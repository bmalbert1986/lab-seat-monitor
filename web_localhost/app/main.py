"""Lab Seat Monitor - painel web local (FastAPI)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .config import config_path, load_config, public_config
from .ip_utils import parse_ip_list
from .ocs_client import OcsClient, OcsComputer, OcsError
from .ping_scan import arp_table, ping_many

BASE_DIR = Path(__file__).resolve().parent.parent

app = FastAPI(title="Lab Seat Monitor", version="1.0.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def _find_room(cfg: dict[str, Any], room_id: str) -> dict[str, Any]:
    for room in cfg["rooms"]:
        if room["id"] == room_id:
            return room
    raise HTTPException(status_code=404, detail="Sala não encontrada")


def _index_ocs(computers: list[OcsComputer]):
    by_ip: dict[str, OcsComputer] = {}
    by_mac: dict[str, OcsComputer] = {}
    for comp in computers:
        for ip in comp.ips:
            by_ip.setdefault(ip, comp)
        for mac in comp.macs:
            by_mac.setdefault(mac, comp)
    return by_ip, by_mac


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    cfg = load_config()
    return templates.TemplateResponse(
        request,
        "index.html",
        {"rooms": cfg["rooms"], "disk_warn_gb": cfg["disk_warn_gb"]},
    )


@app.get("/config", response_class=HTMLResponse)
async def config_page(request: Request):
    cfg = load_config()
    return templates.TemplateResponse(
        request,
        "config.html",
        {"cfg": cfg, "config_file": str(config_path())},
    )


@app.get("/api/health")
async def health():
    cfg = load_config()
    ocs_status: dict[str, Any] = {"enabled": cfg["ocs"]["enabled"], "ok": None}
    if cfg["ocs"]["enabled"]:
        try:
            ocs_status["ok"] = await OcsClient(cfg["ocs"]).ping()
        except OcsError as exc:
            ocs_status.update(ok=False, error=str(exc))
    return {"app": "ok", "config": str(config_path()), "ocs": ocs_status}


@app.get("/api/config")
async def get_config():
    return public_config(load_config())


@app.get("/api/salas")
async def list_rooms():
    cfg = load_config()
    return [
        {**room, "total": len(parse_ip_list(room["ips"]))} for room in cfg["rooms"]
    ]


@app.get("/api/ocs/computers")
async def ocs_computers():
    cfg = load_config()
    if not cfg["ocs"]["enabled"]:
        raise HTTPException(status_code=503, detail="OCS desabilitado na config")
    try:
        computers = await OcsClient(cfg["ocs"]).computers()
    except OcsError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return [c.to_dict() for c in computers]


@app.get("/api/sala/{room_id}/scan")
async def scan_room(room_id: str):
    cfg = load_config()
    room = _find_room(cfg, room_id)
    ips = parse_ip_list(room["ips"])

    ping_cfg = cfg["ping"]
    pings = await ping_many(ips, ping_cfg["timeout_ms"], ping_cfg["concurrency"])
    arp = await arp_table()

    ocs_error: str | None = None
    by_ip: dict[str, OcsComputer] = {}
    by_mac: dict[str, OcsComputer] = {}
    if cfg["ocs"]["enabled"]:
        try:
            by_ip, by_mac = _index_ocs(await OcsClient(cfg["ocs"]).computers())
        except OcsError as exc:
            ocs_error = str(exc)

    warn_gb = float(cfg["disk_warn_gb"])
    hosts = []
    for res in pings:
        comp = by_ip.get(res.ip)
        if comp is None:  # fallback por MAC (tabela ARP)
            comp = by_mac.get(arp.get(res.ip, ""))
        free_gb = comp.free_gb if comp else None
        hosts.append(
            {
                "ip": res.ip,
                "online": res.online,
                "latency_ms": res.latency_ms,
                "hostname": comp.hostname if comp else None,
                "os": comp.os if comp else None,
                "free_gb": free_gb,
                "low_disk": free_gb is not None and free_gb < warn_gb,
                "in_inventory": comp is not None,
            }
        )

    return {
        "room": {"id": room["id"], "name": room["name"]},
        "summary": {
            "total": len(hosts),
            "online": sum(h["online"] for h in hosts),
            "offline": sum(not h["online"] for h in hosts),
            "low_disk": sum(h["low_disk"] for h in hosts),
        },
        "ocs_error": ocs_error,
        "disk_warn_gb": warn_gb,
        "hosts": hosts,
    }
