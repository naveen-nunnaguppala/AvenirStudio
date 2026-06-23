"""Generate AI video clips via the vendored WanGP, for the `visual_source = ai` path.

Runs in MPT's venv; shells out to WanGP's OWN interpreter through wangp_bridge.py
(WanGP needs Python 3.11 + torch/CUDA, so it cannot share this venv). Clips are
then handed to MoneyPrinterTurbo via `--video-source local --video-materials`.

WanGP install is one-time and GPU-side; see studio/wangp_setup.md. Until then,
is_ready() is False and the batch transparently falls back to Pexels.
"""
import json
import os
import subprocess
import tempfile

from studio import config

BRIDGE = os.path.join(config.STUDIO_DIR, "wangp_bridge.py")
_RES = {"9:16": "720x1280", "16:9": "1280x720", "1:1": "1024x1024"}


def is_ready():
    """True only if WanGP is installed (its python + shared/api.py present)."""
    return bool(config.wangp_python()) and os.path.exists(
        os.path.join(config.WANGP_DIR, "shared", "api.py")
    )


def _to_prompt(text):
    text = text.strip()
    # Turn a bare keyword into a usable text-to-video prompt.
    if len(text.split()) <= 4:
        return f"cinematic b-roll footage of {text}, high quality, smooth camera motion, realistic"
    return text


def generate_clips(prompts, aspect="9:16", out_dir=None, settings=None):
    """Render one clip per prompt with WanGP. Returns a list of mp4 paths (may be empty)."""
    prompts = [p for p in (prompts or []) if str(p).strip()]
    if not prompts:
        return []
    if not is_ready():
        print("    [ai] WanGP is not installed — see studio/wangp_setup.md. Falling back to Pexels.")
        return []

    s = config.get_ai_settings()
    if settings:
        s.update(settings)

    n = int(s.get("num_clips", len(prompts)))
    prompts = [_to_prompt(p) for p in prompts][:n] if len(prompts) >= n else [_to_prompt(p) for p in prompts]
    # Default into MPT's allowed local-materials dir so cli.py --video-source local
    # will accept the clips (see app/services/video.py:preprocess_video).
    out_dir = out_dir or os.path.join(config.MPT_DIR, "storage", "local_videos", "ai")
    os.makedirs(out_dir, exist_ok=True)

    job = {
        "prompts": prompts,
        "model_type": s.get("wangp_model_type", ""),  # "" -> bridge auto-resolves
        "model_hint": s.get("wangp_model", "wan2.2"),
        "resolution": _RES.get(aspect, "720x1280"),
        "steps": int(s.get("steps", 25)),
        "clip_seconds": int(s.get("clip_seconds", 5)),
        "fps": 24,
        "out_dir": out_dir,
        "cli_args": s.get("cli_args", ["--profile", "4", "--attention", "sdpa"]),
    }

    print(f"    [ai] generating {len(prompts)} clip(s) with WanGP ({job['resolution']})... this is slow.")
    with tempfile.TemporaryDirectory() as td:
        jp, rp = os.path.join(td, "job.json"), os.path.join(td, "result.json")
        with open(jp, "w", encoding="utf-8") as f:
            json.dump(job, f)
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        # PYTHONPATH must include WANGP_DIR so `from shared.api import init` resolves.
        # The bridge is run with cwd=WANGP_DIR, but env PYTHONPATH is what Python uses.
        env["PYTHONPATH"] = config.WANGP_DIR
        try:
            subprocess.run([config.wangp_python(), BRIDGE, jp, rp], cwd=config.WANGP_DIR, env=env)
        except Exception as exc:
            print(f"    [ai] WanGP bridge failed to launch: {exc}")
            return []
        if not os.path.exists(rp):
            print("    [ai] WanGP produced no result file.")
            return []
        with open(rp, "r", encoding="utf-8") as f:
            out = json.load(f)

    for e in out.get("errors", []):
        print(f"    [ai] {e}")
    return out.get("clips", [])
