(() => {
  const $ = (id) => document.getElementById(id);
  const SVG_NS = "http://www.w3.org/2000/svg";
  let timer = null;

  function esc(value) {
    const div = document.createElement("div");
    div.textContent = value ?? "";
    return div.innerHTML;
  }

  async function loadHealth() {
    const pill = $("ocs-status");
    try {
      const data = await (await fetch("/api/health")).json();
      if (!data.ocs.enabled) {
        pill.textContent = "OCS: desligado";
        pill.className = "pill";
      } else if (data.ocs.ok) {
        pill.textContent = "OCS: conectado";
        pill.className = "pill ok";
      } else {
        pill.textContent = "OCS: indisponível";
        pill.className = "pill bad";
        pill.title = data.ocs.error || "";
      }
    } catch {
      pill.textContent = "OCS: ?";
      pill.className = "pill bad";
    }
  }

  function drawPlant(hosts) {
    const svg = $("plant");
    svg.replaceChildren();
    const perRow = 11;
    const w = 44, h = 36, gapX = 8, gapY = 14;
    const rows = Math.ceil(hosts.length / perRow);
    const startX = (600 - (perRow * (w + gapX) - gapX)) / 2;
    svg.setAttribute("viewBox", `0 0 600 ${Math.max(120, rows * (h + gapY) + 30)}`);

    hosts.forEach((host, i) => {
      const x = startX + (i % perRow) * (w + gapX);
      const y = 20 + Math.floor(i / perRow) * (h + gapY);
      const rect = document.createElementNS(SVG_NS, "rect");
      rect.setAttribute("x", x); rect.setAttribute("y", y);
      rect.setAttribute("width", w); rect.setAttribute("height", h);
      rect.setAttribute("rx", 5);
      rect.setAttribute(
        "class", `seat${host.online ? " on" : ""}${host.low_disk ? " low" : ""}`
      );
      const title = document.createElementNS(SVG_NS, "title");
      title.textContent = `${host.ip} - ${host.online ? "online" : "offline"}` +
        (host.hostname ? ` - ${host.hostname}` : "");
      rect.appendChild(title);
      svg.appendChild(rect);

      const label = document.createElementNS(SVG_NS, "text");
      label.setAttribute("x", x + w / 2); label.setAttribute("y", y + h / 2 + 3);
      label.setAttribute("class", "seat-label");
      label.textContent = host.ip.split(".").pop();
      svg.appendChild(label);
    });
  }

  function render(data) {
    $("c-total").textContent = data.summary.total;
    $("c-online").textContent = data.summary.online;
    $("c-offline").textContent = data.summary.offline;
    $("c-low").textContent = data.summary.low_disk;

    const err = $("error");
    err.hidden = !data.ocs_error;
    err.textContent = data.ocs_error
      ? `Inventário OCS indisponível (${data.ocs_error}). Exibindo apenas ping.`
      : "";

    drawPlant(data.hosts);
    $("rows").innerHTML = data.hosts.map((h) => `
      <tr>
        <td>${esc(h.ip)}</td>
        <td class="${h.online ? "on" : "off"}">${h.online ? "Online" : "Offline"}</td>
        <td>${h.latency_ms != null ? h.latency_ms + " ms" : "-"}</td>
        <td>${esc(h.hostname) || "-"}</td>
        <td>${esc(h.os) || "-"}</td>
        <td class="${h.low_disk ? "low" : ""}">${h.free_gb != null ? h.free_gb : "-"}</td>
      </tr>`).join("");
  }

  async function scan() {
    const btn = $("refresh");
    btn.disabled = true;
    btn.textContent = "Varrendo...";
    try {
      const resp = await fetch(`/api/sala/${encodeURIComponent($("room").value)}/scan`);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      render(await resp.json());
    } catch (e) {
      const err = $("error");
      err.hidden = false;
      err.textContent = `Falha na varredura: ${e.message}`;
    } finally {
      btn.disabled = false;
      btn.textContent = "Varrer agora";
    }
  }

  $("refresh").addEventListener("click", scan);
  $("room").addEventListener("change", scan);
  $("auto").addEventListener("change", (ev) => {
    clearInterval(timer);
    if (ev.target.checked) timer = setInterval(scan, 30000);
  });

  loadHealth();
  scan();
})();
