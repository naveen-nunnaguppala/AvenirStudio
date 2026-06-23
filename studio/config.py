"""Shared paths and settings for MoneyPrinter Studio.

Studio code runs inside MoneyPrinterTurbo's Python 3.14 venv. This module
locates the repo, the vendored MPT app, and resolves API keys from a small
fallback chain so the user only has to enter each key once.
"""
import json
import os

STUDIO_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(STUDIO_DIR)
MPT_DIR = os.path.join(REPO_ROOT, "MoneyPrinterTurbo")

STUDIO_CONFIG = os.path.join(STUDIO_DIR, "studio_config.json")
CHANNELS_XLSX = os.path.join(STUDIO_DIR, "channels.xlsx")
CHANNELS_TEMPLATE = os.path.join(STUDIO_DIR, "channels.example.xlsx")
TOKENS_DIR = os.path.join(STUDIO_DIR, "tokens")
THUMBNAILS_DIR = os.path.join(STUDIO_DIR, "thumbnails")
OAUTH_CLIENT_SECRET = os.path.join(STUDIO_DIR, "client_secret.json")

DEFAULT_NANOBANANA_MODEL = "gemini-3.1-flash-image-preview"
DEFAULT_NANOBANANA_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

# Vendored WanGP (deepbeepmeep/Wan2GP) for local AI video generation.
WANGP_DIR = os.path.join(REPO_ROOT, "Wan2GP")
DEFAULT_AI_SETTINGS = {
    "wangp_model": "wan2.2",   # WanGP model id (balanced quality)
    "num_clips": 5,            # clips generated per video (MPT fits them to audio)
    "clip_seconds": 5,         # length of each AI clip
    "steps": 25,               # sampling steps (quality vs speed)
}


def mpt_venv_python():
    """Path to MoneyPrinterTurbo's venv interpreter."""
    if os.name == "nt":
        return os.path.join(MPT_DIR, ".venv", "Scripts", "python.exe")
    return os.path.join(MPT_DIR, ".venv", "bin", "python")


def wangp_python():
    """Path to WanGP's own interpreter, or '' if not installed.

    WanGP needs Python 3.11 (not 3.14) and its setup.py creates a separate env
    (default 'env_venv') recorded in Wan2GP/envs.json. We resolve the active env
    from there, then fall back to scanning common env-dir names.
    """
    pyexe = "python.exe" if os.name == "nt" else "python"
    bindir = "Scripts" if os.name == "nt" else "bin"

    envs_json = os.path.join(WANGP_DIR, "envs.json")
    try:
        with open(envs_json, "r", encoding="utf-8") as f:
            data = json.load(f)
        name = data.get("active") or next(iter(data.get("envs", {})), None)
        env = data.get("envs", {}).get(name) if name else None
        if env and env.get("path"):
            base = env["path"]
            if not os.path.isabs(base):
                base = os.path.join(WANGP_DIR, base)
            p = (os.path.join(base, pyexe) if env.get("type") == "conda"
                 else os.path.join(base, bindir, pyexe))
            if os.path.exists(p):
                return p
    except Exception:
        pass

    for sub in ("env_venv", "env_uv", ".venv", "venv", "env"):
        p = os.path.join(WANGP_DIR, sub, bindir, pyexe)
        if os.path.exists(p):
            return p
    return ""


def get_ai_settings():
    s = dict(DEFAULT_AI_SETTINGS)
    s.update(load_studio_config().get("ai_video", {}))
    return s


def _load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def load_studio_config():
    return _load_json(STUDIO_CONFIG)


def save_studio_config(data):
    with open(STUDIO_CONFIG, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def _mpt_toml():
    try:
        import toml
        return toml.load(os.path.join(MPT_DIR, "config.toml"))
    except Exception:
        return {}


def get_gemini_api_key():
    """Google AI key for Nano Banana 2 / Gemini image API (thumbnails).

    Order: studio_config.json -> env GEMINI_API_KEY -> MPT config.toml
    [app].gemini_api_key -> repo config.json nanobanana2_api_key.
    """
    sc = load_studio_config()
    if sc.get("gemini_api_key"):
        return sc["gemini_api_key"]
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    app = _mpt_toml().get("app", {})
    if str(app.get("gemini_api_key", "")).strip():
        return app["gemini_api_key"]
    return _load_json(os.path.join(REPO_ROOT, "config.json")).get("nanobanana2_api_key", "")


def get_nanobanana_model():
    return load_studio_config().get("nanobanana2_model", DEFAULT_NANOBANANA_MODEL)


def get_nanobanana_base_url():
    return load_studio_config().get("nanobanana2_api_base_url", DEFAULT_NANOBANANA_BASE_URL)
