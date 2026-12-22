# Tests

These drive the app in Chrome the way a thumb would (phone-sized screen, touch taps and swipes). Run all seven before every push:

    python3 tests/test_app.py       # every day, session, how-to and picture; no field under 16 px (no zoom)
    python3 tests/test_fixes.py     # one check per bug fixed in build 25, so none of them comes back
    python3 tests/test_days.py      # future days are view-only (three ways), coming back to the app, reload mid-session, rest timer
    python3 tests/test_text.py      # every word on every screen: nothing Chris threw out, nothing broken; writes tests/out/all_text.txt
    python3 tests/test_monkey.py    # random use: thousands of taps, typing and Back presses, checked after every step
    python3 tests/test_update.py    # Update app and the offline copy, against a server that caches like GitHub Pages
    python3 tests/test_upgrade.py   # a phone on build 27 (and one on build 24) meeting the current build: Update button and plain reopen

Needs Python with Playwright and Pillow, and Google Chrome at /usr/bin/google-chrome. Screenshots land in tests/out/.

What they can't do: run on an iPhone or in Safari. Anything iPhone-only (taps, the keyboard, scrolling feel) still needs a look on the phone.
