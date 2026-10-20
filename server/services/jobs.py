import uuid
import threading
import time
from datetime import datetime
from typing import Dict, Any, Optional, Callable

class BackgroundJob:
    def __init__(self, job_type: str):
        self.id = str(uuid.uuid4())
        self.type = job_type
        self.status = "pending"  # pending, running, completed, failed
        self.progress = 0.0
        self.result: Optional[Any] = None
        self.error: Optional[str] = None
        self.created_at = datetime.utcnow().isoformat()

    def update_progress(self, progress: float):
        self.progress = min(1.0, max(0.0, progress))

    def complete(self, result: Any):
        self.result = result
        self.progress = 1.0
        self.status = "completed"

    def fail(self, error: str):
        self.status = "failed"
        self.error = error

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "status": self.status,
            "progress": self.progress,
            "result": self.result,
            "error": self.error,
            "created_at": self.created_at,
        }

_jobs: Dict[str, BackgroundJob] = {}

def create_job(job_type: str, fn: Callable[..., Any], *args, **kwargs) -> BackgroundJob:
    job = BackgroundJob(job_type)
    _jobs[job.id] = job

    def runner():
        job.status = "running"
        try:
            res = fn(job, *args, **kwargs)
            job.complete(res)
        except Exception as e:
            job.fail(str(e))

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    return job

def get_job(job_id: str) -> Optional[BackgroundJob]:
    return _jobs.get(job_id)
