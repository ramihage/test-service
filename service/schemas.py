"""Pydantic models for the web API."""

from pydantic import BaseModel


class ColumnSpecModel(BaseModel):
    name: str
    type: str = "str"
    required: bool = True


class EnrichmentConfigModel(BaseModel):
    join_column: str
    field_mapping: dict[str, str]


class ConditionRequest(BaseModel):
    csv_content: str
    column_specs: list[ColumnSpecModel]
    enrich_config: EnrichmentConfigModel | None = None


class ConditionResponse(BaseModel):
    result_url: str
    quarantine_url: str | None
    stats: dict[str, int]


class JobStatusResponse(BaseModel):
    job_id: str
    status: str  # pending, processing, completed, failed
    result_url: str | None = None
    quarantine_url: str | None = None
    stats: dict[str, int] | None = None
    error: str | None = None
