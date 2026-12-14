from fastapi import APIRouter, HTTPException, Request

from app import __version__
from app.config import ROOT
from app.schemas.setup import Health, SourceInventory
from app.services.inventory import inventory

router = APIRouter(prefix="/api/v1", tags=["Workspace"])


@router.get("/health")
def health(request: Request) -> Health:
    """Check the API process independently of storage and analytics availability."""
    return Health(version=__version__, environment=request.app.state.settings.environment)


@router.get("/setup/files")
def source_files(request: Request) -> SourceInventory:
    """Check the expected filenames without opening any CSV or running ingestion."""
    try:
        return inventory(ROOT, request.app.state.settings.raw_dir)
    except OSError as exc:
        raise HTTPException(503, "Cannot access the configured dataset folder.") from exc
