from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from ..database.connection import connect
from ..services import replay, reports
from ..services.monitor import pipeline, quality
from .analytics import read
from .decisions import Forecast

router = APIRouter(prefix="/api/v1", tags=["Operations"])


@router.get("/pipeline/status")
def history():
    return read(pipeline)


@router.get("/data-quality")
def checks():
    return read(quality)


class Export(Forecast):
    kind: Literal["executive", "quality", "customers", "sellers", "forecast"] = "executive"
    format: Literal["csv", "xlsx", "pdf"] = "pdf"


@router.get("/reports/export")
def download(options: Annotated[Export, Query()]):
    mime = {
        "csv": "text/csv",
        "pdf": "application/pdf",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    content = reports.render(options.kind, options.format, *read(reports.build, options))
    name = f"CommerceIQ-{options.kind}.{options.format}"
    return Response(
        content,
        media_type=mime[options.format],
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )


@router.get("/replay")
def replay_status(request: Request):
    return {**read(replay.status), "interval": request.app.state.settings.replay_seconds}


class Control(BaseModel):
    batch_size: int = Field(500, ge=1, le=5000)


@router.post("/replay/{action}")
def control(
    action: Literal["start", "resume", "pause", "reset"], request: Request, options: Control
):
    if not request.app.state.settings.replay_seconds:
        raise HTTPException(409, "Enable the replay scheduler first.")
    if request.headers.get("x-commerceiq") != "workspace":
        raise HTTPException(403, "Use the local workspace controls.")
    with connect() as conn:
        return replay.command(conn, action, options.batch_size)
