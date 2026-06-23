"""Bridge executed by WanGP's OWN Python interpreter to render clips headlessly.

studio/ai_video.py (running in MPT's venv) invokes this with WanGP's python:
    <wangp_python> studio/wangp_bridge.py <job.json> <result.json>
run with cwd = <repo>/Wan2GP so `from shared.api import init` resolves.

job.json:  {"prompts":[...], "model_type":"", "resolution":"720x1280",
            "steps":25, "clip_seconds":5, "fps":24, "out_dir":"...",
            "cli_args":["--profile","4","--attention","sdpa"]}
result.json: {"clips":[...absolute mp4 paths...], "errors":[...]}

NOTE: written against docs/API.md. The exact `model_type` id and accepted
`resolution` values depend on the installed WanGP build — if a model isn't
resolved, set "wangp_model_type" in studio_config.json (Export Settings in the
WanGP UI shows valid values). Uses WanGP per its Terms; integrations must
disclose WanGP usage.
"""
import json
import os
import shutil
import sys
from pathlib import Path


def _resolve_model(session, hint="wan2.2"):
    """Pick the best available T2V model matching the hint.

    Priority: t2v_2_2 (full Wan 2.2), t2v_1.3B (lighter, faster on 8GB VRAM),
    then any other T2V model. Falls back to 't2v' if nothing resolves.
    """
    preferred = ["t2v_2_2", "t2v_1.3B", "t2v"]
    try:
        defs = {d.get("model_type") or d.get("id"): d for d in session.list_model_metadata()}
    except Exception:
        return preferred[-1]

    # Prefer models that are already downloaded
    for mt in preferred:
        if mt in defs:
            try:
                av = session.get_model_availability(mt)
                if av.get("available") or av.get("status_code", 0) >= 2:
                    return mt
            except Exception:
                pass
    # Fall back to first preferred that exists in catalog (will download)
    for mt in preferred:
        if mt in defs:
            return mt
    return preferred[-1]


def main(job_path, result_path):
    with open(job_path, "r", encoding="utf-8") as f:
        job = json.load(f)
    out_dir = job["out_dir"]
    os.makedirs(out_dir, exist_ok=True)

    from shared.api import init

    session = init(root=Path(os.getcwd()), cli_args=job.get("cli_args", []))
    model_type = job.get("model_type") or _resolve_model(session, job.get("model_hint", "wan2.2"))

    fps = int(job.get("fps", 24))
    secs = int(job.get("clip_seconds", 5))
    frames = fps * secs + 1
    clips, errors = [], []

    for i, prompt in enumerate(job["prompts"], 1):
        settings = {
            "model_type": model_type,
            "prompt": prompt,
            "resolution": job.get("resolution", "720x1280"),
            "num_inference_steps": int(job.get("steps", 25)),
            "video_length": frames,
            "duration_seconds": secs,
            "force_fps": fps,
        }
        try:
            res = session.submit_task(settings).result()
            # generated_files contains absolute paths to WanGP's outputs/ folder
            files = getattr(res, "generated_files", None) or []
            if getattr(res, "success", False) and files:
                src = files[0]
                dst = os.path.join(out_dir, f"clip_{i:02d}.mp4")
                os.makedirs(out_dir, exist_ok=True)
                shutil.copyfile(src, dst)
                clips.append(dst)
            else:
                msgs = "; ".join(getattr(e, "message", str(e)) for e in getattr(res, "errors", []))
                errors.append(f"prompt {i}: {msgs or 'no output file'}")
        except Exception as exc:
            errors.append(f"prompt {i}: {exc}")

    with open(result_path, "w", encoding="utf-8") as f:
        json.dump({"clips": clips, "errors": errors}, f)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("usage: wangp_bridge.py <job.json> <result.json>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
