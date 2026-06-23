# MoneyPrinter Studio

A multi-channel "content studio" layered on top of the vendored MoneyPrinterTurbo
(MPT) engine. You write scripts in a spreadsheet (no LLM), and Studio renders the
videos and uploads them to the right YouTube channel — on a schedule.

Lives in the tracked [`studio/`](../studio/) package and runs in MPT's Python 3.14
venv. Open it from the **GUI** (`studio/run_gui.bat`, double-click) or from the
AvenirStudio menu **option 6 — Open Studio GUI**.

## What it does

- **Multiple channels / niches** — a `channels` sheet, one row per channel.
- **Long + short per channel** — two sheets each: `<channel> (long)` (16:9) and
  `<channel> (short)` (9:16).
- **Per-video** `thumbnail_prompt` (→ 16:9 thumbnail via Nano Banana 2) and `bgm`.
- **Auto-upload** to the channel's YouTube account with title/description/tags +
  custom thumbnail, via the **YouTube Data API v3**.
- **Scheduling** — a future `publish_at` uploads the video private with
  `status.publishAt`; YouTube publishes it at that time (PC can be off).
- **No LLM** — generation calls MPT's `cli.py` with your `script` + `terms`.

## The workbook — `studio/channels.xlsx`

Created automatically from `channels.example.xlsx` on first run. See the
`how_to_use` tab inside it.

- **`channels` sheet**: `channel_id`, `channel_name`, `niche`, `youtube_account`,
  `default_privacy`, `default_category`, `made_for_kids`, `default_bgm`.
- **Content sheets** `<channel_id> (long)` / `<channel_id> (short)`, columns:
  `status`, `subject`, `script`, `terms`, `title`, `description`, `tags`,
  `thumbnail_prompt`, `bgm`, `voice`, `publish_at`, `privacy`, and tool-written
  `output_video`, `thumbnail_file`, `youtube_url`, `error`.

`status`: `pending` → `generated` → `uploaded`/`scheduled` (or `error`). `bgm`:
`random`, `none`, or a filename in `MoneyPrinterTurbo/resource/songs/`. `publish_at`:
blank = immediate (per `privacy`); `YYYY-MM-DD HH:MM` = scheduled.

## Setup

The required packages are already in MPT's venv (`openpyxl`, Google API client,
`google-auth-oauthlib`; see `MoneyPrinterTurbo/requirements-py314.txt`). For
uploads, do the one-time **[YouTube setup](youtube_setup.md)** (Google Cloud
project + `studio/client_secret.json`), then connect each channel.

Keys: a **Pexels** key (footage) and, for thumbnails, a **Gemini** key — both
settable in the GUI **Settings** page.

## Usage

### GUI (recommended)
Double-click `studio/run_gui.bat` (or menu option 6). Pages:
- **Channels** — add channels; **Connect YouTube** (one-time OAuth per channel).
- **Content** — pick channel + long/short, edit rows in a table, Save.
- **Generate & Upload** — Generate pending / Upload generated / Generate+Upload;
  watch the live log + status counts.
- **Settings** — Pexels / Gemini keys, default voice.

### Command line (same engine)
```powershell
# from the repo root, using MPT's venv
MoneyPrinterTurbo\.venv\Scripts\python.exe -m studio.batch generate   # render pending rows
MoneyPrinterTurbo\.venv\Scripts\python.exe -m studio.batch upload     # upload generated rows
MoneyPrinterTurbo\.venv\Scripts\python.exe -m studio.batch all        # both
# connect a channel for upload:
MoneyPrinterTurbo\.venv\Scripts\python.exe -m studio.youtube_upload authorize <account>
```

## Limits & notes

- YouTube API quota ≈ 6 uploads/day per Google Cloud project (shared by all
  channels; increasable). Custom thumbnails need a **verified** channel.
- `studio/channels.xlsx`, `studio/studio_config.json`, `studio/client_secret.json`
  and `studio/tokens/` are git-ignored (user data + secrets).
- Generation reuses the validated MPT pipeline; see [MoneyPrinterTurbo.md](MoneyPrinterTurbo.md).
