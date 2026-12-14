"""Run from the repository root with python scripts/validate_dataset.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.config import ROOT, Settings
from pipelines.validate import validate, write_report


def main() -> int:
    report = validate(ROOT / Settings().raw_dir)
    target = ROOT / "reports/dataset_validation_report.json"
    write_report(report, target)
    for entry in report["files"].values():
        print(
            entry["filename"], entry.get("record_count", "unreadable"), entry["errors"]
        )
    print(report["status"], report["blocking_errors"], report["purchase_range"])
    print(target)
    return int(bool(report["blocking_errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
