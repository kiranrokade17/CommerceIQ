from pathlib import Path

import numpy as np
import pandas as pd
import pandera.pandas as pa

from .extract import SOURCES, digest, records
from .transform import transform


def stage(conn, folder: Path, name: str, run_id, expected: dict):
    source = SOURCES[name]
    path = folder / source.filename
    columns = ", ".join(source.columns)
    statement = f"COPY staging.{name} (run_id, record_no, {columns}) FROM STDIN"
    with conn.cursor() as cur, cur.copy(statement) as copy:
        for number, row in enumerate(records(path, source), 1):
            copy.write_row((run_id, number, *row))
    copied = conn.execute(
        f"SELECT count(*) FROM staging.{name} WHERE run_id = %s", (run_id,)
    ).fetchone()[0]
    if copied != expected["record_count"]:
        raise ValueError(
            f"{name}: staged {copied} rows, expected {expected['record_count']}"
        )
    if digest(path) != expected["sha256"]:
        raise ValueError(f"{name} changed after validation")


def merge(conn, name: str) -> int:
    keys = SOURCES[name].key or ("zip_prefix",)
    fields = [
        col.name
        for col in conn.execute(f"SELECT * FROM ready_{name} LIMIT 0").description
    ]
    nonkey = [col for col in fields if col not in keys]
    assignments = ", ".join(f"{col} = EXCLUDED.{col}" for col in nonkey)
    names = ", ".join(fields)
    keylist = ", ".join(keys)
    # Never silently remove an older source key or leave a superseded invalid row in place.
    if conn.execute(f"""
        SELECT EXISTS(SELECT 1 FROM clean.{name} old
            WHERE NOT EXISTS (SELECT 1 FROM ready_{name} new
            WHERE {" AND ".join(f"old.{col}=new.{col}" for col in keys)}))
    """).fetchone()[0]:
        raise ValueError(
            f"{name}: previously loaded keys disappeared. Review before replacing data."
        )
    conn.execute(f"""
        INSERT INTO clean.{name} AS target ({names})
        SELECT {names} FROM ready_{name}
        ON CONFLICT ({keylist}) DO UPDATE SET {assignments}
        WHERE target IS DISTINCT FROM EXCLUDED
    """)
    return conn.execute(f"SELECT count(*) FROM clean.{name}").fetchone()[0]


def load_source(conn, folder: Path, run_id, name: str, info: dict) -> dict:
    stage(conn, folder, name, run_id, info)
    conn.execute(f"ANALYZE staging.{name}")
    rejected = transform(conn, name, run_id)
    conn.execute(f"ANALYZE ready_{name}")
    output = merge(conn, name)
    # Export joins run before commit, so autovacuum cannot yet see the new cardinalities.
    conn.execute(f"ANALYZE clean.{name}")
    total = info["record_count"]
    accepted = total - rejected
    represented = output
    if name == "geolocation":
        represented = conn.execute(
            "SELECT coalesce(sum(observations),0) FROM clean.geolocation"
        ).fetchone()[0]
    conn.execute(
        """
        INSERT INTO control.sources
            (run_id, source, filename, sha256, size_bytes, total, accepted, rejected, clean_rows)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """,
        (
            run_id,
            name,
            info["filename"],
            info["sha256"],
            info["size_bytes"],
            total,
            accepted,
            rejected,
            output,
        ),
    )
    return {
        "source": name,
        "total": total,
        "accepted": accepted,
        "rejected": rejected,
        "clean_rows": output,
        "represented": represented,
    }


def reconcile(results: list[dict]):
    frame = pd.DataFrame(results)
    schema = pa.DataFrameSchema(
        {
            "source": pa.Column(str, pa.Check.isin(list(SOURCES)), unique=True),
            **{
                field: pa.Column(int, pa.Check.ge(0))
                for field in (
                    "total",
                    "accepted",
                    "rejected",
                    "represented",
                    "clean_rows",
                )
            },
        },
        strict=True,
    )
    schema.validate(frame)
    if not np.array_equal(frame.total, frame.accepted + frame.rejected):
        raise ValueError("Staged records do not reconcile")
    if not np.array_equal(frame.accepted, frame.represented):
        raise ValueError("Clean records do not reconcile")


def export_csv(conn, query: str, path: Path, params=()):
    with (
        path.open("xb") as target,
        conn.cursor() as cur,
        cur.copy(f"COPY ({query}) TO STDOUT WITH (FORMAT CSV, HEADER)", params) as copy,
    ):
        for block in copy:
            target.write(block)


def export_snapshot(conn, run_id, processed: Path, rejected: Path, changed: list[str]):
    output = processed / str(run_id)
    quarantine = rejected / str(run_id)
    output.mkdir(parents=True)
    quarantine.mkdir(parents=True)
    for name in [
        *SOURCES,
        "product_details",
        "customer_frequency",
        "delivery_features",
    ]:
        export_csv(conn, f"SELECT * FROM clean.{name}", output / f"{name}.csv")
    for name in changed:
        fields = ", ".join(f"s.{col}" for col in SOURCES[name].columns)
        export_csv(
            conn,
            f"""
            SELECT r.record_no, r.reason, {fields}
            FROM control.rejections r JOIN staging.{name} s USING (run_id, record_no)
            WHERE r.run_id = %s AND r.source = %s ORDER BY r.record_no
        """,
            quarantine / f"{name}.csv",
            (run_id, name),
        )
