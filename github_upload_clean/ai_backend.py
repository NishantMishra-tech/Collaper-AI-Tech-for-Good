import base64
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ENV_CANDIDATES = [BASE_DIR / "appol.env", BASE_DIR / ".env", BASE_DIR / "app.env"]
IMAGES_DIR = BASE_DIR / "generated_images"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)


def load_env_keys() -> dict:
    keys = {}
    for env_path in ENV_CANDIDATES:
        if env_path.exists():
            for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                if k not in keys:
                    keys[k] = v.strip().strip('"').strip("'")
    for env_name in ("GEMINI_API_KEY", "HF_TOKEN", "CF_ACCOUNT_ID", "CF_API_TOKEN"):
        if os.getenv(env_name):
            keys[env_name] = os.getenv(env_name).strip()
    return keys


# Ordered fallback chains: if the primary model fails or hits a rate limit,
# Collaper AI automatically cascades down to the next available model.
FAST_MODELS = ["gemini-3.5-flash-lite", "gemini-3-flash-preview"]

PRO_MODELS = ["gemini-3-flash-preview", "gemini-3.5-flash-lite"]


def _call_hf_image(prompt: str, hf_token: str) -> tuple[bool, bytes | str]:
    if not hf_token:
        return False, "missing_key"

    url = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"
    payload = json.dumps({
        "inputs": prompt,
        "parameters": {"num_inference_steps": 4, "width": 512, "height": 512},
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {hf_token}",
            "Content-Type": "application/json",
            "Accept": "image/png",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            data = resp.read()
            if data and len(data) > 512:
                return True, data
            return False, "crash"
    except urllib.error.HTTPError as e:
        if e.code in (402, 429):
            return False, "limit"
        return False, "crash"
    except Exception:
        return False, "crash"


def _call_cf_image(prompt: str, account_id: str, api_token: str) -> tuple[bool, bytes | str]:
    if not account_id or not api_token:
        return False, "missing_key"

    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    payload = json.dumps({
        "prompt": prompt,
        "steps": 4,
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            raw = resp.read()
            content_type = resp.headers.get("Content-Type", "")
            if "application/json" in content_type:
                parsed = json.loads(raw.decode("utf-8"))
                b64_img = parsed.get("result", {}).get("image")
                if b64_img:
                    return True, base64.b64decode(b64_img)
                return False, "crash"
            if raw and len(raw) > 512:
                return True, raw
            return False, "crash"
    except urllib.error.HTTPError as e:
        if e.code in (402, 429):
            return False, "limit"
        return False, "crash"
    except Exception:
        return False, "crash"


def generate_fast_image(prompt: str) -> tuple[bool, str]:
    keys = load_env_keys()
    hf_token = keys.get("HF_TOKEN", "")
    cf_account = keys.get("CF_ACCOUNT_ID", "")
    cf_token = keys.get("CF_API_TOKEN", "")

    hf_ok, hf_res = _call_hf_image(prompt, hf_token)
    if hf_ok and isinstance(hf_res, bytes):
        out_path = IMAGES_DIR / f"img_{int(time.time() * 1000)}.png"
        out_path.write_bytes(hf_res)
        return True, str(out_path)

    cf_ok, cf_res = _call_cf_image(prompt, cf_account, cf_token)
    if cf_ok and isinstance(cf_res, bytes):
        out_path = IMAGES_DIR / f"img_{int(time.time() * 1000)}.png"
        out_path.write_bytes(cf_res)
        return True, str(out_path)

    reasons = {hf_res, cf_res}
    if "limit" in reasons and "crash" not in reasons:
        return False, "Daily free image limit reached on both AI servers. Please try again later!"
    if "limit" in reasons:
        return False, "Our free image servers hit their usage limit right now. Please try again later!"
    if reasons == {"missing_key"}:
        return False, "Image API keys are missing in appol.env or .env. Please add HF_TOKEN or Cloudflare keys."
    return False, "Oops! The image generator hit a temporary hiccup. Please try again in a few seconds."
