"""REST API routes — state, control, scenarios."""

from __future__ import annotations

from fastapi import APIRouter

from src.simulator.house import House
from src.simulator.scenarios import SCENARIOS
from src.simulator.timeline import Timeline
from src.simulator.physics import step_physics
from src.discovery import publish_discovery

router = APIRouter()

# Global simulation state
house = House.create_default()
timeline = Timeline(start_hour=6.0)


@router.get("/state")
async def get_state():
    """Return full simulator state."""
    return {
        "house": house.model_dump(),
        "timeline": {
            "sim_hour": timeline.sim_hour_clamped,
            "speed": timeline.speed,
            "running": timeline.running,
        },
    }


@router.post("/timeline/start")
async def timeline_start():
    timeline.start()
    return {"running": True}


@router.post("/timeline/pause")
async def timeline_pause():
    timeline.pause()
    return {"running": False}


@router.post("/timeline/speed")
async def timeline_set_speed(speed: float):
    timeline.set_speed(speed)
    return {"speed": timeline.speed}


@router.post("/timeline/set-hour")
async def timeline_set_hour(hour: float):
    timeline.set_hour(hour)
    return {"sim_hour": timeline.sim_hour_clamped}


@router.post("/scenario/{name}")
async def run_scenario(name: str):
    if name not in SCENARIOS:
        return {"error": f"Unknown scenario: {name}"}
    actions = SCENARIOS[name](house)
    return {"scenario": name, "actions": actions}


@router.post("/control/outdoor-temp")
async def set_outdoor_temp(value: float):
    house.outdoor_temperature = value
    return {"outdoor_temperature": house.outdoor_temperature}


@router.post("/control/cloud-factor")
async def set_cloud_factor(value: float):
    house.cloud_factor = max(0.0, min(1.0, value))
    return {"cloud_factor": house.cloud_factor}


@router.post("/control/wind")
async def set_wind(value: float):
    house.wind_speed = max(0.0, value)
    return {"wind_speed": house.wind_speed}


@router.post("/discovery")
async def trigger_discovery():
    await publish_discovery()
    return {"status": "discovery sent"}


@router.post("/room/{room_id}/door")
async def toggle_door(room_id: str):
    room = house.rooms.get(room_id)
    if not room:
        return {"error": f"Unknown room: {room_id}"}
    room.door_open = not room.door_open
    return {"room": room_id, "door_open": room.door_open}


@router.post("/room/{room_id}/window")
async def toggle_window(room_id: str):
    room = house.rooms.get(room_id)
    if not room:
        return {"error": f"Unknown room: {room_id}"}
    room.window_open = not room.window_open
    return {"room": room_id, "window_open": room.window_open}


@router.post("/room/{room_id}/light")
async def toggle_light(room_id: str):
    room = house.rooms.get(room_id)
    if not room:
        return {"error": f"Unknown room: {room_id}"}
    room.light_on = not room.light_on
    room.light_brightness = 255 if room.light_on else 0
    return {"room": room_id, "light_on": room.light_on, "light_brightness": room.light_brightness}


@router.post("/room/{room_id}/motion")
async def set_motion(room_id: str, active: bool = True):
    room = house.rooms.get(room_id)
    if not room:
        return {"error": f"Unknown room: {room_id}"}
    room.motion = active
    return {"room": room_id, "motion": room.motion}
