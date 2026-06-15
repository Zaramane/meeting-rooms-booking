from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import auth, bookings, rooms
from app.core.config import settings
from app.db.init_db import create_tables, seed_demo_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    if settings.seed_demo_data:
        await seed_demo_data()
    yield


app = FastAPI(title=settings.app_title, lifespan=lifespan)

app.include_router(auth.router)
app.include_router(rooms.router)
app.include_router(bookings.router)


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
