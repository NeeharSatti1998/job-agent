from celery import Celery
from celery.schedules import crontab
from dotenv import load_dotenv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL","redis://localhost:6379/0")

celery_app = Celery("job_agent",broker=REDIS_URL)

celery_app.conf.beat_schedule = {
    "daily-job-scan": {
        "task": "worker.tasks.run_pipeline_task",
        "schedule": crontab(hour=12, minute=0) 
    }        
}

@celery_app.task
def run_pipeline_task():
    import asyncio
    from agents.graph import run_pipeline
    asyncio.run(run_pipeline())
    print("[CELERY] pipeline task completed")


@celery_app.task
def run_pipeline_now():
    import asyncio
    from agents.graph import run_pipeline
    asyncio.run(run_pipeline())
    print("[CELERY] manual pipeline run completed")