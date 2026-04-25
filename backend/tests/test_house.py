"""Unit testy pre House / Room modely (house.py)."""

import pytest

from src.simulator.house import House, Room


class TestRoom:
    def test_default_values(self):
        room = Room(name="Test")
        assert room.temperature == 21.0
        assert room.humidity == 45.0
        assert room.target_temperature == 22.0
        assert room.heating_on is False
        assert room.window_open is False
        assert room.light_on is False
        assert room.light_brightness == 0
        assert room.motion is False
        assert room.door_open is False

    def test_custom_values(self):
        room = Room(name="Spálňa", temperature=18.5, humidity=55.0, heating_on=True)
        assert room.temperature == 18.5
        assert room.humidity == 55.0
        assert room.heating_on is True

    def test_pydantic_serialization(self):
        room = Room(name="Test", light_on=True, light_brightness=128)
        data = room.model_dump()
        assert data["name"] == "Test"
        assert data["light_on"] is True
        assert data["light_brightness"] == 128


class TestHouse:
    def test_default_values(self):
        house = House()
        assert house.outdoor_temperature == 12.0
        assert house.cloud_factor == 0.3
        assert house.wind_speed == 5.0
        assert house.water_leak is False
        assert house.power_outage is False
        assert house.fve_production == 0.0
        assert house.house_consumption == 300.0
        assert house.battery_soc == 50.0
        assert house.rooms == {}

    def test_create_default_has_five_rooms(self):
        house = House.create_default()
        assert len(house.rooms) == 5

    def test_create_default_room_keys(self):
        house = House.create_default()
        expected_keys = {"obyvacka", "spalna", "kuchyna", "kupelna", "chodba"}
        assert set(house.rooms.keys()) == expected_keys

    def test_create_default_room_names(self):
        house = House.create_default()
        assert house.rooms["obyvacka"].name == "Obývačka"
        assert house.rooms["spalna"].name == "Spálňa"
        assert house.rooms["kuchyna"].name == "Kuchyňa"
        assert house.rooms["kupelna"].name == "Kúpeľňa"
        assert house.rooms["chodba"].name == "Chodba"

    def test_create_default_temperatures(self):
        house = House.create_default()
        assert house.rooms["obyvacka"].temperature == 21.5
        assert house.rooms["spalna"].temperature == 20.0
        assert house.rooms["kuchyna"].temperature == 22.0
        assert house.rooms["kupelna"].temperature == 23.0
        assert house.rooms["chodba"].temperature == 20.5

    def test_create_default_returns_independent_instances(self):
        h1 = House.create_default()
        h2 = House.create_default()
        h1.rooms["obyvacka"].temperature = 99.0
        assert h2.rooms["obyvacka"].temperature != 99.0

    def test_pydantic_serialization(self):
        house = House.create_default()
        data = house.model_dump()
        assert "rooms" in data
        assert "outdoor_temperature" in data
        assert "battery_soc" in data
        assert len(data["rooms"]) == 5
