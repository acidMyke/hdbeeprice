from fastapi import APIRouter
from sqlmodel import select

from application.core.database import AsyncSessionDep

router = APIRouter()


@router.get("")
async def health_check():
    return {"status": "ok"}


@router.get("/db")
async def db_check(db: AsyncSessionDep):
    await db.exec(select(1))
    return {"status": "ok"}
