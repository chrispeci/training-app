# training-app

Personal training and food app. Phone-first, works offline, add it to your home screen.

- Program content: `data/program.json` (sessions, food, rules) and `data/howto.json` (steps, photos, videos).
- Everything you log stays on the phone (browser storage). Use Body → Backup now and then.
- Exercise photos: `photos/L_*.jpg` are full-size copies from [free-exercise-db](https://github.com/yuhonas/free-exercise-db) (public domain). `photos/s_*.jpg` are stills from YouTube videos their makers published under the Creative Commons Attribution (CC BY) licence. The app shows no credit line on screen (owner's call, 22 Dec 2026), so the credit lives here and in `data/howto.json` (`source` on each exercise). Every still comes from one of these videos:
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
  - "Banded shoulder dislocates" by Trainer Mira: https://www.youtube.com/watch?v=Z-I-YoxN55w
  - "McGill Big 3: Cómo Hacerlos Bien para Fortalecer el Core y Proteger la Espalda" by Lorena Pazzi Fitness: https://www.youtube.com/watch?v=Kz_pVWfk460
  - "How to do a Half Kneeling Hip Flexor Stretch Against a Wall or Couch" by Get Strong with Emily: https://www.youtube.com/watch?v=hNdECbXkQHk
  - "Wall quadriceps-hip flexor stretch; solo and partner versions | Stretch Therapy" by Kit Laughlin (Stretch Therapy): https://www.youtube.com/watch?v=0-WMSkf-kg4
  - "Seated Forward (Paschimottanasana) | yoga oefeningen" by Gezond10: https://www.youtube.com/watch?v=nwdyOjT-lW0
  - "Sphinx Pose | yoga oefeningen" by Gezond10: https://www.youtube.com/watch?v=7YPzCoGp5Pg
  - "Pigeon Pose | The King of Hip Openers | yoga oefeningen" by Gezond10: https://www.youtube.com/watch?v=NnB3aC_yiOQ
  - "Rotation Right pose (Chakrasana right) | yoga oefeningen" by Gezond10: https://www.youtube.com/watch?v=XXJDeuixZ80
  - "Aprenda a BANANEIRA (Handstand) em 2 PASSOS" by MoveRio: https://www.youtube.com/watch?v=b4lwta1G1Zs
  - "Single-arm lat stretch" by Kim Schaper: https://www.youtube.com/watch?v=ThFRQ31Ycpw
  - "How to Do a 90:90 Static Stretch" by Get Strong with Emily: https://www.youtube.com/watch?v=HtYIESq_D-g
  - "How to do a Floor Pigeon Stretch" by Get Strong with Emily: https://www.youtube.com/watch?v=hjrk_325law
  - "How to do a Reverse Tabletop to Foldover Dynamic Stretch" by Get Strong with Emily: https://www.youtube.com/watch?v=vlMyOJiJczo
  - "Hamstring Stretch" by Motion: https://www.youtube.com/watch?v=9N0qvQblZXk
  - "Cherie demos chair piriformis | Hip pain and sciatica self-treatment | Stretch Therapy" by Kit Laughlin (Stretch Therapy): https://www.youtube.com/watch?v=IoJWQyZ86Wg
  - "Scapular Push Ups" by Onyx Athletic Perfomance: https://www.youtube.com/watch?v=HXrvjjeYucg
  - "Foam roller thoracic spine extension movement and mobility | Feat. Tim Keeley | No.26 | Physio REHAB" by Physio REHAB: https://www.youtube.com/watch?v=qCrYe698zJU
  - "Yoga Stretch & Strengthening Routine for Wrists and Forearms" by Kim Robinson Yoga: https://www.youtube.com/watch?v=ozovyG4DCl8
  - "5 Simple Chair Yoga Poses to Feel Amazing Every Day #ChairYoga #YogaForBeginners #FeelAmazing" by Yoga ETC with Tina: https://www.youtube.com/watch?v=WDwvYzkwVV4
  - "Sandsack Training / Boxen lernen für Anfänger am Sandsack" by Coach Ferhat: https://www.youtube.com/watch?v=F1UYaW4q9bY
  - "How to Lacrosse Ball Roll Your Glutes" by Get Strong with Emily: https://www.youtube.com/watch?v=n1kKEzJt29M
  - "How to do a Half Kneeling Dynamic Hip Flexor Stretch" by Get Strong with Emily: https://www.youtube.com/watch?v=ZDlarMAc6hA
  - "90/90 Trail Leg Liftoffs | 5-Level Hip Internal Rotation Progression" by Ethos: https://www.youtube.com/watch?v=kcXzSB4QT-s
  - "Step Into a Cupping Appointment" by Southern California University of Health Sciences: https://www.youtube.com/watch?v=1fIEzHldM4k
  - "Arm Swings as Chi-Gong with Dan" by Mark Rauterkus: https://www.youtube.com/watch?v=3WI5Y_AWSYg
  - "Toe Touch" by Paleo University: https://www.youtube.com/watch?v=2QPIzYHM5_8
  - "How to do a Deep Squat Hold" by Get Strong with Emily: https://www.youtube.com/watch?v=HUFXoff6y_M
  - "“How to Sit in Vajrasana(Thunderbolt) Pose Correctly | Improve Digestion & Calm Your Mind”" by Byra Conscious: https://www.youtube.com/watch?v=zM61jNpBL-w
  - "How to do a Prone Y Raise" by Get Strong with Emily: https://www.youtube.com/watch?v=YpE7HmoJ2wY

## What a day's log holds

One entry per day in the phone's browser storage (`day:YYYY-MM-DD`), plus `settings`.

- `done[key]` is a tick and `missed[key]` is a cross. Every checklist box is one box with three states: blank, tick, cross. Meals use `meal_<name>`; the line under a crossed meal ("What did you have?") is `had[<name>]`, and the export leaves that meal's planned calories and protein out.
- `sets[slot]` is the reps for each set. `setLoads[slot]` is the weight typed for each set (an empty one follows the set before it). `loads[slot]` is the weight the card started from that day; it is pinned the first time anything on the card is logged, an empty one included, so typing on a card can't move its own starting point. `setHeld[slot]` marks weights that were put on a set only to hold it while an earlier set was changed (a set already done keeps its weight); such a set lets go again if its reps are deleted.
- `move` (walk or ride) and `protein` (beef or chicken) are kept with the day once the walk box or a meal box is marked, so changing the default later doesn't rewrite days already logged.
- `settings.loads[exercise]` is the weight on the last set done, which the next session starts from (`settings.loadDates` says which day it came from, so logging an older day never overwrites a newer one).
- Days ahead of today are view-only everywhere.

## Back

Everything that opens on top of a tab (session, how-to, library, a list, the picture viewer) is one step in the phone's Back history, numbered with how many things are open at that step (`history.state.n`). When Back lands on a step the app closes things until that many are open (`popstate` in `app.js`). For about a quarter of a second after a screen closes, taps are ignored, so the second tap of a double tap can't press what was underneath. Tests that open or close screens by setting `S.stack` directly have to set the step number too (`SYNC` in the test scripts).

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

Pictures, icons and fonts are saved once and kept from build to build (`KEEP` in `sw.js`). The saved copy goes by file name, so a replaced picture needs a new file name. The page itself fetches every picture in the background a few seconds after opening (`savePhotos` in `app.js`), so the whole set is there offline, and once per build it drops saved pictures the how-tos no longer use (`prunePhotos`).
