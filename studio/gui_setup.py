"""Setup section: readiness across all environments + classic-tools config editor."""
import streamlit as st

from studio import mpv2


def render():
    st.subheader("⚙️ Setup & readiness")
    st.caption("Status of every component across the three environments. Green = ready to use.")

    for label, (ok, detail) in mpv2.readiness().items():
        c1, c2 = st.columns([3, 5])
        c1.markdown(("✅ " if ok else "❌ ") + f"**{label}**")
        c2.caption(str(detail))

    st.divider()
    st.markdown("### Classic tools configuration (`config.json`)")
    st.caption("Used by the YouTube/Twitter/Affiliate/Outreach modules.")
    cfg = mpv2.load_config_json()

    firefox = st.text_input("Default Firefox profile path", value=cfg.get("firefox_profile", ""),
                            help="A Firefox profile already logged into your accounts.")
    col1, col2 = st.columns(2)
    ollama_url = col1.text_input("Ollama base URL", value=cfg.get("ollama_base_url", "http://127.0.0.1:11434"))
    ollama_model = col2.text_input("Ollama model", value=cfg.get("ollama_model", ""))

    st.markdown("**Outreach email (SMTP)**")
    email = cfg.get("email", {}) if isinstance(cfg.get("email"), dict) else {}
    c1, c2 = st.columns(2)
    smtp = c1.text_input("SMTP server", value=email.get("smtp_server", "smtp.gmail.com"))
    port = c2.number_input("SMTP port", value=int(email.get("smtp_port", 587) or 587), step=1)
    c1, c2 = st.columns(2)
    user = c1.text_input("SMTP username (email)", value=email.get("username", ""))
    pw = c2.text_input("SMTP password (app password)", value=email.get("password", ""), type="password")
    niche = st.text_input("Google Maps scraper niche", value=cfg.get("google_maps_scraper_niche", ""))

    if st.button("💾 Save config.json"):
        cfg["firefox_profile"] = firefox
        cfg["ollama_base_url"] = ollama_url
        cfg["ollama_model"] = ollama_model
        cfg["email"] = {"smtp_server": smtp, "smtp_port": int(port), "username": user, "password": pw}
        cfg["google_maps_scraper_niche"] = niche
        mpv2.save_config_json(cfg)
        st.success("Saved config.json")
        st.rerun()

    st.divider()
    st.markdown("### Guides")
    st.markdown(
        "- **Complete setup:** `docs/Setup.md`\n"
        "- **Studio (video studio):** `docs/Studio.md`\n"
        "- **Video engine (MoneyPrinterTurbo):** `docs/MoneyPrinterTurbo.md`\n"
        "- **YouTube upload (OAuth):** `studio/youtube_setup.md`\n"
        "- **AI video (WanGP):** `studio/wangp_setup.md`"
    )
