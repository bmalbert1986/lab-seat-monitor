"""Cliente mínimo da API REST do OCS Inventory (`/ocsapi/v1`).

O formato exato da resposta varia entre versões/plugins, então o parsing
é tolerante: aceita lista ou dicionário e vários nomes de campo.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any

import httpx


@dataclass
class OcsComputer:
    id: str
    hostname: str = ""
    os: str = ""
    ips: list[str] = field(default_factory=list)
    macs: list[str] = field(default_factory=list)
    free_gb: float | None = None  # menor espaço livre entre as unidades locais
    last_inventory: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class OcsError(RuntimeError):
    pass


def norm_mac(mac: str) -> str:
    return re.sub(r"[^0-9a-f]", "", (mac or "").lower())


def _to_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return list(value.values())
    return [value]


def _parse_computer(raw_id: str, raw: dict[str, Any]) -> OcsComputer:
    hw = raw.get("hardware") or raw
    comp = OcsComputer(
        id=str(raw.get("id") or raw_id),
        hostname=str(hw.get("name") or hw.get("NAME") or ""),
        os=str(hw.get("osname") or hw.get("OSNAME") or ""),
        last_inventory=str(hw.get("lastdate") or hw.get("LASTDATE") or ""),
    )

    default_ip = hw.get("ipaddr") or hw.get("IPADDR")
    if default_ip:
        comp.ips.append(str(default_ip))

    for net in _as_list(raw.get("networks")):
        if not isinstance(net, dict):
            continue
        ip = net.get("ipaddress") or net.get("IPADDRESS")
        mac = net.get("macaddr") or net.get("MACADDR")
        if ip and str(ip) not in comp.ips:
            comp.ips.append(str(ip))
        if mac:
            comp.macs.append(norm_mac(str(mac)))

    free_values: list[float] = []
    for drive in _as_list(raw.get("drives")):
        if not isinstance(drive, dict):
            continue
        free_mb = _to_float(drive.get("free") or drive.get("FREE"))
        if free_mb is not None and free_mb >= 0:
            free_values.append(free_mb / 1024)  # OCS informa em MB
    if free_values:
        comp.free_gb = round(min(free_values), 1)
    return comp


class OcsClient:
    def __init__(self, cfg: dict[str, Any]):
        self.base_url = str(cfg["base_url"]).rstrip("/")
        self.auth = (cfg.get("username", ""), cfg.get("password", ""))
        self.verify = bool(cfg.get("verify_tls", False))
        self.timeout = float(cfg.get("timeout_s", 8))

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        try:
            async with httpx.AsyncClient(
                auth=self.auth, verify=self.verify, timeout=self.timeout
            ) as client:
                resp = await client.get(f"{self.base_url}{path}", params=params)
                resp.raise_for_status()
                return resp.json()
        except httpx.HTTPStatusError as exc:
            raise OcsError(f"OCS respondeu HTTP {exc.response.status_code}") from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise OcsError(f"Falha ao consultar OCS: {exc.__class__.__name__}") from exc

    async def computers(self) -> list[OcsComputer]:
        data = await self._get(
            "/computers", {"include[]": ["networks", "drives"], "limit": 2000}
        )
        if isinstance(data, dict):
            data = data.get("computers", data)
        items: list[tuple[str, Any]] = (
            list(data.items())
            if isinstance(data, dict)
            else [(str(i), v) for i, v in enumerate(_as_list(data))]
        )
        return [
            _parse_computer(key, value)
            for key, value in items
            if isinstance(value, dict)
        ]

    async def ping(self) -> bool:
        await self._get("/computers", {"limit": 1})
        return True
