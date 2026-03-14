"""Physics models — temperature, PV production, consumption."""

from __future__ import annotations

import math
import random

from src.simulator.house import House, Room

# Constants
K_HEATING = 0.02
K_OUTSIDE = 0.005
K_WINDOW = 0.05
PV_PEAK_W = 5000
SUNRISE_H = 6.0
SUNSET_H = 20.0
P_BASE_W = 300.0


def step_room_temperature(room: Room, outdoor_temp: float, dt: float = 1.0) -> None:
    """Update room temperature for one time step.

    T(t+1) = T(t) + k_heating*(T_target - T) + k_outside*(T_outside - T) + k_window*window
    """
    delta = 0.0
    if room.heating_on:
        delta += K_HEATING * (room.target_temperature - room.temperature)
    delta += K_OUTSIDE * (outdoor_temp - room.temperature)
    if room.window_open:
        delta += K_WINDOW * (outdoor_temp - room.temperature)
    room.temperature = round(room.temperature + delta * dt, 2)


def calc_pv_production(hour: float, cloud_factor: float) -> float:
    """PV production bell curve: P = P_peak * sin(...) * cloud_factor."""
    if hour < SUNRISE_H or hour > SUNSET_H:
        return 0.0
    progress = (hour - SUNRISE_H) / (SUNSET_H - SUNRISE_H)
    power = PV_PEAK_W * math.sin(math.pi * progress) * (1.0 - cloud_factor)
    return round(max(0.0, power), 1)


def calc_consumption(hour: float) -> float:
    """Simple consumption profile with random noise."""
    # Higher in morning (7-9) and evening (17-21)
    profile = P_BASE_W
    if 7 <= hour <= 9:
        profile += 800
    elif 12 <= hour <= 13:
        profile += 500
    elif 17 <= hour <= 21:
        profile += 1200
    noise = random.uniform(-50, 50)
    return round(max(100.0, profile + noise), 1)


def step_physics(house: House, sim_hour: float, dt: float = 1.0) -> None:
    """Run one simulation step for the entire house."""
    for room in house.rooms.values():
        step_room_temperature(room, house.outdoor_temperature, dt)

    house.fve_production = calc_pv_production(sim_hour, house.cloud_factor)
    house.house_consumption = calc_consumption(sim_hour)

    # Simple battery logic
    net = house.fve_production - house.house_consumption
    house.battery_soc = round(
        max(0.0, min(100.0, house.battery_soc + net * 0.001 * dt)), 1
    )
