import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from solace import entry, website_handover


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    folder = tmp_path / "client site"
    folder.mkdir()
    monkeypatch.setattr(website_handover.shutil, "which", lambda path: path)
    monkeypatch.setattr(website_handover.sys.stdin, "isatty", lambda: True)
    monkeypatch.setenv("PATH", str(tmp_path))
    run = Mock()
    monkeypatch.setattr(website_handover.subprocess, "run", run)
    return folder, run


@pytest.mark.parametrize("answer", ["", "no", "maybe"])
def test_does_not_run_without_confirmation(prepared, monkeypatch, capsys, answer):
    folder, run = prepared
    monkeypatch.setattr("builtins.input", lambda _: answer)
    assert website_handover.main([str(folder)]) == 0
    assert str(folder) in capsys.readouterr().out
    run.assert_not_called()


def test_piped_answer_cannot_confirm(prepared, monkeypatch):
    folder, run = prepared
    monkeypatch.setattr(website_handover.sys.stdin, "isatty", lambda: False)
    prompt = Mock(return_value="yes")
    monkeypatch.setattr("builtins.input", prompt)
    assert website_handover.main([str(folder)]) == 2
    prompt.assert_not_called()
    run.assert_not_called()


def test_missing_folder_does_not_run(prepared, capsys):
    folder, run = prepared
    assert website_handover.main([str(folder / "missing")]) == 2
    assert "existing website folder" in capsys.readouterr().err
    run.assert_not_called()


def test_missing_parslet_does_not_install(prepared, monkeypatch, capsys):
    folder, run = prepared
    monkeypatch.setattr(website_handover.shutil, "which", lambda _: None)
    assert website_handover.main([str(folder)]) == 2
    assert "did not install" in capsys.readouterr().err
    run.assert_not_called()


@pytest.mark.parametrize(
    ("output", "child_status", "status", "shown"),
    [
        (website_handover.OK, 0, 0, website_handover.OK),
        ("Missing environment settings: TITLE, API_KEY", 0, 1, "TITLE, API_KEY"),
        ("TTK did not return a supported JSON report. Check your TTK version.", 0, 2, "site-env-check JSON mode"),
        ("Missing environment settings: API_KEY=sample_secret", 0, 2, "did not complete"),
        (website_handover.OK, 1, 2, "did not complete"),
    ],
)
def test_only_shows_supported_reports(prepared, monkeypatch, capsys, output, child_status, status, shown):
    folder, run = prepared
    monkeypatch.setattr("builtins.input", lambda _: "yes")
    monkeypatch.setattr(entry.sys, "argv", ["solace", "check-website", str(folder)])
    run.return_value = subprocess.CompletedProcess([], child_status, f"sample_secret\n{output}\n", "sample_secret")
    assert entry.main() == status
    received = capsys.readouterr()
    assert shown in received.out + received.err
    assert "sample_secret" not in received.out + received.err
    (command,), kwargs = run.call_args
    assert command == [
        str(folder.parent / "parslet"),
        "run",
        str(website_handover.WORKFLOW),
        "--offline",
        "--no-cache",
    ]
    assert kwargs["env"]["PARSLET_HANDOVER_PROJECT"] == str(folder)
    assert Path(kwargs["cwd"]) != folder
    assert kwargs["stdin"] == subprocess.DEVNULL


def test_timeout_hides_child_output(prepared, monkeypatch, capsys):
    folder, run = prepared
    monkeypatch.setattr("builtins.input", lambda _: "yes")
    run.side_effect = subprocess.TimeoutExpired("parslet", 45, output="sample_secret")
    assert website_handover.main([str(folder)]) == 2
    assert "sample_secret" not in capsys.readouterr().err
