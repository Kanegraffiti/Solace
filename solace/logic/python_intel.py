"""Deterministic offline Python help that never executes user-provided code."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from solace.logic import python_workflows as workflows


@dataclass(frozen=True)
class PythonAnswer:
    code: str
    explanation: str
    confidence: float


_RECIPES = (
    ({"hello", "print", "output"}, 'print("Hello, world!")', "print writes a value to standard output."),
    (
        {"read", "file", "text"},
        'from pathlib import Path\n\ntext = Path("input.txt").read_text(encoding="utf-8")\nprint(text)',
        "pathlib provides a concise, cross-platform way to read a UTF-8 text file.",
    ),
    (
        {"write", "file", "text"},
        'from pathlib import Path\n\nPath("output.txt").write_text("Hello\\n", encoding="utf-8")',
        "write_text creates or replaces a text file.",
    ),
    (
        {"json", "read", "load"},
        'import json\nfrom pathlib import Path\n\ndata = json.loads(Path("data.json").read_text(encoding="utf-8"))\nprint(data)',
        "The standard-library json module converts JSON text into Python values.",
    ),
    (
        {"json", "write", "save"},
        'import json\nfrom pathlib import Path\n\ndata = {"answer": 42}\nPath("data.json").write_text(json.dumps(data, indent=2), encoding="utf-8")',
        "json.dumps serializes Python values; indent makes the file readable.",
    ),
    (
        {"list", "comprehension", "squares"},
        "squares = [number ** 2 for number in range(10)]",
        "A list comprehension transforms every value produced by an iterable.",
    ),
    (
        {"function", "define", "def"},
        'def greet(name: str) -> str:\n    """Return a friendly greeting."""\n    return f"Hello, {name}!"',
        "Use def to declare a function; type hints and a docstring document its contract.",
    ),
    (
        {"class", "dataclass", "object"},
        'from dataclasses import dataclass\n\n@dataclass\nclass Person:\n    name: str\n    age: int\n\nperson = Person("Ada", 36)',
        "A dataclass generates common methods while keeping attributes explicit.",
    ),
    (
        {"arguments", "cli", "argparse"},
        workflows.CLI_ARGUMENTS,
        "Save as preview.py, then run python preview.py shipments.csv. "
        "argparse supplies --help and reports bad input with a nonzero exit status. "
        "This example checks the path without opening the file.",
    ),
    (
        {"exception", "error", "handle"},
        'try:\n    value = int(user_input)\nexcept ValueError:\n    print("Please enter a whole number.")',
        "Catch the narrow exception you expect instead of hiding unrelated failures.",
    ),
)


# Specific phrases take precedence over the introductory examples.
_WORKFLOWS = (
    (
        (
            "check python environment",
            "check pip environment",
            "pip interpreter",
            "pip environment",
            "modulenotfounderror",
            "modulenotfounderror for",
            "modulenotfounderror no module named",
            "virtual environment check",
        ),
        workflows.ENVIRONMENT_CHECK,
        "Run this using the interpreter that failed. Replace openpyxl with the "
        "top-level import name you are diagnosing. Compare the printed interpreter "
        "with python -m pip --version. On Termux, use a project virtual environment; "
        "do not replace Termux's system pip with pip install --upgrade pip.",
    ),
    (
        (
            "clean csv",
            "clean a csv",
            "csv cleanup",
            "validate csv",
            "validate a csv",
            "deduplicate csv",
            "deduplicate a csv",
            "tidy csv",
        ),
        workflows.CSV_CLEANUP,
        "This shipment example requires shipment_id and status. It keeps the first valid "
        "row for each ID, flags skipped rows, and writes a new file. Exclusive creation "
        "refuses to overwrite an existing output. Adjust the schema for your own data.",
    ),
    (
        (
            "inspect xlsx",
            "read xlsx",
            "read an xlsx",
            "inspect excel",
            "openpyxl",
            "read a workbook",
            "inspect a workbook",
        ),
        workflows.EXCEL_INSPECTION,
        "With openpyxl installed, inspect five rows from the first sheet without saving "
        "anything. data_only=False returns formulas, not calculated values. This does "
        "not require Excel or a Google account.",
    ),
    (
        (
            "dry run rename",
            "dry run for renaming",
            "preview renames",
            "preview a rename",
            "preview file renames",
            "batch rename",
        ),
        workflows.FILE_PREVIEW,
        "This example only prints proposed changes. Review them before adding any "
        "rename call; an existing destination is flagged, not overwritten.",
    ),
    (
        ("unit test", "unit tests", "unittest", "test a function"),
        workflows.UNIT_TEST,
        "Save as test_status.py and run python -m unittest test_status. Start with "
        "one normal case and one edge case. No extra package is required.",
    ),
    (
        (
            "dependency order",
            "task dependencies",
            "workflow dependencies",
            "topological sort",
            "topologicalsorter",
            "dag",
        ),
        workflows.WORKFLOW_ORDER,
        "Python 3.9+ can order dependent tasks with graphlib. This prints the plan "
        "without running its steps. Use Parslet when you want to run and manage a workflow.",
    ),
)


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_]+", text.casefold())


def lookup_python(query: str) -> Optional[PythonAnswer]:
    """Return a supported built-in recipe or abstain on weak matches."""
    words = _words(query)
    normalised = " " + " ".join(words) + " "
    candidates = [
        (len(phrase.split()), code, explanation)
        for phrases, code, explanation in _WORKFLOWS
        for phrase in phrases
        if f" {phrase} " in normalised
    ]
    if candidates:
        strongest = max(item[0] for item in candidates)
        choices = {(code, explanation) for size, code, explanation in candidates if size == strongest}
        if len(choices) != 1:
            return None
        code, explanation = choices.pop()
        return PythonAnswer(code, explanation, 1.0)

    # Preserve direct topic lookups but do not give a generic answer for a word
    # such as "error", "read" or "file" buried in an unrelated question.
    tokens = set(words) - {"python", "py"}
    if tokens in ({"json"}, {"file"}):
        return None
    matches = []
    for keywords, code, explanation in _RECIPES:
        score = len(tokens & keywords)
        if score >= 2 or (score == 1 and len(tokens) == 1):
            matches.append((score, len(keywords), code, explanation))
    if not matches:
        return None
    strongest = max(item[0] for item in matches)
    choices = [(size, code, explanation) for score, size, code, explanation in matches if score == strongest]
    if len(choices) != 1:
        return None
    size, code, explanation = choices[0]
    return PythonAnswer(code, explanation, min(1.0, 0.35 + strongest / size))
