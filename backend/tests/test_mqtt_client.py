"""Unit testy pre MqttManager (mqtt_client.py)."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch, call

import pytest

from src.mqtt_client import MqttManager, MqttSettings


class TestMqttSettings:
    def test_defaults(self, monkeypatch):
        # Isolate from any .env file by clearing all HOMIQ_ env vars
        for key in ["HOMIQ_MQTT_HOST", "HOMIQ_MQTT_PORT", "HOMIQ_MQTT_USERNAME", "HOMIQ_MQTT_PASSWORD"]:
            monkeypatch.delenv(key, raising=False)
        # Prevent pydantic-settings from reading the .env file
        with patch.object(MqttSettings, "model_config", {"env_prefix": "HOMIQ_"}):
            s = MqttSettings(_env_file=None)
        assert s.mqtt_host == "localhost"
        assert s.mqtt_port == 1883
        assert s.mqtt_username == "mqtt"
        assert s.mqtt_password == "123456789"


class TestMqttManagerConnected:
    def test_connected_false_initially(self):
        mgr = MqttManager()
        assert mgr.connected is False

    def test_connected_true_when_client_set(self):
        mgr = MqttManager()
        mgr._client = MagicMock()
        assert mgr.connected is True

    def test_connected_false_after_clearing_client(self):
        mgr = MqttManager()
        mgr._client = MagicMock()
        mgr._client = None
        assert mgr.connected is False


class TestMqttManagerConnect:
    async def test_connect_success(self):
        mgr = MqttManager()
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.subscribe = AsyncMock()
        mock_client.messages = aiter([])  # empty async iterator

        with patch("src.mqtt_client.aiomqtt.Client", return_value=mock_client):
            await mgr.connect()

        assert mgr.connected is True
        mock_client.subscribe.assert_called_once_with("homiq/sim/+/+/set")

    async def test_connect_failure_leaves_client_none(self):
        """When MQTT broker is unavailable, _client stays None (no crash)."""
        mgr = MqttManager()

        import aiomqtt

        with patch("src.mqtt_client.aiomqtt.Client", side_effect=OSError("refused")):
            await mgr.connect()

        assert mgr.connected is False

    async def test_connect_mqtt_error_leaves_client_none(self):
        import aiomqtt

        mgr = MqttManager()
        with patch("src.mqtt_client.aiomqtt.Client",
                   side_effect=aiomqtt.MqttError("conn refused")):
            await mgr.connect()

        assert mgr.connected is False


class TestMqttManagerDisconnect:
    async def test_disconnect_cancels_listen_task(self):
        mgr = MqttManager()
        mock_task = MagicMock()
        mock_task.cancel = MagicMock()
        mgr._listen_task = mock_task

        mock_client = AsyncMock()
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mgr._client = mock_client

        await mgr.disconnect()

        mock_task.cancel.assert_called_once()

    async def test_disconnect_no_client_no_crash(self):
        mgr = MqttManager()
        # Should not raise even with nothing set
        await mgr.disconnect()

    async def test_disconnect_calls_aexit(self):
        mgr = MqttManager()
        mock_client = AsyncMock()
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mgr._client = mock_client

        await mgr.disconnect()

        mock_client.__aexit__.assert_called_once_with(None, None, None)


class TestMqttManagerPublish:
    async def test_publish_when_connected(self):
        mgr = MqttManager()
        mock_client = AsyncMock()
        mock_client.publish = AsyncMock()
        mgr._client = mock_client

        await mgr.publish("topic/test", "hello")

        mock_client.publish.assert_called_once_with("topic/test", "hello")

    async def test_publish_when_not_connected_does_nothing(self):
        mgr = MqttManager()
        # _client is None — should not raise
        await mgr.publish("topic/test", "hello")


class TestMqttManagerOnCommand:
    def test_on_command_registers_callback(self):
        mgr = MqttManager()
        cb = AsyncMock()
        mgr.on_command(cb)
        assert cb in mgr._command_callbacks

    def test_on_command_multiple_callbacks(self):
        mgr = MqttManager()
        cb1, cb2 = AsyncMock(), AsyncMock()
        mgr.on_command(cb1)
        mgr.on_command(cb2)
        assert mgr._command_callbacks == [cb1, cb2]


class TestMqttManagerListen:
    async def test_listen_calls_callbacks_for_each_message(self):
        mgr = MqttManager()
        cb = AsyncMock()
        mgr.on_command(cb)

        # Build a fake message
        fake_msg = MagicMock()
        fake_msg.topic = MagicMock()
        fake_msg.topic.__str__ = lambda self: "homiq/sim/sensor/temp/set"
        fake_msg.payload = b"22.5"

        async def fake_messages():
            yield fake_msg

        mock_client = MagicMock()
        mock_client.messages = fake_messages()
        mgr._client = mock_client

        await mgr._listen()

        cb.assert_awaited_once_with("homiq/sim/sensor/temp/set", "22.5")

    async def test_listen_handles_string_payload(self):
        mgr = MqttManager()
        cb = AsyncMock()
        mgr.on_command(cb)

        fake_msg = MagicMock()
        fake_msg.topic = MagicMock()
        fake_msg.topic.__str__ = lambda self: "homiq/sim/test/topic/set"
        fake_msg.payload = "ON"  # string payload (not bytes)

        async def fake_messages():
            yield fake_msg

        mock_client = MagicMock()
        mock_client.messages = fake_messages()
        mgr._client = mock_client

        await mgr._listen()

        cb.assert_awaited_once_with("homiq/sim/test/topic/set", "ON")

    async def test_listen_exits_cleanly_on_cancelled(self):
        mgr = MqttManager()

        async def raise_cancelled():
            raise asyncio.CancelledError()
            yield  # make it an async generator

        mock_client = MagicMock()
        mock_client.messages = _cancelled_aiter()
        mgr._client = mock_client

        # Should not propagate CancelledError
        await mgr._listen()

    async def test_listen_returns_immediately_with_no_client(self):
        mgr = MqttManager()
        mgr._client = None
        # Should not raise
        await mgr._listen()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def aiter(items):
    """Create an async iterator from a list."""
    async def _gen():
        for item in items:
            yield item
    return _gen()


def _cancelled_aiter():
    """Async iterator that raises CancelledError on first iteration."""
    async def _gen():
        raise asyncio.CancelledError()
        yield  # pragma: no cover
    return _gen()
