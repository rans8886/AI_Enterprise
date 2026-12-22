import requests

from config_store import load_config

DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "gemma3:1b"
DEFAULT_GROQ_MODEL = "llama-3.1-8b-instant"
GROQ_API_BASE = "https://api.groq.com/openai/v1"


class LLMError(Exception):
    pass


def _ollama_url(config):
    return (config.get("ollama_url") or DEFAULT_OLLAMA_URL).strip().rstrip("/")


def _ollama_model(config):
    return (config.get("ollama_model") or DEFAULT_OLLAMA_MODEL).strip()


def _groq_key(config):
    return (config.get("groq_api_key") or "").strip()


def _groq_model(config):
    return (config.get("groq_model") or DEFAULT_GROQ_MODEL).strip()


def call_ollama(prompt, config):
    url = f"{_ollama_url(config)}/api/generate"
    payload = {"model": _ollama_model(config), "prompt": prompt, "stream": False}
    try:
        response = requests.post(url, json=payload, timeout=180)
    except requests.RequestException as exc:
        raise LLMError(f"Ollama is unavailable at {_ollama_url(config)}: {exc}") from exc
    if response.status_code >= 400:
        raise LLMError(f"Ollama returned {response.status_code}: {response.text[:300]}")
    try:
        data = response.json()
    except ValueError as exc:
        raise LLMError("Ollama returned an invalid response.") from exc
    text = (data.get("response") or "").strip()
    if not text:
        raise LLMError(f"Ollama model '{_ollama_model(config)}' returned an empty response.")
    return text


def call_groq(prompt, config):
    api_key = _groq_key(config)
    if not api_key:
        raise LLMError("Groq API key is not configured. Add it on the Settings page.")
    payload = {
        "model": _groq_model(config),
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    try:
        response = requests.post(f"{GROQ_API_BASE}/chat/completions", json=payload, headers=headers, timeout=90)
    except requests.RequestException as exc:
        raise LLMError(f"Could not reach the Groq API: {exc}") from exc
    if response.status_code == 401:
        raise LLMError("Groq rejected the API key (401). Check the Groq API key in Settings.")
    if response.status_code >= 400:
        raise LLMError(f"Groq API error ({response.status_code}): {response.text[:300]}")
    try:
        data = response.json()
        text = (data["choices"][0]["message"]["content"] or "").strip()
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise LLMError("Groq returned an unexpected response.") from exc
    if not text:
        raise LLMError("Groq returned an empty response.")
    return text


def generate(prompt, config=None):
    config = config or load_config()
    provider = (config.get("llm_provider") or "ollama").strip().lower()
    if provider == "groq":
        return {"text": call_groq(prompt, config), "provider": "groq", "fallback": False}
    try:
        return {"text": call_ollama(prompt, config), "provider": "ollama", "fallback": False}
    except LLMError as ollama_error:
        if not _groq_key(config):
            raise LLMError(f"{ollama_error} No Groq API key is configured for fallback.") from ollama_error
        try:
            result = {
                "text": call_groq(prompt, config),
                "provider": "groq",
                "fallback": True,
                "fallback_reason": str(ollama_error),
            }
            return result
        except LLMError as groq_error:
            raise LLMError(f"Ollama failed ({ollama_error}) and Groq fallback failed ({groq_error}).") from groq_error


def test_ollama(config=None):
    config = config or load_config()
    url = _ollama_url(config)
    try:
        response = requests.get(f"{url}/api/tags", timeout=10)
    except requests.RequestException as exc:
        return False, f"Could not reach Ollama at {url}: {exc}"
    if response.status_code >= 400:
        return False, f"Ollama returned {response.status_code}: {response.text[:200]}"
    try:
        models = [item.get("name", "") for item in response.json().get("models", [])]
    except (ValueError, AttributeError):
        return False, "Ollama returned an unexpected response."
    model = _ollama_model(config)
    if models and not any(item == model or item.split(":")[0] == model for item in models):
        available = ", ".join(models)
        return True, f"Ollama is running at {url}. Model '{model}' not found; available: {available}."
    return True, f"Ollama is running at {url} with model '{model}'."


def test_groq(config=None):
    config = config or load_config()
    api_key = _groq_key(config)
    if not api_key:
        return False, "Groq API key is not set."
    try:
        response = requests.get(f"{GROQ_API_BASE}/models", headers={"Authorization": f"Bearer {api_key}"}, timeout=15)
    except requests.RequestException as exc:
        return False, f"Could not reach the Groq API: {exc}"
    if response.status_code == 401:
        return False, "Groq rejected the API key (401)."
    if response.status_code >= 400:
        return False, f"Groq API returned {response.status_code}: {response.text[:200]}"
    return True, "Groq connection successful."
