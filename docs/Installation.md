# AvenirStudio — Installation Guide

This guide takes you from a fresh clone to generating and uploading your first scheduled YouTube Short.

---

## Prerequisites

| Requirement | Why | Get it |
|---|---|---|
| **Windows 10/11** | Only OS supported right now | — |
| **Python 3.14** | Runtime for the whole project | [python.org](https://www.python.org/downloads/) |
| **Git** | Cloning and updates | [git-scm.com](https://git-scm.com) |
| **A free Pexels account** | Stock footage API | [pexels.com/api](https://www.pexels.com/api/) |
| **NVIDIA GPU** *(optional)* | AI video generation via WanGP | — |

---

## Step 1 — Clone the repo

```powershell
git clone https://github.com/<your-username>/AvenirStudio.git
cd AvenirStudio
```

---

## Step 2 — Set up the video engine (required)

The video compositing engine runs in its own Python 3.14 virtual environment.

```powershell
# Install vendored MoneyPrinterTurbo (the video engine)
git clone --depth 1 https://github.com/harry0703/MoneyPrinterTurbo.git MoneyPrinterTurbo

cd MoneyPrinterTurbo
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.\.venv\Scripts\python.exe -m pip install sentencepiece==0.2.1   # pre-install binary wheel
.\.venv\Scripts\python.exe -m pip install -r requirements-py314.txt
cd ..
```

**Config:** copy the example and add your Pexels key:

```powershell
Copy-Item MoneyPrinterTurbo\config.example.toml MoneyPrinterTurbo\config.toml
```

Open `MoneyPrinterTurbo\config.toml` and set:
```toml
[app]
pexels_api_keys = ["YOUR_FREE_PEXELS_KEY"]
```

Get a free key at [pexels.com/api](https://www.pexels.com/api/) (instant, no credit card).

---

## Step 3 — Launch the Studio GUI

```powershell
studio\run_gui.bat
```

A browser tab opens at **http://localhost:8501**. That's the control panel for everything.

---

## Step 4 — Add your first channel and script

1. **Channels page** → fill in `channel_id`, `channel_name`, `niche`.
2. **Content page** → pick your channel + format (short/long) → add a row:
   - `status` = `pending`
   - `subject` = short title
   - `script` = the exact narration you want spoken
   - `terms` = comma-separated footage keywords (e.g. `coffee, espresso, cafe`)
3. Save the sheet, then **Generate & Upload → Generate pending**.

The video appears in `MoneyPrinterTurbo/storage/tasks/<id>/final-1.mp4` and the row flips to `generated`.

---

## Step 5 — Connect YouTube for auto-upload *(optional)*

To upload videos from the GUI, do the one-time Google Cloud setup:

1. Create a **Google Cloud project** → enable **YouTube Data API v3**.
2. Create an **OAuth 2.0 Desktop client** → download `client_secret.json` → place it at `studio/client_secret.json`.
3. In the GUI **Channels page** → click **Connect YouTube** next to your channel → sign in.

Full walkthrough: [studio/youtube_setup.md](../studio/youtube_setup.md).

After connecting, use **Generate & Upload → Upload generated** or **Generate + Upload** for a single step.

---

## Step 6 — Set up AI video *(optional, requires NVIDIA GPU)*

For AI-generated footage instead of Pexels (better visual match to your script):

```powershell
# Clone WanGP into the repo root
git clone --depth 1 https://github.com/deepbeepmeep/Wan2GP.git Wan2GP
cd Wan2GP

# Create Python 3.14 venv and install (CUDA 12.8 torch first)
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
.\.venv\Scripts\python.exe -m pip install sentencepiece==0.2.1
.\.venv\Scripts\python.exe -m pip install -r requirements-py314.txt
cd ..
```

Then launch the WanGP WebUI once to download a Wan model:
```powershell
cd Wan2GP
.\.venv\Scripts\python.exe wgp.py
```

Per-video, set `visual_source = ai` in your content sheet to use AI footage instead of Pexels. Full guide: [studio/wangp_setup.md](../studio/wangp_setup.md).

---

## Step 7 — Classic tools *(optional, "later")*

The Twitter Bot, YouTube Shorts (AI images), Affiliate Marketing, and Outreach tools need a separate Python 3.12 environment:

```powershell
Copy-Item config.example.json config.json
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Then configure `config.json` (Firefox profile, Ollama URL, SMTP) via the **Setup** page in the GUI. See [docs/Setup.md](Setup.md) for the full list.

---

## Environment summary

| Environment | Path | Python | Used for |
|---|---|---|---|
| Studio + engine | `MoneyPrinterTurbo/.venv` | 3.14 | GUI, video generation, YouTube upload |
| AI video | `Wan2GP/.venv` | 3.14 | WanGP AI footage |
| Classic tools | `venv/` | 3.12 | Twitter, AFM, Outreach, YouTube Shorts |

---

## What's git-ignored (never committed)

```
MoneyPrinterTurbo/     # vendored engine — clone it yourself (Step 2)
Wan2GP/                # vendored AI video — clone it yourself (Step 6)
venv/                  # classic tools venv
studio/channels.xlsx   # your content (personal)
studio/tokens/         # YouTube OAuth tokens (secret)
studio/client_secret.json  # Google OAuth client (secret)
studio/thumbnails/     # uploaded thumbnails
config.json            # classic tools config (may contain keys)
.mp/                   # account caches
```

---

## Troubleshooting

**"No channels workbook found"** → Run `python -m studio.make_template` from the repo root using the MPT venv.

**"sentencepiece fails to build"** → Pre-install the binary wheel: `.venv\Scripts\python.exe -m pip install sentencepiece==0.2.1` before the main requirements.

**"Could not find a version that satisfies torch"** → Use the PyTorch CUDA index: `--index-url https://download.pytorch.org/whl/cu128`.

**"Slider got unexpected argument show_reset_button"** → WanGP's WebUI needs `gradio==5.50.0`. Run `.venv\Scripts\python.exe -m pip install gradio==5.50.0`.

**YouTube upload quota exceeded** → The default is ~6 uploads/day per Google Cloud project. Request an increase via the Google Cloud console.
