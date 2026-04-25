"""House model — rooms, devices, sensor states."""

from __future__ import annotations

from pydantic import BaseModel


class Room(BaseModel):
    name: str
    temperature: float = 21.0
    humidity: float = 45.0
    target_temperature: float = 22.0
    heating_on: bool = False
    window_open: bool = False
    light_on: bool = False
    light_brightness: int = 0
    motion: bool = False
    door_open: bool = False
    door_locked: bool = False
    fan_on: bool = False
    co2_ppm: float = 600.0  # typical indoor starting value


# --- Request body models for room-control API endpoints ---

class WindowCommand(BaseModel):
    open: bool


class LightCommand(BaseModel):
    on: bool
    brightness: int = 0  # 0–255


class DoorCommand(BaseModel):
    open: bool


class LockCommand(BaseModel):
    locked: bool


class MotionCommand(BaseModel):
    active: bool


class HeatingCommand(BaseModel):
    on: bool | None = None
    target_temperature: float | None = None


class FanCommand(BaseModel):
    on: bool


class HumidityCommand(BaseModel):
    humidity: float  # percent, 0–100


class Co2Command(BaseModel):
    co2_ppm: float  # ppm, manually set for demo purposes


class House(BaseModel):
    rooms: dict[str, Room] = {}
    outdoor_temperature: float = 12.0
    cloud_factor: float = 0.3
    wind_speed: float = 5.0
    water_leak: bool = False
    power_outage: bool = False
    fve_production: float = 0.0
    house_consumption: float = 300.0
    battery_soc: float = 50.0

    @classmethod
    def create_default(cls) -> House:
        return cls(
            rooms={
                "obyvacka": Room(name="Obývačka", temperature=21.5, humidity=45),
                "spalna": Room(name="Spálňa", temperature=20.0, humidity=50),
                "kuchyna": Room(name="Kuchyňa", temperature=22.0, humidity=55),
                "kupelna": Room(name="Kúpeľňa", temperature=23.0, humidity=65),
                "chodba": Room(name="Chodba", temperature=20.5, humidity=40),
            },
        )
