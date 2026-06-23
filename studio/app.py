"""MoneyPrinter Studio — Streamlit control panel.

Run via studio/run_gui.bat (double-click) or:
    MoneyPrinterTurbo\\.venv\\Scripts\\python.exe -m streamlit run studio\\app.py
"""
import os
import re
import shutil
import subprocess
import sys

# Make the repo root importable regardless of the working directory.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import streamlit as st

from studio import config, sheets, youtube_upload

BATCH_LOG = os.path.join(config.STUDIO_DIR, "batch.log")

st.set_page_config(page_title="MoneyPrinter Studio", page_icon="🎬", layout="wide")

st.markdown(
    """
    <style>
      #MainMenu, footer {visibility: hidden;}
      .block-container {padding-top: 2rem;}
      .studio-hero {
        background: linear-gradient(100deg,#FF4B6E 0%,#9C27B0 55%,#3F51B5 100%);
        padding: 18px 24px; border-radius: 14px; margin-bottom: 18px;
        color: white; box-shadow: 0 6px 24px rgba(0,0,0,.35);
      }
      .studio-hero h1 {margin:0; font-size:1.7rem;}
      .studio-hero p {margin:.2rem 0 0; opacity:.92;}
      div[data-testid="stMetric"] {background:#161B26; border:1px solid #2A3140;
        border-radius:12px; padding:12px 16px;}
      .stButton>button {border-radius:10px; font-weight:600;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ----------------------------- data helpers -----------------------------
def ensure_workbook():
    if not os.path.exists(config.CHANNELS_XLSX):
        if os.path.exists(config.CHANNELS_TEMPLATE):
            shutil.copy(config.CHANNELS_TEMPLATE, config.CHANNELS_XLSX)
        else:
            st.error("No channels workbook or template found. Run "
                     "`python -m studio.make_template` first.")
            st.stop()
    sheets.ensure_columns(config.CHANNELS_XLSX)  # migrate older workbooks
    return config.CHANNELS_XLSX


def read_df(sheet_name):
    wb = sheets.load(config.CHANNELS_XLSX)
    if sheet_name not in wb.sheetnames:
        return None
    ws = wb[sheet_name]
    values = list(ws.values)
    if not values:
        return pd.DataFrame()
    header = [str(h) if h is not None else "" for h in values[0]]
    return pd.DataFrame(values[1:], columns=header).fillna("")


def write_df(sheet_name, df):
    """Rewrite a sheet's data rows from df, preserving header, dropdowns, other sheets."""
    wb = sheets.load(config.CHANNELS_XLSX)
    ws = wb[sheet_name]
    headers = [sheets.cell_text(c.value) for c in ws[1]]
    if ws.max_row > 1:
        ws.delete_rows(2, ws.max_row - 1)
    for _, row in df.iterrows():
        ws.append(["" if pd.isna(row.get(h, "")) else row.get(h, "") for h in headers])
    wb.save(config.CHANNELS_XLSX)


def set_cell(sheet_name, subject_value, column, value):
    """Write one cell on the row whose 'subject' matches. Returns True if found."""
    wb = sheets.load(config.CHANNELS_XLSX)
    ws = wb[sheet_name]
    for _row, get, put in sheets.iter_rows(ws):
        if get("subject") == subject_value:
            put(column, value)
            wb.save(config.CHANNELS_XLSX)
            return True
    return False


def status_counts():
    wb = sheets.load(config.CHANNELS_XLSX)
    counts = {}
    for sheet_name, _cid, _fmt in sheets.content_sheets(wb):
        for _row, get, _put in sheets.iter_rows(wb[sheet_name]):
            if not get("subject") and not get("script"):
                continue
            s = (get("status") or "pending").lower()
            counts[s] = counts.get(s, 0) + 1
    return counts


def run_batch(mode):
    env = os.environ.copy()
    env["PYTHONPATH"] = config.REPO_ROOT
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    logf = open(BATCH_LOG, "w", encoding="utf-8")
    proc = subprocess.Popen(
        [config.mpt_venv_python(), "-m", "studio.batch", mode, config.CHANNELS_XLSX],
        cwd=config.REPO_ROOT, env=env, stdout=logf, stderr=subprocess.STDOUT,
    )
    st.session_state["batch_pid"] = proc.pid


def connect_youtube(account):
    env = os.environ.copy()
    env["PYTHONPATH"] = config.REPO_ROOT
    subprocess.Popen(
        [config.mpt_venv_python(), "-m", "studio.youtube_upload", "authorize", account],
        cwd=config.REPO_ROOT, env=env,
    )


# ------------------------------- layout --------------------------------
ensure_workbook()
st.markdown(
    '<div class="studio-hero"><h1>🎬 AvenirStudio</h1>'
    '<p>Multi-channel scripts → videos → scheduled YouTube uploads. No LLM — you write the scripts.</p></div>',
    unsafe_allow_html=True,
)

section = st.sidebar.radio("Section", ["🎬 Studio", "🧰 Modules", "⚙️ Setup"])
page = None
if section.endswith("Studio"):
    page = st.sidebar.radio("Studio", ["Dashboard", "Channels", "Content", "Generate & Upload", "Settings"])
st.sidebar.caption(f"Workbook: {os.path.basename(config.CHANNELS_XLSX)}")


def get_channels():
    return sheets.channels(sheets.load(config.CHANNELS_XLSX))


if section.endswith("Modules"):
    import studio.gui_modules as gui_modules
    gui_modules.render()
    st.stop()
if section.endswith("Setup"):
    import studio.gui_setup as gui_setup
    gui_setup.render()
    st.stop()


# ------------------------------ Dashboard ------------------------------
if page == "Dashboard":
    chans = get_channels()
    counts = status_counts()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Channels", len(chans))
    c2.metric("Pending", counts.get("pending", 0))
    c3.metric("Generated", counts.get("generated", 0))
    c4.metric("Uploaded / Scheduled", counts.get("uploaded", 0) + counts.get("scheduled", 0))
    st.subheader("Channels")
    if chans:
        st.dataframe(pd.DataFrame(chans), width="stretch", hide_index=True)
    else:
        st.info("No channels yet — add one on the **Channels** page.")
    st.caption("Errors: %d" % counts.get("error", 0))

# ------------------------------ Channels -------------------------------
elif page == "Channels":
    st.subheader("Channels")
    st.caption("One row per YouTube channel/niche. `youtube_account` names the OAuth token.")
    df = read_df(sheets.CHANNELS_SHEET)
    edited = st.data_editor(df, num_rows="dynamic", width="stretch", key="ch_editor")
    if st.button("💾 Save channels"):
        write_df(sheets.CHANNELS_SHEET, edited)
        st.success("Saved. Use **Content** to add videos, then create the channel's sheets if missing.")

    st.divider()
    st.subheader("YouTube connection")
    for ch in get_channels():
        acct = ch.get("youtube_account") or ch.get("channel_id")
        col1, col2, col3 = st.columns([3, 2, 2])
        col1.write(f"**{ch.get('channel_name') or ch.get('channel_id')}**  ·  account `{acct}`")
        if youtube_upload.is_connected(acct):
            col2.success("Connected")
        else:
            col2.warning("Not connected")
        if col3.button("Connect YouTube", key=f"conn_{acct}"):
            connect_youtube(acct)
            st.info("A browser window will open — sign in and approve, then click Refresh.")
    if st.button("🔄 Refresh connection status"):
        st.rerun()

# ------------------------------- Content -------------------------------
elif page == "Content":
    chans = get_channels()
    if not chans:
        st.info("Add a channel first on the **Channels** page.")
        st.stop()
    cols = st.columns([3, 2])
    cid = cols[0].selectbox("Channel", [c["channel_id"] for c in chans])
    fmt = cols[1].radio("Format", ["short", "long"], horizontal=True)
    sheet_name = f"{cid} ({fmt})"

    wb = sheets.load(config.CHANNELS_XLSX)
    if sheet_name not in wb.sheetnames:
        st.warning(f"Sheet '{sheet_name}' does not exist yet.")
        if st.button(f"➕ Create '{sheet_name}'"):
            ws = wb.create_sheet(sheet_name)
            ws.append(sheets.CONTENT_COLUMNS)
            wb.save(config.CHANNELS_XLSX)
            st.rerun()
        st.stop()

    st.caption(f"Editing **{sheet_name}** — {'9:16 vertical (Shorts)' if fmt=='short' else '16:9 landscape'}. "
               "Fill `script`, `terms`, `thumbnail_prompt`, `bgm`, `publish_at`; set `status=pending`.")
    df = read_df(sheet_name)
    colcfg = {
        "visual_source": st.column_config.SelectboxColumn(
            "visual_source", options=list(sheets.VISUAL_SOURCES),
            help="pexels = stock footage; ai = WanGP-generated clips (slow, needs WanGP)"),
        "status": st.column_config.SelectboxColumn(
            "status", options=["pending", "generated", "uploaded", "scheduled", "skip", "error"]),
        "privacy": st.column_config.SelectboxColumn(
            "privacy", options=["", "public", "unlisted", "private"]),
    }
    edited = st.data_editor(df, num_rows="dynamic", width="stretch", height=420,
                            key=f"editor_{sheet_name}", column_config=colcfg)
    if st.button("💾 Save sheet"):
        write_df(sheet_name, edited)
        st.success("Saved.")

    st.divider()
    st.markdown("**🖼️ Thumbnails** — upload a 16:9 image per video (used automatically "
                "at upload). Auto-generation needs a **paid** Gemini key; manual upload is free. "
                "Generate one from the row's `thumbnail_prompt`, then upload it here.")
    df2 = read_df(sheet_name)
    subjects = [s for s in (df2["subject"].tolist() if "subject" in df2 else []) if str(s).strip()]
    if not subjects:
        st.caption("Add some videos above first.")
    else:
        sel = st.selectbox("Video", subjects, key=f"thumb_sel_{sheet_name}")
        try:
            cur = str(df2[df2["subject"] == sel].iloc[0].get("thumbnail_file", "") or "")
        except Exception:
            cur = ""
        if cur and os.path.exists(cur):
            st.image(cur, caption="Current thumbnail", width=260)
        elif cur:
            st.warning(f"thumbnail_file is set but the file is missing: {cur}")
        else:
            st.caption("No thumbnail uploaded yet for this video.")
        up = st.file_uploader("Upload thumbnail (PNG/JPG, 1280x720 recommended)",
                              type=["png", "jpg", "jpeg"], key=f"thumb_up_{sheet_name}")
        if up is not None and st.button("💾 Save thumbnail", key=f"thumb_save_{sheet_name}"):
            os.makedirs(config.THUMBNAILS_DIR, exist_ok=True)
            safe = re.sub(r"[^a-zA-Z0-9]+", "_", f"{sheet_name}_{sel}")[:60].strip("_")
            ext = os.path.splitext(up.name)[1].lower() or ".png"
            dest = os.path.join(config.THUMBNAILS_DIR, safe + ext)
            with open(dest, "wb") as f:
                f.write(up.getbuffer())
            if set_cell(sheet_name, sel, "thumbnail_file", dest):
                st.success(f"Saved and linked to '{sel}'.")
                st.rerun()
            else:
                st.error("Could not find that row to link the thumbnail.")

# -------------------------- Generate & Upload --------------------------
elif page == "Generate & Upload":
    st.subheader("Generate & Upload")
    counts = status_counts()
    c1, c2, c3 = st.columns(3)
    c1.metric("Pending", counts.get("pending", 0))
    c2.metric("Generated", counts.get("generated", 0))
    c3.metric("Uploaded / Scheduled", counts.get("uploaded", 0) + counts.get("scheduled", 0))

    b1, b2, b3 = st.columns(3)
    if b1.button("🎬 Generate pending"):
        run_batch("generate"); st.info("Generation started in the background.")
    if b2.button("⬆️ Upload generated"):
        run_batch("upload"); st.info("Upload started in the background.")
    if b3.button("⚡ Generate + Upload"):
        run_batch("all"); st.info("Generate+upload started in the background.")

    st.divider()
    if st.button("🔄 Refresh status / log"):
        st.rerun()
    st.caption("Progress log (studio/batch.log):")
    if os.path.exists(BATCH_LOG):
        with open(BATCH_LOG, "r", encoding="utf-8", errors="replace") as f:
            lines = [ln for ln in f.read().splitlines() if ln.strip()]
        st.code("\n".join(lines[-25:]) or "(empty)", language="text")
    else:
        st.info("No run yet.")
    st.caption("Note: generation takes a few minutes per video. Uploads need a Pexels key, "
               "a connected channel, and (for thumbnails) a Gemini key.")

# ------------------------------ Settings -------------------------------
elif page == "Settings":
    st.subheader("Settings & keys")
    sc = config.load_studio_config()

    st.markdown("**Pexels API key** (footage — saved to MoneyPrinterTurbo/config.toml)")
    pexels = st.text_input("Pexels key", value="", type="password",
                           placeholder="leave blank to keep current")
    st.markdown("**Gemini / Nano Banana key** (auto thumbnails — **paid**; manual upload in Content is free)")
    gemini = st.text_input("Gemini key", value=sc.get("gemini_api_key", ""), type="password")
    voice = st.text_input("Default voice", value=sc.get("default_voice", "en-US-JennyNeural-Female"))

    with st.expander("🎥 AI video (WanGP) settings"):
        ai = config.get_ai_settings()
        ai_model_type = st.text_input("WanGP model_type (blank = auto-pick a Wan 2.2 text-to-video model)",
                                      value=ai.get("wangp_model_type", ""))
        col1, col2, col3 = st.columns(3)
        num_clips = col1.number_input("Clips per video", value=int(ai.get("num_clips", 5)), step=1)
        clip_seconds = col2.number_input("Clip seconds", value=int(ai.get("clip_seconds", 5)), step=1)
        steps = col3.number_input("Steps", value=int(ai.get("steps", 25)), step=1)
        st.caption("Per video set `visual_source = ai` in Content. Slow on a laptop GPU — see studio/wangp_setup.md.")

    if st.button("💾 Save settings"):
        sc["gemini_api_key"] = gemini
        sc["default_voice"] = voice
        sc["ai_video"] = {
            "wangp_model": "wan2.2",
            "wangp_model_type": ai_model_type,
            "num_clips": int(num_clips),
            "clip_seconds": int(clip_seconds),
            "steps": int(steps),
        }
        config.save_studio_config(sc)
        if pexels.strip():
            try:
                import toml
                tp = os.path.join(config.MPT_DIR, "config.toml")
                cfg = toml.load(tp)
                cfg.setdefault("app", {})["pexels_api_keys"] = [pexels.strip()]
                with open(tp, "w", encoding="utf-8") as f:
                    toml.dump(cfg, f)
            except Exception as exc:
                st.error(f"Could not write Pexels key: {exc}")
        st.success("Saved.")
    st.caption("See studio/youtube_setup.md to connect YouTube channels.")
