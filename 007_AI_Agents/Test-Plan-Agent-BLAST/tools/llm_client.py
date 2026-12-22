import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config_store import load_config
from tools.errors import ToolError

STAGE = "llm"
GROQ_API_BASE = "https://api.groq.com/openai/v1"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"


def _api_key(config):
    return (config.get("groq_api_key") or "").strip()


def _model(config):
    return (config.get("groq_model") or DEFAULT_GROQ_MODEL).strip()


def generate(prompt, config=None):
    config = config or load_config()
    api_key = _api_key(config)
    if not api_key:
        raise ToolError(
            "CONFIG_MISSING",
            "Groq API key is not configured. Add it in Settings or .env.",
            stage=STAGE,
        )
    model = _model(config)
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 4096,
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    response = None
    for attempt in range(2):
        try:
            response = requests.post(f"{GROQ_API_BASE}/chat/completions", json=payload, headers=headers, timeout=90)
        except requests.RequestException as exc:
            if attempt == 0:
                time.sleep(2)
                continue
            raise ToolError(
                "LLM_UNAVAILABLE",
                f"Could not reach the Groq API: {exc}",
                retryable=True,
                stage=STAGE,
            ) from exc
        if response.status_code == 429 or response.status_code >= 500:
            if attempt == 0:
                time.sleep(2)
                continue
        break
    if response.status_code == 401:
        raise ToolError("LLM_AUTH_FAILED", "Groq rejected the API key (401). Check the Groq API key in Settings.", stage=STAGE)
    if response.status_code == 429:
        raise ToolError("LLM_RATE_LIMITED", "Groq rate limit reached (429). Try again shortly.", retryable=True, stage=STAGE)
    if response.status_code == 400:
        raise ToolError("LLM_BAD_REQUEST", f"Groq rejected the request (400): {response.text[:300]}", stage=STAGE)
    if response.status_code >= 400:
        raise ToolError(
            "LLM_UNAVAILABLE",
            f"Groq API error ({response.status_code}): {response.text[:300]}",
            retryable=response.status_code >= 500,
            stage=STAGE,
        )
    try:
        data = response.json()
        text = (data["choices"][0]["message"]["content"] or "").strip()
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise ToolError("LLM_INVALID_OUTPUT", "Groq returned an unexpected response.", stage=STAGE) from exc
    if not text:
        raise ToolError("LLM_INVALID_OUTPUT", "Groq returned an empty response.", stage=STAGE)
    return text


def test_connection(config=None):
    config = config or load_config()
    api_key = _api_key(config)
    if not api_key:
        return False, "Groq API key is not configured."
    try:
        response = requests.get(
            f"{GROQ_API_BASE}/models",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=15,
        )
    except requests.RequestException as exc:
        return False, f"Could not reach the Groq API: {exc}"
    if response.status_code == 401:
        return False, "Groq rejected the API key (401)."
    if response.status_code >= 400:
        return False, f"Groq API returned {response.status_code}: {response.text[:200]}"
    model = _model(config)
    try:
        ids = [item.get("id") for item in response.json().get("data", [])]
    except (ValueError, AttributeError):
        ids = []
    if ids and model not in ids:
        return True, f"Connected to Groq, but model '{model}' was not found in the account model list."
    return True, f"Connected to Groq with model '{model}'."
