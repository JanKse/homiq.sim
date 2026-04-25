"""WebSocket endpoint — real-time state push to frontend."""

from __future__ import annotations

import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.simulator.house import House
from src.simulator.physics import step_physics
from src.simulator.timeline import Timeline

router = APIRouter()
logger = logging.getLogger(__name__)


class ConnectionManager:
    """Tracks active WebSocket connections and broadcasts state."""

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    @property
    def connections(self) -> list[WebSocket]:
        return list(self._connections)

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.append(ws)
        logger.info("WS client connected (%d total)", len(self._connections))

    def disconnect(self, ws: WebSocket) -> None:
        if ws in self._connections:
            self._connections.remove(ws)
        logger.info("WS client disconnected (%d total)", len(self._connections))

    async def broadcast(self, data: dict) -> None:
        """Send JSON payload to all connected clients, removing dead connections."""
        message = json.dumps(data)
        dead: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


async def ws_simulation_loop(house: House, timeline: Timeline, interval: float = 0.1) -> None:
    """Background task: advance physics once and broadcast state to all WS clients."""
    logger.info("WebSocket simulation loop started (interval=%.2fs)", interval)
    while True:
        dt = timeline.tick()
        if dt > 0:
            step_physics(house, timeline.sim_hour_clamped, dt)

        if manager.connections:
            state = {
                "house": house.model_dump(),
                "timeline": {
                    "sim_hour": timeline.sim_hour_clamped,
                    "speed": timeline.speed,
                    "running": timeline.running,
                },
            }
            await manager.broadcast(state)

        await asyncio.sleep(interval)


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    await manager.connect(ws)
    try:
        # Keep connection alive — discard any incoming messages
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(ws)
