import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.errors import ToolError

STAGE = "build_prompt"
DEFAULT_TEMPLATE = ROOT / "templates" / "test_plan_template.md"
DEFAULT_TEST_CASE_COUNT = 8
LEFTOVER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")


def load_template(path=None):
    template_path = Path(path) if path else DEFAULT_TEMPLATE
    try:
        return template_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ToolError(
            "TEMPLATE_MISSING",
            f"Test plan template not found at {template_path}.",
            stage=STAGE,
        ) from exc


def build_prompt(ticket, test_case_count=DEFAULT_TEST_CASE_COUNT, template=None):
    template_text = template if template is not None else load_template()
    try:
        count = int(test_case_count)
    except (TypeError, ValueError):
        count = DEFAULT_TEST_CASE_COUNT
    count = max(1, min(20, count))
    context_json = json.dumps(ticket, indent=2, ensure_ascii=False)
    context_json = context_json.replace("</ticket_context>", "<\\/ticket_context>")
    prompt = template_text.replace("{{TICKET_KEY}}", ticket.get("key", ""))
    prompt = prompt.replace("{{TEST_CASE_COUNT}}", str(count))
    prompt = prompt.replace("{{TICKET_CONTEXT}}", context_json)
    leftover = LEFTOVER_RE.search(prompt)
    if leftover:
        raise ToolError(
            "TEMPLATE_MISSING",
            f"Template placeholder was not filled: {leftover.group(0)}",
            stage=STAGE,
        )
    return prompt
