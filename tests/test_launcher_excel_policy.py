import importlib
import sys

import pytest


@pytest.fixture
def excel_cli(temp_home, monkeypatch):
    sys.modules.pop("solace.launcher", None)
    launcher = importlib.import_module("solace.launcher")
    monkeypatch.setattr(launcher.core, "CONFIG", {"assistant": {"ai_policy": "off"}})
    monkeypatch.setattr(launcher.core, "PROMPT_DEFAULTS_ONLY", False)
    monkeypatch.setitem(launcher.core.COMMANDS, "excel", launcher._handle_excel)
    output = []
    monkeypatch.setattr(launcher.core.console, "print", lambda *args, **kwargs: output.extend(args))
    return launcher, output


def unexpected_call(*args, **kwargs):
    pytest.fail("The local model path must not be used")


@pytest.mark.parametrize(
    ("command", "text"),
    [
        ("excel", "How do I use UNSUPPORTEDFORMULA?"),
        ("excel", "formula UNSUPPORTEDFORMULA"),
        ("assist", "How do I use the UNSUPPORTEDFORMULA formula in Excel?"),
    ],
)
def test_excel_off_never_checks_or_runs_model(excel_cli, monkeypatch, command, text):
    launcher, output = excel_cli
    monkeypatch.setattr(launcher, "runtime_status", unexpected_call)
    monkeypatch.setattr(launcher, "run_qwen", unexpected_call)

    handlers = {"excel": launcher._handle_excel, "assist": launcher._handle_assist}
    handlers[command](text)

    assert "Local model fallback is off" in output[-1].renderable


@pytest.mark.parametrize("policy", ["off", "ask", "auto"])
def test_built_in_excel_guide_never_uses_model(excel_cli, monkeypatch, policy):
    launcher, output = excel_cli
    launcher.core.CONFIG["assistant"]["ai_policy"] = policy
    monkeypatch.setattr(launcher, "runtime_status", unexpected_call)
    monkeypatch.setattr(launcher, "run_qwen", unexpected_call)
    monkeypatch.setattr(launcher.Confirm, "ask", unexpected_call)

    launcher._handle_excel("XLOOKUP")

    assert "XLOOKUP" in output[-1].renderable


@pytest.mark.parametrize(
    ("policy", "scripted", "approved", "should_run", "should_ask"),
    [
        ("ask", True, False, False, False),
        ("ask", False, False, False, True),
        ("ask", False, True, True, True),
        ("auto", True, False, True, False),
    ],
)
def test_excel_fallback_settings(excel_cli, monkeypatch, policy, scripted, approved, should_run, should_ask):
    launcher, output = excel_cli
    launcher.core.CONFIG["assistant"]["ai_policy"] = policy
    monkeypatch.setattr(launcher.core, "PROMPT_DEFAULTS_ONLY", scripted)
    monkeypatch.setattr(launcher, "runtime_status", lambda: (True, "ready"))
    calls = []
    prompts = []

    def confirm(question, *, default):
        prompts.append((question, default))
        return approved

    def run_model(prompt, *, interactive):
        calls.append((prompt, interactive))

    monkeypatch.setattr(launcher.Confirm, "ask", confirm)
    monkeypatch.setattr(launcher, "run_qwen", run_model)

    launcher._handle_excel("formula UNSUPPORTEDFORMULA")

    assert len(prompts) == int(should_ask)
    assert len(calls) == int(should_run)
    if prompts:
        assert prompts[0][1] is False
    if calls:
        assert "UNSUPPORTEDFORMULA" in calls[0][0]
        assert calls[0][1] is False
    if policy == "ask" and scripted:
        assert "scripted mode will not assume consent" in output[-1]


def test_explicit_qwen_request_is_not_a_fallback(excel_cli, monkeypatch):
    launcher, _ = excel_cli
    monkeypatch.setattr(launcher, "runtime_status", lambda: (True, "ready"))
    monkeypatch.setattr(launcher.core, "_log_event", lambda *args: None)
    calls = []
    monkeypatch.setattr(launcher, "run_qwen", lambda prompt, *, interactive: calls.append((prompt, interactive)))

    launcher._handle_qwen("Hello")

    assert calls == [("Hello", False)]
