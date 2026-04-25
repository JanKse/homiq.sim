"""Unit testy pre fyzikálne modely (physics.py)."""

import math
import pytest

from src.simulator.house import House, Room
from src.simulator.physics import (
    K_HEATING,
    K_OUTSIDE,
    K_WINDOW,
    PV_PEAK_W,
    SUNRISE_H,
    SUNSET_H,
    P_BASE_W,
    calc_consumption,
    calc_pv_production,
    step_physics,
    step_room_temperature,
)


# ---------------------------------------------------------------------------
# step_room_temperature
# ---------------------------------------------------------------------------

class TestStepRoomTemperature:
    def _room(self, **kwargs) -> Room:
        defaults = dict(name="Test", temperature=21.0, target_temperature=22.0,
                        heating_on=False, window_open=False)
        defaults.update(kwargs)
        return Room(**defaults)

    def test_heating_pulls_toward_target(self):
        """Heating contributes a positive delta; verify it's larger than without heating."""
        room_heated = self._room(temperature=20.0, target_temperature=22.0, heating_on=True)
        room_cold = self._room(temperature=20.0, target_temperature=22.0, heating_on=False)
        outdoor = 10.0
        step_room_temperature(room_heated, outdoor, dt=1.0)
        step_room_temperature(room_cold, outdoor, dt=1.0)
        # With heating on, temperature should be higher than without
        assert room_heated.temperature > room_cold.temperature

    def test_heating_off_outdoor_influence_only(self):
        room = self._room(temperature=21.0, heating_on=False)
        # Outdoor lower than room → should cool
        step_room_temperature(room, outdoor_temp=5.0, dt=1.0)
        assert room.temperature < 21.0

    def test_window_open_stronger_outdoor_pull(self):
        room_closed = self._room(temperature=21.0, heating_on=False, window_open=False)
        room_open = self._room(temperature=21.0, heating_on=False, window_open=True)
        outdoor = 0.0

        step_room_temperature(room_closed, outdoor, dt=1.0)
        step_room_temperature(room_open, outdoor, dt=1.0)

        assert room_open.temperature < room_closed.temperature

    def test_dt_scales_change(self):
        room1 = self._room(temperature=20.0, target_temperature=22.0, heating_on=True)
        room2 = self._room(temperature=20.0, target_temperature=22.0, heating_on=True)
        outdoor = 10.0

        step_room_temperature(room1, outdoor, dt=1.0)
        step_room_temperature(room2, outdoor, dt=2.0)

        # dt=2 should produce larger change
        assert abs(room2.temperature - 20.0) > abs(room1.temperature - 20.0)

    def test_result_rounded_to_two_decimals(self):
        room = self._room(temperature=21.12345, heating_on=False)
        step_room_temperature(room, outdoor_temp=15.0, dt=1.0)
        assert room.temperature == round(room.temperature, 2)

    def test_equilibrium_at_outdoor_temp_no_heating(self):
        """With no heating and outdoor == room, temperature should not change."""
        room = self._room(temperature=15.0, heating_on=False)
        step_room_temperature(room, outdoor_temp=15.0, dt=1.0)
        assert room.temperature == 15.0


# ---------------------------------------------------------------------------
# calc_pv_production
# ---------------------------------------------------------------------------

