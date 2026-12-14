import csv
import hashlib
import json
import math
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from .extract import RELATIONS, SOURCES, Source, digest, records

PATTERNS = {
    "id": re.compile(r"[0-9a-f]{32}"),
    "zip": re.compile(r"[0-9]{1,5}"),
    "integer": re.compile(r"-?[0-9]{1,9}"),
    "money": re.compile(r"-?[0-9]{1,12}(?:\.[0-9]{1,2})?"),
    "state": re.compile(r"[A-Za-z]{2}"),
    "timestamp": re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}"),
}


def compatible(value: str, kind: str) -> bool:
    if kind == "text":
        return True
    try:
        if kind == "float":
            return math.isfinite(float(value))
        if not PATTERNS[kind].fullmatch(value):
            return False
        if kind == "timestamp":
            datetime.fromisoformat(value)
        return True
    except ValueError:
        return False


def profile(
    path: Path, source: Source, report: dict, references: dict, name: str
) -> list[str]:
    if path.is_symlink() or not path.is_file():
        raise ValueError("File missing or not a regular file")
    initial = path.stat()
    report.update(size_bytes=initial.st_size, sha256=digest(path))
    fields = source.columns
    columns = list(fields)
    keys = ([source.key] if source.key else []) + [(col,) for col in source.candidates]
    indexes = {key: [columns.index(col) for col in key] for key in keys}
    key_counts = {key: Counter() for key in keys}
    links = [
        (columns.index(c), counts)
        for (table, c), counts in references.items()
        if table == name
    ]
    missing, invalid = Counter(), Counter()
    dates = {}
    seen = set()
    count = 0
    for count, row in enumerate(records(path, source), 1):
        # Only digests are retained for full-row duplicate detection.
        seen.add(hashlib.blake2b("\x00".join(row).encode(), digest_size=20).digest())
        for (col, kind), value in zip(fields.items(), row, strict=True):
            if not value.strip():
                missing[col] += 1
            elif not compatible(value, kind):
                invalid[col] += 1
            elif kind == "timestamp":
                bounds = dates.setdefault(col, {"min": value, "max": value})
                bounds["min"] = min(bounds["min"], value)
                bounds["max"] = max(bounds["max"], value)
        for key, offsets in indexes.items():
            key_counts[key][tuple(row[i] for i in offsets)] += 1
        for offset, counts in links:
            if row[offset].strip():
                counts[row[offset]] += 1

    if not count:
        raise ValueError("No records")
    if initial.st_mtime_ns != path.stat().st_mtime_ns or report["sha256"] != digest(
        path
    ):
        raise ValueError("File changed during profiling")
    report.update(
        record_count=count,
        duplicate_records=count - len(seen),
        columns={
            col: {
                "expected_type": kind,
                "missing": missing[col],
                "missing_pct": round(100 * missing[col] / count, 5),
                "invalid_type": invalid[col],
            }
            for col, kind in fields.items()
        },
        date_ranges=dates,
        candidate_keys={
            ",".join(key): {
                "distinct": len(counter),
                "duplicate_excess": count - len(counter),
                "null_rows": sum(
                    n
                    for values, n in counter.items()
                    if any(not v.strip() for v in values)
                ),
                "selected": key == source.key,
            }
            for key, counter in key_counts.items()
        },
    )
    errors = []
    if invalid:
        errors.append(f"Incompatible values by column: {dict(invalid)}")
    for col in source.key + source.required:
        if missing[col]:
            errors.append(f"{missing[col]} missing required {col}")
    if source.key and len(key_counts[source.key]) != count:
        errors.append("Duplicate primary key")
    return errors


def validate(folder: Path) -> dict:
    start = perf_counter()
    files, errors, joins = {}, [], []
    try:
        names = {p.name for p in folder.iterdir()}
    except OSError:
        names = set()
    references = {}
    for child, field, parent, target, _ in RELATIONS:
        references[child, field] = Counter()
        references[parent, target] = Counter()
    for name, source in SOURCES.items():
        report = files[name] = {"filename": source.filename, "errors": []}
        try:
            if source.filename not in names:
                raise ValueError("Expected filename missing or directory inaccessible")
            report["errors"] = profile(
                folder / source.filename, source, report, references, name
            )
        except (OSError, ValueError, csv.Error) as exc:
            report["errors"] = [
                str(exc) if not isinstance(exc, OSError) else type(exc).__name__
            ]
        errors.extend(f"{name}: {msg}" for msg in report["errors"])
    for child, field, parent, target, mandatory in RELATIONS:
        if any("record_count" not in files[table] for table in (child, parent)):
            continue
        values, lookup = references[child, field], references[parent, target]
        missing = [k for k in values if k not in lookup]
        unmatched = sum(values[k] for k in missing)
        joins.append(
            {
                "source": f"{child}.{field}",
                "target": f"{parent}.{target}",
                "required": mandatory,
                "checked_rows": values.total(),
                "unmatched_rows": unmatched,
                "unmatched_keys": len(missing),
            }
        )
        if mandatory and unmatched:
            errors.append(f"{child}.{field}: {unmatched} unmatched references")
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "duration_seconds": round(perf_counter() - start, 3),
        "status": "blocked" if errors else "passed",
        "blocking_errors": errors,
        "files": files,
        "relationships": joins,
        "record_count": sum(f.get("record_count", 0) for f in files.values()),
        "purchase_range": files["orders"]
        .get("date_ranges", {})
        .get("order_purchase_timestamp"),
    }


def write_report(data: dict, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_name(f".{target.name}.{uuid4().hex}.tmp")
    temp.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    temp.replace(target)
