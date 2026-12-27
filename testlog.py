# Stellite NX - test logging (for testers: small logs that show exactly what happened in a song)
#
# Copyright (C) 2026 Starborne. Part of a work based on Stellite by Jinx (https://github.com/JinxTheCatto/Stellite);
# free software under the terms of the GNU Affero General Public License version 3 (see LICENSE).
# It comes WITHOUT ANY WARRANTY.
#
# While test logging is on, every stretch of play (play key on, one song) gets a folder in testlogs/:
#   keys.csv     every key Stellite pressed or let go, with the reason (overdrive included)
#   frames.csv   every frame: how much the game's label looks like PERFECT and like GOOD
#   events.csv   the app's feed (song found, chart synced, overdrive planned...) and the chart's clock
#   goods/       a short clip (label + highway) around every GOOD the game showed
#   summary.json version, screen, song, instrument, chart, timing settings, what was counted
# "Make test report" zips all of it into one small file to send.

from __future__ import annotations

import json
import os
import queue
import re
import threading
import time
import zipfile
from collections import deque

import cv2
import numpy as np

# The PERFECT / GOOD templates were cut from 1440p recordings: labels are scaled to that size first,
# so any screen size scores the same way.
JUDGE_REF_H = 1440.0
GOOD_LEVEL = 0.88


