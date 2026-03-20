"""
config.py — YAML config loader with dot-notation access & env override

Usage:
    from config import load_config

    cfg = load_config("config.yaml")
    print(cfg.mqtt.host)      # dot-notation
    print(cfg["mqtt"]["port"]) # dict-notation
    print(cfg.get("mqtt.timeout", 30))  # nested key with default

Environment override:
    Any key can be overridden by setting an env var with prefix APP_
    e.g.  APP_MQTT_HOST=192.168.1.100  overrides cfg.mqtt.host
"""

import os
import yaml
from pathlib import Path
from typing import Any


class ConfigDict(dict):
    """
    A dict subclass that supports dot-notation access and nested key lookup.

    Example:
        cfg = ConfigDict({"mqtt": {"host": "localhost", "port": 1883}})
        cfg.mqtt.host   # → "localhost"
        cfg.get("mqtt.port", 1883)  # nested get with default
    """

    def __getattr__(self, key: str) -> Any:
        try:
            value = self[key]
            if isinstance(value, dict):
                return ConfigDict(value)
            return value
        except KeyError:
            raise AttributeError(f"Config key '{key}' not found")

    def get(self, key: str, default: Any = None) -> Any:  # type: ignore[override]
        """Support nested dot-notation keys: cfg.get('mqtt.host', 'localhost')"""
        if "." in key:
            parts = key.split(".", 1)
            sub = super().get(parts[0])
            if isinstance(sub, dict):
                return ConfigDict(sub).get(parts[1], default)
            return default
        return super().get(key, default)


def _apply_env_overrides(cfg: dict, prefix: str = "APP") -> dict:
    """
    Override config values from environment variables.
    Naming convention: APP_SECTION_KEY=value → cfg["section"]["key"] = value

    Args:
        cfg:    Config dict to override.
        prefix: Env var prefix (default: APP).

    Returns:
        Updated config dict.
    """
    for env_key, env_val in os.environ.items():
        if not env_key.startswith(f"{prefix}_"):
            continue
        parts = env_key[len(prefix) + 1:].lower().split("_")
        target = cfg
        for part in parts[:-1]:
            target = target.setdefault(part, {})
        # Auto-cast to int/float/bool if possible
        target[parts[-1]] = _cast(env_val)
    return cfg


def _cast(value: str) -> Any:
    """Auto-cast string values from env to Python types."""
    if value.lower() in ("true", "yes"):
        return True
    if value.lower() in ("false", "no"):
        return False
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        pass
    return value


def load_config(path: str | Path, env_prefix: str = "APP") -> ConfigDict:
    """
    Load a YAML config file and return a dot-accessible ConfigDict.
    Environment variables with the given prefix override file values.

    Args:
        path:       Path to the YAML config file.
        env_prefix: Prefix for env overrides (default: "APP").

    Returns:
        ConfigDict with loaded + overridden config.

    Raises:
        FileNotFoundError: If the config file does not exist.
        yaml.YAMLError:    If the file is not valid YAML.

    Example:
        cfg = load_config("config.yaml")
        host = cfg.mqtt.host
        port = cfg.get("mqtt.port", 1883)
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(path, "r") as f:
        raw = yaml.safe_load(f) or {}

    raw = _apply_env_overrides(raw, prefix=env_prefix)
    return ConfigDict(raw)


def save_config(cfg: dict, path: str | Path) -> None:
    """
    Save a config dict back to a YAML file.

    Args:
        cfg:  Dict to save.
        path: Output file path.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        yaml.dump(dict(cfg), f, default_flow_style=False, allow_unicode=True)


# ── Demo ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import tempfile

    sample = {
        "mqtt": {"host": "localhost", "port": 1883, "topic": "sensors/#"},
        "logging": {"level": "INFO"},
        "robot": {"speed": 0.5, "safe_mode": True},
    }

    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.dump(sample, f)
        tmp_path = f.name

    cfg = load_config(tmp_path)
    print(f"MQTT host : {cfg.mqtt.host}")
    print(f"MQTT port : {cfg.mqtt.port}")
    print(f"Log level : {cfg.logging.level}")
    print(f"Nested get: {cfg.get('robot.speed', 1.0)}")
    print(f"Missing   : {cfg.get('robot.missing_key', 'default_value')}")
