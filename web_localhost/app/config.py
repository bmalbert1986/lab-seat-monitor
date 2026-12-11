"""Configuração do painel (arquivo JSON local, criado na primeira execução)."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = Path(r"C:\SalaMonitor\web_config.json")

DEFAULT_CONFIG: dict[str, Any] = {
    "host": "127.0.0.1",
    "port": 8787,
    "disk_warn_gb": 15,
    "ping": {"timeout_ms": 800, "concurrency": 64},
    "ocs": {
        "enabled": True,
        "base_url": "http://10.0.0.250/ocsapi/v1",
        "username": "admin",
        "password": "change-me",
        "verify_tls": False,
        "timeout_s": 8,
    },
    "rooms": [
        {"id": "lab-01", "name": "Lab 01", "ips": "10.0.0.1-21"},
    ],
}


def config_path() -> Path:
    override = os.environ.get("SALAMONITOR_CONFIG")
    return Path(override) if override else DEFAULT_CONFIG_PATH


def _merge(base: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load_config() -> dict[str, Any]:
    """Lê a config; se não existir, cria com valores de exemplo."""
    path = config_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(DEFAULT_CONFIG, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return copy.deepcopy(DEFAULT_CONFIG)
    data = json.loads(path.read_text(encoding="utf-8"))
    return _merge(DEFAULT_CONFIG, data)


def public_config(cfg: dict[str, Any]) -> dict[str, Any]:
    """Versão sem senha, segura para devolver na API."""
    out = copy.deepcopy(cfg)
    out["ocs"]["password"] = "***" if out["ocs"].get("password") else ""
    return out
