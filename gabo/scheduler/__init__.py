"""Run ingestion and embedding on a cron schedule.

Real implementation will use APScheduler (single-machine, in-process). This
stub provides a synchronous `run_once()` so the job's contract can be
exercised without registering any background timers.
"""

from gabo.scheduler.jobs import ingestion_job, run_once

__all__ = ["ingestion_job", "run_once"]