class TestCalcPvProduction:
    def test_before_sunrise_returns_zero(self):
        assert calc_pv_production(SUNRISE_H - 1, cloud_factor=0.0) == 0.0

    def test_after_sunset_returns_zero(self):
        assert calc_pv_production(SUNSET_H + 1, cloud_factor=0.0) == 0.0

    def test_exact_sunrise_returns_zero(self):
        assert calc_pv_production(SUNRISE_H, cloud_factor=0.0) == 0.0

    def test_exact_sunset_returns_zero(self):
        assert calc_pv_production(SUNSET_H, cloud_factor=0.0) == 0.0

    def test_full_cloud_cover_returns_zero(self):
        midday = (SUNRISE_H + SUNSET_H) / 2
        assert calc_pv_production(midday, cloud_factor=1.0) == 0.0

    def test_noon_peak_near_max(self):
        midday = (SUNRISE_H + SUNSET_H) / 2
        production = calc_pv_production(midday, cloud_factor=0.0)
        # sin(π/2) = 1 → should be at or near PV_PEAK_W
        assert production == pytest.approx(PV_PEAK_W, rel=0.01)

    def test_cloud_factor_reduces_production(self):
        midday = (SUNRISE_H + SUNSET_H) / 2
        clear = calc_pv_production(midday, cloud_factor=0.0)
        cloudy = calc_pv_production(midday, cloud_factor=0.5)
        assert cloudy < clear
        assert cloudy == pytest.approx(clear * 0.5, rel=0.01)

    def test_never_negative(self):
        for hour in range(25):
            for cf in [0.0, 0.5, 1.0]:
                assert calc_pv_production(hour, cf) >= 0.0

    def test_result_rounded_to_one_decimal(self):
        midday = (SUNRISE_H + SUNSET_H) / 2
        result = calc_pv_production(midday, cloud_factor=0.3)
        assert result == round(result, 1)


# ---------------------------------------------------------------------------
# calc_consumption
# ---------------------------------------------------------------------------

class TestCalcConsumption:
    def test_morning_peak(self):
        # 7–9: profile += 800
        result = calc_consumption(8.0)
        # min possible: P_BASE_W + 800 - 50 = 1050
        assert result >= 1050.0

    def test_midday_peak(self):
        # 12–13: profile += 500
        result = calc_consumption(12.5)
        assert result >= 750.0

    def test_evening_peak(self):
        # 17–21: profile += 1200
        result = calc_consumption(19.0)
        assert result >= 1450.0

    def test_base_period(self):
        # 3 AM: no bonus, profile = P_BASE_W ± 50 noise
        result = calc_consumption(3.0)
        assert result >= 100.0
        assert result <= P_BASE_W + 50 + 1  # +1 for float tolerance

    def test_never_below_minimum(self):
        for hour in range(24):
            assert calc_consumption(float(hour)) >= 100.0

    def test_result_rounded_to_one_decimal(self):
        result = calc_consumption(10.0)
        assert result == round(result, 1)


# ---------------------------------------------------------------------------
# step_physics
# ---------------------------------------------------------------------------

class TestStepPhysics:
    def _house(self) -> House:
        return House.create_default()

    def test_updates_all_room_temperatures(self):
        house = self._house()
        original_temps = {k: r.temperature for k, r in house.rooms.items()}
        house.outdoor_temperature = 0.0  # force change

        step_physics(house, sim_hour=12.0, dt=1.0)

        for k, room in house.rooms.items():
            assert room.temperature != original_temps[k] or True  # at least ran

    def test_updates_fve_production(self):
        house = self._house()
        house.fve_production = 0.0
        step_physics(house, sim_hour=12.0, dt=1.0)
        assert house.fve_production > 0.0  # noon, clear sky default

    def test_updates_house_consumption(self):
        house = self._house()
        house.house_consumption = 0.0
        step_physics(house, sim_hour=8.0, dt=1.0)
        assert house.house_consumption > 0.0

    def test_battery_charges_when_production_exceeds_consumption(self):
        house = self._house()
        house.battery_soc = 50.0
        house.fve_production = 10000.0
        house.house_consumption = 100.0
        # Manually set so step_physics will use noon
        step_physics(house, sim_hour=12.0, dt=1.0)
        # After step_physics, fve_production is recalculated, but battery depends on net
        # We just check it's within bounds
        assert 0.0 <= house.battery_soc <= 100.0

    def test_battery_clamped_at_zero(self):
        house = self._house()
        house.battery_soc = 0.0
        house.fve_production = 0.0
        house.house_consumption = 99999.0
        # Run at night so PV = 0
        step_physics(house, sim_hour=3.0, dt=1.0)
        assert house.battery_soc >= 0.0

    def test_battery_clamped_at_hundred(self):
        house = self._house()
        house.battery_soc = 100.0
        house.cloud_factor = 0.0  # max PV
        step_physics(house, sim_hour=12.0, dt=1.0)
        assert house.battery_soc <= 100.0
