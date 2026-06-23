# MoneyPrinterTurbo Integration

[MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) (MPT) is a
separate, full-featured short-video generator. Unlike MoneyPrinterV2's YouTube
pipeline (which generates AI **images**), MPT builds videos from **HD stock
footage** (Pexels/Pixabay/Coverr), free **edge-tts** narration, auto subtitles,
and background music — composited with MoviePy 2.x (no ImageMagick required).

It is **vendored** into this repo at `MoneyPrinterTurbo/` and runs in its **own
Python 3.14 virtual environment**, completely separate from MoneyPrinterV2's
environment. The two apps never share packages. From MoneyPrinterV2's main menu,
option **5 — "Generate Videos (MoneyPrinterTurbo)"** launches it.

> The `MoneyPrinterTurbo/` folder is git-ignored. It is a normal clone of the
> upstream repo, so you can update it later with `git pull` from inside it.

---

## Why a separate venv, and what changed for Python 3.14

MPT pins exact dependency versions. On CPython 3.14 (June 2026) all of them
install **except** two, which we handle without touching output quality:

| Package | Issue on 3.14 | What we did | Quality impact |
|---|---|---|---|
| `pydub` | stdlib `audioop` was removed in Python 3.13 (PEP 594) | added **`audioop-lts`** (official drop-in) | none |
| `litellm` | every release ≤1.89.x declares `Requires-Python <3.14` | **omitted** (only used by the `litellm` gateway provider, lazy-imported) | none unless you use the LiteLLM gateway |
| `azure-cognitiveservices-speech` | binary wheel may lag 3.14 | installed **best-effort**, not required | none (edge-tts is the default, free TTS) |

Everything that affects the actual output — the LLM script, Pexels footage,
edge-tts voice, **faster-whisper** subtitles (`ctranslate2 4.8.0` ships 3.14
wheels), and MoviePy compositing — runs at full upstream quality.

The 3.14-tuned dependency list lives in
[`MoneyPrinterTurbo/requirements-py314.txt`](../MoneyPrinterTurbo/requirements-py314.txt)
(a copy of upstream `requirements.txt` with the two changes above). The upstream
files are left untouched.

---

## One-time setup (already done once during integration)

If you ever need to rebuild MPT's environment from scratch (Windows / PowerShell,
from the repo root):

```powershell
# 1. Get MPT (skip if the MoneyPrinterTurbo/ folder already exists)
git clone https://github.com/harry0703/MoneyPrinterTurbo.git MoneyPrinterTurbo

# 2. Create its own Python 3.14 venv
cd MoneyPrinterTurbo
py -3.14 -m venv .venv

# 3. Install the 3.14-compatible dependencies
.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.\.venv\Scripts\python.exe -m pip install -r requirements-py314.txt
cd ..
```

ffmpeg is provided automatically by the bundled `imageio-ffmpeg` package, so you
do **not** need to install ffmpeg separately. (Installing a system ffmpeg and
putting it on `PATH` is optional and only widens codec coverage.)

---

## Configuration (the only manual step before generating)

MPT auto-creates `MoneyPrinterTurbo/config.toml` from `config.example.toml` on
first run. Open it and set **two** things:

### 1. A footage source key (required)
MPT downloads stock clips from Pexels (default). Get a **free** Pexels API key at
<https://www.pexels.com/api/> and set it:

```toml
[app]
video_source = "pexels"
pexels_api_keys = ["YOUR_PEXELS_KEY_HERE"]   # straight ASCII quotes only
```

### 2. An LLM provider for the script (required — pick ONE)

