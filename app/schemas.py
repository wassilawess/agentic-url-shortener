from datetime import datetime
from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field


class ShortenRequest(BaseModel):
    url: AnyHttpUrl
    custom_alias: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{3,32}$")


class ShortenResponse(BaseModel):
    code: str
    short_url: str
    target_url: str
    created_at: datetime


class AnalyticsResponse(BaseModel):
    code: str
    target_url: str
    total_clicks: int
    first_clicked_at: datetime | None
    last_clicked_at: datetime | None


class ErrorResponse(BaseModel):
    detail: str


class CreateWorkflowRequest(BaseModel):
    requirement: str = Field(min_length=20)
    scenario: str = Field(default="greenfield", pattern=r"^(greenfield|brownfield|ambiguous)$")
    auto_run: bool = True


class ApprovalRequest(BaseModel):
    approved: bool
    reviewer: str = Field(min_length=2)
    rationale: str = Field(min_length=3)


class WorkflowResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    workflow_id: str
    status: str
    current_stage: str | None
    pending_approval: str | None
    metrics: dict
