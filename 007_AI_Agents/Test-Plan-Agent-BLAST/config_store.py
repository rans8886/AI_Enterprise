import json
import os
from pathlib import Path

from dotenv import load_dotenv

SOURCE_DIR = Path(__file__).resolve().parent
FALLBACK_ENV = SOURCE_DIR.parent.parent / "003_Local_TC_Generator" / "src" / ".env"
CONFIG_PATH = SOURCE_DIR / "config.json"

DEFAULTS = {
    "jira_url": "",
    "jira_email": "",
    "jira_api_token": "",
    "groq_api_key": "",
    "groq_model": "openai/gpt-oss-20b",
}

ENV_ALIASES = {
    "jira_url": ("JIRA_URL", "JIRA_BASE_URL", "JIRA_SITE_URL", "JIRA_HOST"),
    "jira_email": ("JIRA_EMAIL", "JIRA_USER_EMAIL", "JIRA_USERNAME", "JIRA_LOGIN"),
    "jira_api_token": ("JIRA_API_TOKEN", "JIRA_TOKEN", "JIRA_API_KEY", "JIRA_PASSWORD"),
    "groq_api_key": ("GROQ_API_KEY", "GROQ_TOKEN", "GROQ_KEY"),
    "groq_model": ("GROQ_MODEL",),
}

REQUIRED_FIELDS = (
    ("jira_url", "Jira URL"),
    ("jira_email", "Jira email"),
    ("jira_api_token", "Jira API token"),
    ("groq_api_key", "Groq API key"),
)


def _load_env_files():
    for env_file in (SOURCE_DIR / ".env", FALLBACK_ENV):
        if env_file.is_file():
            load_dotenv(env_file, override=False)


def _env_value(key):
    for name in ENV_ALIASES.get(key, ()):
        value = os.getenv(name)
        if value and value.strip():
            return value.strip()
    return None


def _normalize_jira_url(value):
    value = (value or "").strip().rstrip("/")
    if "/browse/" in value:
        value = value.split("/browse/", 1)[0].rstrip("/")
    if value and not value.startswith(("http://", "https://")):
        value = "https://" + value
    return value


def _normalize(config):
    normalized = {}
    for key, default in DEFAULTS.items():
        value = config.get(key, default)
        value = default if value is None else str(value).strip()
        if key == "jira_url":
            value = _normalize_jira_url(value)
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


def missing_fields(config):
    return [label for key, label in REQUIRED_FIELDS if not (config.get(key) or "").strip()]


def is_jira_configured(config):
    return all((config.get(key) or "").strip() for key in ("jira_url", "jira_email", "jira_api_token"))


def is_groq_configured(config):
    return bool((config.get("groq_api_key") or "").strip())