| Option | Cost | config.toml |
|---|---|---|
| **Ollama** (local, free) | free, needs Ollama installed + a model pulled | `llm_provider = "ollama"`, `ollama_base_url = "http://localhost:11434"`, `ollama_model_name = "qwen2.5:7b"` (use a model you've pulled) |
| **OpenAI** | paid API key | `llm_provider = "openai"`, `openai_api_key = "sk-..."`, `openai_model_name = "gpt-4o-mini"` |
| **Gemini** | free tier available | `llm_provider = "gemini"`, `gemini_api_key = "..."`, `gemini_model_name = "gemini-2.5-flash"` |
| **Pollinations** | free, no key | `llm_provider = "pollinations"` (quality/availability varies) |

> If you already use Ollama with MoneyPrinterV2, reuse the same server here —
> just make sure `ollama_model_name` matches a model from `ollama list`.

Subtitles default to `subtitle_provider = "edge"` (free, from edge-tts timing).
To use the more precise local Whisper instead, set `subtitle_provider = "whisper"`
— it works on 3.14 (the `[whisper]` section controls model size/device).

---

## Running it

### From the MoneyPrinterV2 menu (the integration)
```powershell
python src/main.py          # run from the repo root
# choose option 5: Generate Videos (MoneyPrinterTurbo)
#   1. Open WebUI (recommended)
#   2. Generate one video from a topic (headless CLI)
```
The launcher ([src/mpt_launcher.py](../src/mpt_launcher.py)) shells out to MPT's
own venv, so MoneyPrinterV2 itself does not need any of MPT's dependencies.

### Directly (without MoneyPrinterV2)
```powershell
cd MoneyPrinterTurbo

# WebUI (opens in browser at http://127.0.0.1:8501)
.\.venv\Scripts\python.exe -m streamlit run .\webui\Main.py

# Headless: generate one video
.\.venv\Scripts\python.exe cli.py --video-subject "The history of coffee"
```

Generated videos and intermediate files land in `MoneyPrinterTurbo/storage/`.

---

## Spreadsheet batch generation (no LLM / no Ollama)

If you'd rather **write the scripts yourself** and skip the LLM entirely, use the
spreadsheet workflow. You fill in [`MoneyPrinterTurbo/video_scripts.xlsx`](../MoneyPrinterTurbo/video_scripts.xlsx),
and [`batch_generate.py`](../MoneyPrinterTurbo/batch_generate.py) generates a
video for every row marked `pending`.

Because you supply both the **script** and the footage **terms**, MoneyPrinterTurbo
never calls a language model — `app/services/task.py` skips script generation
when `video_script` is set and skips term generation when `video_terms` is set.
No Ollama, OpenAI, or Gemini key is needed. (You still need a free **Pexels** key
in `config.toml` for the stock footage.)

### Spreadsheet columns

| Column | Required | Meaning |
|---|---|---|
| `status` | yes | `pending` = generate it. The tool overwrites this with `done` or `error`. Use `skip` to ignore a row; blank counts as pending. |
| `subject` | yes | Short title/topic. Names the output and is the footage-search fallback if `terms` is empty. |
| `script` | yes | The exact narration text spoken in the video. **This is what replaces the LLM.** |
| `terms` | no | Comma-separated **English** footage keywords (e.g. `coffee, espresso, cafe`). If blank, `subject` is used. Better terms → better footage. |
| `aspect` | no | `9:16` (default), `16:9`, or `1:1`. |
| `voice` | no | edge-tts voice, e.g. `en-US-JennyNeural-Female` (default), `en-US-GuyNeural-Male`, `en-GB-SoniaNeural-Female`. |
| `output_video` | — | Filled by the tool: path to the generated `.mp4`. |
| `error` | — | Filled by the tool if a row fails. |

The shipped template includes two worked examples plus blank rows, with dropdowns
for `status` and `aspect` and a `how_to_use` tab.

### Running the batch

From the MoneyPrinterV2 menu: **option 5 → 3** ("Batch-generate from spreadsheet").

Or directly:
```powershell
cd MoneyPrinterTurbo
.\.venv\Scripts\python.exe batch_generate.py
# optional: point at a different sheet
.\.venv\Scripts\python.exe batch_generate.py path\to\my_scripts.xlsx
```

Notes:
- **Close the spreadsheet in Excel** before running, or the tool can't write results back (Windows file lock).
- Progress is saved after every row, so you can stop and resume; already-`done`/`error` rows are skipped on the next run.
- Generated videos land in `MoneyPrinterTurbo/storage/tasks/<task-id>/final-1.mp4` (also written to the `output_video` column).

## Note on language

MoneyPrinterV2 (this project) is entirely in English. MoneyPrinterTurbo's
upstream source contains some Chinese code comments; they do not affect
operation, and this guide plus the config reference above give you everything in
English. The generated video's language is controlled in the WebUI/CLI
(script language), independent of the source comments.
