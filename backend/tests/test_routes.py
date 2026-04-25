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
