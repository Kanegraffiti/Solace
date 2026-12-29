"""Examples for everyday Python automation. These strings are never executed by Solace."""

from textwrap import dedent

CSV_CLEANUP = dedent("""
    import csv

    with open("shipments.csv", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {"shipment_id", "status"}
        if not required.issubset(reader.fieldnames or ()):
            raise SystemExit("Expected shipment_id and status columns.")

        rows = []
        seen = set()
        for raw in reader:
            shipment_id = (raw["shipment_id"] or "").strip()
            status = (raw["status"] or "").strip().casefold()
            unsafe = ("=", "+", "-", "@")
            if (not shipment_id or not status or shipment_id in seen
                    or shipment_id.startswith(unsafe) or status.startswith(unsafe)):
                print(f"Review row {reader.line_num}: missing field, duplicate ID, or formula-like value")
                continue
            seen.add(shipment_id)
            rows.append({"shipment_id": shipment_id, "status": status})

    with open("shipments_clean.csv", "x", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=["shipment_id", "status"])
        writer.writeheader()
        writer.writerows(rows)
""").strip()

EXCEL_INSPECTION = dedent("""
    from itertools import islice
    from openpyxl import load_workbook

    book = load_workbook("shipments.xlsx", read_only=True, data_only=False)
    try:
        print("Sheets:", ", ".join(book.sheetnames))
        sheet = book[book.sheetnames[0]]
        for row in islice(sheet.iter_rows(values_only=True), 5):
            print(row)
    finally:
        book.close()
""").strip()

FILE_PREVIEW = dedent("""
    from pathlib import Path

    folder = Path("incoming")
    for source in sorted(folder.glob("*.csv")):
        if not source.is_file():
            continue
        target = source.with_name("review_" + source.name)
        if target.exists():
            print(f"Skip existing destination: {target}")
        else:
            print(f"Would rename {source} to {target}")
""").strip()

UNIT_TEST = dedent("""
    import unittest

    def normalise_status(value: str) -> str:
        return value.strip().casefold()

    class StatusTests(unittest.TestCase):
        def test_strips_spaces_and_normalises_case(self):
            self.assertEqual(normalise_status("  DELIVERED "), "delivered")

        def test_empty_input(self):
            self.assertEqual(normalise_status("  "), "")

    if __name__ == "__main__":
        unittest.main()
""").strip()

WORKFLOW_ORDER = dedent("""
    from graphlib import CycleError, TopologicalSorter

    # Each key depends on the steps in its set.
    dependencies = {
        "read_csv": set(),
        "validate": {"read_csv"},
        "write_report": {"validate"},
    }
    try:
        order = list(TopologicalSorter(dependencies).static_order())
    except CycleError as exc:
        raise SystemExit(f"Dependencies contain a cycle: {exc}") from exc

    for step in order:
        print(step)
""").strip()

CLI_ARGUMENTS = dedent("""
    import argparse
    from pathlib import Path

    def main() -> int:
        parser = argparse.ArgumentParser(description="Preview a CSV input")
        parser.add_argument("input", type=Path, help="Existing CSV file")
        args = parser.parse_args()
        if not args.input.is_file():
            parser.error("input must be an existing file")
        print(f"Input: {args.input}")
        return 0

    if __name__ == "__main__":
        raise SystemExit(main())
""").strip()

ENVIRONMENT_CHECK = dedent("""
    import importlib.util
    import sys

    print("Interpreter:", sys.executable)
    print("Python:", sys.version.split()[0])
    print("Virtual environment:", sys.prefix != sys.base_prefix)
    for name in ("pip", "openpyxl"):
        spec = importlib.util.find_spec(name)
        print(f"{name}: {spec.origin if spec else 'not installed here'}")
""").strip()
