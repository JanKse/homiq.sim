"""Integračné testy pre REST API (api/routes.py) — používa httpx.AsyncClient."""

import pytest
from httpx import AsyncClient, ASGITransport

from src.main import app
import src.api.routes as routes_module
from src.simulator.house import House
from src.simulator.timeline import Timeline


@pytest.fixture(autouse=True)
def reset_state():
    """Reset global simulation state before each test."""
    routes_module.house = House.create_default()
    routes_module.timeline = Timeline(start_hour=6.0)
    yield


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


class TestGetState:
    async def test_returns_200(self, client):
        resp = await client.get("/api/state")
        assert resp.status_code == 200

    async def test_response_shape(self, client):
        data = (await client.get("/api/state")).json()
        assert "house" in data
        assert "timeline" in data

    async def test_timeline_fields(self, client):
        data = (await client.get("/api/state")).json()
        tl = data["timeline"]
        assert "sim_hour" in tl
        assert "speed" in tl
        assert "running" in tl

    async def test_house_has_rooms(self, client):
        data = (await client.get("/api/state")).json()
        assert len(data["house"]["rooms"]) == 5


class TestTimelineControls:
    async def test_start(self, client):
        resp = await client.post("/api/timeline/start")
        assert resp.status_code == 200
        assert resp.json()["running"] is True
        assert routes_module.timeline.running is True

    async def test_pause(self, client):
        routes_module.timeline.start()
        resp = await client.post("/api/timeline/pause")
        assert resp.status_code == 200
        assert resp.json()["running"] is False
        assert routes_module.timeline.running is False

    async def test_set_speed(self, client):
        resp = await client.post("/api/timeline/speed", params={"speed": 100.0})
        assert resp.status_code == 200
        assert resp.json()["speed"] == 100.0
        assert routes_module.timeline.speed == 100.0

    async def test_set_speed_clamps(self, client):
        resp = await client.post("/api/timeline/speed", params={"speed": 9999.0})
        assert resp.json()["speed"] == 1000.0

    async def test_set_hour(self, client):
        resp = await client.post("/api/timeline/set-hour", params={"hour": 14.5})
        assert resp.status_code == 200
        assert resp.json()["sim_hour"] == pytest.approx(14.5)


class TestScenarioEndpoint:
    async def test_known_scenario_morning(self, client):
        resp = await client.post("/api/scenario/morning")
        assert resp.status_code == 200
        data = resp.json()
        assert data["scenario"] == "morning"
        assert len(data["actions"]) == 2

    async def test_known_scenario_leave(self, client):
        resp = await client.post("/api/scenario/leave")
        assert resp.status_code == 200
        assert resp.json()["scenario"] == "leave"

    async def test_unknown_scenario_returns_error(self, client):
        resp = await client.post("/api/scenario/neexistuje")
        assert resp.status_code == 200  # returns 200 with error field
        assert "error" in resp.json()

    async def test_scenario_actually_mutates_house(self, client):
        await client.post("/api/scenario/leave")
        for room in routes_module.house.rooms.values():
            assert room.light_on is False
            assert room.target_temperature == 18.0

    async def test_all_scenarios_callable_via_api(self, client):
        scenarios = ["morning", "leave", "arrive", "night",
                     "water_leak", "power_outage", "window_winter"]
        for name in scenarios:
            routes_module.house = House.create_default()
            resp = await client.post(f"/api/scenario/{name}")
            assert resp.status_code == 200, f"scenario '{name}' failed"
            assert "error" not in resp.json(), f"scenario '{name}' returned error"


class TestControlEndpoints:
    async def test_outdoor_temp(self, client):
        resp = await client.post("/api/control/outdoor-temp", params={"value": -10.0})
        assert resp.status_code == 200
        assert resp.json()["outdoor_temperature"] == -10.0
        assert routes_module.house.outdoor_temperature == -10.0

    async def test_cloud_factor_clamps_to_0_1(self, client):
        resp = await client.post("/api/control/cloud-factor", params={"value": 5.0})
        assert resp.json()["cloud_factor"] == 1.0

        resp = await client.post("/api/control/cloud-factor", params={"value": -1.0})
        assert resp.json()["cloud_factor"] == 0.0

    async def test_wind_clamps_to_zero(self, client):
        resp = await client.post("/api/control/wind", params={"value": -5.0})
        assert resp.json()["wind_speed"] == 0.0

    async def test_wind_positive(self, client):
        resp = await client.post("/api/control/wind", params={"value": 12.5})
        assert resp.json()["wind_speed"] == 12.5


