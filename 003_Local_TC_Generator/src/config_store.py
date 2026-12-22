import json
import os
from pathlib import Path

from dotenv import load_dotenv

SOURCE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SOURCE_DIR.parent
WORKSPACE_DIR = PROJECT_DIR.parent
CONFIG_PATH = SOURCE_DIR / "config.json"

DEFAULTS = {
    "jira_url": "",
    "jira_email": "",
    "jira_api_token": "",
    "llm_provider": "ollama",
    "ollama_url": "http://localhost:11434",
    "ollama_model": "gemma3:1b",
    "groq_api_key": "",
    "groq_model": "llama-3.1-8b-instant",
}

ENV_ALIASES = {
    "jira_url": ("JIRA_URL", "JIRA_BASE_URL", "JIRA_SITE_URL", "JIRA_HOST"),
    "jira_email": ("JIRA_EMAIL", "JIRA_USER_EMAIL", "JIRA_USERNAME", "JIRA_LOGIN"),
    "jira_api_token": ("JIRA_API_TOKEN", "JIRA_TOKEN", "JIRA_API_KEY", "JIRA_PASSWORD"),
    "llm_provider": ("LLM_PROVIDER", "PROVIDER"),
    "ollama_url": ("OLLAMA_URL", "OLLAMA_BASE_URL", "OLLAMA_HOST"),
    "ollama_model": ("OLLAMA_MODEL", "OLLAMA_MODEL_NAME"),
    "groq_api_key": ("GROQ_API_KEY", "GROQ_TOKEN", "GROQ_KEY"),
    "groq_model": ("GROQ_MODEL",),
}

JIRA_FIELDS = (
    ("jira_url", "Jira URL"),
    ("jira_email", "Jira email"),
    ("jira_api_token", "Jira API token"),
)


def _load_env_files():
    for directory in (SOURCE_DIR, PROJECT_DIR, WORKSPACE_DIR, Path.cwd()):
        env_file = directory / ".env"
        if env_file.is_file():
            load_dotenv(env_file, override=False)


def _env_value(key):
    for name in ENV_ALIASES.get(key, ()):
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return None


def _normalize_provider(value):
    value = (value or "").strip().lower()
    if value in {"groq", "cloud"}:
        return "groq"
    return "ollama"


def _normalize_web_url(value):
    value = (value or "").strip().rstrip("/")
    if value and not value.startswith(("http://", "https://")):
        value = "https://" + value
    if "/browse/" in value:
        value = value.split("/browse/", 1)[0].rstrip("/")
    return value


def _normalize_ollama_url(value):
    value = (value or "").strip().rstrip("/")
    if value and not value.startswith(("http://", "https://")):
        value = "http://" + value
    return value


def _normalize(config):
    normalized = {}
    for key, default in DEFAULTS.items():
        value = config.get(key, default)
        value = default if value is None else str(value).strip()
        if key == "llm_provider":
            value = _normalize_provider(value)
        elif key == "jira_url":
            value = _normalize_web_url(value)
        elif key == "ollama_url":
            value = _normalize_ollama_url(value) or DEFAULTS["ollama_url"]
        elif key == "ollama_model":
            value = value or DEFAULTS["ollama_model"]
        elif key == "groq_model":
            value = value or DEFAULTS["groq_model"]
        normalized[key] = value
    return normalized


def _env_defaults():
    config = {}
    for key, default in DEFAULTS.items():
        value = _env_value(key)
        config[key] = value if value is not None else default
    return _normalize(config)


def load_config():
    _load_env_files()
    config = _env_defaults()
    if CONFIG_PATH.is_file():
        try:
            stored = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            stored = {}
        if isinstance(stored, dict):
            for key in DEFAULTS:
                if key in stored:
                    config[key] = stored[key]
            config = _normalize(config)
    return config


def save_config(config):
    normalized = _normalize(config)
    CONFIG_PATH.write_text(json.dumps(normalized, indent=2), encoding="utf-8")
    return normalized


def missing_jira_fields(config):
    return [label for key, label in JIRA_FIELDS if not (config.get(key) or "").strip()]


def missing_settings(config):
    missing = missing_jira_fields(config)
    if config.get("llm_provider") == "groq" and not (config.get("groq_api_key") or "").strip():
        missing.append("Groq API key")
    return missing
