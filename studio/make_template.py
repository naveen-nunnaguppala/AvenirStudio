"""Generate studio/channels.example.xlsx (the multi-channel workbook template).

Run in the MPT venv:  python -m studio.make_template
"""
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

from studio import config, sheets

HFILL = PatternFill("solid", fgColor="1F4E78")
HFONT = Font(bold=True, color="FFFFFF", size=11)
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _style_header(ws, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill, cell.font = HFILL, HFONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER
    ws.freeze_panes = "A2"


def _content_sheet(wb, name, example_rows):
    ws = wb.create_sheet(name)
    ws.append(sheets.CONTENT_COLUMNS)
    _style_header(ws, len(sheets.CONTENT_COLUMNS))
    for r in example_rows:
        ws.append([r.get(col, "") for col in sheets.CONTENT_COLUMNS])
    for _ in range(6):  # blank rows to fill in
        ws.append(["pending"] + [""] * (len(sheets.CONTENT_COLUMNS) - 1))
    widths = {"A": 11, "B": 24, "C": 60, "D": 32, "E": 24, "F": 40, "G": 24,
              "H": 40, "I": 14, "J": 24, "K": 18, "L": 10, "M": 34, "N": 28,
              "O": 30, "P": 28}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    dv = DataValidation(type="list", formula1='"pending,generated,uploaded,scheduled,skip,error"', allow_blank=True)
    dv.add("A2:A500")
    ws.add_data_validation(dv)
    dvp = DataValidation(type="list", formula1='"public,unlisted,private"', allow_blank=True)
    dvp.add("L2:L500")
    ws.add_data_validation(dvp)
    return ws


def build():
    wb = Workbook()

    # --- channels config sheet ---
    ch = wb.active
    ch.title = sheets.CHANNELS_SHEET
    ch.append(sheets.CHANNEL_COLUMNS)
    _style_header(ch, len(sheets.CHANNEL_COLUMNS))
    ch.append(["demo", "Demo Channel", "general knowledge", "demo",
               "private", "22", "no", "random"])
    for col, w in {"A": 14, "B": 20, "C": 22, "D": 18, "E": 16, "F": 16, "G": 14, "H": 16}.items():
        ch.column_dimensions[col].width = w

    short_rows = [{
        "status": "pending", "subject": "The history of coffee",
        "script": ("Coffee started in Ethiopia, where a goat herder noticed his goats got "
                   "energetic after eating bright red berries. Monks turned those berries into "
                   "a drink to stay awake through long prayers. From there it spread across the "
                   "world and became one of the most traded goods on Earth."),
        "terms": "coffee, coffee beans, espresso, cafe, sunrise",
        "title": "The Surprising Origin of Coffee #shorts",
        "description": "How coffee went from Ethiopian berries to a global obsession.",
        "tags": "coffee, history, shorts, facts",
        "thumbnail_prompt": "A dramatic close-up of roasted coffee beans with steam, bold text space, vivid lighting",
        "bgm": "random", "voice": "en-US-JennyNeural-Female",
        "publish_at": "", "privacy": "",
    }]
    long_rows = [{
        "status": "pending", "subject": "Three habits that improve focus",
        "script": ("If you struggle to concentrate, three simple habits can help. First, work "
                   "in focused twenty five minute sprints, then take a short break. Second, turn "
                   "off notifications so your attention stays in one place. Third, plan tomorrow "
                   "before you finish today, so you start with a clear target. Do these "
                   "consistently for a week and you will notice a real difference in how much "
                   "deep work you get done."),
        "terms": "focus, working on laptop, office desk, planner, reading",
        "title": "3 Habits That Actually Improve Your Focus",
        "description": "Three evidence-based habits to sharpen concentration and get more deep work done.",
        "tags": "productivity, focus, habits, deep work",
        "thumbnail_prompt": "A calm minimalist desk with a laptop and notebook, soft morning light, space for bold title text",
        "bgm": "random", "voice": "en-US-GuyNeural-Male",
        "publish_at": "", "privacy": "",
    }]

    _content_sheet(wb, "demo (short)", short_rows)
    _content_sheet(wb, "demo (long)", long_rows)

    # --- how_to_use sheet ---
    info = wb.create_sheet("how_to_use")
    for line in [
        ["MoneyPrinter Studio — multi-channel workbook"],
        [""],
        ["'channels' sheet: one row per YouTube channel/niche."],
        ["  channel_id        short id; content sheets are named '<channel_id> (long)' and '<channel_id> (short)'."],
        ["  youtube_account   name of the OAuth token used to upload (tokens/<name>.json)."],
        ["  default_privacy   public / unlisted / private (used when a row leaves 'privacy' blank)."],
        ["  default_category  YouTube category id (22=People&Blogs, 27=Education, 24=Entertainment, 28=Science&Tech)."],
        ["  made_for_kids     yes / no.   default_bgm: random / none / a file in MoneyPrinterTurbo/resource/songs."],
        [""],
        ["Content sheets (one row = one video):"],
        ["  status            pending -> generated -> uploaded/scheduled. 'skip' to ignore. Tool writes this back."],
        ["  subject/script    subject = topic; script = the exact narration (you write it; no LLM)."],
        ["  terms             comma-separated ENGLISH footage keywords (blank = use subject)."],
        ["  title/description/tags   YouTube metadata. title blank = use subject. tags comma-separated."],
        ["  thumbnail_prompt  text prompt -> 16:9 thumbnail via Nano Banana 2 (needs a Gemini key in Settings)."],
        ["  bgm               random / none / a song filename. voice: an edge-tts voice name."],
        ["  publish_at        blank = publish now (per privacy). A future time (YYYY-MM-DD HH:MM) = scheduled."],
        ["  privacy           public / unlisted / private (blank = channel default)."],
        ["  output_video / thumbnail_file / youtube_url / error   filled in by the tool."],
        [""],
        ["short sheets render 9:16 (Shorts); long sheets render 16:9. Add more channels by copying the pattern."],
    ]:
        info.append(line)
    info.column_dimensions["A"].width = 110
    info["A1"].font = Font(bold=True, size=12)

    os.makedirs(config.STUDIO_DIR, exist_ok=True)
    wb.save(config.CHANNELS_TEMPLATE)
    print("Wrote", config.CHANNELS_TEMPLATE)


if __name__ == "__main__":
    build()
