"""Parser de listas de IP: único, faixa no último octeto ou faixa completa."""

from __future__ import annotations

import ipaddress
import re

MAX_HOSTS = 1024

_SINGLE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")
_SHORT_RANGE = re.compile(r"^(\d{1,3}\.\d{1,3}\.\d{1,3})\.(\d{1,3})-(\d{1,3})$")
_FULL_RANGE = re.compile(r"^(\d{1,3}(?:\.\d{1,3}){3})-(\d{1,3}(?:\.\d{1,3}){3})$")


def parse_ip_list(text: str) -> list[str]:
    """Aceita separadores por linha, vírgula, ponto-e-vírgula ou espaço.

    Exemplos: ``10.0.0.5``, ``10.0.0.1-21``, ``10.0.0.1-10.0.0.21``.
    """
    result: list[str] = []
    seen: set[str] = set()

    def add(ip: str) -> None:
        if ip not in seen and len(result) < MAX_HOSTS:
            seen.add(ip)
            result.append(ip)

    for token in re.split(r"[\s,;]+", text.strip()):
        if not token:
            continue
        try:
            if _SINGLE.match(token):
                add(str(ipaddress.IPv4Address(token)))
            elif (m := _SHORT_RANGE.match(token)):
                prefix, start, end = m.group(1), int(m.group(2)), int(m.group(3))
                for last in range(start, min(end, 255) + 1):
                    add(str(ipaddress.IPv4Address(f"{prefix}.{last}")))
            elif (m := _FULL_RANGE.match(token)):
                start_ip = int(ipaddress.IPv4Address(m.group(1)))
                end_ip = int(ipaddress.IPv4Address(m.group(2)))
                for value in range(start_ip, min(end_ip, start_ip + MAX_HOSTS) + 1):
                    add(str(ipaddress.IPv4Address(value)))
        except ValueError:
            continue  # token inválido é ignorado
    return result
