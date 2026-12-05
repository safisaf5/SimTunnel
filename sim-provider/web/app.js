"use strict";
const P = (() => {
  const esc = s => (s == null ? "" : String(s)).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  async function api(path, opts) {
    const res = await fetch(path, opts);
    if (!res.ok) { let d = res.statusText; try { d = (await res.json()).detail || d; } catch (e) {} throw new Error(d); }
    return res.headers.get("content-type", "").includes("json") ? res.json() : res.text();
  }
  function toast(m, e) { const t = document.getElementById("toast"); t.textContent = m; t.className = "toast show" + (e ? " err" : ""); setTimeout(() => t.className = "toast", 3000); }

  async function refresh() {
    const sel = document.getElementById("reader");
    try {
      const { readers } = await api("/api/readers");
      sel.innerHTML = readers.length ? readers.map(r => `<option>${esc(r)}</option>`).join("") : `<option value="">aucun lecteur</option>`;
      loadCard();
    } catch (e) { sel.innerHTML = `<option value="">${esc(e.message)}</option>`; document.getElementById("cardInfo").innerHTML = ""; }
  }
  async function loadCard() {
    const el = document.getElementById("cardInfo");
    const reader = document.getElementById("reader").value;
    if (!reader) { el.innerHTML = ""; return; }
    try {
      const c = await api("/api/card?reader=" + encodeURIComponent(reader));
      el.innerHTML =
        `<div class="k">Carte</div><div class="v">${c.present ? "présente ✓" : "absente"}</div>` +
        (c.atr ? `<div class="k">ATR</div><div class="v mono">${esc(c.atr)}</div>` : "") +
        (c.iccid ? `<div class="k">ICCID</div><div class="v mono">${esc(c.iccid)}</div>` : "") +
        (c.error ? `<div class="v" style="color:var(--err)">${esc(c.error)}</div>` : "");
    } catch (e) { el.innerHTML = `<div class="v" style="color:var(--err)">${esc(e.message)}</div>`; }
  }
  async function start() {
    try {
      await api("/api/share/start", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reader: document.getElementById("reader").value, port: parseInt(document.getElementById("port").value || "7000", 10) }) });
      toast("Partage démarré"); status();
    } catch (e) { toast(e.message, true); }
  }
  async function stop() { try { await api("/api/share/stop", { method: "POST" }); toast("Partage arrêté"); status(); } catch (e) { toast(e.message, true); } }
  async function status() {
    const s = await api("/api/share");
    const pill = document.getElementById("sharePill");
    pill.textContent = s.sharing ? "actif" : "arrêté"; pill.className = "pill" + (s.sharing ? " on" : "");
    document.getElementById("btnStart").disabled = s.sharing;
    document.getElementById("btnStop").disabled = !s.sharing;
    document.getElementById("shareMeta").textContent = s.sharing
      ? `Lecteur ${s.reader} · port ${s.port} · PID ${s.pid}` : "";
  }
  function logs() {
    const out = document.getElementById("log");
    try {
      const ev = new EventSource("/api/logs/stream");
      ev.onmessage = m => { try { const e = JSON.parse(m.data); const d = document.createElement("div");
        d.textContent = `[${new Date(e.ts * 1000).toLocaleTimeString()}] ${e.message}`; out.appendChild(d);
        while (out.childNodes.length > 500) out.removeChild(out.firstChild); out.scrollTop = out.scrollHeight; } catch (x) {} };
    } catch (e) {}
  }
  function init() {
    document.getElementById("reader").addEventListener("change", loadCard);
    refresh(); status(); logs();
    setInterval(status, 5000);
  }
  return { init, refresh, start, stop };
})();
document.addEventListener("DOMContentLoaded", P.init);