class TestGetRoom:
    async def test_known_room_returns_200(self, client):
        resp = await client.get("/api/room/obyvacka")
        assert resp.status_code == 200

    async def test_known_room_shape(self, client):
        data = (await client.get("/api/room/obyvacka")).json()
        assert "temperature" in data
        assert "window_open" in data
        assert "light_on" in data
        assert "door_open" in data

    async def test_room_includes_co2_and_air_quality(self, client):
        data = (await client.get("/api/room/obyvacka")).json()
        assert "co2_ppm" in data
        assert "air_quality" in data
        assert data["air_quality"] in ("good", "moderate", "poor", "unhealthy")

    async def test_unknown_room_returns_404(self, client):
        resp = await client.get("/api/room/neexistuje")
        assert resp.status_code == 404


class TestWindowControl:
    async def test_open_window(self, client):
        resp = await client.post("/api/room/obyvacka/window", json={"open": True})
        assert resp.status_code == 200
        assert resp.json()["window_open"] is True
        assert routes_module.house.rooms["obyvacka"].window_open is True

    async def test_close_window(self, client):
        routes_module.house.rooms["obyvacka"].window_open = True
        resp = await client.post("/api/room/obyvacka/window", json={"open": False})
        assert resp.json()["window_open"] is False
        assert routes_module.house.rooms["obyvacka"].window_open is False

    async def test_unknown_room_404(self, client):
        resp = await client.post("/api/room/xyz/window", json={"open": True})
        assert resp.status_code == 404


class TestLightControl:
    async def test_turn_on_with_brightness(self, client):
        resp = await client.post("/api/room/spalna/light", json={"on": True, "brightness": 180})
        assert resp.status_code == 200
        data = resp.json()
        assert data["light_on"] is True
        assert data["light_brightness"] == 180
        assert routes_module.house.rooms["spalna"].light_on is True

    async def test_turn_off(self, client):
        routes_module.house.rooms["spalna"].light_on = True
        resp = await client.post("/api/room/spalna/light", json={"on": False})
        assert resp.json()["light_on"] is False

    async def test_brightness_clamps_to_255(self, client):
        resp = await client.post("/api/room/spalna/light", json={"on": True, "brightness": 999})
        assert resp.json()["light_brightness"] == 255

    async def test_brightness_clamps_to_0(self, client):
        resp = await client.post("/api/room/spalna/light", json={"on": False, "brightness": -10})
        assert resp.json()["light_brightness"] == 0

    async def test_default_brightness_is_0(self, client):
        resp = await client.post("/api/room/kuchyna/light", json={"on": True})
        assert resp.json()["light_brightness"] == 0

    async def test_unknown_room_404(self, client):
        resp = await client.post("/api/room/xyz/light", json={"on": True})
        assert resp.status_code == 404


class TestDoorControl:
    async def test_open_door(self, client):
        resp = await client.post("/api/room/chodba/door", json={"open": True})
        assert resp.status_code == 200
        assert resp.json()["door_open"] is True
        assert routes_module.house.rooms["chodba"].door_open is True

    async def test_close_door(self, client):
        routes_module.house.rooms["chodba"].door_open = True
        resp = await client.post("/api/room/chodba/door", json={"open": False})
        assert resp.json()["door_open"] is False

    async def test_unknown_room_404(self, client):
        resp = await client.post("/api/room/xyz/door", json={"open": True})
        assert resp.status_code == 404


class TestLockControl:
    async def test_lock_door(self, client):
        resp = await client.post("/api/room/chodba/lock", json={"locked": True})
        assert resp.status_code == 200
        assert resp.json()["door_locked"] is True
        assert routes_module.house.rooms["chodba"].door_locked is True

    async def test_unlock_door(self, client):
        routes_module.house.rooms["chodba"].door_locked = True
        resp = await client.post("/api/room/chodba/lock", json={"locked": False})
        assert resp.json()["door_locked"] is False

    async def test_unknown_room_404(self, client):
        resp = await client.post("/api/room/xyz/lock", json={"locked": True})
        assert resp.status_code == 404


class TestMotionControl:
    async def test_trigger_motion(self, client):
        resp = await client.post("/api/room/chodba/motion", json={"active": True})
        assert resp.status_code == 200
        assert resp.json()["motion"] is True
        assert routes_module.house.rooms["chodba"].motion is True

    async def test_clear_motion(self, client):
        routes_module.house.rooms["chodba"].motion = True
        resp = await client.post("/api/room/chodba/motion", json={"active": False})
        assert resp.json()["motion"] is False

    async def test_unknown_room_404(self, client):
        resp = await client.post("/api/room/xyz/motion", json={"active": True})
        assert resp.status_code == 404


