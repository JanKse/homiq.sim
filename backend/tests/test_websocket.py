"""Unit and integration tests for api/websocket.py."""

from __future__ import annotations

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from src.api.websocket import ConnectionManager, ws_simulation_loop
from src.simulator.house import House
from src.simulator.timeline import Timeline


# ---------------------------------------------------------------------------
# ConnectionManager unit tests
# ---------------------------------------------------------------------------


class TestConnectionManager:
    async def test_connect_accepts_websocket(self):
        mgr = ConnectionManager()
        ws = MagicMock()
        ws.accept = AsyncMock()
        await mgr.connect(ws)
        ws.accept.assert_awaited_once()
        assert ws in mgr.connections

    async def test_disconnect_removes_websocket(self):
        mgr = ConnectionManager()
        ws = MagicMock()
        ws.accept = AsyncMock()
        await mgr.connect(ws)
        mgr.disconnect(ws)
        assert ws not in mgr.connections

    async def test_disconnect_unknown_ws_is_noop(self):
        mgr = ConnectionManager()
        ws = MagicMock()
        # Should not raise
        mgr.disconnect(ws)

    async def test_broadcast_sends_json_to_all(self):
        mgr = ConnectionManager()
        ws1 = MagicMock()
        ws1.accept = AsyncMock()
        ws1.send_text = AsyncMock()
        ws2 = MagicMock()
        ws2.accept = AsyncMock()
        ws2.send_text = AsyncMock()

        await mgr.connect(ws1)
        await mgr.connect(ws2)
        await mgr.broadcast({"key": "value"})

        expected = json.dumps({"key": "value"})
        ws1.send_text.assert_awaited_once_with(expected)
        ws2.send_text.assert_awaited_once_with(expected)

    async def test_broadcast_removes_dead_connections(self):
        mgr = ConnectionManager()
        ws_dead = MagicMock()
        ws_dead.accept = AsyncMock()
        ws_dead.send_text = AsyncMock(side_effect=RuntimeError("disconnected"))
        ws_ok = MagicMock()
        ws_ok.accept = AsyncMock()
        ws_ok.send_text = AsyncMock()

        await mgr.connect(ws_dead)
        await mgr.connect(ws_ok)
        await mgr.broadcast({"x": 1})

        assert ws_dead not in mgr.connections
        assert ws_ok in mgr.connections

    async def test_connections_property_returns_snapshot(self):
        """Mutating the returned list must not affect internal state."""
        mgr = ConnectionManager()
        ws = MagicMock()
        ws.accept = AsyncMock()
        await mgr.connect(ws)
        snapshot = mgr.connections
        snapshot.clear()
        assert len(mgr.connections) == 1


# ---------------------------------------------------------------------------
# ws_simulation_loop unit tests
# ---------------------------------------------------------------------------


