# Sabaq

A short daily lesson on industrial automation, electronics and robotics, as an app you install on your phone.

Every morning at 6:00 AM India time, a GitHub Action asks Claude for today's lesson (each level and language you choose), saves it in this repository, and GitHub Pages publishes it. The app on your phone picks it up the next time you open it.

## Setup (one time, about 15 minutes)

1. **Create the repository.** On github.com, click **New repository**, name it `sabaq`, set it to **Public**, and leave it empty (no README). Free GitHub Pages needs a public repo. The lessons are public; your API key is not.
2. **Push this folder** to it (see the commands at the bottom).
3. **Add your Claude API key.** Get a key at console.anthropic.com → API Keys. In the repo: **Settings → Secrets and variables → Actions → New repository secret**. Name: `ANTHROPIC_API_KEY`, value: your key.
4. **Turn on GitHub Pages.** **Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main`, folder `/ (root)` → Save.**
5. **Make the first lesson now.** **Actions** tab → **Daily lesson** → **Run workflow**. Wait about 2–4 minutes for a green tick.
6. **Open the app** at `https://<your-github-username>.github.io/sabaq/` on your phone.
   - Android (Chrome): ⋮ menu → **Install app** or **Add to Home screen**.
   - iPhone (Safari): Share → **Add to Home Screen**.

After that, a new lesson appears every morning by itself.

## Settings

In **Settings → Secrets and variables → Actions → Variables**, you can add:

| Variable | Default | Example |
|---|---|---|
| `SABAQ_LANGS` | `English,Hindi` | `English,Hinglish,Telugu` |
| `SABAQ_LEVELS` | `beginner,advanced` | `beginner` |
| `SABAQ_MODEL` | `claude-opus-5-5` | `claude-haiku-5-5` (much cheaper) |

Each level × language is one Claude request per day, so 2 levels × 2 languages = 4 requests a day. Fewer languages or one level costs less.

## Files

- `index.html`, `sw.js`, `manifest.webmanifest`, `icon-*.png`, `apple-touch-icon.png`: the phone app (works offline after the first load).
- `scripts/generate.py`: writes the day's lessons with Claude.
- `.github/workflows/daily.yml`: runs the script every day at 00:30 UTC.
- `lessons/`: one folder per day, plus `index.json` that the app reads.
- `glossary/`: every term from past lessons, per language, for the app's **Look up** box.

## Make a lesson by hand (optional)

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...        # never commit this
python scripts/generate.py           # today's lesson
SABAQ_DATE=2026-12-05 python scripts/generate.py   # a specific day
```

## Push commands

```bash
git remote add origin https://github.com/<your-github-username>/sabaq.git
git push -u origin main
```
