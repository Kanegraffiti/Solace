import ast
import csv
import subprocess
import sys
from pathlib import Path

import pytest

from solace.assistant_router import route_request
from solace.logic.python_intel import lookup_python


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("How do I clean a CSV?", "csv.DictReader"),
        ("Can I read an xlsx in Termux?", "read_only=True"),
        ("preview file renames", "Would rename"),
        ("write a unit test", "unittest.TestCase"),
        ("run tasks in dependency order", "TopologicalSorter"),
        ("argparse", "ArgumentParser"),
        ("ModuleNotFoundError for openpyxl", "sys.executable"),
        ("Python read a text file", "read_text"),
    ],
)
def test_recipes_match_and_parse(question, expected):
    answer = lookup_python(question)
    assert answer and expected in answer.code
    ast.parse(answer.code, feature_version=(3, 9))


@pytest.mark.parametrize("question", ["error in a Django migration", "unsupported sdk", "json", "file"])
def test_weak_or_ambiguous_matches_are_not_guessed(question):
    assert lookup_python(question) is None


def test_python_intent_does_not_operate_on_files_or_workbooks():
    route = route_request("Python: inspect a workbook")
    assert (route.command, route.arguments) == ("code", "python inspect a workbook")
    assert route_request("python preview file renames").command == "code"
    assert route_request("make an Excel formula for totals").command == "excel"


def test_csv_recipe_keeps_first_valid_row_and_never_overwrites(tmp_path):
    source = "shipment_id,status\n 001 , DELIVERED \n001,pending\n002,\n003,=1+1\n"
    (tmp_path / "shipments.csv").write_text(source, encoding="utf-8")
    answer = lookup_python("clean a CSV")
    command = [sys.executable, "-c", answer.code]
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, check=True)
    assert result.stdout.count("Review row") == 3
    output = tmp_path / "shipments_clean.csv"
    with output.open(newline="", encoding="utf-8") as stream:
        assert list(csv.DictReader(stream)) == [{"shipment_id": "001", "status": "delivered"}]
    original = output.read_bytes()
    rerun = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, check=False)
    assert rerun.returncode != 0 and "FileExistsError" in rerun.stderr
    assert output.read_bytes() == original
    assert (tmp_path / "shipments.csv").read_text(encoding="utf-8") == source


@pytest.mark.parametrize("entry_point", ["/assist python", "/code python"])
def test_cli_teaches_csv_without_opening_or_writing_files(tmp_path, monkeypatch, entry_point):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("PYTHONPATH", str(Path(__file__).resolve().parents[1]))
    result = subprocess.run(
        [sys.executable, "-m", "solace", "--accept-defaults", "-c", entry_point + " clean a CSV"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "csv.DictReader" in result.stdout
    assert "refuses to overwrite" in " ".join(result.stdout.replace("│", " ").split())
    assert not list(tmp_path.glob("*.csv"))
