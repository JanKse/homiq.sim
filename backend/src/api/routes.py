"""REST API routes — state, control, scenarios."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from src.mqtt_client import mqtt_manager
from src.simulator.house import (
    House,
    WindowCommand,
    LightCommand,
    DoorCommand,
    LockCommand,
    MotionCommand,
    HeatingCommand,
    FanCommand,
    HumidityCommand,
    Co2Command,
)
from src.simulator.scenarios import SCENARIOS
from src.simulator.timeline import Timeline
from src.simulator.physics import step_physics, calc_air_quality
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


# ---------------------------------------------------------------------------
# Room control helpers
# ---------------------------------------------------------------------------

def _get_room(room_id: str):
    """Return the Room for *room_id* or raise 404."""
    room = house.rooms.get(room_id)
    if room is None:
        raise HTTPException(status_code=404, detail=f"Room '{room_id}' not found")
    return room


async def _publish(topic: str, payload: str) -> None:
    """Publish *payload* to *topic* — silently skipped when broker is offline."""
    await mqtt_manager.publish(topic, payload)


# ---------------------------------------------------------------------------
# Room endpoints
# ---------------------------------------------------------------------------

@router.get("/room/{room_id}")
async def get_room(room_id: str):
    """Return the current state of a single room."""
    room = _get_room(room_id)
    data = room.model_dump()
    data["air_quality"] = calc_air_quality(room.co2_ppm)
    return data


@router.post("/room/{room_id}/window")
async def control_window(room_id: str, cmd: WindowCommand):
    """Open or close the window in a room."""
    room = _get_room(room_id)
    room.window_open = cmd.open
    await _publish(
        f"homiq/sim/binary_sensor/okno_{room_id}/state",
        "ON" if cmd.open else "OFF",
    )
    return {"room": room_id, "window_open": room.window_open}


@router.post("/room/{room_id}/light")
async def control_light(room_id: str, cmd: LightCommand):
    """Switch room light on/off and set brightness (0–255)."""
    room = _get_room(room_id)
    room.light_on = cmd.on
    room.light_brightness = max(0, min(255, cmd.brightness))
    await _publish(
        f"homiq/sim/light/{room_id}/state",
        "ON" if cmd.on else "OFF",
    )
    return {"room": room_id, "light_on": room.light_on, "light_brightness": room.light_brightness}


@router.post("/room/{room_id}/door")
async def control_door(room_id: str, cmd: DoorCommand):
    """Open or close the door of a room."""
    room = _get_room(room_id)
    room.door_open = cmd.open
    await _publish(
        f"homiq/sim/binary_sensor/dvere_{room_id}/state",
        "ON" if cmd.open else "OFF",
    )
    return {"room": room_id, "door_open": room.door_open}


@router.post("/room/{room_id}/lock")
async def control_lock(room_id: str, cmd: LockCommand):
    """Lock or unlock the door of a room."""
    room = _get_room(room_id)
    room.door_locked = cmd.locked
    await _publish(
        f"homiq/sim/binary_sensor/zamok_{room_id}/state",
        "ON" if cmd.locked else "OFF",
    )
    return {"room": room_id, "door_locked": room.door_locked}


@router.post("/room/{room_id}/motion")
async def control_motion(room_id: str, cmd: MotionCommand):
    """Simulate a motion event in a room."""
    room = _get_room(room_id)
    room.motion = cmd.active
    await _publish(
        f"homiq/sim/binary_sensor/pohyb_{room_id}/state",
        "ON" if cmd.active else "OFF",
    )
    return {"room": room_id, "motion": room.motion}


@router.post("/room/{room_id}/heating")
async def control_heating(room_id: str, cmd: HeatingCommand):
    """Toggle heating and/or set target temperature for a room."""
    room = _get_room(room_id)
    if cmd.on is not None:
        room.heating_on = cmd.on
    if cmd.target_temperature is not None:
        room.target_temperature = cmd.target_temperature
    await _publish(
        f"homiq/sim/switch/heating_{room_id}/state",
        "ON" if room.heating_on else "OFF",
    )
    return {
        "room": room_id,
        "heating_on": room.heating_on,
        "target_temperature": room.target_temperature,
    }


@router.post("/room/{room_id}/fan")
async def control_fan(room_id: str, cmd: FanCommand):
    """Turn the ventilation fan on or off in a room."""
    room = _get_room(room_id)
    room.fan_on = cmd.on
    await _publish(
        f"homiq/sim/switch/fan_{room_id}/state",
        "ON" if cmd.on else "OFF",
    )
    return {"room": room_id, "fan_on": room.fan_on}


@router.post("/room/{room_id}/humidity")
async def control_humidity(room_id: str, cmd: HumidityCommand):
    """Manually override the humidity reading for demo purposes."""
    room = _get_room(room_id)
    room.humidity = max(0.0, min(100.0, cmd.humidity))
    await _publish(
        f"homiq/sim/sensor/vlhkost_{room_id}/state",
        str(round(room.humidity, 1)),
    )
    return {"room": room_id, "humidity": room.humidity}


@router.post("/room/{room_id}/co2")
async def control_co2(room_id: str, cmd: Co2Command):
    """Manually override the CO2 reading for demo purposes."""
    room = _get_room(room_id)
    room.co2_ppm = max(0.0, cmd.co2_ppm)
    quality = calc_air_quality(room.co2_ppm)
    await _publish(
        f"homiq/sim/sensor/co2_{room_id}/state",
        str(round(room.co2_ppm, 1)),
    )
    return {"room": room_id, "co2_ppm": room.co2_ppm, "air_quality": quality}


@router.get("/air-quality")
async def get_air_quality():
    """Return CO2 and air quality label for every room plus an overall house rating."""
    rooms_data = {
        room_id: {
            "co2_ppm": room.co2_ppm,
            "air_quality": calc_air_quality(room.co2_ppm),
        }
        for room_id, room in house.rooms.items()
    }
    # Overall = worst label across all rooms
    order = ["unhealthy", "poor", "moderate", "good"]
    labels = [v["air_quality"] for v in rooms_data.values()]
    overall = next((label for label in order if label in labels), "good")
    return {"rooms": rooms_data, "overall": overall}
