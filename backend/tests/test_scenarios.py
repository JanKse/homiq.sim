"""Unit testy pre scenáre a havárie (scenarios.py)."""

import pytest

from src.simulator.house import House
from src.simulator.scenarios import (
    SCENARIOS,
    emergency_power_outage,
    emergency_water_leak,
    emergency_window_winter,
    scenario_arrive,
    scenario_leave,
    scenario_morning,
    scenario_night,
)


def default_house() -> House:
    return House.create_default()


class TestScenarioMorning:
    def test_all_rooms_heating_on(self):
        house = default_house()
        scenario_morning(house)
        for room in house.rooms.values():
            assert room.heating_on is True

    def test_kitchen_light_on(self):
        house = default_house()
        scenario_morning(house)
        assert house.rooms["kuchyna"].light_on is True
        assert house.rooms["kuchyna"].light_brightness == 200

    def test_other_rooms_lights_unchanged(self):
        house = default_house()
        # All lights start off by default
        scenario_morning(house)
        assert house.rooms["obyvacka"].light_on is False
        assert house.rooms["spalna"].light_on is False

    def test_returns_two_action_strings(self):
        house = default_house()
        actions = scenario_morning(house)
        assert len(actions) == 2
        assert all(isinstance(a, str) for a in actions)


class TestScenarioLeave:
    def test_all_lights_off(self):
        house = default_house()
        for room in house.rooms.values():
            room.light_on = True
            room.light_brightness = 255
        scenario_leave(house)
        for room in house.rooms.values():
            assert room.light_on is False
            assert room.light_brightness == 0

    def test_all_target_temps_set_to_18(self):
        house = default_house()
        scenario_leave(house)
        for room in house.rooms.values():
            assert room.target_temperature == 18.0

    def test_returns_two_action_strings(self):
        house = default_house()
        actions = scenario_leave(house)
        assert len(actions) == 2
        assert all(isinstance(a, str) for a in actions)


class TestScenarioArrive:
    def test_all_rooms_heating_on(self):
        house = default_house()
        scenario_arrive(house)
        for room in house.rooms.values():
            assert room.heating_on is True

    def test_all_target_temps_set_to_22(self):
        house = default_house()
        scenario_arrive(house)
        for room in house.rooms.values():
            assert room.target_temperature == 22.0

    def test_hallway_light_and_motion(self):
        house = default_house()
        scenario_arrive(house)
        assert house.rooms["chodba"].light_on is True
        assert house.rooms["chodba"].light_brightness == 180
        assert house.rooms["chodba"].motion is True

    def test_returns_two_action_strings(self):
        house = default_house()
        actions = scenario_arrive(house)
        assert len(actions) == 2
        assert all(isinstance(a, str) for a in actions)


class TestScenarioNight:
    def test_all_lights_off(self):
        house = default_house()
        for room in house.rooms.values():
            room.light_on = True
            room.light_brightness = 100
        scenario_night(house)
        for room in house.rooms.values():
            assert room.light_on is False
            assert room.light_brightness == 0

    def test_bedroom_target_temp_19(self):
        house = default_house()
        scenario_night(house)
        assert house.rooms["spalna"].target_temperature == 19.0

    def test_returns_two_action_strings(self):
        house = default_house()
        actions = scenario_night(house)
        assert len(actions) == 2
        assert all(isinstance(a, str) for a in actions)


class TestEmergencyWaterLeak:
    def test_sets_water_leak_flag(self):
        house = default_house()
        emergency_water_leak(house)
        assert house.water_leak is True

    def test_returns_emergency_message(self):
        house = default_house()
        actions = emergency_water_leak(house)
        assert len(actions) == 1
        assert "HAVÁRIA" in actions[0]


class TestEmergencyPowerOutage:
    def test_sets_power_outage_flag(self):
        house = default_house()
        emergency_power_outage(house)
        assert house.power_outage is True

    def test_all_lights_off(self):
        house = default_house()
        for room in house.rooms.values():
            room.light_on = True
            room.light_brightness = 200
        emergency_power_outage(house)
        for room in house.rooms.values():
            assert room.light_on is False
            assert room.light_brightness == 0

    def test_all_heating_off(self):
        house = default_house()
        for room in house.rooms.values():
            room.heating_on = True
        emergency_power_outage(house)
        for room in house.rooms.values():
            assert room.heating_on is False

    def test_returns_emergency_message(self):
        house = default_house()
        actions = emergency_power_outage(house)
        assert len(actions) == 1
        assert "HAVÁRIA" in actions[0]


class TestEmergencyWindowWinter:
    def test_opens_living_room_window(self):
        house = default_house()
        emergency_window_winter(house)
        assert house.rooms["obyvacka"].window_open is True

    def test_sets_outdoor_temp_to_minus_5(self):
        house = default_house()
        emergency_window_winter(house)
        assert house.outdoor_temperature == -5.0

    def test_returns_emergency_message(self):
        house = default_house()
        actions = emergency_window_winter(house)
        assert len(actions) == 1
        assert "HAVÁRIA" in actions[0]


class TestScenariosDict:
    def test_all_expected_keys_present(self):
        expected = {"morning", "leave", "arrive", "night",
                    "water_leak", "power_outage", "window_winter"}
        assert set(SCENARIOS.keys()) == expected

    def test_all_values_are_callable(self):
        for name, fn in SCENARIOS.items():
            assert callable(fn), f"SCENARIOS['{name}'] is not callable"
