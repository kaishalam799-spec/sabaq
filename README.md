# Sabaq

A short daily lesson on industrial automation, electronics and robotics, as an app you install on your phone.

## 📲 Install on your phone: **https://kaishalam799-spec.github.io/sabaq/install.html**

Free, and **no GitHub account or sign-in is needed**. Open the link in Chrome (Android) or Safari (iPhone) and tap **Install**. If it opened inside WhatsApp or Instagram, tap **⋮ → Open in Chrome** first. You don't need to download anything from this GitHub page. To send it to friends, use **Share with friends** at the bottom of the app.

A 90-lesson course. All lessons are stored in this repository and published free with GitHub Pages: no API key, no subscription and nothing to run each day.

How the app hands out lessons (it keeps your progress on your phone):

- Lesson 1 opens the first time you use the app. After that, **one new lesson opens every day at 6:00 AM India time**.
- Want more today? Tap **Read next lesson** at the end of a lesson. Your next new lesson still comes at the following 6:00 AM, so read 1, 2 and 3 today and you get Lesson 4 tomorrow.
- Missed some days? Those lessons open anyway and wait for you, marked **NEW** in the **Logbook**.
- Every lesson you have opened is in the **Logbook**, and **← Lesson N** goes back one lesson.

## Setup

1. GitHub Pages: **Settings → Pages → Source: Deploy from a branch → `main`, `/ (root)`**.
2. Open `https://<your-github-username>.github.io/sabaq/` on your phone and install it:
   - Android (Chrome): ⋮ menu → **Install app** or **Add to Home screen**.
   - iPhone (Safari): Share → **Add to Home Screen**.

Levels (beginner, advanced) and languages (English, Hindi) are chosen in the app.

## Files

- `index.html`, `sw.js`, `manifest.webmanifest`, `icon-*.png`, `apple-touch-icon.png`: the phone app (works offline for lessons already opened).
- `lessons/NNN/<level>-<language>.json`: the lessons; `lessons/index.json` is the list the app reads.
- `glossary/`: every term from the course, per language, for the app's **Look up** box.
- `scripts/generate.py`: the 90-topic curriculum, the lesson format, and (optional) writing lessons with the Claude API.
- `scripts/save_lessons.py`: saves lessons written without the API (checks them, then rebuilds the index and glossaries).
- `.github/workflows/daily.yml`: optional, run by hand: writes lessons with the Claude API if you ever add an `ANTHROPIC_API_KEY` secret.

## Add or change lessons without an API key

Put the files in a folder like `batch/12/beginner-English.json` (one sub-folder per lesson number), then:

```bash
python scripts/save_lessons.py batch
```

## Push commands

```bash
git remote add origin https://github.com/<your-github-username>/sabaq.git
git push -u origin main
```
