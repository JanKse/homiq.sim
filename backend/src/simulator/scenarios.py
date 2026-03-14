"""Predefined scenarios — morning, leave, arrive, night, emergencies."""

from __future__ import annotations

from src.simulator.house import House


def scenario_morning(house: House) -> list[str]:
    """Ráno — zapnúť kúrenie, svetlá v kuchyni."""
    actions = []
    for room in house.rooms.values():
        room.heating_on = True
    house.rooms["kuchyna"].light_on = True
    house.rooms["kuchyna"].light_brightness = 200
    actions.append("Kúrenie zapnuté vo všetkých miestnostiach")
    actions.append("Svetlo v kuchyni zapnuté")
    return actions


def scenario_leave(house: House) -> list[str]:
    """Odchod do práce — zhasnúť, znížiť teplotu."""
    actions = []
    for room in house.rooms.values():
        room.light_on = False
        room.light_brightness = 0
        room.target_temperature = 18.0
    actions.append("Všetky svetlá zhasnuté")
    actions.append("Cieľová teplota znížená na 18°C")
    return actions


def scenario_arrive(house: House) -> list[str]:
    """Príchod domov — zvýšiť teplotu, svetlo v chodbe."""
    actions = []
    for room in house.rooms.values():
        room.target_temperature = 22.0
        room.heating_on = True
    house.rooms["chodba"].light_on = True
    house.rooms["chodba"].light_brightness = 180
    house.rooms["chodba"].motion = True
    actions.append("Cieľová teplota 22°C, kúrenie zapnuté")
    actions.append("Svetlo v chodbe zapnuté, pohyb detekovaný")
    return actions


def scenario_night(house: House) -> list[str]:
    """Noc — zhasnúť, znížiť teplotu v spálni."""
    actions = []
    for room in house.rooms.values():
        room.light_on = False
        room.light_brightness = 0
    house.rooms["spalna"].target_temperature = 19.0
    actions.append("Všetky svetlá zhasnuté")
    actions.append("Spálňa: cieľová teplota 19°C")
    return actions


def emergency_water_leak(house: House) -> list[str]:
    """Únik vody v kuchyni."""
    house.water_leak = True
    return ["HAVÁRIA: Únik vody v kuchyni detekovaný!"]


def emergency_power_outage(house: House) -> list[str]:
    """Výpadok prúdu."""
    house.power_outage = True
    for room in house.rooms.values():
        room.light_on = False
        room.light_brightness = 0
        room.heating_on = False
    return ["HAVÁRIA: Výpadok prúdu! Všetky zariadenia vypnuté."]


def emergency_window_winter(house: House) -> list[str]:
    """Otvorené okno v zime."""
    house.rooms["obyvacka"].window_open = True
    house.outdoor_temperature = -5.0
    return ["HAVÁRIA: Otvorené okno v obývačke pri -5°C!"]


SCENARIOS = {
    "morning": scenario_morning,
    "leave": scenario_leave,
    "arrive": scenario_arrive,
    "night": scenario_night,
    "water_leak": emergency_water_leak,
    "power_outage": emergency_power_outage,
    "window_winter": emergency_window_winter,
}
