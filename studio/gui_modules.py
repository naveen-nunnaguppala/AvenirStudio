"""Modules section: native GUI pages for the classic AvenirStudio tools.

Account data is edited directly (.mp/*.json); actions shell out to MPV2's env via
studio.mpv2.run_action -> src/actions.py.
"""
import uuid

import pandas as pd
import streamlit as st

from studio import mpv2


def _account_editor(provider, columns):
    accounts = mpv2.get_accounts(provider)
    df = pd.DataFrame(accounts) if accounts else pd.DataFrame(columns=columns)
    for c in columns:
        if c not in df.columns:
            df[c] = ""
    df = df[columns]
    edited = st.data_editor(df, num_rows="dynamic", width="stretch", key=f"acc_{provider}")
    if st.button(f"💾 Save {provider} accounts", key=f"save_{provider}"):
        recs = []
        for _, r in edited.iterrows():
            rec = {c: ("" if pd.isna(r[c]) else r[c]) for c in columns}
            has_data = any(str(rec.get(k, "")).strip() for k in columns if k != "id")
            if not has_data:
                continue
            if not str(rec.get("id", "")).strip():
                rec["id"] = str(uuid.uuid4())
            recs.append(rec)
        mpv2.save_accounts(provider, recs)
        st.success("Saved.")
        st.rerun()
    return mpv2.get_accounts(provider)


def _pick(accts, label, key):
    labels = [a.get("nickname") or a.get("id") for a in accts]
    sel = st.selectbox(label, labels, key=key)
    return accts[labels.index(sel)] if accts else None


def _model_input():
    return st.text_input("Ollama model", value="llama3.2:3b", key=f"model_{st.session_state.get('_mod','')}",
                         help="A model from `ollama list` (classic tools generate text with Ollama).")


def _launch(args):
    pid, err = mpv2.run_action(args)
    if err:
        st.error(err)
    else:
        st.success(f"Started (pid {pid}). A console window runs the Selenium/automation flow.")


def render():
    tool = st.sidebar.radio("Module", ["YouTube (classic)", "Twitter Bot",
                                       "Affiliate Marketing", "Outreach"])
    st.session_state["_mod"] = tool
    if not mpv2.mpv2_python():
        st.warning("⚠️ AvenirStudio's own environment isn't set up yet, so these **actions won't run** "
                   "until you finish it (see the **Setup** page / `docs/Setup.md`). You can still configure "
                   "accounts and settings here now.")

    if tool == "YouTube (classic)":
        st.subheader("YouTube Shorts — classic (AI images + Selenium)")
        st.caption("Generates AI-image Shorts and uploads via your pre-logged-in Firefox profile. "
                   "This is the original MPV2 tool, separate from Studio's stock/AI-footage videos.")
        accts = _account_editor("youtube", ["id", "nickname", "firefox_profile", "niche", "language"])
        st.divider()
        if accts:
            acc = _pick(accts, "Account", "yt_pick")
            model = _model_input()
            if st.button("▶️ Generate + Upload Short"):
                _launch(["youtube", acc["id"], model])

    elif tool == "Twitter Bot":
        st.subheader("Twitter / X Bot")
        st.caption("Generates and posts tweets via Selenium using a pre-logged-in Firefox profile.")
        accts = _account_editor("twitter", ["id", "nickname", "firefox_profile", "topic"])
        st.divider()
        if accts:
            acc = _pick(accts, "Account", "tw_pick")
            model = _model_input()
            if st.button("▶️ Post a tweet"):
                _launch(["twitter", acc["id"], model])

    elif tool == "Affiliate Marketing":
        st.subheader("Affiliate Marketing (Amazon → Twitter)")
        st.caption("Scrapes a product, writes a pitch with the LLM, and shares it from a Twitter account.")
        link = st.text_input("Affiliate / product link")
        tw = mpv2.get_accounts("twitter")
        if not tw:
            st.info("Add a Twitter account first on the **Twitter Bot** page.")
        else:
            acc = _pick(tw, "Twitter account", "afm_pick")
            model = _model_input()
            if st.button("▶️ Generate pitch + share"):
                if link.strip():
                    _launch(["afm", link.strip(), acc["id"], model])
                else:
                    st.warning("Enter a product link first.")

    elif tool == "Outreach":
        st.subheader("Local Business Outreach")
        st.caption("Scrapes Google Maps (requires Go) and emails businesses via SMTP. "
                   "Configure the niche + SMTP on the **Setup** page first.")
        if st.button("▶️ Run outreach"):
            _launch(["outreach"])
