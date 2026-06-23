<div align="center">

<img src="https://img.shields.io/badge/AvenirStudio-v1.0-FF4B6E?style=for-the-badge&logoColor=white" alt="AvenirStudio"/>

# AvenirStudio

**An AI-powered content studio that turns your scripts into polished short videos and auto-uploads them to YouTube — with zero LLM required.**

Write your own scripts in a spreadsheet. The engine handles voiceover, footage, subtitles, compositing, and scheduled publishing.

[![Python 3.14](https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue?style=for-the-badge)](LICENSE)
[![Platform: Windows](https://img.shields.io/badge/Platform-Windows-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://microsoft.com/windows)
[![GPU: NVIDIA](https://img.shields.io/badge/GPU-NVIDIA_CUDA-76B900?style=for-the-badge&logo=nvidia&logoColor=white)](https://developer.nvidia.com/cuda)

<img src="https://img.shields.io/badge/Stock_Footage-Pexels-05A081?style=flat-square&logo=pexels&logoColor=white"/>
<img src="https://img.shields.io/badge/AI_Video-WanGP-FF6B35?style=flat-square"/>
<img src="https://img.shields.io/badge/TTS-edge--tts_(free)-4CAF50?style=flat-square"/>
<img src="https://img.shields.io/badge/Upload-YouTube_Data_API-FF0000?style=flat-square&logo=youtube&logoColor=white"/>

</div>

---

## What is AvenirStudio?

AvenirStudio is a multi-channel YouTube content studio you control from a **stylish browser GUI** — no terminal required. You write the scripts; the engine does everything else.

```
Your script  →  AI voiceover  →  Stock footage (or AI-generated clips)
             →  Burned-in subtitles  →  Background music  →  Final 9:16 Short
             →  Custom thumbnail  →  Scheduled YouTube upload
```

**No LLM is ever called.** Every word spoken in the video comes from your spreadsheet.

---

## Features

| Feature | Detail |
|---|---|
| **Multi-channel studio** | Unlimited channels, each with its own niche, voice, and YouTube account |
| **Long + short format** | `(long)` sheets → 16:9 · `(short)` sheets → 9:16 Shorts |
| **Spreadsheet-driven** | Write scripts in `channels.xlsx` — no coding |
| **Free TTS** | `edge-tts` (700+ voices, no API key needed) |
| **Stock footage** | Pexels HD · Pixabay · Coverr — auto-downloaded to match your terms |
| **AI footage** | Optional WanGP local generation (NVIDIA GPU) for perfect visual match |
| **Subtitles** | Burned-in, styled, synced to voiceover |
| **Thumbnails** | Upload your own per video (prompt is pre-written for you) |
| **YouTube upload** | YouTube Data API v3 — full metadata, custom thumbnail, OAuth per channel |
| **Native scheduling** | Set `publish_at` → video uploads as private, YouTube publishes at that time |
| **Classic tools** | Twitter Bot · YouTube Shorts (AI images) · Affiliate Marketing · Outreach |

---

## Quick Start

> Full guide: **[docs/Installation.md](docs/Installation.md)**

```powershell
# 1. Clone
git clone https://github.com/<your-username>/AvenirStudio.git
cd AvenirStudio

# 2. Install the video engine (Python 3.14)
cd MoneyPrinterTurbo
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-py314.txt
cd ..

# 3. Add your free Pexels key to MoneyPrinterTurbo/config.toml

# 4. Launch the Studio GUI
studio\run_gui.bat
```

A browser tab opens at `http://localhost:8501`. Add a channel, write a script, click **Generate**.

---

## Project Structure

```
AvenirStudio/
├── studio/                  # The GUI + multi-channel engine (tracked)
│   ├── app.py               # Streamlit control panel
│   ├── batch.py             # Script → video pipeline
│   ├── youtube_upload.py    # YouTube Data API upload + scheduling
│   ├── channels.xlsx        # Your content (git-ignored)
│   └── run_gui.bat          # Double-click launcher
├── src/                     # Classic tools (Twitter, AFM, Outreach)
│   ├── main.py              # Terminal menu
│   └── actions.py           # Headless action runner
├── MoneyPrinterTurbo/       # Video engine — vendored (git-ignored)
├── Wan2GP/                  # AI video generator — vendored (git-ignored)
└── docs/                    # Guides
    ├── Installation.md      # Full setup walkthrough
    ├── Studio.md            # Studio GUI guide
    └── Setup.md             # All environments + keys
```

---

## Three Ways to Generate Footage

| Method | Setup | Quality | Speed |
|---|---|---|---|
| **Pexels** (default) | Free API key | Good | Fast (~2 min/video) |
| **AI video — WanGP** | NVIDIA GPU + ~15 GB download | Exact match to script | Slow (minutes/clip) |
| **Local materials** | Your own mp4 files | Perfect | Instant |

Set per-video with the `visual_source` column: `pexels` (default) or `ai`.

---

## YouTube Scheduling

Set `publish_at` in your spreadsheet (`YYYY-MM-DD HH:MM`). AvenirStudio uploads the video as **private** with a `publishAt` timestamp — YouTube publishes it automatically at that time. **Your PC does not need to be on.**

See [studio/youtube_setup.md](studio/youtube_setup.md) for the one-time Google Cloud OAuth setup.

---

## Classic Tools (Modules)

AvenirStudio also ships the original automation tools, accessible from the **Modules** section of the GUI:

- **YouTube Shorts** — AI-image shorts via Selenium upload
- **Twitter / X Bot** — LLM-generated tweets, auto-posted
- **Affiliate Marketing** — Amazon product → pitch → Twitter
- **Local Business Outreach** — Google Maps scrape → cold email

These tools require MPV2's Python 3.12 environment and Ollama. See [docs/Setup.md](docs/Setup.md).

---

## Docs

| Guide | What it covers |
|---|---|
| [Installation.md](docs/Installation.md) | Full step-by-step from zero to first video |
| [Setup.md](docs/Setup.md) | All three environments, every key |
| [Studio.md](docs/Studio.md) | GUI pages, workbook format, column reference |
| [MoneyPrinterTurbo.md](docs/MoneyPrinterTurbo.md) | Video engine internals |
| [studio/youtube_setup.md](studio/youtube_setup.md) | Google Cloud + OAuth |
| [studio/wangp_setup.md](studio/wangp_setup.md) | AI video (WanGP) on Python 3.14 |

---

## Tech Stack

| Layer | Technology |
|---|---|
| GUI | Streamlit 1.58 |
| Video engine | MoneyPrinterTurbo (vendored) · MoviePy 2.x |
| TTS | edge-tts (free) |
| AI video | WanGP · PyTorch 2.11 + CUDA 12.8 |
| Upload | YouTube Data API v3 · google-auth-oauthlib |
| Spreadsheet | openpyxl |
| Runtime | Python 3.14 |

---

## License

[AGPL-3.0](LICENSE) — AvenirStudio is open source.  
The vendored **MoneyPrinterTurbo** engine retains its own AGPL-3.0 license.  
The vendored **WanGP** integration discloses its use of WanGP per WanGP's Terms.

---

<div align="center">
Built with ❤️ · AvenirStudio
</div>
