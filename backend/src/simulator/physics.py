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

# CO2 constants (ppm)
CO2_OUTDOOR = 415.0          # typical outdoor CO2 level
K_CO2_PERSON = 15.0          # ppm generated per step when motion is active
K_CO2_VENTILATION = 0.01     # natural leakage / infiltration rate
K_CO2_WINDOW = 0.08          # extra ventilation when window is open
K_CO2_FAN = 0.05             # extra ventilation when fan is on

# Air quality thresholds (ASHRAE / RESET Air inspired)
AQ_GOOD_MAX = 800
AQ_MODERATE_MAX = 1200
AQ_POOR_MAX = 1800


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
        step_room_co2(room, dt)

    house.fve_production = calc_pv_production(sim_hour, house.cloud_factor)
    house.house_consumption = calc_consumption(sim_hour)

    # Simple battery logic
    net = house.fve_production - house.house_consumption
    house.battery_soc = round(
        max(0.0, min(100.0, house.battery_soc + net * 0.001 * dt)), 1
    )


def calc_air_quality(co2_ppm: float) -> str:
    """Return a human-readable air quality label based on CO2 concentration."""
    if co2_ppm < AQ_GOOD_MAX:
        return "good"
    elif co2_ppm < AQ_MODERATE_MAX:
        return "moderate"
    elif co2_ppm < AQ_POOR_MAX:
        return "poor"
    return "unhealthy"


def step_room_co2(room: Room, dt: float = 1.0) -> None:
    """Update room CO2 level for one time step.

    CO2 rises when occupancy is detected (motion), and drops toward outdoor
    level via natural ventilation, open windows, and fan airflow.
    """
    vent_rate = (
        K_CO2_VENTILATION
        + (K_CO2_WINDOW if room.window_open else 0.0)
        + (K_CO2_FAN if room.fan_on else 0.0)
    )
    generation = K_CO2_PERSON if room.motion else 0.0
    delta = generation - vent_rate * (room.co2_ppm - CO2_OUTDOOR)
    room.co2_ppm = round(max(CO2_OUTDOOR, room.co2_ppm + delta * dt), 1)
