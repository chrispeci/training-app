# training-app

Personal training and food app. Phone-first, works offline, add it to your home screen.

- Program content: `data/program.json` (sessions, food, rules) and `data/howto.json` (steps, photos, videos).
- Everything you log stays on the phone (browser storage). Use Body → Backup now and then.
- Exercise photos: [free-exercise-db](https://github.com/yuhonas/free-exercise-db) (public domain). Files named `photos/s_*.jpg` are stills from YouTube videos their makers published under the Creative Commons Attribution (CC BY) licence; each how-to screen credits its source:
  - "Elephant walk: best lower back and hamstring stretch" by Kit Laughlin (Stretch Therapy): https://www.youtube.com/watch?v=Fu01tG0aYiM
  - "Pike Push Up with Feet Elevated" by Lance Goyke: https://www.youtube.com/watch?v=Z7QvNiUtjwQ
  - "How To Do Archer Push-up" by Fitness Volt: https://www.youtube.com/watch?v=ZHNruO0JYW0
  - "Copenhagen plank - short lever" by Kim Schaper: https://www.youtube.com/watch?v=AQ6VzxaJem0
  - "Suitcase Carry For Core Strength & Endurance" by REACH Rehab + Chiropractic Performance Center: https://www.youtube.com/watch?v=rMQZYi4mJ5o
  - "Single Leg Sit to Stand" by Onyx Athletic Perfomance: https://www.youtube.com/watch?v=shXvZcZBs0Q
  - "How to L Sit with Perfect form | L Sit Progressions" by Termar Lawton: https://www.youtube.com/watch?v=KsYapfzQh4A
  - "Are You Doing DIPS Correctly? AVOID MISTAKES! [BARS + RINGS]" by School of Calisthenics: https://www.youtube.com/watch?v=ZHvuqzdaZUQ
  - "4 Isometric Strength Exercises for Neck Pain" by Physio REHAB (Tim Keeley): https://www.youtube.com/watch?v=j9Gy2HFo7W0
  - "How to Perform Muscle Ups - MU Training Progressions" by Top Form Fitness: https://www.youtube.com/watch?v=rrQ3SKHMtdM

## Publishing a new build

The build number lives in three places and all three move together (the test suite checks they match):

1. `const VERSION` in `app.js` (shown at the bottom of Body)
2. `<meta name="app-version">` in `index.html`
3. the `?v=` on `app.css` and `app.js` in `index.html` (a new address each build, so a phone can never reuse an older script)

Before pushing, run the test scripts in `tests/` (see `tests/README.md`). Pushing to `main` publishes it. Phones pick it up the next time the app is opened with a connection, or straight away with Body → Update app.

## The offline helper (`sw.js`): leave it exactly as it is

`sw.js` does not change from build to build. Not the cache name, not a comment: one changed byte counts. (Its own comment saying to bump `CACHE` with every build is out of date, and stays, because fixing it would be a change.) It doesn't need to change: on every open it asks the server for the app files first and saves what it gets, so a new build reaches the phone through the helper that is already there.

Why it matters: when the file changes, every phone installs a new helper while the app is open and the old one is swapped out underneath the page. Builds 25 to 27 did that on every release. While testing build 28 it stalled: build 27 phone, Update pressed, app reopened within the minute, blank page that never loaded (Chrome, about every second try). With the file untouched nothing is swapped and the stall can't happen. `tests/test_app.py` fails if the file's fingerprint changes.

If the offline logic itself ever has to change:

- Don't call `skipWaiting()` during install. Have the new helper answer a message instead (`self.addEventListener('message', e => { if (e.data === 'skip') self.skipWaiting(); })`) and have the page send `'skip'` when it finds a helper waiting. In testing that freed every stalled case at once; asking the registration to update again did not.
- Add a "reopen straight after the update" check for the changed-helper case to `tests/test_upgrade.py` and run it several times over (`python3 tests/test_upgrade.py 5`). The stall came and went from run to run.
- Then update the fingerprint in `tests/test_app.py`.

Pictures, icons and fonts are saved once and kept from build to build (`KEEP` in `sw.js`). The saved copy goes by file name, so a replaced picture needs a new file name.
