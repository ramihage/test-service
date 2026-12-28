"""In-memory job storage for async processing.

See ADR-0001: jobs are stored in-process and lost on restart.
Acceptable for lightweight CSV workloads.
"""

import time
import uuid
from typing import Any

_jobs: dict[str, dict[str, Any]] = {}


def create_job() -> str:
    """Create a new job and return its ID."""
    job_id = str(uuid.uuid4())
    _jobs[job_id] = {
        "status": "pending",
        "created_at": time.time(),
        "result": None,
        "error": None,
    }
    return job_id


def get_job(job_id: str) -> dict[str, Any] | None:
    """Retrieve job state by ID."""
    return _jobs.get(job_id)


def update_job(job_id: str, **kwargs: Any) -> None:
    """Update job state fields."""
    if job_id in _jobs:
        _jobs[job_id].update(kwargs)


def cleanup_old_jobs(max_age_seconds: float = 3600) -> None:
    """Remove jobs older than max_age_seconds."""
    cutoff = time.time() - max_age_seconds
    to_remove = [
        jid for jid, job in _jobs.items()
        if job["created_at"] < cutoff
    ]
    for jid in to_remove:
        del _jobs[jid]
