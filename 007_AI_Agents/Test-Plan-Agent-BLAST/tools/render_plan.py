import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.errors import ToolError

STAGE = "render_plan"
VALID_PRIORITIES = ("High", "Medium", "Low")


def _text(value, default="Not specified"):
    if value is None:
        return default
    if isinstance(value, str):
        value = value.strip()
        return value or default
    if isinstance(value, (int, float)):
        return str(value)
    return default


def _string_list(value):
    if isinstance(value, str):
        value = value.strip()
        return [value] if value else []
    if not isinstance(value, list):
        return []
    result = []
    for item in value:
        if isinstance(item, (str, int, float)):
            text = str(item).strip()
            if text:
                result.append(text)
    return result


def _list_or_default(value):
    items = _string_list(value)
    return items or ["Not specified"]


def _steps(value):
    items = _string_list(value)
    return items or ["Not specified"]


def _priority(value):
    text = _text(value, "Medium").strip().capitalize()
    return text if text in VALID_PRIORITIES else "Medium"


def _test_cases(value, limit):
    cases = []
    if isinstance(value, list):
        for item in value:
            if not isinstance(item, dict):
                continue
            cases.append(
                {
                    "id": f"TC-{len(cases) + 1:03d}",
                    "title": _text(item.get("title")),
                    "preconditions": _text(item.get("preconditions")),
                    "steps": _steps(item.get("steps")),
                    "expected_result": _text(item.get("expected_result")),
                    "priority": _priority(item.get("priority")),
                }
            )
            if limit and len(cases) >= limit:
                break
    if not cases:
        cases = [
            {
                "id": "TC-001",
                "title": "Not specified",
                "preconditions": "Not specified",
                "steps": ["Not specified"],
                "expected_result": "Not specified",
                "priority": "Medium",
            }
        ]
    return cases


def _environments(value):
    items = []
    if isinstance(value, (str, int, float)):
        text = str(value).strip()
        if text:
            items.append({"name": text, "details": "Not specified"})
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, dict):
                items.append({"name": _text(item.get("name")), "details": _text(item.get("details"))})
            elif isinstance(item, (str, int, float)):
                text = str(item).strip()
                if text:
                    items.append({"name": text, "details": "Not specified"})
    return items or [{"name": "Not specified", "details": "Not specified"}]


def _risks(value):
    items = []
    if isinstance(value, (str, int, float)):
        text = str(value).strip()
        if text:
            items.append({"risk": text, "mitigation": "Not specified"})
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, dict):
                items.append({"risk": _text(item.get("risk")), "mitigation": _text(item.get("mitigation"))})
            elif isinstance(item, (str, int, float)):
                text = str(item).strip()
                if text:
                    items.append({"risk": text, "mitigation": "Not specified"})
    return items or [{"risk": "Not specified", "mitigation": "Not specified"}]


def _schedule(value):
    items = []
    if isinstance(value, (str, int, float)):
        text = str(value).strip()
        if text:
            items.append({"milestone": text, "owner": "Not specified", "target_date": "Not specified"})
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, dict):
                items.append(
                    {
                        "milestone": _text(item.get("milestone")),
                        "owner": _text(item.get("owner")),
                        "target_date": _text(item.get("target_date")),
                    }
                )
            elif isinstance(item, (str, int, float)):
                text = str(item).strip()
                if text:
                    items.append({"milestone": text, "owner": "Not specified", "target_date": "Not specified"})
    return items or [{"milestone": "Not specified", "owner": "Not specified", "target_date": "Not specified"}]


def parse_plan_json(text):
    cleaned = (text or "").strip()
    if not cleaned:
        raise ToolError("LLM_INVALID_OUTPUT", "Groq returned an empty response.", stage=STAGE)
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ToolError("LLM_INVALID_OUTPUT", "Groq response did not contain a JSON object.", stage=STAGE)
    candidate = cleaned[start : end + 1]
    try:
        data = json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise ToolError("LLM_INVALID_OUTPUT", f"Groq response was not valid JSON: {exc.msg}", stage=STAGE) from exc
    if not isinstance(data, dict):
        raise ToolError("LLM_INVALID_OUTPUT", "Groq response JSON was not an object.", stage=STAGE)
    return data


