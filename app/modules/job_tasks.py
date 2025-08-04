import os
import json
import uuid

JOBS_DIR = "/app/jobs"

class JobError(Exception):
    """Exception raised for job‐task errors."""
    pass

def _job_path(job_id: str) -> str:
    return os.path.join(JOBS_DIR, f"{job_id}.json")

def create_job(config: dict) -> dict:
    """
    Create a new job JSON under JOBS_DIR.
    Returns the job record.
    """
    os.makedirs(JOBS_DIR, exist_ok=True)
    job_id = str(uuid.uuid4())
    job = {"id": job_id, "config": config}
    with open(_job_path(job_id), "w") as f:
        json.dump(job, f, indent=2)
    return job

def list_jobs() -> list:
    """Return all job records stored in JOBS_DIR."""
    os.makedirs(JOBS_DIR, exist_ok=True)
    out = []
    for fn in os.listdir(JOBS_DIR):
        if fn.endswith(".json"):
            with open(os.path.join(JOBS_DIR, fn)) as f:
                out.append(json.load(f))
    return out

def delete_job(job_id: str):
    """Remove a job by ID, or raise if it does not exist."""
    p = _job_path(job_id)
    if os.path.exists(p):
        os.remove(p)
    else:
        raise JobError(f"Job {job_id} does not exist")
