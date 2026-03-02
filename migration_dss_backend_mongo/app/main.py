from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.settings import settings
from app.routers.health import router as health_router
from app.routers.profiles import router as profiles_router
from app.routers.datasets import router as datasets_router
from app.routers.runs import router as runs_router

app = FastAPI(title="Migration-Based Employment DSS API (MongoDB)", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(profiles_router)
app.include_router(datasets_router)
app.include_router(runs_router)