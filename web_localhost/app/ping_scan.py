"""Ping paralelo usando o utilitário `ping` do sistema (sem privilégios extras)."""

from __future__ import annotations

import asyncio
import platform
import re
from dataclasses import dataclass

_IS_WINDOWS = platform.system().lower() == "windows"
_LATENCY = re.compile(r"[=<]\s*(\d+(?:[.,]\d+)?)\s*ms", re.IGNORECASE)
_TTL = re.compile(r"ttl[=:]", re.IGNORECASE)


@dataclass
class PingResult:
    ip: str
    online: bool
    latency_ms: float | None = None


def _command(ip: str, timeout_ms: int) -> list[str]:
    if _IS_WINDOWS:
        return ["ping", "-n", "1", "-w", str(timeout_ms), ip]
    return ["ping", "-c", "1", "-W", str(max(1, round(timeout_ms / 1000))), ip]


async def ping_one(ip: str, timeout_ms: int, sem: asyncio.Semaphore) -> PingResult:
    async with sem:
        try:
            proc = await asyncio.create_subprocess_exec(
                *_command(ip, timeout_ms),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
            out, _ = await asyncio.wait_for(
                proc.communicate(), timeout=timeout_ms / 1000 + 3
            )
        except (asyncio.TimeoutError, OSError):
            return PingResult(ip, False)

    text = out.decode(errors="ignore")
    # "TTL=" só aparece em resposta real (evita falso positivo do Windows
    # com "Host de destino inacessível", que também retorna código 0).
    online = proc.returncode == 0 and bool(_TTL.search(text))
    latency = None
    if online:
        m = _LATENCY.search(text)
        if m:
            latency = float(m.group(1).replace(",", "."))
        elif "<" in text:
            latency = 1.0
    return PingResult(ip, online, latency)


async def ping_many(
    ips: list[str], timeout_ms: int = 800, concurrency: int = 64
) -> list[PingResult]:
    sem = asyncio.Semaphore(max(1, concurrency))
    return await asyncio.gather(*(ping_one(ip, timeout_ms, sem) for ip in ips))


_ARP_LINE = re.compile(
    r"(\d{1,3}(?:\.\d{1,3}){3})\s+([0-9a-f]{2}(?:[-:][0-9a-f]{2}){5})", re.IGNORECASE
)


async def arp_table() -> dict[str, str]:
    """Mapa IP -> MAC (normalizado, só hex) a partir de `arp -a`."""
    try:
        proc = await asyncio.create_subprocess_exec(
            "arp", "-a",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=5)
    except (asyncio.TimeoutError, OSError):
        return {}
    table: dict[str, str] = {}
    for ip, mac in _ARP_LINE.findall(out.decode(errors="ignore")):
        table[ip] = re.sub(r"[^0-9a-f]", "", mac.lower())
    return table
