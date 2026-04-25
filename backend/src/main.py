import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import router as api_router
from src.api.websocket import router as ws_router
from src.mqtt_client import mqtt_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Reuse uvicorn's handlers so app logs share the same format
    uvicorn_logger = logging.getLogger("uvicorn")
    app_logger = logging.getLogger("src")
    app_logger.handlers = uvicorn_logger.handlers
    app_logger.setLevel(uvicorn_logger.level or logging.INFO)

    await mqtt_manager.connect()
    yield
    await mqtt_manager.disconnect()


app = FastAPI(
    title="HOMIQ Simulator",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")
app.include_router(ws_router)
