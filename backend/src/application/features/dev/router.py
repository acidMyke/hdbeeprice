from typing import Any

from fastapi import APIRouter
from sqlmodel import Field, SQLModel

from application.core.database import DatabaseSession
from application.features.ml_worker.services import create_job

router = APIRouter()


class DevCreateJob(SQLModel):
    job_type: str
    configuration: dict[str, Any] = Field(default_factory=dict)


@router.post("/dev/create_job")
async def dev_create_job(db: DatabaseSession, body: DevCreateJob):
    create_job(db, body.job_type, body.configuration)
