"""Unit testy pre sensor publisher (publisher.py)."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, call, patch

import pytest

from src.publisher import publish_sensor_states, sensor_publish_loop
from src.simulator.house import House, Room


def _mock_manager() -> MagicMock:
    mgr = MagicMock()
    mgr.publish = AsyncMock()
    return mgr


class TestPublishSensorStates:
    async def test_publishes_outdoor_temperature(self):
        house = House.create_default()
        house.outdoor_temperature = 8.5
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)

        mgr.publish.assert_any_call(
            "homiq/sim/sensor/teplota_vonku/state", "8.5"
        )

    async def test_publishes_fve_production(self):
        house = House.create_default()
        house.fve_production = 3200.0
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)

        mgr.publish.assert_any_call(
            "homiq/sim/sensor/fve_vyroba/state", "3200.0"
        )

    async def test_publishes_house_consumption(self):
        house = House.create_default()
        house.house_consumption = 1850.0
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)

        mgr.publish.assert_any_call(
            "homiq/sim/sensor/spotreba_dom/state", "1850.0"
        )

    async def test_publishes_battery_soc(self):
        house = House.create_default()
        house.battery_soc = 72.0
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)

        mgr.publish.assert_any_call(
            "homiq/sim/sensor/bateria_soc/state", "72.0"
        )

    async def test_publishes_obyvacka_temperature(self):
        house = House.create_default()
        house.rooms["obyvacka"].temperature = 22.3
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)

        mgr.publish.assert_any_call(
            "homiq/sim/sensor/teplota_obyvacka/state", "22.3"
        )

    async def test_publishes_obyvacka_humidity(self):
        house = House.create_default()
        house.rooms["obyvacka"].humidity = 45.0
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)

        mgr.publish.assert_any_call(
            "homiq/sim/sensor/vlhkost_obyvacka/state", "45.0"
        )

    async def test_water_leak_off_publishes_OFF(self):
        house = House.create_default()
        house.water_leak = False
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)

        mgr.publish.assert_any_call(
            "homiq/sim/binary_sensor/water_leak_kuchyna/state", "OFF"
        )

    async def test_water_leak_on_publishes_ON(self):
        house = House.create_default()
        house.water_leak = True
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)

        mgr.publish.assert_any_call(
            "homiq/sim/binary_sensor/water_leak_kuchyna/state", "ON"
        )

    async def test_motion_on_publishes_ON(self):
        house = House.create_default()
        house.rooms["chodba"].motion = True
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)

        mgr.publish.assert_any_call(
            "homiq/sim/binary_sensor/pohyb_chodba/state", "ON"
        )

    async def test_door_closed_publishes_OFF(self):
        house = House.create_default()
        house.rooms["chodba"].door_open = False
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)

        mgr.publish.assert_any_call(
            "homiq/sim/binary_sensor/dvere_vstupne/state", "OFF"
        )

    async def test_door_open_publishes_ON(self):
        house = House.create_default()
        house.rooms["chodba"].door_open = True
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)

        mgr.publish.assert_any_call(
            "homiq/sim/binary_sensor/dvere_vstupne/state", "ON"
        )

    async def test_numeric_values_rounded_to_one_decimal(self):
        house = House.create_default()
        house.outdoor_temperature = 8.123456
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)

        mgr.publish.assert_any_call(
            "homiq/sim/sensor/teplota_vonku/state", "8.1"
        )

    async def test_missing_obyvacka_room_does_not_raise(self):
        house = House(rooms={})
        mgr = _mock_manager()

        # Should not raise even with no rooms
        await publish_sensor_states(house, mgr)

    async def test_missing_chodba_room_does_not_raise(self):
        house = House(rooms={"obyvacka": Room(name="Obývačka")})
        mgr = _mock_manager()

        await publish_sensor_states(house, mgr)


class TestSensorPublishLoop:
    async def test_loop_calls_publish_multiple_times(self):
        house = House.create_default()
        mgr = _mock_manager()
        call_count = 0

        async def fake_sleep(_: float):
            nonlocal call_count
            call_count += 1
            if call_count >= 3:
                raise asyncio.CancelledError

        with patch("src.publisher.asyncio.sleep", side_effect=fake_sleep):
            with pytest.raises(asyncio.CancelledError):
                await sensor_publish_loop(house, mgr, interval=0.0)

        assert mgr.publish.call_count >= 3  # at least once per iteration

    async def test_loop_cancelled_cleanly(self):
        house = House.create_default()
        mgr = _mock_manager()

        async def immediate_cancel(_: float):
            raise asyncio.CancelledError

        with patch("src.publisher.asyncio.sleep", side_effect=immediate_cancel):
            with pytest.raises(asyncio.CancelledError):
                await sensor_publish_loop(house, mgr, interval=0.0)

    async def test_loop_survives_publish_error(self):
        """Transient publish errors should not kill the loop."""
        house = House.create_default()
        mgr = _mock_manager()
        call_count = 0

        original_publish = mgr.publish

        async def failing_publish(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 4:
                raise OSError("broker gone")

        mgr.publish = failing_publish

        sleep_calls = 0

        async def counting_sleep(_: float):
            nonlocal sleep_calls
            sleep_calls += 1
            if sleep_calls >= 3:
                raise asyncio.CancelledError

        with patch("src.publisher.asyncio.sleep", side_effect=counting_sleep):
            with pytest.raises(asyncio.CancelledError):
                await sensor_publish_loop(house, mgr, interval=0.0)

        assert sleep_calls == 3
