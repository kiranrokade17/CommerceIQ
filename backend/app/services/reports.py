"""Build small auditable summaries. Full row-level exports use the table API."""

import csv
import io
import json
from datetime import UTC, datetime
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..analytics.service import metadata, report, safe_cell, table
from ..api.decisions import Forecast, analysis
from ..schemas.analytics import Filters, TableFilters
from .monitor import quality


def build(conn, options):
    f = Filters(**options.model_dump(include=set(Filters.model_fields)))
    kind = options.kind
    source = metadata(conn)
    notes = [
        ["Source", "Olist Brazil | " + source["snapshot"]],
        ["Generated", datetime.now(UTC).isoformat(timespec="seconds")],
    ]
    if kind == "quality":
        data = quality(conn)
        records = [
            {
                k: r[k]
                for k in ("source", "total", "accepted", "rejected", "clean_rows", "accepted_pct")
            }
            for r in data["files"]
        ]
        notes.extend(
            [
                ["Scope", "Entire loaded snapshot. Independent of purchase filters."],
                [
                    "Definition",
                    "Accepted percentage = accepted source rows / total input rows x 100.",
                ],
                [
                    "Finding",
                    f"{sum(r['rejected'] for r in records):,} excluded source rows. "
                    f"{data['checks']['delivered_missing_payment']} deliveries lack payments.",
                ],
                ["Action", "Inspect rejection reasons and reconcile missing payment records."],
                ["Limit", "Geolocation aggregation also reduces the clean row count."],
            ]
        )
    else:
        notes.extend(
            [
                ["Purchase dates", f"{f.start or source['start']} to {f.end or source['end']}"],
                ["Filters", json.dumps(f.model_dump(exclude_none=True, exclude={"start", "end"}))],
            ]
        )
        report_area = "customers" if kind == "customers" else "overview"
        data = report(conn, report_area, f)
        s = data["summary"]
        notes.extend(
            [
                ["Orders", s["orders"]],
                ["Delivered GMV (BRL)", s["gmv"]],
                [
                    "Scope",
                    "GMV excludes freight. Payments and ratings cover matched orders.",
                ],
                [
                    "Limit",
                    "Historical final outcomes. Associations cannot establish cause or profit.",
                ],
            ]
        )
        if kind == "executive":
            records = [
                {"measure": k, "value": v, "prior": (data["previous"] or {}).get(k)}
                for k, v in s.items()
                if k
                in (
                    "orders",
                    "delivered",
                    "customers",
                    "gmv",
                    "payment",
                    "freight",
                    "aov",
                    "repeat_pct",
                    "on_time_pct",
                    "cancellation_pct",
                    "rating",
                )
            ]
            notes.extend(
                [
                    [
                        "Definition",
                        "AOV = delivered GMV / priced delivered orders. Rates are percentages.",
                    ],
                    [
                        "Finding",
                        f"{s['late']} late deliveries among {s['timed']} valid comparisons.",
                    ],
                    [
                        "Action",
                        "Compare delay concentrations by state before changing delivery promises.",
                    ],
                ]
            )
        elif kind == "customers":
            records = data["sections"]["segments"]
            notes.extend(
                [
                    [
                        "Definition",
                        "Days since last delivered purchase. Frequency counts orders per buyer.",
                    ],
                    [
                        "Finding",
                        f"{s['customers']} buyers across {len(records)} segments. "
                        f"Reference {s['reference_date']}.",
                    ],
                    [
                        "Action",
                        "Compare cohort returns before outreach. Churn is unobserved.",
                    ],
                ]
            )
        elif kind == "sellers":
            result = table(conn, "sellers", TableFilters(**f.model_dump(), size=20))
            records = [
                {k: r[k] for k in ("seller_id", "orders", "gmv", "score", "rating", "on_time_pct")}
                for r in result["rows"]
            ]
            notes.extend(
                [
                    [
                        "Definition",
                        "Score weights on-time %, (rating - 1) x 25 and 100 minus cancellation %.",
                    ],
                    [
                        "Finding",
                        f"Top {len(records)} of {result['total']} linked sellers by delivered GMV.",
                    ],
                    [
                        "Action",
                        "Review shared carrier routes. Blank scores have insufficient samples.",
                    ],
                ]
            )
        else:
            forecast = analysis(
                conn,
                "forecasting",
                Forecast(**f.model_dump(), target=options.target, horizon=options.horizon),
            )
            if "message" in forecast:
                from fastapi import HTTPException

                raise HTTPException(422, forecast["message"])
            records = forecast["validation"]
            notes.extend(
                [
                    [
                        "Definition",
                        "Validation MAE and RMSE in target units. WAPE and MAPE in percent.",
                    ],
                    [
                        "Finding",
                        f"{options.target}, {options.horizon} days. Cutoff {forecast['end']}. "
                        f"Selected {forecast['model']}. Test MAE {forecast['test']['mae']:.2f}.",
                    ],
                    [
                        "Action",
                        "Benchmark again after new observations. Historical demonstration only.",
                    ],
                ]
            )
    return notes, records


def render(kind, fmt, notes, records):
    title = "CommerceIQ | " + kind.title() + " report"
    stream = io.BytesIO()

    def cell(v):
        if v is None:
            return "Unavailable"
        return round(v, 4) if isinstance(v, float) else safe_cell(v)

    body = (
        [list(records[0]), *[list(r.values()) for r in records]]
        if records
        else [["No eligible records"]]
    )
    grid = [[cell(v) for v in row] for row in [[title], *notes, [], *body]]
    if fmt == "csv":
        text = io.StringIO(newline="")
        csv.writer(text).writerows(grid)
        return text.getvalue().encode("utf-8-sig")
    if fmt == "xlsx":
        book = Workbook()
        sheet = book.active
        sheet.title = kind.title()
        for i, row in enumerate(grid, 1):
            sheet.append(row)
            if i in (1, len(notes) + 3):
                for c in sheet[i]:
                    c.font = Font(color="FFFFFF", bold=True)
                    c.fill = PatternFill("solid", fgColor="4338CA")
        for col in sheet.columns:
            sheet.column_dimensions[col[0].column_letter].width = 36
        book.save(stream)
    else:
        styles = getSampleStyleSheet()
        doc = SimpleDocTemplate(
            stream,
            pagesize=landscape(A4),
            leftMargin=35,
            rightMargin=35,
            topMargin=28,
            bottomMargin=28,
            title=title,
        )
        parts = [Paragraph(title, styles["Title"])]
        for k, v in notes:
            parts.append(Paragraph(f"<b>{k}</b>   " + escape(str(cell(v))), styles["BodyText"]))
        parts.append(Spacer(1, 12))
        t = Table([[str(cell(v)) for v in row] for row in body], repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4338CA")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("LINEBELOW", (0, 1), (-1, -1), 0.4, colors.lightgrey),
                ]
            )
        )
        parts.append(t)
        doc.build(parts)
    return stream.getvalue()
