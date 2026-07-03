from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .routers.api import router
from .services.supabase_init import ensure_storage_bucket


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_storage_bucket()
    await init_db()
    yield


app = FastAPI(title="Aramex Reconciliation", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok"}
