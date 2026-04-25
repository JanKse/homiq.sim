"""Sensor state publisher — periodically pushes House state to MQTT topics."""

from __future__ import annotations

import asyncio
import logging

from src.mqtt_client import MqttManager
from src.simulator.house import House

logger = logging.getLogger(__name__)


async def publish_sensor_states(house: House, manager: MqttManager) -> None:
    """Publish all sensor states from *house* to MQTT once."""
    obyvacka = house.rooms.get("obyvacka")
    chodba = house.rooms.get("chodba")
    kuchyna = house.rooms.get("kuchyna")

    # Numeric sensors — plain string numbers
    numeric: list[tuple[str, float]] = [
        ("homiq/sim/sensor/teplota_vonku/state", house.outdoor_temperature),
        ("homiq/sim/sensor/fve_vyroba/state", house.fve_production),
        ("homiq/sim/sensor/spotreba_dom/state", house.house_consumption),
        ("homiq/sim/sensor/bateria_soc/state", house.battery_soc),
    ]
    if obyvacka:
        numeric.append(("homiq/sim/sensor/teplota_obyvacka/state", obyvacka.temperature))
        numeric.append(("homiq/sim/sensor/vlhkost_obyvacka/state", obyvacka.humidity))

    for topic, value in numeric:
        await manager.publish(topic, str(round(value, 1)))

    # Binary sensors — ON / OFF
    binary: list[tuple[str, bool]] = [
        ("homiq/sim/binary_sensor/water_leak_kuchyna/state", house.water_leak),
    ]
    if chodba:
        binary.append(("homiq/sim/binary_sensor/pohyb_chodba/state", chodba.motion))
        binary.append(("homiq/sim/binary_sensor/dvere_vstupne/state", chodba.door_open))

    for topic, flag in binary:
        await manager.publish(topic, "ON" if flag else "OFF")

    logger.debug("Sensor states published")


async def sensor_publish_loop(
    house: House,
    manager: MqttManager,
    interval: float = 5.0,
) -> None:
    """Background loop that calls publish_sensor_states every *interval* seconds."""
    logger.info("Sensor publish loop started (interval=%.1fs)", interval)
    while True:
        try:
            await publish_sensor_states(house, manager)
        except Exception as exc:  # noqa: BLE001 — keep loop alive on transient errors
            logger.warning("Publish error: %s", exc)
        await asyncio.sleep(interval)
