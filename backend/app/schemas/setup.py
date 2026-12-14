from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    version: str
    environment: str


class SourceFile(BaseModel):
    label: str
    filename: str
    present: bool


class SourceInventory(BaseModel):
    directory: str
    files: list[SourceFile]
    checked_at: datetime
