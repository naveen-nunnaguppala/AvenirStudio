"""Helpers to configure and drive the classic AvenirStudio tools from the GUI.

The classic engines (Twitter/YouTube/AFM/Outreach) live in MPV2's own
environment (Python 3.12 + Selenium + Ollama + Firefox). The GUI runs in MPT's
venv, so it edits the plain-JSON account/config files directly and executes
*actions* by shelling out to `src/actions.py` via MPV2's interpreter.
"""
import json
import os
import subprocess

from studio import config

MP_DIR = os.path.join(config.REPO_ROOT, ".mp")
CONFIG_JSON = os.path.join(config.REPO_ROOT, "config.json")
CONFIG_EXAMPLE = os.path.join(config.REPO_ROOT, "config.example.json")
ACTIONS = os.path.join(config.REPO_ROOT, "src", "actions.py")


def mpv2_python():
    """AvenirStudio's own venv interpreter, or '' if not set up yet."""
    for sub in ("venv", ".venv"):
        p = os.path.join(config.REPO_ROOT, sub,
                         "Scripts" if os.name == "nt" else "bin",
                         "python.exe" if os.name == "nt" else "python")
        if os.path.exists(p):
            return p
    return ""


# ---- account caches (.mp/<provider>.json = {"accounts": [...]}) ----
def _accounts_path(provider):
    return os.path.join(MP_DIR, f"{provider}.json")


def get_accounts(provider):
    p = _accounts_path(provider)
    if not os.path.exists(p):
        return []
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f).get("accounts", [])
    except Exception:
        return []


def save_accounts(provider, accounts):
    os.makedirs(MP_DIR, exist_ok=True)
    with open(_accounts_path(provider), "w", encoding="utf-8") as f:
        json.dump({"accounts": accounts}, f, indent=2)


# ---- config.json (classic tools' config) ----
def load_config_json():
    for path in (CONFIG_JSON, CONFIG_EXAMPLE):
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    return {}


def save_config_json(data):
    with open(CONFIG_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


# ---- run a classic-tool action headlessly in MPV2's env ----
def run_action(args):
    """Launch src/actions.py with args via MPV2's python. Returns (pid, error)."""
    py = mpv2_python()
    if not py:
        return None, "AvenirStudio environment not set up. See the Setup page / docs/Setup.md."
    if not os.path.exists(ACTIONS):
        return None, f"Missing {ACTIONS}"
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        proc = subprocess.Popen([py, ACTIONS, *[str(a) for a in args]],
                                cwd=config.REPO_ROOT, env=env)
        return proc.pid, None
    except Exception as exc:
        return None, str(exc)


def _pexels_set():
    try:
        import toml
        app = toml.load(os.path.join(config.MPT_DIR, "config.toml")).get("app", {})
        return bool([k for k in app.get("pexels_api_keys", []) if str(k).strip()])
    except Exception:
        return False


def readiness():
    """Return {label: (ok_bool, detail)} for the Setup page."""
    cfg = load_config_json()
    return {
        "MPT video engine (venv)": (os.path.exists(config.mpt_venv_python()),
                                    config.mpt_venv_python()),
        "Pexels API key": (_pexels_set(), "MoneyPrinterTurbo/config.toml [app].pexels_api_keys"),
        "YouTube OAuth client": (os.path.exists(config.OAUTH_CLIENT_SECRET),
                                 "studio/client_secret.json (see studio/youtube_setup.md)"),
        "Gemini key (thumbnails, optional)": (bool(config.get_gemini_api_key()),
                                              "Settings → Gemini key (paid)"),
        "WanGP (AI video, optional)": (bool(config.wangp_python()),
                                       config.wangp_python() or "see studio/wangp_setup.md"),
        "MPV2 env (classic tools)": (bool(mpv2_python()),
                                     mpv2_python() or "create venv + pip install -r requirements.txt"),
        "config.json (classic tools)": (os.path.exists(CONFIG_JSON),
                                        "copy config.example.json → config.json"),
        "Ollama (classic LLM)": (bool(str(cfg.get("ollama_base_url", "")).strip()),
                                 cfg.get("ollama_base_url", "not configured")),
    }
