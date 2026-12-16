from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Filters(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    start: date | None = None
    end: date | None = None
    state: str | None = Field(None, pattern="^[A-Z]{2}$")
    category: str | None = Field(None, min_length=1, max_length=100)
    seller: str | None = Field(None, pattern="^[0-9a-f]{32}$")
    product: str | None = Field(None, pattern="^[0-9a-f]{32}$")
    status: str | None = Field(None, pattern="^[a-z_]{1,32}$")
    payment: str | None = Field(None, pattern="^[a-z_]{1,32}$")
    grain: Literal["day", "week", "month"] = "month"
    service_weight: int = Field(40, ge=0, le=100)
    rating_weight: int = Field(40, ge=0, le=100)
    completion_weight: int = Field(20, ge=0, le=100)

    @model_validator(mode="after")
    def check(self):
        if self.start and self.end and self.start > self.end:
            raise ValueError("Start must be on or before end")
        if self.service_weight + self.rating_weight + self.completion_weight != 100:
            raise ValueError("Seller weights must add up to 100")
        return self


class TableFilters(Filters):
    page: int = Field(1, ge=1, le=100000)
    size: int = Field(10, ge=1, le=100)
    sort: str | None = Field(None, pattern="^[a-z_]{1,40}$")
    direction: Literal["asc", "desc"] = "desc"
    search: str = Field("", max_length=100)
    format: Literal["json", "csv"] = "json"


Row = dict[str, str | int | float | bool | date | None]


class Window(BaseModel):
    start: date
    end: date
    prior_start: date | None
    prior_end: date | None
    complete: bool


class Report(BaseModel):
    snapshot: str
    window: Window
    summary: Row
    previous: Row | None
    trend: list[Row]
    sections: dict[str, list[Row]]


class TableResult(BaseModel):
    snapshot: str
    page: int
    size: int
    total: int
    rows: list[Row]
