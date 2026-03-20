"""
mqtt_client.py — MQTT wrapper built on paho-mqtt

Designed for Week 1 (ros2_iot_base) and reused by all IoT/Robotics projects.

Usage:
    from mqtt_client import MQTTClient

    client = MQTTClient(host="localhost", port=1883, client_id="robot_01")
    client.connect()

    # Subscribe with callback
    @client.on_message("sensors/temperature")
    def handle_temp(payload):
        print(f"Temp: {payload['value']} °C")

    # Publish
    client.publish("robot/status", {"state": "moving", "speed": 0.5})

    # Block and listen
    client.loop_forever()
"""

import json
import time
import threading
from typing import Any, Callable, Optional

import paho.mqtt.client as mqtt

from logger import get_logger

log = get_logger("mqtt_client")


class MQTTClient:
    """
    A thin, opinionated MQTT client wrapper.

    Features:
    - Auto-reconnect on disconnect
    - JSON publish / subscribe helpers
    - Decorator-style topic subscription
    - Thread-safe publish from any thread
    - Last-Will-and-Testament (LWT) support

    Args:
        host:       MQTT broker hostname or IP.
        port:       Broker port (default 1883, use 8883 for TLS).
        client_id:  Unique client identifier.
        username:   Optional broker username.
        password:   Optional broker password.
        keepalive:  Keepalive interval in seconds (default 60).
        lwt_topic:  Topic for Last-Will message (optional).
        lwt_payload: Payload sent on unexpected disconnect (optional).
    """

    def __init__(
        self,
        host: str = "localhost",
        port: int = 1883,
        client_id: str = "python_utils_client",
        username: Optional[str] = None,
        password: Optional[str] = None,
        keepalive: int = 60,
        lwt_topic: Optional[str] = None,
        lwt_payload: Optional[dict] = None,
    ):
        self.host = host
        self.port = port
        self.keepalive = keepalive
        self._subscriptions: dict[str, list[Callable]] = {}
        self._connected = threading.Event()

        self._client = mqtt.Client(client_id=client_id)

        if username and password:
            self._client.username_pw_set(username, password)

        if lwt_topic:
            lwt_msg = json.dumps(lwt_payload or {"status": "offline"})
            self._client.will_set(lwt_topic, lwt_msg, qos=1, retain=True)

        # Wire internal callbacks
        self._client.on_connect    = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message    = self._on_message

    # ── Connection ─────────────────────────────────────────────────────────────

    def connect(self, timeout: float = 10.0) -> None:
        """
        Connect to the broker and block until connected (or timeout).

        Args:
            timeout: Max seconds to wait for connection.

        Raises:
            TimeoutError: If connection not established within timeout.
        """
        log.info(f"Connecting to MQTT broker at {self.host}:{self.port} ...")
        self._client.connect_async(self.host, self.port, self.keepalive)
        self._client.loop_start()

        if not self._connected.wait(timeout):
            raise TimeoutError(f"Could not connect to MQTT broker at {self.host}:{self.port}")

    def disconnect(self) -> None:
        """Gracefully disconnect from the broker."""
        self._client.loop_stop()
        self._client.disconnect()
        log.info("MQTT disconnected")

    # ── Publish ────────────────────────────────────────────────────────────────

    def publish(
        self,
        topic: str,
        payload: Any,
        qos: int = 1,
        retain: bool = False,
    ) -> None:
        """
        Publish a message. Dicts/lists are auto-serialised to JSON.

        Args:
            topic:   MQTT topic string.
            payload: Data to send. Dict/list → JSON. Anything else → str().
            qos:     Quality of service (0 / 1 / 2).
            retain:  Whether broker should retain the message.

        Example:
            client.publish("robot/status", {"state": "idle"})
            client.publish("sensors/raw", 42.7)
        """
        if isinstance(payload, (dict, list)):
            msg = json.dumps(payload)
        else:
            msg = str(payload)

        result = self._client.publish(topic, msg, qos=qos, retain=retain)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            log.error(f"Publish failed on '{topic}': rc={result.rc}")
        else:
            log.debug(f"→ [{topic}] {msg}")

    # ── Subscribe ──────────────────────────────────────────────────────────────

    def subscribe(
        self,
        topic: str,
        callback: Callable[[Any], None],
        qos: int = 1,
    ) -> None:
        """
        Subscribe to a topic with a callback function.
        Payloads are auto-parsed from JSON when possible.

        Args:
            topic:    MQTT topic string (supports wildcards: # and +).
            callback: Function called with parsed payload on each message.
            qos:      Quality of service.

        Example:
            def on_sensor(data):
                print(data["temperature"])

            client.subscribe("sensors/#", on_sensor)
        """
        if topic not in self._subscriptions:
            self._subscriptions[topic] = []
            self._client.subscribe(topic, qos=qos)
            log.info(f"Subscribed to '{topic}'")

        self._subscriptions[topic].append(callback)

    def on_message(self, topic: str, qos: int = 1):
        """
        Decorator for subscribing to a topic.

        Example:
            @client.on_message("sensors/temperature")
            def handle_temp(payload):
                print(payload["value"])
        """
        def decorator(func: Callable):
            self.subscribe(topic, func, qos=qos)
            return func
        return decorator

    # ── Blocking loop ──────────────────────────────────────────────────────────

    def loop_forever(self) -> None:
        """Block and process messages until KeyboardInterrupt."""
        log.info("Listening for messages (Ctrl+C to stop)...")
        try:
            while True:
                time.sleep(0.1)
        except KeyboardInterrupt:
            log.info("Stopping MQTT loop...")
            self.disconnect()

    # ── Internal callbacks ─────────────────────────────────────────────────────

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            log.success(f"Connected to MQTT broker at {self.host}:{self.port}")  # type: ignore
            self._connected.set()
            # Re-subscribe after reconnect
            for topic in self._subscriptions:
                client.subscribe(topic)
        else:
            log.error(f"Connection failed with rc={rc}")

    def _on_disconnect(self, client, userdata, rc):
        self._connected.clear()
        if rc != 0:
            log.warning(f"Unexpected disconnect (rc={rc}). Auto-reconnecting...")

    def _on_message(self, client, userdata, message):
        topic = message.topic
        raw = message.payload.decode("utf-8", errors="replace")
        log.debug(f"← [{topic}] {raw}")

        # Try JSON parse, fall back to raw string
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = raw

        # Match topic to registered handlers (exact + wildcard)
        for sub_topic, callbacks in self._subscriptions.items():
            if mqtt.topic_matches_sub(sub_topic, topic):
                for cb in callbacks:
                    try:
                        cb(payload)
                    except Exception as exc:
                        log.error(f"Handler error on '{topic}': {exc}")


# ── Demo ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys

    broker = sys.argv[1] if len(sys.argv) > 1 else "localhost"
    client = MQTTClient(host=broker, client_id="demo_publisher",
                        lwt_topic="demo/status", lwt_payload={"status": "offline"})

    try:
        client.connect(timeout=5)
    except TimeoutError as e:
        log.error(str(e))
        sys.exit(1)

    @client.on_message("demo/#")
    def on_demo(payload):
        log.info(f"Received: {payload}")

    client.publish("demo/hello", {"message": "Hello from python-utils!", "ts": time.time()})
    client.publish("demo/status", {"status": "online"}, retain=True)

    time.sleep(2)
    client.disconnect()
