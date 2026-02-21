from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models  # noqa: F401 — registers all models with SQLAlchemy
from app.config import settings
from app.database import init_db
from app.routers import admin, auth, fields, matches, players, solo, teams


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Sportify API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(players.router)
app.include_router(teams.router)
app.include_router(fields.router)
app.include_router(matches.router)
app.include_router(admin.router)
app.include_router(solo.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
