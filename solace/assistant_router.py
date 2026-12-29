"""Deterministic intent routing for Solace's assistant entry point.

Routing is deliberately inspectable and side-effect free.  It chooses an
existing Solace command or reports that a local model would be needed; the
caller remains responsible for confirmation and execution policy.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class AssistantRoute:
    kind: str
    command: Optional[str]
    arguments: str
    reason: str


def _contains(text: str, words: set[str]) -> bool:
    return bool(set(re.findall(r"[a-z0-9]+", text.casefold())) & words)


_JOURNAL_TOPIC = re.compile(
    r"^(?:please\s+)?(?:search(?:\s+in)?|find(?:\s+in)?|look\s+in|recall)\s+"
    r"(?:my\s+|the\s+)?(?:journal(?:\s+(?:entries|memories))?|diary(?:\s+entries)?|"
    r"notes|memor(?:y|ies))\s+(?:for|about|of)\b\s*(.*)$",
    re.IGNORECASE | re.DOTALL,
)
_JOURNAL_QUESTION = re.compile(
    r"^(?:what\s+did\s+i\s+(?:write|note|record)|do\s+i\s+have\s+notes)"
    r"\s+about\s+(.+?)\s*[?]?$",
    re.IGNORECASE | re.DOTALL,
)
_JOURNAL_RECAP = re.compile(
    r"^(?:please\s+)?(?:(?:show|give)(?:\s+me)?\s+)?(?:my\s+|the\s+|a\s+)?"
    r"(?:recent\s+)?(weekly|monthly)\s+(?:journal|diary)\s+(?:recaps?|summar(?:y|ies))[.!?]?$",
    re.IGNORECASE,
)


def _journal_route(request: str) -> Optional[AssistantRoute]:
    """Recognise explicit, read-only journal requests and isolate the search topic."""
    recap = _JOURNAL_RECAP.fullmatch(request)
    if recap:
        period = "week" if recap.group(1).lower() == "weekly" else "month"
        return AssistantRoute("deterministic", "summarize", period, "local journal recaps")

    search = _JOURNAL_TOPIC.fullmatch(request) or _JOURNAL_QUESTION.fullmatch(request)
    if search:
        topic = search.group(1).strip()
        if not topic:
            raise ValueError("What should I look for? Try: /assist search my journal for Lagos")
        return AssistantRoute("deterministic", "search", topic, "local memory search")
    return None


def route_request(request: str) -> AssistantRoute:
    """Select a deterministic Solace skill before considering a local model."""

    clean = request.strip()
    if not clean:
        raise ValueError("Tell Solace what you want help with.")
    lower = clean.casefold()

    grammar = re.match(
        r"^(?:please\s+)?(?:fix|correct|edit|check|improve)\s+(?:the\s+)?(?:english|grammar)\s*(?::|in)?\s*(.*)$",
        clean,
        re.IGNORECASE,
    )
    if grammar and grammar.group(1).strip():
        return AssistantRoute("deterministic", "grammar", grammar.group(1).strip(), "English editing")

    journal = _journal_route(clean)
    if journal is not None:
        return journal

    python = re.match(r"^(?:python|py)(?:\s+|:\s*)(.+)$", clean, re.IGNORECASE | re.DOTALL)
    if python and python.group(1).strip():
        return AssistantRoute("deterministic", "code", f"python {python.group(1).strip()}", "offline Python reference")

    if _contains(lower, {"file", "folder", "directory"}) and _contains(
        lower, {"find", "copy", "move", "rename", "delete", "trash", "restore", "list"}
    ):
        return AssistantRoute("deterministic", "file", clean, "safe file management")

    if _contains(lower, {"project", "website", "archive", "zip"}) and _contains(
        lower, {"inspect", "find", "extract", "run", "launch", "start"}
    ):
        return AssistantRoute("deterministic", "do", clean, "guarded project workflow")

    if _contains(lower, {"excel", "spreadsheet", "workbook", "formula", "pivot"}):
        return AssistantRoute("deterministic", "excel", clean, "offline spreadsheet tools")

    terminal_do = re.match(r"^(?:please\s+)?(?:bash|terminal)\s+(?:do\s+)?(.+)$", clean, re.IGNORECASE)
    if terminal_do:
        return AssistantRoute("deterministic", "bash", "do " + terminal_do.group(1).strip(), "checked terminal task")
    if lower.startswith(("check bash ", "validate bash ")):
        command = clean.split(" ", 2)[2]
        return AssistantRoute("deterministic", "bash", f"check {command}", "Bash syntax checking")
    if _contains(lower, {"bash", "shell", "termux"}):
        return AssistantRoute("deterministic", "ask", f"bash {clean}", "offline Bash knowledge")

    return AssistantRoute("local_model", None, clean, "no confident deterministic skill matched")


__all__ = ["AssistantRoute", "route_request"]
