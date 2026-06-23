"""Batch processor for the multi-channel studio workbook.

Modes:
  generate  (default) — render each pending row via MoneyPrinterTurbo/cli.py and
                        generate its thumbnail. status: pending -> generated.
  upload              — upload each 'generated' row to its channel's YouTube
                        account (Phase 2). status: generated -> uploaded/scheduled.
  all                 — generate then upload.

Generation supplies the hand-written script + terms, so cli.py never calls an LLM.

Usage (run in the MPT venv, from the repo root):
    python -m studio.batch [generate|upload|all] [path\\to\\channels.xlsx]
"""
import os
import re
import subprocess
import sys
import uuid

from studio import config, sheets, thumbnail

ASPECT_BY_FORMAT = {"short": "9:16", "long": "16:9"}
DEFAULT_VOICE = "en-US-JennyNeural-Female"


def _slug(*parts):
    base = re.sub(r"[^a-zA-Z0-9]+", "-", "-".join(p for p in parts if p)).strip("-").lower()
    return f"{base[:48] or 'video'}-{uuid.uuid4().hex[:8]}"


def _bgm_args(bgm_value, channel_default):
    v = (bgm_value or channel_default or "").strip()
    low = v.lower()
    if low in ("", "random"):
        return ["--bgm-type", "random"]
    if low in ("none", "no", "off"):
        return ["--bgm-type", "none"]
    path = v if os.path.isabs(v) else os.path.join(config.MPT_DIR, "resource", "songs", v)
    return ["--bgm-type", "custom", "--bgm-file", path]


def _subprocess_env():
    env = os.environ.copy()
    env["PYTHONPATH"] = config.MPT_DIR
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _last_lines(text, n=4):
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    return " | ".join(lines[-n:])[:400]


def _ai_clips(get, aspect, task_id):
    """Generate AI clips for this row via WanGP. Empty list => caller uses Pexels."""
    try:
        from studio import ai_video
    except Exception as exc:
        print(f"    [ai] module unavailable: {exc}")
        return []
    raw = get("ai_prompts") or get("terms") or get("subject")
    prompts = [p.strip() for p in re.split(r"[\n,]", raw) if p.strip()]
    # MPT only accepts local materials inside storage/local_videos (security guard
    # in app/services/video.py:preprocess_video), so write clips there.
    out_dir = os.path.join(config.MPT_DIR, "storage", "local_videos", task_id)
    return ai_video.generate_clips(prompts, aspect=aspect, out_dir=out_dir)


def generate_row(channel, fmt, get, put):
    """Render one video + thumbnail. Returns True on success."""
    subject = get("subject")
    script = get("script")
    if not script:
        put("status", "error")
        put("error", "script is empty (LLM disabled, a script is required)")
        return False

    terms = get("terms") or subject
    aspect = get("aspect") or ASPECT_BY_FORMAT[fmt]
    voice = get("voice") or DEFAULT_VOICE
    task_id = _slug(channel["channel_id"], fmt, subject)

    # Footage source: Pexels stock (default) or WanGP-generated AI clips.
    visual = (get("visual_source") or "pexels").strip().lower()
    source_args = ["--video-source", "pexels", "--video-terms", terms]
    if visual == "ai":
        clips = _ai_clips(get, aspect, task_id)
        if clips:
            source_args = ["--video-source", "local", "--video-materials", ",".join(clips)]
        else:
            print("    AI clips unavailable; using Pexels for this video.")

    cmd = [
        config.mpt_venv_python(), os.path.join(config.MPT_DIR, "cli.py"),
        "--task-id", task_id,
        "--video-subject", subject or script[:60],
        "--video-script", script,
        "--video-aspect", aspect,
        "--voice-name", voice,
    ] + source_args + _bgm_args(get("bgm"), channel.get("default_bgm"))

    print(f"    rendering ({fmt}, {aspect}, {visual}) task={task_id}")
    result = subprocess.run(cmd, cwd=config.MPT_DIR, env=_subprocess_env(),
                            capture_output=True, text=True)
    output = os.path.join(config.MPT_DIR, "storage", "tasks", task_id, "final-1.mp4")
    if result.returncode != 0 or not os.path.exists(output):
        put("status", "error")
        put("error", _last_lines(result.stderr or result.stdout) or f"cli exit {result.returncode}")
        return False

    put("output_video", output)

    prompt = get("thumbnail_prompt")
    if prompt:
        thumb = os.path.join(config.MPT_DIR, "storage", "tasks", task_id, "thumbnail.png")
        saved = thumbnail.generate_thumbnail(prompt, thumb, aspect="16:9")
        if saved:
            put("thumbnail_file", saved)

    put("status", "generated")
    put("error", "")
    return True


def upload_row(channel, get, put):
    """Upload one already-generated row to YouTube (Phase 2)."""
    try:
        from studio import youtube_upload
    except Exception:
        put("error", "upload not available yet (Phase 2: studio/youtube_upload.py)")
        return False
    return youtube_upload.upload_row(channel, get, put)


def process(xlsx_path, mode="generate"):
    sheets.ensure_columns(xlsx_path)  # migrate older workbooks (adds new columns)
    wb = sheets.load(xlsx_path)
    chans = {c["channel_id"]: c for c in sheets.channels(wb)}
    if not chans:
        sys.exit("No channels found. Add rows to the 'channels' sheet first.")

    gen = mode in ("generate", "all")
    up = mode in ("upload", "all")
    done = errors = 0

    for sheet_name, channel_id, fmt in sheets.content_sheets(wb):
        ws = wb[sheet_name]
        channel = chans[channel_id]
        print(f"\n## {sheet_name}  (channel='{channel.get('channel_name') or channel_id}', {fmt})")
        for row, get, put in sheets.iter_rows(ws):
            status = get("status").lower()
            if not get("subject") and not get("script"):
                continue

            if gen and status in ("", "pending"):
                print(f"  [row {row}] {get('subject') or 'untitled'}")
                ok = generate_row(channel, fmt, get, put)
                done += ok
                errors += (not ok)
                wb.save(xlsx_path)
                status = get("status").lower()

            if up and status in sheets.READY_TO_UPLOAD:
                print(f"  [row {row}] uploading {get('subject') or 'untitled'}")
                ok = upload_row(channel, get, put)
                done += ok
                errors += (not ok)
                wb.save(xlsx_path)

    print(f"\nFinished ({mode}). {done} ok, {errors} error(s).")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    mode = "generate"
    if args and args[0] in ("generate", "upload", "all"):
        mode = args.pop(0)
    path = args[0] if args else config.CHANNELS_XLSX
    if not os.path.exists(path):
        sys.exit(f"Workbook not found: {path}\nCreate it from {config.CHANNELS_TEMPLATE} "
                 f"or via the Studio GUI.")
    process(path, mode)
