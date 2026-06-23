"""Thumbnail generation via the Nano Banana 2 / Gemini image API.

Ported from src/classes/YouTube.py:generate_image_nanobanana2 into a standalone
function (no browser/account coupling), defaulting to a 16:9 thumbnail.
"""
import base64
import os

import requests

from studio import config


def generate_thumbnail(prompt, out_path, aspect="16:9", timeout=300):
    """Generate a thumbnail image from a text prompt.

    Returns the output path on success, or None (with a printed reason) on
    failure or when no API key is configured — callers should treat a missing
    thumbnail as non-fatal.
    """
    prompt = (prompt or "").strip()
    if not prompt:
        return None

    api_key = config.get_gemini_api_key()
    if not api_key:
        print("    [thumbnail] skipped: no Gemini/Nano Banana API key configured "
              "(set it in Studio Settings or studio_config.json).")
        return None

    base_url = config.get_nanobanana_base_url().rstrip("/")
    model = config.get_nanobanana_model()
    endpoint = f"{base_url}/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": aspect},
        },
    }

    try:
        resp = requests.post(
            endpoint,
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json=payload,
            timeout=timeout,
        )
        resp.raise_for_status()
        body = resp.json()
        for candidate in body.get("candidates", []):
            for part in candidate.get("content", {}).get("parts", []):
                inline = part.get("inlineData") or part.get("inline_data")
                if not inline:
                    continue
                data = inline.get("data")
                mime = inline.get("mimeType") or inline.get("mime_type", "")
                if data and str(mime).startswith("image/"):
                    os.makedirs(os.path.dirname(out_path), exist_ok=True)
                    with open(out_path, "wb") as f:
                        f.write(base64.b64decode(data))
                    return out_path
        print(f"    [thumbnail] no image returned by Nano Banana 2. Response keys: {list(body)}")
        return None
    except Exception as exc:
        print(f"    [thumbnail] generation failed: {exc}")
        return None