class TestWsSimulationLoop:
    async def test_loop_broadcasts_after_one_iteration(self):
        house = House.create_default()
        timeline = Timeline(start_hour=12.0)
        timeline.start()

        mgr_mock = MagicMock()
        mgr_mock.connections = [MagicMock()]  # pretend one client is connected
        mgr_mock.broadcast = AsyncMock()

        call_count = 0

        async def fast_sleep(_interval):
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                raise asyncio.CancelledError

        with patch("src.api.websocket.manager", mgr_mock), \
             patch("asyncio.sleep", side_effect=fast_sleep):
            with pytest.raises(asyncio.CancelledError):
                await ws_simulation_loop(house, timeline, interval=0.1)

        mgr_mock.broadcast.assert_awaited()
        payload = mgr_mock.broadcast.call_args[0][0]
        assert "house" in payload
        assert "timeline" in payload

    async def test_loop_skips_broadcast_when_no_clients(self):
        house = House.create_default()
        timeline = Timeline(start_hour=12.0)
        timeline.start()

        mgr_mock = MagicMock()
        mgr_mock.connections = []  # no clients
        mgr_mock.broadcast = AsyncMock()

        call_count = 0

        async def fast_sleep(_interval):
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                raise asyncio.CancelledError

        with patch("src.api.websocket.manager", mgr_mock), \
             patch("asyncio.sleep", side_effect=fast_sleep):
            with pytest.raises(asyncio.CancelledError):
                await ws_simulation_loop(house, timeline, interval=0.1)

        mgr_mock.broadcast.assert_not_awaited()

    async def test_loop_advances_physics_when_running(self):
        house = House.create_default()
        house.outdoor_temperature = 0.0
        house.rooms["obyvacka"].temperature = 21.0
        timeline = Timeline(start_hour=12.0)
        timeline.start()

        mgr_mock = MagicMock()
        mgr_mock.connections = []
        mgr_mock.broadcast = AsyncMock()

        call_count = 0

        async def fast_sleep(_interval):
            nonlocal call_count
            call_count += 1
            if call_count >= 3:
                raise asyncio.CancelledError

        # Force tick() to return a meaningful dt so physics advances
        with patch("src.api.websocket.manager", mgr_mock), \
             patch("asyncio.sleep", side_effect=fast_sleep), \
             patch.object(timeline, "tick", return_value=1.0):
            with pytest.raises(asyncio.CancelledError):
                await ws_simulation_loop(house, timeline, interval=0.1)

        # With cold outdoor temp and dt=1.0, room temp should decrease
        assert house.rooms["obyvacka"].temperature < 21.0

    async def test_loop_does_not_step_physics_when_paused(self):
        house = House.create_default()
        house.rooms["obyvacka"].temperature = 21.0
        initial_temp = house.rooms["obyvacka"].temperature
        timeline = Timeline(start_hour=12.0)
        # timeline is NOT started — tick() returns 0.0

        mgr_mock = MagicMock()
        mgr_mock.connections = []
        mgr_mock.broadcast = AsyncMock()

        call_count = 0

        async def fast_sleep(_interval):
            nonlocal call_count
            call_count += 1
            if call_count >= 3:
                raise asyncio.CancelledError

        with patch("src.api.websocket.manager", mgr_mock), \
             patch("asyncio.sleep", side_effect=fast_sleep):
            with pytest.raises(asyncio.CancelledError):
                await ws_simulation_loop(house, timeline, interval=0.1)

        assert house.rooms["obyvacka"].temperature == initial_temp


# ---------------------------------------------------------------------------
# WebSocket endpoint integration test
# ---------------------------------------------------------------------------


class TestWebSocketEndpoint:
    @pytest.fixture(autouse=True)
    def reset_ws_module(self):
        """Reset ConnectionManager between tests."""
        import src.api.websocket as ws_module
        original_manager = ws_module.manager
        ws_module.manager = ConnectionManager()
        yield
        ws_module.manager = original_manager

    def test_endpoint_connects_and_receives_broadcast(self):
        """Client connects and receives a manually triggered broadcast."""
        from src.main import app

        with TestClient(app) as client:
            with client.websocket_connect("/ws") as ws:
                import src.api.websocket as ws_module
                state = {
                    "house": House.create_default().model_dump(),
                    "timeline": {"sim_hour": 6.0, "speed": 1.0, "running": False},
                }
                # Broadcast synchronously by running in the event loop
                import asyncio
                loop = asyncio.new_event_loop()
                try:
                    loop.run_until_complete(ws_module.manager.broadcast(state))
                finally:
                    loop.close()

                data = ws.receive_json()
                assert "house" in data
                assert "timeline" in data

    def test_endpoint_tracks_connection_count(self):
        from src.main import app
        import src.api.websocket as ws_module

        with TestClient(app) as client:
            with client.websocket_connect("/ws"):
                assert len(ws_module.manager.connections) == 1
            # After disconnect the manager removes the connection
            assert len(ws_module.manager.connections) == 0
