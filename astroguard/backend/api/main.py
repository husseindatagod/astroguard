"""
AstroGuard FastAPI application.
"""
import asyncio
from contextlib import asynccontextmanager
import structlog
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import orjson
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from core.config import settings
from core.database import init_db
from api.routes import solar, assess, history
from data.space_weather import space_weather_client

logger = structlog.get_logger()

# ─── Scheduler ───────────────────────────────────────────────────────────────
scheduler = AsyncIOScheduler()
_cached_solar_data: dict = {}


async def refresh_solar_data():
    global _cached_solar_data
    try:
        data = await space_weather_client.get_all_current()
        _cached_solar_data = data
        logger.info("solar_data_refreshed", alerts=len(data.get("alerts", [])))
    except Exception as e:
        logger.error("solar_refresh_failed", error=str(e))


# ─── Lifespan ─────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("startup.begin")
    await init_db()
    await refresh_solar_data()  # Initial fetch
    scheduler.add_job(
        refresh_solar_data,
        "interval",
        minutes=settings.ingest_interval_minutes,
        id="solar_refresh",
    )
    scheduler.start()
    logger.info("startup.complete")
    yield
    scheduler.shutdown()
    logger.info("shutdown.complete")


# ─── App ──────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="AstroGuard API",
    description="Autonomous Space Weather Mission Risk Intelligence System",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ──────────────────────────────────────────────────────────────────
app.include_router(solar.router, prefix="/api/v1/solar", tags=["Solar Weather"])
app.include_router(assess.router, prefix="/api/v1", tags=["Assessment"])
app.include_router(history.router, prefix="/api/v1/history", tags=["History"])


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


# ─── WebSocket: live solar stream ─────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, data: dict):
        payload = orjson.dumps(data).decode()
        dead = []
        for ws in self.active:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


@app.websocket("/ws/live")
async def websocket_live(ws: WebSocket):
    await manager.connect(ws)
    try:
        # Send current data immediately on connect
        if _cached_solar_data:
            await ws.send_text(orjson.dumps(_cached_solar_data).decode())
        while True:
            # Ping every 30s to keep alive
            await asyncio.sleep(30)
            if _cached_solar_data:
                await ws.send_text(orjson.dumps(_cached_solar_data).decode())
    except WebSocketDisconnect:
        manager.disconnect(ws)


# Expose cached data for routes
def get_cached_solar() -> dict:
    return _cached_solar_data