def validate_plan(data, ticket, test_case_count=8, provider="groq", model="llama-3.1-8b-instant"):
    ticket_key = ticket.get("key") or "Not specified"
    summary = ticket.get("summary") or "Not specified"
    scope = data.get("scope") if isinstance(data.get("scope"), dict) else {}
    strategy = data.get("test_strategy") if isinstance(data.get("test_strategy"), dict) else {}
    try:
        limit = max(1, min(20, int(test_case_count)))
    except (TypeError, ValueError):
        limit = 8
    return {
        "schema_version": "1.0",
        "ticket_key": ticket_key,
        "title": _text(data.get("title"), f"Test Plan - {ticket_key}: {summary}"),
        "overview": _text(data.get("overview")),
        "scope": {
            "in_scope": _list_or_default(scope.get("in_scope")),
            "out_of_scope": _list_or_default(scope.get("out_of_scope")),
        },
        "test_strategy": {
            "approach": _list_or_default(strategy.get("approach")),
            "test_types": _list_or_default(strategy.get("test_types")),
            "levels": _list_or_default(strategy.get("levels")),
        },
        "environments": _environments(data.get("environments")),
        "test_data": _list_or_default(data.get("test_data")),
        "entry_criteria": _list_or_default(data.get("entry_criteria")),
        "exit_criteria": _list_or_default(data.get("exit_criteria")),
        "risks": _risks(data.get("risks")),
        "test_cases": _test_cases(data.get("test_cases"), limit),
        "schedule": _schedule(data.get("schedule")),
        "assumptions": _list_or_default(data.get("assumptions")),
        "metadata": {"provider": provider, "model": model, "fallback_used": False},
    }


def _cell(value):
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def _table(headers, rows):
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_cell(item) for item in row) + " |")
    return "\n".join(lines)


def _bullets(items):
    return "\n".join(f"- {item}" for item in items)


def plan_to_markdown(plan, ticket):
    scope = plan["scope"]
    strategy = plan["test_strategy"]
    metadata = plan["metadata"]
    sections = [
        f"# {plan['title']}",
        f"**Ticket:** [{ticket['key']}]({ticket['url']}) · **Type:** {ticket['issue_type']} · "
        f"**Priority:** {ticket['priority']} · **Status:** {ticket['status']}",
        f"**Generated with:** {metadata['provider']} ({metadata['model']})",
        "## Overview",
        plan["overview"],
        "## Scope",
        f"**In scope**\n\n{_bullets(scope['in_scope'])}\n\n**Out of scope**\n\n{_bullets(scope['out_of_scope'])}",
        "## Test Strategy",
        f"**Approach**\n\n{_bullets(strategy['approach'])}\n\n"
        f"**Test types**\n\n{_bullets(strategy['test_types'])}\n\n"
        f"**Levels**\n\n{_bullets(strategy['levels'])}",
        "## Test Environments",
        _table(["Environment", "Details"], [[item["name"], item["details"]] for item in plan["environments"]]),
        f"## Test Data\n\n{_bullets(plan['test_data'])}",
        f"## Entry Criteria\n\n{_bullets(plan['entry_criteria'])}",
        f"## Exit Criteria\n\n{_bullets(plan['exit_criteria'])}",
        f"## Risks and Mitigations\n\n{_table(['Risk', 'Mitigation'], [[item['risk'], item['mitigation']] for item in plan['risks']])}",
        "## Test Cases\n\n"
        + _table(
            ["ID", "Title", "Preconditions", "Steps", "Expected Result", "Priority"],
            [
                [
                    case["id"],
                    case["title"],
                    case["preconditions"],
                    "\n".join(case["steps"]),
                    case["expected_result"],
                    case["priority"],
                ]
                for case in plan["test_cases"]
            ],
        ),
        "## Schedule\n\n"
        + _table(
            ["Milestone", "Owner", "Target date"],
            [[item["milestone"], item["owner"], item["target_date"]] for item in plan["schedule"]],
        ),
        f"## Assumptions\n\n{_bullets(plan['assumptions'])}",
        f"_Generated by {metadata['provider']} ({metadata['model']})._",
    ]
    return "\n\n".join(sections) + "\n"
