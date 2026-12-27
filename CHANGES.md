# Changes from the original Stellite

Stellite NX starts from **Stellite** by Jinx (https://github.com/JinxTheCatto/Stellite), including the Stellite v2 song
chart and overdrive release by Jinx and theyhating. These are the changes made for Stellite NX. Each changed file also says so in its header.

Starborne's main additions: the Stellite NX app (with your own keys and hotkeys), automatic song detection and the
lift (diamond) note fix. The list below covers every change, as the license asks.

## 2026-10-17
- `engine.py` (new): the screen reading and timing were rewritten: note tracking across frames, note speed learning,
  predicted press times, a key scheduler (minimum key-up time, release gaps), hold notes followed along their trails
  (also through overdrive glow and side-by-side holds), lift notes released on time, a debug overlay, debug videos
  and a replay tool.
- `winio.py` (new): Windows key presses with scan codes, hotkeys, timer resolution and screen capture.
- `bot.py`: rebuilt around the new engine, with `config.json` defaults and migration from the original config format.

## 2026-10-18
- Merged with Stellite v2: song charts from fnfpaths (`charts.py`), chart sync and the in-game song timer
  (`overlay.py`, unchanged from Stellite v2).
- `chartassist.py` (new): the chart helps the screen with exact sustain ends and notes the screen missed, only while
  the two agree. The screen engine always plays on its own as well, so when the chart is wrong, missing or out of
  sync, notes still get pressed from the screen.
- `songdetect.py` (new): finds the song on screen (Up Next, playlists, in song) with Windows' text reader.
  Fast indexed matching; a title with its artist loads on the first look.
- `charts.py`: saved charts are used right away and refreshed in the background, charts are read once and saved,
  reading runs in separate processes, and every chart for your instrument can be made ready ahead of time.
- `core.py` (new): the player as one class shared by the app and the console version, with instrument, overdrive,
  song detection and timing controls.
- `app.py` and `ui/` (new): the Stellite NX app window (pywebview), with lane keys, play key, overdrive key, hotkeys and
  settings changeable in the app, and an About screen with the license and credits.
- Overdrive can be pressed automatically on the fnfpaths path (off by default).
- `build_exe.bat`, `make_release.bat`, `tools/make_release.py` (new): build `Stellite.exe` and the release zips.
- `README.md`, `NOTICE.md`, `CHANGES.md`: rewritten / new. `update.bat` was removed (it pulled the original repo over
  this one).

## 2026-10-19 (1.1.0)
- `charts.py` (ChartSync): the chart stays lined up much better. It follows the song with a local fit over the latest
  notes (fnfpaths' tempos are rounded to whole bpm, so a chart slowly runs ahead or behind), locks about 2 seconds
  sooner at the song start, shifts back into place after a lag spike, waits a few seconds before giving up on an
  outdated part of a chart, and looks for the song close to where it was when it does.
- Each chart's timing is learned while you play and saved next to it (`data/charts/*.timing.json`), so a song you
  played before lines up tightly from its first note.
- `engine.py`: lift arrows no longer feed the chart sync (fnfpaths charts from before the lift rework don't have
  them, which made the sync drop in lift-heavy songs).

## 2026-10-23 (1.1.1)
- Automatic overdrive no longer goes off on top of other key presses. fnfpaths' activation spot is the middle of the
  gap before the first overdrive note, but the game can have things in that gap the chart doesn't (a lift, a key
  being let go), and an overdrive press landing on one of those could turn that note into a Good. Now the key
  scheduler presses overdrive itself, at the moment of the window furthest from any key going down or up, and lets
  go of taps that are only lingering (nothing left to play in that lane) a moment before.

## 2026-10-24 (1.1.2)
- From a 3-song recording on 1.1.1: overdrive went off 25-70 ms clear of every note press, and the notes around each
  activation were pressed within a few ms of the chart, so the presses themselves are on time.
- Fixed: a note key could be let go after only 0.5 ms (when the next note in that lane was very close), or 12-23 ms
  (when it was cleared just before overdrive). Keys now always stay down long enough for the game to see the press,
  and only keys that have been down longer than a normal tap are cleared before overdrive.
- Debug video (F5): every frame's PERFECT / GOOD label is now scored into the `_frames.csv`, so a run can be checked
  from the small CSV files alone, without the video.

## 2026-10-24 (1.1.3)
- Found the overdrive Goods: from a Through the Fire and Flames run on 1.1.2 (drums, 26 activations), every one of
  the 26 Goods came from an overdrive press and nothing else. Fortnite counts the overdrive key as a hit on the next
  note: the note disappears and the combo goes up the moment overdrive is pressed, before the note's own key goes
  down (also with no key held at all). Pressed 30-70 ms before that note, as 1.1.0-1.1.2 did, it's judged Good.
- Automatic overdrive now presses the overdrive key on the first overdrive note itself, 1.5 ms before that note's own
  key (at the time the screen sees it, or the chart's if the screen hasn't seen it), so the game reads it as a
  Perfect hit on that note. `overdrive_offset_ms` still shifts it.
- Taps are no longer let go early before overdrive (held keys turned out not to matter).

## 2026-10-24 (1.1.4)
- 1.1.3 took Through the Fire and Flames from 26 overdrive Goods to 1. That last one: letting go of the overdrive key
  counts as a lift too. Overdrive came up 40 ms after it went down, 121 ms before a lift arrow in another lane, and the
  game took that lift right then, early, as a Good (lifts 190 ms or more away were left alone).
- The overdrive key now stays down until the next lift arrow if one comes within 0.3 s and is let go 1.5 ms before
  it (a Perfect on that lift), otherwise it comes up after 40 ms as before.

## 2026-10-24 (1.1.5)
- 1.1.4 took Through the Fire and Flames to 0 Goods. The one miss left was a lift arrow 88 ms behind an L note
  (about 4:06): the screen only made it out faintly in the last ~30 ms before the line, and a faint arrow that
  first shows up that close is normally treated as a hit sparkle and ignored. It's now kept when the song's chart
  (synced and agreeing with the screen) has a note in that lane at that moment that no other screen note has taken.

## 2026-10-25 (1.1.6-test)
- Test build for testers. `testlog.py` (new): with Settings > Test logging on (the default in test builds) every song
  gets a small folder in `testlogs/`: every key press and release with its reason, the PERFECT / GOOD label scored
  on every frame, the feed and the chart's clock, and a 1-second clip of the highway and label around each GOOD.
  Settings > Make test report zips them into one file to send. `TESTING.md` explains it for testers.
- The PERFECT / GOOD scoring (test logs and the F5 debug video) now scales the label to the 1440p size its templates
  come from, so it works on 1080p, 1440p and 4K screens alike.

## 2026-11-01 (1.1.7-test)
- From testers' logs (97 songs on 1.1.6-test, 84 GOODs): 26 of the GOODs were overdrive activations, and they all
  had one thing in common. The overdrive key plays the note it lands on, so that note's own key, pressed 1.5 ms later,
  is taken by the game as an early hit on the next note or lift in the same lane, if one comes within about 150 ms.
  That happened on 27 activations and 26 of them were GOODs; on the other 109 activations (nothing close behind in
  that lane) there were none.
- In that case the overdrive key now plays the note alone: its own key isn't pressed, and when the next thing in that
  lane is a lift, the overdrive key stays down and is let go on the lift instead. Holds and everything else are
  played as before.

## 2026-11-15 (1.1.8-test)
- Screen capture tries every graphics adapter before giving up, and when Windows refuses to let Stellite copy the
  screen (COMError -2005270524, DXGI_ERROR_UNSUPPORTED, usual on laptops with two graphics chips) it now says so
  in plain words with the fix (Windows Graphics settings: Stellite.exe on Power saving / High performance).
- Song detection works on Windows without the English text reader: it uses an installed Latin-script one (Turkish,
  Spanish, German...) and says so in the feed; with none installed the feed says how to add English.
- Sync on GO (button or hotkey) pressed after the song has started no longer restarts the chart from zero at that
  moment, which threw it far off or locked it a few bars wrong. It says it only works on the GO, and Stellite keeps
  looking for the song's place from the notes on screen.
