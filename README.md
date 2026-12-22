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

The build number lives in four places and all four move together (the test suite checks they match):

1. `const VERSION` in `app.js` (shown at the bottom of Body)
2. `<meta name="app-version">` in `index.html`
3. the `?v=` on `app.css` and `app.js` in `index.html` (a new address each build, so a phone can never reuse an older script)
4. `CACHE` in `sw.js` (`training-v` + number)

`KEEP` in `sw.js` (pictures, icons, fonts) only changes when a picture is replaced under the same file name. Pictures are kept on the phone from build to build.

Before pushing, run the four test scripts in `tests/` (see `tests/README.md`). Pushing to `main` publishes it. Phones pick it up the next time the app is opened with a connection, or straight away with Body → Update app.
