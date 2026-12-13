"""Run MarginGuard on bundled synthetic records. No accounts or network."""
import argparse
from decimal import Decimal
import json
from pathlib import Path

from openpyxl import load_workbook

from .local_pilot import purge, run


def demo(root):
    examples = Path(__file__).resolve().parents[1] / "examples"
    run_id = run(root, {
        "orders": examples / "orders.csv",
        "deliveries": examples / "deliveries.csv",
        "invoices": examples / "accounting" / "synthetic-ap.csv",
    })
    path = root / run_id / "report.xlsx"
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            currency, value = workbook["Summary"]["A5"].value, workbook["Summary"]["B5"].value
            issue_rows = list(workbook["Review"].iter_rows(min_row=2, values_only=True))
            if currency != "EUR" or Decimal(str(value)) != Decimal("250") or len(issue_rows) != 3:
                raise ValueError("Synthetic acceptance mismatch")
        finally:
            workbook.close()
    except Exception:
        purge(root, run_id)
        raise
    return {
        "synthetic": True,
        "potential_discrepancy_not_savings": {"EUR": "250.00"},
        "findings": 3,
        "run_id": run_id,
        "report": str(path.resolve()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="Private output folder, outside iCloud or shared folders")
    args = parser.parse_args()
    try:
        result = demo(args.root)
    except (OSError, ValueError, ArithmeticError):
        parser.exit(2, "Demo refused: choose a private output folder and check the bundled fixtures.\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
