"""Timeline — simulation clock with adjustable speed."""

from __future__ import annotations

import asyncio
import logging
import time

logger = logging.getLogger(__name__)


class Timeline:
    def __init__(self, start_hour: float = 6.0) -> None:
        self.sim_hour: float = start_hour
        self.speed: float = 1.0  # 1x, 10x, 100x, 1000x
        self.running: bool = False
        self._last_real_time: float = 0.0

    @property
    def sim_hour_clamped(self) -> float:
        return self.sim_hour % 24.0

    def start(self) -> None:
        self.running = True
        self._last_real_time = time.monotonic()

    def pause(self) -> None:
        self.running = False

    def set_speed(self, speed: float) -> None:
        self.speed = max(1.0, min(1000.0, speed))

    def tick(self) -> float:
        """Advance simulation clock. Returns delta hours since last tick."""
        if not self.running:
            return 0.0
        now = time.monotonic()
        real_dt = now - self._last_real_time
        self._last_real_time = now
        # Convert real seconds to simulated hours
        sim_dt_hours = (real_dt / 3600.0) * self.speed
        self.sim_hour += sim_dt_hours
        return sim_dt_hours

    def set_hour(self, hour: float) -> None:
        self.sim_hour = hour % 24.0
        self._last_real_time = time.monotonic()
