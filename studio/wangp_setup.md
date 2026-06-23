# Local AI video (WanGP) setup — optional

Studio can generate footage with **WanGP** ([deepbeepmeep/Wan2GP](https://github.com/deepbeepmeep/Wan2GP))
instead of Pexels stock, per video (`visual_source = ai`). This is **optional** —
Pexels stays the default. Use AI clips when stock footage doesn't match the topic.

> WanGP runs in `Wan2GP/.venv` (Python 3.14, shared with the rest of the project).
> We verified all critical T2V deps have cp314 wheels (June 2026). Studio calls it
> headlessly and feeds clips into MoneyPrinterTurbo as local materials.

## Requirements (verified against `Wan2GP/requirements.txt` + `setup.py`)

- **Python 3.14** ✅ — the Studio-managed install uses `Wan2GP/.venv` on Python 3.14.
  Key findings: `torch 2.12.1` ships a `cp314-cp314-win_amd64.whl` on the CUDA-13
  Microsoft index; `torchcodec==0.10.0` also has a cp314 wheel.
  Two packages have **no cp314 wheel** but are **only** used by optional face/pose
  features, never by Wan 2.2 text-to-video: `taichi` (SCAIL pose, skipped) and
  `insightface` (face swap, skipped).
- **NVIDIA GPU** — you have an **RTX 4070 Laptop (8 GB VRAM)** ✓ (WanGP runs from 6 GB,
  with `--profile 4` for VRAM optimisation). Its torch install targets CUDA 13.
- **~2–3 GB disk** for PyTorch/CUDA + ~10–15 GB for the Wan 2.2 model weights.
- Expect **minutes per 5-second clip** on a laptop GPU — use AI footage selectively.

## Install (one-time — the venv at `Wan2GP/.venv` is already created)

The venv was created during setup. If you need to rebuild from scratch:

```powershell
cd Wan2GP

# 1. Create venv (Python 3.14 — same as the whole project)
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel

# 2. Pre-install packages that need exact wheels BEFORE the main file:
#    a) CUDA torch (PyPI ships CPU-only; must use the PyTorch CUDA index)
.\.venv\Scripts\python.exe -m pip install torch torchvision ^
    --index-url https://download.pytorch.org/whl/cu128
#    b) sentencepiece (binary wheel avoids a cmake build step)
.\.venv\Scripts\python.exe -m pip install sentencepiece==0.2.1

# 3. Install the rest
.\.venv\Scripts\python.exe -m pip install -r requirements-py314.txt

cd ..
```

**What `requirements-py314.txt` changes from upstream:**
- `torch`/`torchvision` → installed from PyTorch `cu128` index in step 2 above
- `pydantic>=2.13` → avoids `pydantic-core 2.33.x` (no cp314 wheel; forced Rust build)
- `gradio>=6.0` → `gradio 5.x` pins `pydantic<2.12` (causes the above conflict)
- `moviepy==2.2.1` → replaces 1.0.3 which uses `audioop` (removed in Python 3.13)
- `audioop-lts` → stdlib `audioop` replacement for Python 3.13+
- `taichi` **skipped** → SCAIL pose renderer only, lazy import, never T2V
- `insightface` **skipped** → face-swap only, no cp314 Windows wheel, lazy import
- `torchcodec` **skipped** → needs system FFmpeg DLLs on Windows; `av` (PyAV) is used instead
- `gradio_rangeslider` **skipped** → requires `gradio<6.0` (conflicts with our upgrade)
- `jax`, `speechbrain`, `pyannote`, `sherpa-onnx` etc. **skipped** → audio-only

## Download the model

After the venv install, launch the WanGP WebUI once to download a **Wan 2.2
text-to-video** model (~10–15 GB):

```powershell
cd Wan2GP
.\.venv\Scripts\python.exe wgp.py
```

Pick **Wan 2.2** from the model selector and generate a test clip. Once it works,
Studio can drive it headlessly.

## Configure (optional tuning)

In the GUI **Settings → AI video** (or `studio/studio_config.json` under `"ai_video"`):

- `wangp_model_type` — exact WanGP model id. **Find it** by opening the WanGP UI,
  choosing your model, and clicking **Export Settings** (the `model_type` field).
  Leave blank to let the bridge auto-pick a Wan 2.2 text-to-video model.
- `num_clips` — how many clips per video (default 5).
- `clip_seconds` — length of each clip in seconds (default 5).
- `steps` — sampling steps, quality vs speed (default 25).
- `cli_args` — extra WanGP args, e.g. `["--profile","4","--attention","sdpa"]`
  for 8 GB VRAM.

## Use

Per row in a content sheet: set **`visual_source = ai`** and optionally
`ai_prompts` (comma/newline-separated scene prompts; blank → derived from `terms`).
Then click **Generate** as usual.

The pipeline:  
`studio/ai_video.py` (MPT venv) → `studio/wangp_bridge.py` (WanGP's .venv) →
clips in `MoneyPrinterTurbo/storage/local_videos/<task>/` → `cli.py --video-source local`

If WanGP clips fail for any reason, the row automatically falls back to Pexels.

## Technical notes

- Driven through WanGP's documented Python API (`shared/api.py` — `init()` +
  `submit_task()` + `result.generated_files`). Per WanGP's Terms, this integration
  discloses that it uses WanGP.
- `taichi` (SCAIL cylinder renderer) and `insightface` (face encoder) are intentionally
  omitted — they are lazy-imported only in `models/wan/scail/` and `preprocessing/arc/`,
  never on the standard Wan 2.2 T2V path.