class Judge:
    def __init__(self, res_dir: str):
        self.tpl = {}
        for name in ("perfect", "good"):
            t = cv2.imread(os.path.join(res_dir, "assets", "judge", name + ".png"), cv2.IMREAD_GRAYSCALE)
            if t is not None:
                self.tpl[name] = [cv2.resize(t, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s != 1.0 else t
                                  for s in (1.0,)]

    def normalize(self, label_gray: np.ndarray, screen_h: int) -> np.ndarray:
        f = JUDGE_REF_H / float(screen_h)
        if abs(f - 1.0) > 0.01:
            label_gray = cv2.resize(label_gray, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        return label_gray

    def scores(self, norm: np.ndarray):
        """(perfect, good) for a label already scaled to 1440p."""
        region = norm[75:min(norm.shape[0], 210), 0:min(norm.shape[1], 320)]
        out = []
        for name in ("perfect", "good"):
            best = 0.0
            for t in self.tpl.get(name, []):
                if region.shape[0] >= t.shape[0] and region.shape[1] >= t.shape[1]:
                    best = max(best, float(cv2.matchTemplate(region, t, cv2.TM_CCOEFF_NORMED).max()))
            out.append(best)
        return out[0], out[1]


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (text or "").lower())[:40] or "nosong"


class TestLog:
    CLIP_BEFORE = 0.6   # seconds kept before a GOOD shows up
    CLIP_AFTER = 0.25

    def __init__(self, app_dir: str, res_dir: str, version: str, screen_h: int):
        self.root = os.path.join(app_dir, "testlogs")
        self.app_dir = app_dir
        self.version = version
        self.screen_h = screen_h
        self.judge = Judge(res_dir)
        self.active = False
        self.t0 = 0.0
        self.folder = ""
        self.meta = {}
        self._q = None
        self._thread = None
        self._lock = threading.Lock()

    # ---- main loop side (cheap) ----
    def start(self, t0: float, meta: dict):
        os.makedirs(self.root, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        name = f"{stamp}_{_slug(meta.get('song'))}_{meta.get('instrument', '')}"
        self.folder = os.path.join(self.root, name)
        os.makedirs(os.path.join(self.folder, "goods"), exist_ok=True)
        self.t0 = t0
        self.meta = dict(meta, version=self.version, started=time.strftime("%Y-%m-%d %H:%M:%S"))
        self.frames = []
        self.events = []
        self.goods = []
        self.ring = deque()
        self.pending = []      # goods waiting for the frames after them
        self._good_on = False
        self._last_good = -1e9
        self._q = queue.Queue(maxsize=600)
        self.active = True
        self._thread = threading.Thread(target=self._run, name="test-log", daemon=True)
        self._thread.start()

    def frame(self, t: float, highway_gray: np.ndarray, label_gray: np.ndarray, playing: bool):
        if not self.active:
            return
        small = cv2.resize(highway_gray, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
        try:
            self._q.put_nowait((t, small, np.ascontiguousarray(label_gray), playing))
        except queue.Full:
            pass  # never slow the player down

    def event(self, t: float, kind: str, text: str = ""):
        if self.active:
            with self._lock:
                self.events.append((t - self.t0, kind, text.replace("\n", " ")))

    def stop(self, trace, keys, extra: dict | None = None):
        if not self.active:
            return None
        self.active = False
        self._q.put(None)
        self._thread.join(timeout=10)
        t0 = self.t0
        with open(os.path.join(self.folder, "keys.csv"), "w") as f:
            f.write("time_s,key,action,reason\n")
            for t, lane, down, why in list(trace):
                if t >= t0:
                    f.write(f"{t - t0:.4f},{keys[lane] if 0 <= lane < len(keys) else 'overdrive'},"
                            f"{'down' if down else 'up'},{why}\n")
        with open(os.path.join(self.folder, "frames.csv"), "w") as f:
            f.write("time_s,playing,perfect,good\n")
            for t, playing, p, g in self.frames:
                f.write(f"{t:.4f},{int(playing)},{p:.3f},{g:.3f}\n")
        with open(os.path.join(self.folder, "events.csv"), "w", encoding="utf-8") as f:
            f.write("time_s,kind,text\n")
            with self._lock:
                for t, kind, text in self.events:
                    f.write(f"{t:.4f},{kind},\"{text.replace(chr(34), chr(39))}\"\n")
        if (not self.frames or self.frames[-1][0] < 5.0) and not self.goods:
            # a few seconds of nothing (play switched on and off, song picked right after): not worth a log
            import shutil
            shutil.rmtree(self.folder, ignore_errors=True)
            return None
        summary = dict(self.meta)
        summary.update(extra or {})
        summary["goods_seen"] = [round(g, 3) for g in self.goods]
        summary["frames"] = len(self.frames)
        summary["seconds"] = round(self.frames[-1][0], 1) if self.frames else 0.0
        with open(os.path.join(self.folder, "summary.json"), "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=1)
        return self.folder, len(self.goods)

    # ---- worker ----
    def _run(self):
        while True:
            item = self._q.get()
            if item is None:
                break
            t, small, label, playing = item
            rel = t - self.t0
            norm = self.judge.normalize(label, self.screen_h)
            p, g = self.judge.scores(norm)
            self.frames.append((rel, playing, p, g))
            lab_small = cv2.resize(norm, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
            self.ring.append((rel, small, lab_small, p, g))
            while self.ring and rel - self.ring[0][0] > self.CLIP_BEFORE + self.CLIP_AFTER + 0.2:
                self.ring.popleft()
            is_good = g >= GOOD_LEVEL and g > p
            if is_good and not self._good_on and rel - self._last_good > 0.15:
                self.goods.append(rel)
                self.pending.append(rel)
                self.event(t, "good", "GOOD on screen")
            if is_good:
                self._last_good = rel
            self._good_on = is_good
            for tg in list(self.pending):
                if rel >= tg + self.CLIP_AFTER:
                    self.pending.remove(tg)
                    self._clip(tg)
        for tg in self.pending:
            self._clip(tg)

    def _clip(self, tg: float):
        frames = [r for r in self.ring if tg - self.CLIP_BEFORE <= r[0] <= tg + self.CLIP_AFTER]
        if not frames:
            return
        try:
            h = max(max(r[1].shape[0], r[2].shape[0]) for r in frames)
            w = frames[0][1].shape[1] + frames[0][2].shape[1]
            w, h = w - w % 2, (h + 20) - (h + 20) % 2
            path = os.path.join(self.folder, "goods", f"good_{tg:08.3f}s.mp4")
            vw = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 20.0, (w, h))
            for rel, hw, lab, p, g in frames:
                canvas = np.zeros((h, w, 3), np.uint8)
                canvas[20:20 + lab.shape[0], :lab.shape[1]] = cv2.cvtColor(lab, cv2.COLOR_GRAY2BGR)[:h - 20, :w]
                x = lab.shape[1]
                canvas[20:20 + hw.shape[0], x:x + hw.shape[1]] = cv2.cvtColor(hw, cv2.COLOR_GRAY2BGR)[:h - 20, :w - x]
                cv2.putText(canvas, f"t={rel:8.3f}s  perfect {p:.2f}  good {g:.2f}", (4, 14),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1, cv2.LINE_AA)
                vw.write(canvas)
            vw.release()
        except Exception:
            pass


def make_report(app_dir: str) -> str | None:
    """Zip every test log into one file next to the app. Returns its path, or None if there's nothing."""
    root = os.path.join(app_dir, "testlogs")
    if not os.path.isdir(root) or not os.listdir(root):
        return None
    path = os.path.join(app_dir, time.strftime("Stellite-test-report-%Y%m%d-%H%M%S.zip"))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, names in os.walk(root):
            for n in names:
                full = os.path.join(base, n)
                z.write(full, os.path.relpath(full, app_dir))
    return path
