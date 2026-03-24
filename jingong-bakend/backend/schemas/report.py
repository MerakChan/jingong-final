from typing import Literal

from pydantic import BaseModel, Field


class ReportRequest(BaseModel):
    reportType: Literal["daily", "weekly"] = Field(default="daily")


class ReportResponse(BaseModel):
    pass
