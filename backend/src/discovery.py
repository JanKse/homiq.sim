"""HA MQTT Discovery — auto-register simulated entities in Home Assistant."""

from __future__ import annotations

import json
import logging

from src.mqtt_client import mqtt_manager

logger = logging.getLogger(__name__)

DEVICE_INFO = {
    "identifiers": ["homiq_sim"],
    "name": "HOMIQ Simulátor",
    "manufacturer": "HOMIQ-Systems",
    "model": "Home Simulator v1",
}

# (discovery_type, object_id, config)
ENTITIES: list[tuple[str, str, dict]] = [
    ("sensor", "sim_teplota_obyvacka", {
        "name": "Teplota obývačka (SIM)",
        "state_topic": "homiq/sim/sensor/teplota_obyvacka/state",
        "unit_of_measurement": "°C",
        "device_class": "temperature",
    }),
    ("sensor", "sim_vlhkost_obyvacka", {
        "name": "Vlhkosť obývačka (SIM)",
        "state_topic": "homiq/sim/sensor/vlhkost_obyvacka/state",
        "unit_of_measurement": "%",
        "device_class": "humidity",
    }),
    ("sensor", "sim_teplota_vonku", {
        "name": "Teplota vonku (SIM)",
        "state_topic": "homiq/sim/sensor/teplota_vonku/state",
        "unit_of_measurement": "°C",
        "device_class": "temperature",
    }),
    ("binary_sensor", "sim_dvere_vstupne", {
        "name": "Dvere vstupné (SIM)",
        "state_topic": "homiq/sim/binary_sensor/dvere_vstupne/state",
        "device_class": "door",
    }),
    ("binary_sensor", "sim_pohyb_chodba", {
        "name": "Pohyb chodba (SIM)",
        "state_topic": "homiq/sim/binary_sensor/pohyb_chodba/state",
        "device_class": "motion",
    }),
    ("binary_sensor", "sim_water_leak_kuchyna", {
        "name": "Únik vody kuchyňa (SIM)",
        "state_topic": "homiq/sim/binary_sensor/water_leak_kuchyna/state",
        "device_class": "moisture",
    }),
    ("sensor", "sim_fve_vyroba", {
        "name": "FVE výroba (SIM)",
        "state_topic": "homiq/sim/sensor/fve_vyroba/state",
        "unit_of_measurement": "W",
        "device_class": "power",
    }),
    ("sensor", "sim_spotreba_dom", {
        "name": "Spotreba dom (SIM)",
        "state_topic": "homiq/sim/sensor/spotreba_dom/state",
        "unit_of_measurement": "W",
        "device_class": "power",
    }),
    ("sensor", "sim_bateria_soc", {
        "name": "Batéria SOC (SIM)",
        "state_topic": "homiq/sim/sensor/bateria_soc/state",
        "unit_of_measurement": "%",
        "device_class": "battery",
    }),
]


async def publish_discovery() -> None:
    """Send MQTT Discovery messages for all simulated entities."""
    for disc_type, object_id, config in ENTITIES:
        topic = f"homeassistant/{disc_type}/{object_id}/config"
        payload = {
            **config,
            "unique_id": object_id,
            "device": DEVICE_INFO,
        }
        await mqtt_manager.publish(topic, json.dumps(payload))
        logger.info("Discovery → %s", topic)
