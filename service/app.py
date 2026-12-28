"""FastAPI application factory."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Depends, Header, BackgroundTasks
from fastapi.responses import FileResponse

from service import jobs
from service.auth import authenticateldap
from service.schemas import (
    ConditionRequest,
    ConditionResponse,
    JobStatusResponse,
)
from data_conditioning import condition_csv, ColumnSpec, EnrichmentConfig
from data_conditioning.storage import save_results


def _get_storage_dir() -> str:
    return os.environ.get("RESULTS_STORAGE_DIR", "/tmp/data-conditioning-results")


def process_csv_job(
    job_id: str,
    csv_content: str,
    column_specs: list[dict],
    enrich_config: dict | None,
) -> None:
    """Background task: process a CSV job and update job state.

    Runs after the async endpoint returns. Updates the job status
    to 'completed' (with results and URLs) or 'failed' (with error).
    """
    try:
        specs = [
            ColumnSpec(name=cs["name"], type=cs["type"], required=cs["required"])
            for cs in column_specs
        ]
        enrich = None
        if enrich_config:
            enrich = EnrichmentConfig(
                join_column=enrich_config["join_column"],
                field_mapping=enrich_config["field_mapping"],
            )

        result = condition_csv(csv_content, specs, enrich)
        urls = save_results(result, job_id, _get_storage_dir())
        jobs.update_job(
            job_id,
            status="completed",
            result=result,
            urls=urls,
        )
    except Exception as e:
        jobs.update_job(job_id, status="failed", error=str(e))


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Data Conditioning Service",
        description="CSV validation, enrichment, and quarantine",
        version="0.1.0",
        lifespan=lifespan,
    )

    def require_auth(authorization: str = Header(...)) -> str:
        """LDAP authentication dependency. Expects Basic auth header."""
        if not authorization.startswith("Basic "):
            raise HTTPException(status_code=401, detail="Expected Basic auth")

        import base64
        credentials = base64.b64decode(
            authorization.replace("Basic ", "")
        ).decode()
        username, password = credentials.split(":", 1)

        if not authenticateldap(username, password):
            raise HTTPException(status_code=401, detail="Invalid credentials")

        return username

    def _build_condition_params(request: ConditionRequest):
        column_specs = [
            {"name": cs.name, "type": cs.type, "required": cs.required}
            for cs in request.column_specs
        ]
        enrich_config = None
        if request.enrich_config:
            enrich_config = {
                "join_column": request.enrich_config.join_column,
                "field_mapping": request.enrich_config.field_mapping,
            }
        return column_specs, enrich_config

    @app.post("/condition", response_model=ConditionResponse)
    async def condition(
        request: ConditionRequest,
        user: str = Depends(require_auth),
    ) -> ConditionResponse:
        """Synchronously condition a CSV file (under 10 MB)."""
        column_specs, enrich_config = _build_condition_params(request)

        try:
            specs = [
                ColumnSpec(name=cs["name"], type=cs["type"], required=cs["required"])
                for cs in column_specs
            ]
            enrich = None
            if enrich_config:
                enrich = EnrichmentConfig(
                    join_column=enrich_config["join_column"],
                    field_mapping=enrich_config["field_mapping"],
                )

            result = condition_csv(request.csv_content, specs, enrich)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

        job_id = jobs.create_job()
        urls = save_results(result, job_id, _get_storage_dir())
        jobs.update_job(
            job_id,
            status="completed",
            result=result,
            urls=urls,
        )

        return ConditionResponse(
            result_url=urls["valid_url"],
            quarantine_url=urls.get("quarantine_url"),
            stats=result.stats,
        )

    @app.post("/condition/async", response_model=JobStatusResponse)
    async def condition_async(
        request: ConditionRequest,
        background_tasks: BackgroundTasks,
        user: str = Depends(require_auth),
    ) -> JobStatusResponse:
        """Asynchronously condition a CSV file (over 10 MB).

        Returns immediately with a job ID. Processing happens in
        a background task. Poll GET /jobs/{job_id} for status.
        """
        job_id = jobs.create_job()
        jobs.update_job(job_id, status="processing")

        column_specs, enrich_config = _build_condition_params(request)

        background_tasks.add_task(
            process_csv_job,
            job_id=job_id,
            csv_content=request.csv_content,
            column_specs=column_specs,
            enrich_config=enrich_config,
        )

        return JobStatusResponse(
            job_id=job_id,
            status="processing",
        )

    @app.get("/jobs/{job_id}", response_model=JobStatusResponse)
    async def get_job_status(
        job_id: str,
        user: str = Depends(require_auth),
    ) -> JobStatusResponse:
        """Poll job status for async processing."""
        job = jobs.get_job(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")

        urls = job.get("urls", {})
        result = job.get("result")
        return JobStatusResponse(
            job_id=job_id,
            status=job["status"],
            result_url=urls.get("valid_url"),
            quarantine_url=urls.get("quarantine_url"),
            stats=result.stats if result else None,
            error=job.get("error"),
        )

    @app.get("/results/{job_id}/{filename}")
    async def get_result_file(
        job_id: str,
        filename: str,
        user: str = Depends(require_auth),
    ):
        """Serve a result file (valid.csv or quarantine.csv)."""
        if filename not in ("valid.csv", "quarantine.csv"):
            raise HTTPException(status_code=400, detail="Invalid filename")

        file_path = Path(_get_storage_dir()) / job_id / filename
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="File not found")

        return FileResponse(
            path=file_path,
            media_type="text/csv",
            filename=filename,
        )

    return app


app = create_app()
