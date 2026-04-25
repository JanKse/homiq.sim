"""Unit testy pre Timeline (timeline.py)."""

import time
import pytest

from src.simulator.timeline import Timeline


class TestTimeline:
    def test_initial_state(self):
        tl = Timeline(start_hour=6.0)
        assert tl.sim_hour == 6.0
        assert tl.speed == 1.0
        assert tl.running is False

    def test_sim_hour_clamped_wraps_at_24(self):
        tl = Timeline(start_hour=25.5)
        assert tl.sim_hour_clamped == pytest.approx(1.5)

    def test_sim_hour_clamped_no_wrap_needed(self):
        tl = Timeline(start_hour=12.0)
        assert tl.sim_hour_clamped == 12.0

    def test_sim_hour_clamped_exactly_24(self):
        tl = Timeline(start_hour=24.0)
        assert tl.sim_hour_clamped == 0.0

    # --- start / pause ---

    def test_start_sets_running(self):
        tl = Timeline()
        tl.start()
        assert tl.running is True

    def test_pause_clears_running(self):
        tl = Timeline()
        tl.start()
        tl.pause()
        assert tl.running is False

    # --- set_speed ---

    def test_set_speed_normal(self):
        tl = Timeline()
        tl.set_speed(10.0)
        assert tl.speed == 10.0

    def test_set_speed_clamps_minimum_to_1(self):
        tl = Timeline()
        tl.set_speed(0.0)
        assert tl.speed == 1.0

    def test_set_speed_clamps_maximum_to_1000(self):
        tl = Timeline()
        tl.set_speed(9999.0)
        assert tl.speed == 1000.0

    def test_set_speed_boundary_1(self):
        tl = Timeline()
        tl.set_speed(1.0)
        assert tl.speed == 1.0

    def test_set_speed_boundary_1000(self):
        tl = Timeline()
        tl.set_speed(1000.0)
        assert tl.speed == 1000.0

    # --- set_hour ---

    def test_set_hour_normal(self):
        tl = Timeline()
        tl.set_hour(14.5)
        assert tl.sim_hour == 14.5

    def test_set_hour_wraps_over_24(self):
        tl = Timeline()
        tl.set_hour(26.0)
        assert tl.sim_hour == pytest.approx(2.0)

    def test_set_hour_wraps_exactly_24(self):
        tl = Timeline()
        tl.set_hour(24.0)
        assert tl.sim_hour == 0.0

    # --- tick ---

    def test_tick_returns_zero_when_paused(self):
        tl = Timeline()
        tl.pause()
        dt = tl.tick()
        assert dt == 0.0

    def test_tick_does_not_advance_hour_when_paused(self):
        tl = Timeline(start_hour=12.0)
        tl.pause()
        tl.tick()
        assert tl.sim_hour == 12.0

    def test_tick_returns_positive_when_running(self):
        tl = Timeline()
        tl.start()
        time.sleep(0.02)  # 20ms real time
        dt = tl.tick()
        assert dt > 0.0

    def test_tick_advances_sim_hour_when_running(self):
        tl = Timeline(start_hour=6.0)
        tl.start()
        time.sleep(0.02)
        tl.tick()
        assert tl.sim_hour > 6.0

    def test_tick_higher_speed_advances_more(self):
        tl_fast = Timeline(start_hour=0.0)
        tl_slow = Timeline(start_hour=0.0)

        tl_fast.set_speed(100.0)
        tl_slow.set_speed(1.0)

        tl_fast.start()
        tl_slow.start()

        time.sleep(0.05)

        tl_fast.tick()
        tl_slow.tick()

        assert tl_fast.sim_hour > tl_slow.sim_hour
