"""Read/write helpers for the multi-channel studio workbook (channels.xlsx).

Workbook layout:
  - a 'channels' sheet: one row per channel (config + which YouTube account).
  - two content sheets per channel, named "<channel_id> (long)" and
    "<channel_id> (short)". Each row is one video.
"""
import os

from openpyxl import load_workbook

CHANNELS_SHEET = "channels"

CHANNEL_COLUMNS = [
    "channel_id", "channel_name", "niche", "youtube_account",
    "default_privacy", "default_category", "made_for_kids", "default_bgm",
]

CONTENT_COLUMNS = [
    "status", "subject", "script", "terms", "visual_source", "ai_prompts",
    "title", "description", "tags", "thumbnail_prompt", "bgm", "voice",
    "publish_at", "privacy",
    "output_video", "thumbnail_file", "youtube_url", "error",
]

# visual_source: how footage is sourced for a row.
#   "pexels" (default) -> stock footage;  "ai" -> WanGP-generated clips.
VISUAL_SOURCES = ("pexels", "ai")

# Rows the generate step should NOT re-process.
GENERATED_OR_DONE = {"generated", "uploaded", "scheduled", "skip", "skipped", "ignore"}
# Rows the upload step should process (already generated, not yet uploaded).
READY_TO_UPLOAD = {"generated"}

FORMATS = ("long", "short")


def cell_text(v):
    return "" if v is None else str(v).strip()


def load(path):
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    return load_workbook(path)


def header_map(ws):
    """Map normalized header name -> 1-based column index from row 1."""
    m = {}
    for col in range(1, ws.max_column + 1):
        name = cell_text(ws.cell(row=1, column=col).value).lower()
        if name:
            m[name] = col
    return m


def channels(wb):
    """Return a list of channel dicts from the 'channels' sheet."""
    if CHANNELS_SHEET not in wb.sheetnames:
        return []
    ws = wb[CHANNELS_SHEET]
    hm = header_map(ws)
    out = []
    for row in range(2, ws.max_row + 1):
        rec = {name: cell_text(ws.cell(row=row, column=col).value) for name, col in hm.items()}
        if rec.get("channel_id"):
            out.append(rec)
    return out


def content_sheets(wb):
    """Yield (sheet_name, channel_id, fmt) for every recognized content sheet."""
    ids = {c["channel_id"] for c in channels(wb)}
    for name in wb.sheetnames:
        low = name.strip().lower()
        for fmt in FORMATS:
            suffix = f"({fmt})"
            if low.endswith(suffix):
                prefix = name[: low.rfind(suffix)].strip()
                if prefix in ids:
                    yield name, prefix, fmt
                break


def ensure_columns(path):
    """Add any missing CONTENT_COLUMNS headers to existing content sheets.

    Migrates older workbooks in place (new columns appended at the end; the code
    is header-name based, so position does not matter). Returns True if changed.
    """
    wb = load(path)
    changed = False
    for name in wb.sheetnames:
        if name in (CHANNELS_SHEET, "how_to_use"):
            continue
        ws = wb[name]
        hm = header_map(ws)
        if "status" not in hm or "subject" not in hm:
            continue  # not a content sheet
        for col in CONTENT_COLUMNS:
            if col.lower() not in hm:
                ws.cell(row=1, column=ws.max_column + 1).value = col
                hm[col.lower()] = ws.max_column
                changed = True
    if changed:
        wb.save(path)
    return changed


def iter_rows(ws):
    """Yield (row_index, getter, setter) for each data row (row >= 2).

    getter(name) -> stripped cell text; setter(name, value) writes if the
    column exists. Names are matched case-insensitively against the header.
    """
    hm = header_map(ws)

    def make(row):
        def get(name):
            col = hm.get(name.lower())
            return cell_text(ws.cell(row=row, column=col).value) if col else ""

        def put(name, value):
            col = hm.get(name.lower())
            if col:
                ws.cell(row=row, column=col).value = value

        return get, put

    for row in range(2, ws.max_row + 1):
        get, put = make(row)
        yield row, get, put
