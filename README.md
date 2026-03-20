# 🧰 python-utils — Shared Utility Library

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)
![Rich](https://img.shields.io/badge/Rich-logging-green?style=flat)
![MQTT](https://img.shields.io/badge/MQTT-paho--mqtt-3C5280?style=flat)
![YAML](https://img.shields.io/badge/Config-YAML-lightgrey?style=flat)

A shared utility library used across all projects in the **6-week AI + IoT / Robotics & Cyber Security portfolio**. Import once, use everywhere — no duplicated boilerplate.

---

## 📁 Structure

```
python-utils/
├── logger.py        # Colored logging wrapper (Rich)
├── config.py        # YAML config loader with dot-notation & env override
├── mqtt_client.py   # MQTT wrapper (paho-mqtt) — used from Week 1
└── cli.py           # Argparse helper for all security tools
```

---

## 🚀 Quick Start

```bash
git clone https://github.com/Rakkao-hub/python-utils.git
cd python-utils

# สร้าง venv ก่อนเสมอ (macOS ห้ามใช้ pip นอก venv)
python3 -m venv venv
source venv/bin/activate       # macOS / Linux
# venv\Scripts\activate        # Windows

pip install -r requirements.txt
```

> **macOS note:** ใช้ `pip` ภายใน `venv` เท่านั้น อย่า `pip install` ตรงๆ โดยไม่ activate venv

---

## 📖 Usage

### logger.py — Colored logging with Rich

```python
from logger import get_logger

log = get_logger(__name__)
log.info("Starting scan...")
log.success("Target found!")      # custom SUCCESS level
log.warning("No response")
log.error("Connection refused")
log.debug("Raw packet bytes...")
```

Supports log levels: `DEBUG` / `INFO` / `SUCCESS` / `WARNING` / `ERROR`

---

### config.py — YAML config loader

```python
from config import load_config

cfg = load_config("config.yaml")

# Dot-notation access
print(cfg.mqtt.host)
print(cfg.robot.speed)

# Nested get with default
timeout = cfg.get("mqtt.timeout", 30)
```

**Environment override** — any key can be overridden at runtime:
```bash
export APP_MQTT_HOST=192.168.1.100
export APP_MQTT_PORT=1883
```

Example `config.yaml`:
```yaml
mqtt:
  host: localhost
  port: 1883
  topic: sensors/#
robot:
  speed: 0.5
  safe_mode: true
```

---

### mqtt_client.py — MQTT wrapper

```python
from mqtt_client import MQTTClient

client = MQTTClient(host="localhost", port=1883, client_id="robot_01")
client.connect()

# Subscribe with decorator
@client.on_message("sensors/#")
def on_sensor(payload):
    print(f"Received: {payload}")

# Publish JSON
client.publish("robot/status", {"state": "moving", "speed": 0.5})

# Block and listen
client.loop_forever()
```

Supports: auto-reconnect, JSON auto-serialize/deserialize, LWT, wildcards (`#` and `+`)

---

### cli.py — Argparse helper for security tools

```python
from cli import parse_args, verbosity_to_level, parse_ports

# One-liner parse with common security flags
args = parse_args("Port Scanner", require_target=True)

log = get_logger(__name__, level=verbosity_to_level(args.verbose))
ports = parse_ports(args.ports)  # "22,80,8000-8080" → [22, 80, 8000..8080]
```

Built-in flags: `--target` / `--ports` / `--timeout` / `--output` / `--verbose` / `--quiet`

Optional auth flags (pass `with_auth=True`): `--username` / `--password` / `--cookie`

---

## 🔗 Used By

| Week | Project | Modules Used |
|------|---------|-------------|
| 1 | `ros2_iot_base` | `logger`, `config`, `mqtt_client` |
| 1 | `recon_toolkit` | `logger`, `cli` |
| 2 | `autonomous_obstacle_bot` | `logger`, `config` |
| 2 | `network_mapper` | `logger`, `cli` |
| 3+ | All projects | All modules |

---

*Part of a 6-week AI + IoT / Robotics & Cyber Security portfolio project.*
