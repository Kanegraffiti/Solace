"""Small, reviewable Python suggestions; never import or run the user's script."""

from __future__ import annotations

import ast
import io
import tokenize
from dataclasses import dataclass
from pathlib import Path

MAX_SOURCE_BYTES = 32 * 1024


@dataclass(frozen=True)
class Preview:
    explanation: str
    code: str = ""


def read_source(path: Path) -> str:
    """Read one explicitly named small source file, honoring its encoding."""
    if path.suffix != ".py" or not path.is_file():
        raise ValueError("Choose an existing .py file.")
    with path.open("rb") as stream:
        data = stream.read(MAX_SOURCE_BYTES + 1)
    if len(data) > MAX_SOURCE_BYTES:
        raise ValueError("Choose a Python file under 32 KiB for a focused review.")
    encoding, _ = tokenize.detect_encoding(io.BytesIO(data).readline)
    return data.decode(encoding)


def _syntax_message(exc: SyntaxError) -> str:
    location = f"Line {exc.lineno}, column {exc.offset}" if exc.lineno and exc.offset else "Syntax"
    return f"{location}: {exc.msg}. No code ran."


def debug_source(source: str) -> Preview:
    """Compile for diagnostics only and flag one common trap, without executing."""
    try:
        compile(source, "<review>", "exec", dont_inherit=True)
        tree = ast.parse(source)
    except SyntaxError as exc:
        return Preview(_syntax_message(exc))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defaults = (*node.args.defaults, *node.args.kw_defaults)
            if any(isinstance(value, (ast.List, ast.Dict, ast.Set)) for value in defaults):
                note = (
                    f"Line {node.lineno}: this function has a mutable default. "
                    "If you want a fresh list, dict or set on each call, default to None "
                    "and create it inside the function. Test by calling the function twice."
                )
                return Preview(note)
    return Preview("Syntax checks passed. Runtime behaviour was not tested.")


_BODIES = {
    "normalise_status": "return value.strip().casefold()",
    "normalize_status": "return value.strip().casefold()",
    "normalise_header": 'return "_".join(value.strip().casefold().split())',
    "normalize_header": 'return "_".join(value.strip().casefold().split())',
    "is_blank": "return value is None or not value.strip()",
}


def _is_supported_stub(node: ast.FunctionDef) -> bool:
    args = node.args
    return (
        node.name in _BODIES
        and not (args.posonlyargs or args.kwonlyargs or args.vararg or args.kwarg or args.defaults)
        and [arg.arg for arg in args.args] == ["value"]
        and len(node.body) == 1
        and isinstance(node.body[0], ast.Pass)
    )


def complete_source(source: str) -> Preview:
    """Suggest the body of exactly one supported, explicitly empty function."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return Preview(_syntax_message(exc))
    stubs = [node for node in tree.body if isinstance(node, ast.FunctionDef) and _is_supported_stub(node)]
    if len(stubs) != 1:
        return Preview(
            "I can complete one top-level string helper ending in pass: "
            "normalise_status(value), normalise_header(value), or is_blank(value). "
            "I did not guess at a different function."
        )
    stub = stubs[0]
    return Preview(
        f"Replace pass on line {stub.body[0].lineno} in {stub.name}. "
        "The file was not changed. Try one normal input and one blank input.",
        _BODIES[stub.name],
    )
