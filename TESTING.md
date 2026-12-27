# Testing Stellite NX (test build)

Thanks for helping test. This build plays exactly like the normal one, but it also keeps a small log of every song
so we can see what happened when the game shows a **GOOD** (or a miss) instead of a PERFECT.

## How to test
1. Unzip and run `Stellite.exe` like the normal version. Set your instrument, keys and overdrive as usual.
2. Play songs normally. Slower songs and songs where you got Goods before are the most useful, with **Auto overdrive on**.
3. Leave **Settings > Test logging** on (it is on by default). After each song the feed says
   `Test log saved: testlogs/...` and how many GOODs it saw.
4. When you're done, open **Settings > Make test report**. It makes `Stellite-test-report-<date>.zip` next to
   `Stellite.exe` and opens the folder. Send that zip, plus a screenshot of the results screen of any song that wasn't
   100% Perfect (the stats panel: Perfect / Good / Missed notes / Avg. input time).

## What's in a log
Per song, in `testlogs/<date>_<song>_<instrument>/`:
- `keys.csv`: every key Stellite pressed and let go, with the reason
- `frames.csv`: for every frame, how much the label under the combo looks like PERFECT and like GOOD
- `events.csv`: the feed (song found, chart synced, overdrive planned) and the chart's clock
- `goods/`: a 1-second clip of the highway and label around every GOOD
- `summary.json`: Stellite version, screen size, song, instrument and your timing settings

No screenshots of anything outside the note highway and the judgment label are saved, and nothing is uploaded:
the zip only goes where you send it. A song's logs are usually well under 1 MB.
