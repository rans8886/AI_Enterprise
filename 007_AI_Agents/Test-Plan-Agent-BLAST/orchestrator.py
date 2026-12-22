import json
import re
from datetime import datetime
from pathlib import Path

import config_store
from tools import build_prompt as prompt_tool
from tools import fetch_ticket as jira_tool
from tools import llm_client as llm_tool
from tools import render_plan as plan_tool
from tools.errors import ToolError

ROOT = Path(__file__).resolve().parent
TMP_DIR = ROOT / ".tmp"
TICKET_KEY_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9]+-\d+)\b")
TEST_COUNT_RE = re.compile(r"\b(\d+)\s+(?:test\s*cases?|testcases?|tcs?)\b", re.IGNORECASE)
DEFAULT_TEST_CASE_COUNT = 8
MIN_TEST_CASES = 1
MAX_TEST_CASES = 20


def extract_ticket_key(text):
    match = TICKET_KEY_RE.search(text or "")
    return match.group(1).upper() if match else None


def extract_test_case_count(text, default=DEFAULT_TEST_CASE_COUNT):
    match = TEST_COUNT_RE.search(text or "")
    if match:
        value = int(match.group(1))
        if MIN_TEST_CASES <= value <= MAX_TEST_CASES:
            return value
    try:
        fallback = int(default)
    except (TypeError, ValueError):
        fallback = DEFAULT_TEST_CASE_COUNT
    return max(MIN_TEST_CASES, min(MAX_TEST_CASES, fallback))


def _error(code, message, stage, retryable=False):
    return {
        "ok": False,
        "error": {
            "code": code,
            "message": message,
            "stage": stage,
            "retryable": bool(retryable),
        },
    }


def _save_artifacts(ticket_key, ticket, prompt, plan, markdown):
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    artifacts = {
        "ticket": ("_ticket.json", json.dumps(ticket, indent=2, ensure_ascii=False)),
        "prompt": ("_prompt.txt", prompt),
        "plan": ("_plan.json", json.dumps(plan, indent=2, ensure_ascii=False)),
        "markdown": ("_plan.md", markdown),
    }
    paths = {}
    try:
        TMP_DIR.mkdir(parents=True, exist_ok=True)
        for name, (suffix, content) in artifacts.items():
            path = TMP_DIR / f"{ticket_key}_{stamp}{suffix}"
            path.write_text(content, encoding="utf-8")
            paths[name] = str(path)
    except OSError:
        return {}
    return paths


def run(request_text, config=None, default_test_case_count=DEFAULT_TEST_CASE_COUNT):
    config = config or config_store.load_config()
    ticket_key = extract_ticket_key(request_text)
    if not ticket_key:
        return _error(
            "INVALID_JIRA_KEY",
            "No Jira ticket key found. Try a request like: create a test plan for KAN-3.",
            "parse_request",
        )
    missing = config_store.missing_fields(config)
    if missing:
        return _error(
            "CONFIG_MISSING",
            f"Missing configuration: {', '.join(missing)}. Add values in the sidebar and save.",
            "config",
        )
    count = extract_test_case_count(request_text, default_test_case_count)
    model = (config.get("groq_model") or llm_tool.DEFAULT_GROQ_MODEL).strip()
    try:
        ticket = jira_tool.fetch_ticket(ticket_key, config)
        prompt = prompt_tool.build_prompt(ticket, count)
        raw_text = llm_tool.generate(prompt, config)
        try:
            raw_plan = plan_tool.parse_plan_json(raw_text)
        except ToolError as parse_error:
            if parse_error.code != "LLM_INVALID_OUTPUT":
                raise
            correction_prompt = (
                prompt
                + "\n\nIMPORTANT: Your previous response was not valid JSON. "
                + "Return ONLY one valid JSON object matching the required shape, with no markdown fences or extra text."
            )
            raw_text = llm_tool.generate(correction_prompt, config)
            raw_plan = plan_tool.parse_plan_json(raw_text)
        plan = plan_tool.validate_plan(raw_plan, ticket, count, provider="groq", model=model)
        markdown = plan_tool.plan_to_markdown(plan, ticket)
        artifacts = _save_artifacts(ticket_key, ticket, prompt, plan, markdown)
        return {
            "ok": True,
            "ticket": ticket,
            "plan": plan,
            "markdown": markdown,
            "provider": "groq",
            "model": model,
            "test_case_count": count,
            "artifacts": artifacts,
        }
    except ToolError as error:
        return _error(error.code, error.message, error.stage or "orchestrator", error.retryable)
    except Exception as error:
        return _error("UNEXPECTED_ERROR", f"Unexpected error: {error}", "orchestrator")
