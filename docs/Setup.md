# AvenirStudio — Complete Setup Guide

This project is a suite controlled from one **GUI** (MoneyPrinter Studio):

- **Studio** — multi-channel scripted videos (Pexels or AI footage) → scheduled
  YouTube uploads. *The main, fully-working tool.*
- **Modules** — the classic tools: YouTube Shorts (AI images), Twitter Bot,
  Affiliate Marketing, Local Business Outreach.
- **Setup** — readiness checks + config for everything.

It spans **three independent Python environments** (kept separate on purpose):

| Environment | Python | Used by | Required for |
|---|---|---|---|
| `MoneyPrinterTurbo/.venv` | 3.14 | Studio video engine + the GUI itself | **Studio** (core) |
| `Wan2GP/.venv` | 3.10/3.11 | Local AI video (WanGP) | AI footage (optional) |
| `venv` (repo root) | 3.12 | Classic engines (Selenium/Ollama) | **Modules** (optional) |

## Launch the GUI
Double-click **`studio/run_gui.bat`**, or from the terminal menu (`python src/main.py`)
choose **option 6**. The GUI opens in your browser.

---

## 1. Studio (core — do this first)
The MoneyPrinterTurbo venv runs both the video engine and the GUI.

```powershell
cd MoneyPrinterTurbo
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-py314.txt
cd ..
```
Then, in the GUI **Settings**, add a free **Pexels** key (footage). That's enough
to write scripts and generate videos. Details: [Studio.md](Studio.md),
[MoneyPrinterTurbo.md](MoneyPrinterTurbo.md).

## 2. YouTube auto-upload (optional)
For scheduled uploads with metadata + thumbnails, do the one-time Google OAuth
setup and connect each channel: **[studio/youtube_setup.md](../studio/youtube_setup.md)**.
Thumbnails: upload your own per video in **Content** (Gemini auto-gen is paid).

## 3. AI video with WanGP (optional)
To generate footage instead of using Pexels (per video, `visual_source = ai`),
install WanGP into `Wan2GP/`: **[studio/wangp_setup.md](../studio/wangp_setup.md)**.
Needs an NVIDIA GPU; it's slow, so use it selectively.

## 4. Classic tools / Modules (optional — "later")
These reuse the original MPV2 engines and need MPV2's **own** environment:

```powershell
# from the repo root
copy config.example.json config.json
py -3.12 -m venv venv          # classic tools target Python 3.12
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```
Then:
- Install & run **Ollama** (`ollama pull llama3.2:3b`) — classic tools use it for text.
- Create a **Firefox profile** logged into your YouTube/Twitter accounts; put its
  path in **Setup → Firefox profile** (and per account on the Modules pages).
- For **Outreach**: install **Go**, then set the niche + SMTP (Gmail app password)
  on the **Setup** page.
- Add accounts on each **Modules** page (saved to `.mp/*.json`), then use the
  Generate/Post/Run buttons. Actions run via `src/actions.py` in this venv.

> Until step 4 is done, the Modules pages let you configure accounts but the
> action buttons will say the MPV2 environment isn't set up. Studio (steps 1–3)
> works independently.

---

## Readiness at a glance
The GUI **Setup** page shows green/red for each item above. Secrets and data
(`config.json`, `studio/channels.xlsx`, `studio/tokens/`, `studio/client_secret.json`,
`studio/thumbnails/`, `.mp/`, the vendored `MoneyPrinterTurbo/` and `Wan2GP/`)
are git-ignored.
