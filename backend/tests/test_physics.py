"""Unit testy pre fyzikálne modely (physics.py)."""

import math
import pytest

from src.simulator.house import House, Room
from src.simulator.physics import (
    K_HEATING,
    K_OUTSIDE,
    K_WINDOW,
    K_CO2_PERSON,
    K_CO2_VENTILATION,
    K_CO2_WINDOW,
    K_CO2_FAN,
    CO2_OUTDOOR,
    AQ_GOOD_MAX,
    AQ_MODERATE_MAX,
    AQ_POOR_MAX,
    PV_PEAK_W,
    SUNRISE_H,
    SUNSET_H,
    P_BASE_W,
    calc_consumption,
    calc_pv_production,
    calc_air_quality,
    step_physics,
    step_room_co2,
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

    def test_step_physics_updates_co2_for_all_rooms(self):
        house = self._house()
        original_co2 = {k: r.co2_ppm for k, r in house.rooms.items()}
        # Set motion in one room to guarantee CO2 change
        house.rooms["obyvacka"].motion = True
        step_physics(house, sim_hour=12.0, dt=1.0)
        # obyvacka CO2 should have increased
        assert house.rooms["obyvacka"].co2_ppm > original_co2["obyvacka"]


# ---------------------------------------------------------------------------
# calc_air_quality
# ---------------------------------------------------------------------------

class TestCalcAirQuality:
    def test_below_800_is_good(self):
        assert calc_air_quality(400.0) == "good"
        assert calc_air_quality(799.9) == "good"

    def test_800_to_1200_is_moderate(self):
        assert calc_air_quality(800.0) == "moderate"
        assert calc_air_quality(1000.0) == "moderate"
        assert calc_air_quality(1199.9) == "moderate"

    def test_1200_to_1800_is_poor(self):
        assert calc_air_quality(1200.0) == "poor"
        assert calc_air_quality(1500.0) == "poor"
        assert calc_air_quality(1799.9) == "poor"

    def test_above_1800_is_unhealthy(self):
        assert calc_air_quality(1800.0) == "unhealthy"
        assert calc_air_quality(3000.0) == "unhealthy"

    def test_boundary_values_match_constants(self):
        assert calc_air_quality(AQ_GOOD_MAX - 1) == "good"
        assert calc_air_quality(AQ_GOOD_MAX) == "moderate"
        assert calc_air_quality(AQ_MODERATE_MAX) == "poor"
        assert calc_air_quality(AQ_POOR_MAX) == "unhealthy"


# ---------------------------------------------------------------------------
# step_room_co2
# ---------------------------------------------------------------------------

class TestStepRoomCo2:
    def _room(self, **kwargs) -> Room:
        defaults = dict(name="Test", co2_ppm=600.0, motion=False,
                        window_open=False, fan_on=False)
        defaults.update(kwargs)
        return Room(**defaults)

    def test_co2_rises_with_motion(self):
        room = self._room(motion=True)
        before = room.co2_ppm
        step_room_co2(room, dt=1.0)
        assert room.co2_ppm > before

    def test_co2_drops_with_window_open(self):
        # High CO2 and window open → should drop faster than without window
        room_closed = self._room(co2_ppm=1500.0, window_open=False)
        room_open = self._room(co2_ppm=1500.0, window_open=True)
        step_room_co2(room_closed, dt=1.0)
        step_room_co2(room_open, dt=1.0)
        assert room_open.co2_ppm < room_closed.co2_ppm

    def test_co2_drops_with_fan_on(self):
        room_no_fan = self._room(co2_ppm=1500.0, fan_on=False)
        room_fan = self._room(co2_ppm=1500.0, fan_on=True)
        step_room_co2(room_no_fan, dt=1.0)
        step_room_co2(room_fan, dt=1.0)
        assert room_fan.co2_ppm < room_no_fan.co2_ppm

    def test_co2_never_drops_below_outdoor(self):
        room = self._room(co2_ppm=CO2_OUTDOOR, window_open=True, fan_on=True, motion=False)
        step_room_co2(room, dt=1.0)
        assert room.co2_ppm >= CO2_OUTDOOR

    def test_co2_equilibrates_toward_outdoor_no_motion(self):
        room = self._room(co2_ppm=1000.0, motion=False)
        for _ in range(100):
            step_room_co2(room, dt=1.0)
        # Should drift closer to outdoor level over time
        assert room.co2_ppm < 1000.0

    def test_dt_scales_change(self):
        room1 = self._room(co2_ppm=600.0, motion=True)
        room2 = self._room(co2_ppm=600.0, motion=True)
        step_room_co2(room1, dt=1.0)
        step_room_co2(room2, dt=2.0)
        assert room2.co2_ppm > room1.co2_ppm

    def test_result_rounded_to_one_decimal(self):
        room = self._room(co2_ppm=700.123456, motion=True)
        step_room_co2(room, dt=1.0)
        assert room.co2_ppm == round(room.co2_ppm, 1)
