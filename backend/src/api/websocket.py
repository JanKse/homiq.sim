"""WebSocket endpoint — real-time state push to frontend."""

from __future__ import annotations

import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.api.routes import house, timeline
from src.simulator.physics import step_physics

router = APIRouter()
logger = logging.getLogger(__name__)

connections: list[WebSocket] = []


async def broadcast(data: dict) -> None:
    """Send JSON data to all connected WebSocket clients."""
    message = json.dumps(data)
    for ws in connections[:]:
        try:
            await ws.send_text(message)
        except Exception:
            connections.remove(ws)


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    connections.append(ws)
    logger.info("WS client connected (%d total)", len(connections))

    try:
        # Simulation loop — push state at ~10 Hz
        while True:
            dt = timeline.tick()
            if dt > 0:
                step_physics(house, timeline.sim_hour_clamped, dt)

            state = {
                "house": house.model_dump(),
                "timeline": {
                    "sim_hour": timeline.sim_hour_clamped,
                    "speed": timeline.speed,
                    "running": timeline.running,
                },
            }
            await ws.send_text(json.dumps(state))
            await asyncio.sleep(0.1)
    except WebSocketDisconnect:
        pass
    finally:
        if ws in connections:
            connections.remove(ws)
        logger.info("WS client disconnected (%d total)", len(connections))