class TestHeatingControl:
    async def test_turn_heating_on(self, client):
        resp = await client.post("/api/room/spalna/heating", json={"on": True})
        assert resp.status_code == 200
        assert resp.json()["heating_on"] is True
        assert routes_module.house.rooms["spalna"].heating_on is True

    async def test_set_target_temperature(self, client):
        resp = await client.post("/api/room/spalna/heating", json={"target_temperature": 24.5})
        assert resp.json()["target_temperature"] == pytest.approx(24.5)
        assert routes_module.house.rooms["spalna"].target_temperature == pytest.approx(24.5)

    async def test_set_both_on_and_target(self, client):
        resp = await client.post("/api/room/obyvacka/heating", json={"on": True, "target_temperature": 21.0})
        data = resp.json()
        assert data["heating_on"] is True
        assert data["target_temperature"] == pytest.approx(21.0)

    async def test_empty_body_changes_nothing(self, client):
        original_on = routes_module.house.rooms["obyvacka"].heating_on
        original_temp = routes_module.house.rooms["obyvacka"].target_temperature
        resp = await client.post("/api/room/obyvacka/heating", json={})
        assert resp.json()["heating_on"] == original_on
        assert resp.json()["target_temperature"] == pytest.approx(original_temp)

    async def test_unknown_room_404(self, client):
        resp = await client.post("/api/room/xyz/heating", json={"on": True})
        assert resp.status_code == 404


class TestFanControl:
    async def test_turn_fan_on(self, client):
        resp = await client.post("/api/room/kupelna/fan", json={"on": True})
        assert resp.status_code == 200
        assert resp.json()["fan_on"] is True
        assert routes_module.house.rooms["kupelna"].fan_on is True

    async def test_turn_fan_off(self, client):
        routes_module.house.rooms["kupelna"].fan_on = True
        resp = await client.post("/api/room/kupelna/fan", json={"on": False})
        assert resp.json()["fan_on"] is False

    async def test_unknown_room_404(self, client):
        resp = await client.post("/api/room/xyz/fan", json={"on": True})
        assert resp.status_code == 404


class TestHumidityControl:
    async def test_set_humidity(self, client):
        resp = await client.post("/api/room/kupelna/humidity", json={"humidity": 70.0})
        assert resp.status_code == 200
        assert resp.json()["humidity"] == pytest.approx(70.0)
        assert routes_module.house.rooms["kupelna"].humidity == pytest.approx(70.0)

    async def test_clamps_above_100(self, client):
        resp = await client.post("/api/room/kupelna/humidity", json={"humidity": 150.0})
        assert resp.json()["humidity"] == pytest.approx(100.0)

    async def test_clamps_below_0(self, client):
        resp = await client.post("/api/room/kupelna/humidity", json={"humidity": -5.0})
        assert resp.json()["humidity"] == pytest.approx(0.0)

    async def test_unknown_room_404(self, client):
        resp = await client.post("/api/room/xyz/humidity", json={"humidity": 50.0})
        assert resp.status_code == 404


class TestCo2Control:
    async def test_set_co2(self, client):
        resp = await client.post("/api/room/obyvacka/co2", json={"co2_ppm": 1200.0})
        assert resp.status_code == 200
        data = resp.json()
        assert data["co2_ppm"] == pytest.approx(1200.0)
        assert data["air_quality"] == "poor"
        assert routes_module.house.rooms["obyvacka"].co2_ppm == pytest.approx(1200.0)

    async def test_response_includes_air_quality_label(self, client):
        resp = await client.post("/api/room/obyvacka/co2", json={"co2_ppm": 500.0})
        assert resp.json()["air_quality"] == "good"

    async def test_co2_clamps_to_zero_minimum(self, client):
        resp = await client.post("/api/room/obyvacka/co2", json={"co2_ppm": -100.0})
        assert resp.json()["co2_ppm"] >= 0.0

    async def test_unknown_room_404(self, client):
        resp = await client.post("/api/room/xyz/co2", json={"co2_ppm": 800.0})
        assert resp.status_code == 404


class TestAirQuality:
    async def test_returns_all_rooms(self, client):
        resp = await client.get("/api/air-quality")
        assert resp.status_code == 200
        data = resp.json()
        assert "rooms" in data
        assert "overall" in data
        assert set(data["rooms"].keys()) == set(routes_module.house.rooms.keys())

    async def test_each_room_has_co2_and_quality(self, client):
        data = (await client.get("/api/air-quality")).json()
        for room_data in data["rooms"].values():
            assert "co2_ppm" in room_data
            assert "air_quality" in room_data

    async def test_overall_reflects_worst_room(self, client):
        # Force one room to very high CO2 → overall should be unhealthy
        routes_module.house.rooms["obyvacka"].co2_ppm = 2000.0
        data = (await client.get("/api/air-quality")).json()
        assert data["overall"] == "unhealthy"

    async def test_overall_good_when_all_rooms_clean(self, client):
        for room in routes_module.house.rooms.values():
            room.co2_ppm = 500.0
        data = (await client.get("/api/air-quality")).json()
        assert data["overall"] == "good"

    async def test_overall_valid_label(self, client):
        data = (await client.get("/api/air-quality")).json()
        assert data["overall"] in ("good", "moderate", "poor", "unhealthy")
