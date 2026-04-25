from __future__ import annotations

import asyncio
import logging
from typing import Any
import aiomqtt
from pydantic_settings import BaseSettings

logger = logging.getLogger(__name__)


class MqttSettings(BaseSettings):
    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: str | None = "mqtt"
    mqtt_password: str | None = "123456789"

    model_config = {"env_prefix": "HOMIQ_", "env_file": ".env"}


class MqttManager:
    """Async MQTT client wrapper — publish sensor data, subscribe to HA commands."""

    def __init__(self) -> None:
        self.settings = MqttSettings()
        self._client: aiomqtt.Client | None = None
        self._listen_task: asyncio.Task[None] | None = None
        self._command_callbacks: list[Any] = []

    @property
    def connected(self) -> bool:
        return self._client is not None

    async def connect(self) -> None:
        try:
            self._client = aiomqtt.Client(
                hostname=self.settings.mqtt_host,
                port=self.settings.mqtt_port,
                username=self.settings.mqtt_username,
                password=self.settings.mqtt_password,
            )
            await self._client.__aenter__()
            logger.info("MQTT connected to %s:%d", self.settings.mqtt_host, self.settings.mqtt_port)
            # Subscribe to HA command topics
            await self._client.subscribe("homiq/sim/+/+/set")
            self._listen_task = asyncio.create_task(self._listen())
        except (OSError, aiomqtt.MqttError) as e:
            self._client = None
            logger.warning("MQTT not available (%s) — running without broker", e)

    async def disconnect(self) -> None:
        if self._listen_task:
            self._listen_task.cancel()
        if self._client:
            await self._client.__aexit__(None, None, None)
            logger.info("MQTT disconnected")

    async def publish(self, topic: str, payload: str) -> None:
        if self._client:
            await self._client.publish(topic, payload)

    def on_command(self, callback: Any) -> None:
        self._command_callbacks.append(callback)

    async def _listen(self) -> None:
        if not self._client:
            return
        try:
            async for message in self._client.messages:
                topic = str(message.topic)
                payload = message.payload.decode() if isinstance(message.payload, bytes) else str(message.payload)
                logger.debug("MQTT ← %s: %s", topic, payload)
                for cb in self._command_callbacks:
                    await cb(topic, payload)
        except asyncio.CancelledError:
            pass


mqtt_manager = MqttManager()
