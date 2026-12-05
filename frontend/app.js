"use strict";

const App = (() => {
  let TOKEN = localStorage.getItem("simtunnel_token") || "";
  let TRUSTED = false;
  let PROFILES = null;

  // ---- client API ----
  async function api(path, opts = {}) {
    const headers = Object.assign({ "Content-Type": "application/json" }, opts.headers || {});
    if (TOKEN) headers["Authorization"] = "Bearer " + TOKEN;
    const res = await fetch(path, Object.assign({}, opts, { headers }));
    if (res.status === 401) {
      const t = prompt("Accès hors Tailscale : entrez le jeton d'API");
      if (t) { TOKEN = t.trim(); localStorage.setItem("simtunnel_token", TOKEN); return api(path, opts); }
    }
    if (!res.ok) {
      let detail = res.statusText;
      try { detail = (await res.json()).detail || detail; } catch (e) {}
      throw new Error(detail);
    }
    const ct = res.headers.get("content-type") || "";
    return ct.includes("json") ? res.json() : res.text();
  }

  function toast(msg, isErr) {
    const t = document.getElementById("toast");
    t.textContent = msg; t.className = "toast show" + (isErr ? " err" : "");
    setTimeout(() => { t.className = "toast"; }, 3200);
  }
  const esc = s => (s == null ? "" : String(s)).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  const kv = (k, v) => `<div class="kv"><div class="k">${esc(k)}</div><div class="v">${esc(v ?? "—")}</div></div>`;

  // ---- navigation ----
  function initTabs() {
    document.querySelectorAll("#nav button").forEach(btn => {
      btn.onclick = () => {
        document.querySelectorAll("#nav button").forEach(b => b.classList.remove("active"));
        document.querySelectorAll("main section").forEach(s => s.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
        onTab(btn.dataset.tab);
      };
    });
  }
  function onTab(tab) {
    const fns = { modem: loadModem, profils: loadProfiles, sms: loadSMS, appels: loadCalls,
                  sims: loadSims, tunnel: loadTunnel, at: loadPorts };
    if (fns[tab]) fns[tab]();
  }

  // ---- modem ----
  async function loadModem() {
    const g = document.getElementById("modemGrid");
    try {
      const m = await api("/api/modem");
      g.innerHTML = [
        kv("Fabricant", m.manufacturer), kv("Modèle", m.model), kv("Révision", m.revision),
        kv("IMEI", m.imei), kv("État", m.state), kv("Alimentation", m.power_state),
        kv("Signal", m.signal_quality != null ? m.signal_quality + " %" : "—"),
        kv("Techno", Array.isArray(m.access_tech) ? m.access_tech.join(", ") : m.access_tech),
        kv("Opérateur", m.operator_name), kv("Enregistrement", m.registration),
        kv("ICCID", m.sim && m.sim.iccid), kv("IMSI", m.sim && m.sim.imsi),
      ].join("");
      setPills(m);
    } catch (e) { g.innerHTML = `<em style="color:var(--err)">${esc(e.message)}</em>`; setPills(null, e.message); }
  }
  function setPills(m, err) {
    const p = document.getElementById("statusPills");
    if (err || !m) { p.innerHTML = `<span class="pill err">modem indisponible</span>`; return; }
    const reg = (m.registration || "").toLowerCase();
    const regOk = reg.includes("home") || reg.includes("roaming");
    p.innerHTML =
      `<span class="pill ${regOk ? "ok" : "warn"}">${esc(m.registration || "—")}</span>` +
      `<span class="pill"><b>${esc(m.operator_name || "?")}</b></span>` +
      `<span class="pill">signal <b>${m.signal_quality != null ? m.signal_quality + "%" : "?"}</b></span>`;
  }

  // ---- profils ----
  async function loadProfiles() {
    if (!PROFILES) PROFILES = await api("/api/profiles");
    const sp = document.getElementById("selProfile"), sa = document.getElementById("selAdapter");
    sp.innerHTML = PROFILES.modems.map(m =>
      `<option value="${m.key}">${esc(m.label)}</option>`).join("");
    sa.innerHTML = PROFILES.adapters.map(a =>
      `<option value="${a.key}">${esc(a.label)}</option>`).join("");
    sp.value = PROFILES.selected.profile || "";
    sa.value = PROFILES.selected.adapter || "";
    const showInfo = () => {
      const m = PROFILES.modems.find(x => x.key === sp.value) || {};
      const a = PROFILES.adapters.find(x => x.key === sa.value) || {};
      const clk = m.modem_clk_hz ? (m.modem_clk_hz / 1e6).toFixed(3) + " MHz" : "À MESURER";
      document.getElementById("profileInfo").innerHTML =
        `<span class="badge ${m.status}">${esc(m.status)}</span> Horloge SIM : <b>${clk}</b> · ` +
        `SMS ${m.caps_sms ? "✓" : "✗"} · USSD ${m.caps_ussd ? "✓" : "✗"} · Voix ${m.caps_voice ? "✓" : "✗"}<br>${esc(m.notes || "")}`;
      document.getElementById("adapterInfo").innerHTML =
        `Format ${esc(a.form_factor)} · expose ${esc((a.exposes || []).join(", "))} · diode ${esc(a.diode)}<br>${esc(a.notes || "")}`;
    };
    sp.onchange = showInfo; sa.onchange = showInfo; showInfo();
  }
  async function saveProfile() {
    try {
      await api("/api/profiles/select", { method: "POST", body: JSON.stringify({
        profile: document.getElementById("selProfile").value,
        adapter: document.getElementById("selAdapter").value }) });
      toast("Profil enregistré");
    } catch (e) { toast(e.message, true); }
  }

  // ---- SMS ----
  async function loadSMS() {
    const el = document.getElementById("smsList");
    try {
      const { messages } = await api("/api/sms");
      el.innerHTML = messages.length ? messages.map(s =>
        `<tr><td class="mono">${esc(s.number)}</td><td>${esc(s.text)}</td>
         <td style="color:var(--muted)">${esc(s.timestamp || s.state || "")}</td>
         <td><button class="btn danger" style="margin:0;padding:4px 10px" onclick="App.delSMS('${s.id}')">✕</button></td></tr>`
      ).join("") : `<tr><td style="color:var(--muted)">Aucun SMS.</td></tr>`;
    } catch (e) { el.innerHTML = `<tr><td style="color:var(--err)">${esc(e.message)}</td></tr>`; }
  }
  async function sendSMS() {
    try {
      await api("/api/sms", { method: "POST", body: JSON.stringify({
        number: document.getElementById("smsNumber").value,
        text: document.getElementById("smsText").value }) });
      toast("SMS envoyé"); document.getElementById("smsText").value = ""; loadSMS();
    } catch (e) { toast(e.message, true); }
  }
  async function delSMS(id) {
    try { await api("/api/sms/" + id, { method: "DELETE" }); loadSMS(); }
    catch (e) { toast(e.message, true); }
  }

  // ---- USSD ----
  async function ussd(action) {
    const out = document.getElementById("ussdOut");
    const val = document.getElementById("ussdInput").value.trim();
    try {
      let r;
      if (action === "initiate") r = await api("/api/ussd/initiate", { method: "POST", body: JSON.stringify({ code: val }) });
      else if (action === "respond") r = await api("/api/ussd/respond", { method: "POST", body: JSON.stringify({ reply: val }) });
      else r = await api("/api/ussd/cancel", { method: "POST" });
      out.textContent = r.response || r.raw || JSON.stringify(r, null, 2);
    } catch (e) { out.textContent = e.message; }
  }

  // ---- appels ----
  async function dial() {
    try {
      const r = await api("/api/calls", { method: "POST", body: JSON.stringify({ number: document.getElementById("callNumber").value }) });
      toast("Appel lancé" + (r.audio_note ? " — " + r.audio_note : "")); loadCalls();
    } catch (e) { toast(e.message, true); }
  }
  async function loadCalls() {
    const el = document.getElementById("callList");
    try {
      const { calls } = await api("/api/calls");
      el.innerHTML = calls.length ? calls.map(c =>
        `<tr><td class="mono">${esc(c.number)}</td><td>${esc(c.direction || "")}</td><td>${esc(c.state || "")}</td>
         <td><button class="btn secondary" style="margin:0;padding:4px 10px" onclick="App.answer('${c.id}')">Décrocher</button>
             <button class="btn danger" style="margin:0;padding:4px 10px" onclick="App.hangup('${c.id}')">Raccrocher</button></td></tr>`
      ).join("") : `<tr><td style="color:var(--muted)">Aucun appel.</td></tr>`;
    } catch (e) { el.innerHTML = `<tr><td style="color:var(--err)">${esc(e.message)}</td></tr>`; }
  }
  async function hangup(id) { try { await api(`/api/calls/${id}/hangup`, { method: "POST" }); loadCalls(); } catch (e) { toast(e.message, true); } }
  async function answer(id) { try { await api(`/api/calls/${id}/answer`, { method: "POST" }); loadCalls(); } catch (e) { toast(e.message, true); } }

  // ---- SIM distantes ----
  async function loadSims() {
    const el = document.getElementById("simList");
    const { sims } = await api("/api/sims");
    el.innerHTML = sims.length ? sims.map(s =>
      `<tr><td><b>${esc(s.name)}</b><br><span class="mono" style="color:var(--muted)">${esc(s.host)}:${esc(s.port)}</span></td>
       <td class="mono">${esc(s.iccid || "")}</td><td>${esc(s.note || "")}</td>
       <td><button class="btn secondary" style="margin:0;padding:4px 10px" onclick="App.checkSim('${s.id}')">Tester</button>
           <button class="btn danger" style="margin:0;padding:4px 10px" onclick="App.delSim('${s.id}')">✕</button></td></tr>`
    ).join("") : `<tr><td style="color:var(--muted)">Aucune SIM enregistrée.</td></tr>`;
    fillTunnelSims(sims);
  }
  async function addSim() {
    try {
      await api("/api/sims", { method: "POST", body: JSON.stringify({
        name: document.getElementById("simName").value, host: document.getElementById("simHost").value,
        port: parseInt(document.getElementById("simPort").value || "7000", 10),
        iccid: document.getElementById("simIccid").value, note: document.getElementById("simNote").value }) });
      toast("SIM ajoutée"); ["simName","simHost","simIccid","simNote"].forEach(i => document.getElementById(i).value = ""); loadSims();
    } catch (e) { toast(e.message, true); }
  }
  async function delSim(id) { try { await api("/api/sims/" + id, { method: "DELETE" }); loadSims(); } catch (e) { toast(e.message, true); } }
  async function checkSim(id) {
    try { const r = await api(`/api/sims/${id}/check`, { method: "POST" });
      toast(r.reachable ? "Provider joignable ✓" : "Injoignable : " + (r.error || ""), !r.reachable); }
    catch (e) { toast(e.message, true); }
  }
  function fillTunnelSims(sims) {
    const sel = document.getElementById("tunnelSim");
    sel.innerHTML = `<option value="">(aucune / configurée côté serveur)</option>` +
      sims.map(s => `<option value="${s.id}">${esc(s.name)} — ${esc(s.host)}</option>`).join("");
  }

  // ---- tunnel ----
  async function loadTunnel() {
    const g = document.getElementById("tunnelGrid");
    const t = await api("/api/tunnel");
    g.innerHTML = [
      kv("État", t.running ? "en marche" : "arrêté"),
      kv("PID", t.pid), kv("Uptime", t.uptime_s ? Math.round(t.uptime_s) + " s" : "—"),
      kv("Commande", t.command || "(non configurée)"),
    ].join("");
    document.getElementById("btnTunStart").disabled = t.running;
    document.getElementById("btnTunStop").disabled = !t.running;
    if (!document.getElementById("tunnelSim").options.length) { const { sims } = await api("/api/sims"); fillTunnelSims(sims); }
  }
  async function tunnel(action) {
    try {
      if (action === "start") await api("/api/tunnel/start", { method: "POST", body: JSON.stringify({ sim_id: document.getElementById("tunnelSim").value || null }) });
      else await api("/api/tunnel/stop", { method: "POST" });
      loadTunnel();
    } catch (e) { toast(e.message, true); }
  }

  // ---- console AT ----
  async function loadPorts() {
    const sel = document.getElementById("atPort");
    try {
      const { ports, default: def } = await api("/api/modem/ports");
      sel.innerHTML = ports.length ? ports.map(p => `<option>${esc(p)}</option>`).join("") : `<option value="">aucun</option>`;
      if (def) sel.value = def;
    } catch (e) { sel.innerHTML = `<option value="">—</option>`; }
  }
  async function runAT() {
    const out = document.getElementById("atOut");
    try {
      const r = await api("/api/modem/at", { method: "POST", body: JSON.stringify({
        command: document.getElementById("atCmd").value, port: document.getElementById("atPort").value || null }) });
      out.textContent = r.response || "(réponse vide)";
    } catch (e) { out.textContent = e.message; }
  }
  function quickAT(cmd) { document.getElementById("atCmd").value = cmd; runAT(); }

  // ---- logs SSE ----
  function startLogs() {
    const out = document.getElementById("logOut");
    try {
      const ev = new EventSource("/api/logs/stream");
      ev.onmessage = m => {
        try {
          const e = JSON.parse(m.data);
          const time = new Date(e.ts * 1000).toLocaleTimeString();
          const line = document.createElement("div");
          if (e.kind === "tunnel") line.className = "log-tunnel";
          line.textContent = `[${time}] ${e.message}`;
          out.appendChild(line);
          while (out.childNodes.length > 800) out.removeChild(out.firstChild);
          out.scrollTop = out.scrollHeight;
        } catch (err) {}
      };
      ev.onerror = () => { /* reconnexion auto par le navigateur */ };
    } catch (e) {}
  }

  async function init() {
    initTabs();
    try {
      const h = await api("/api/health");
      TRUSTED = !!h.trusted_client;
      document.getElementById("pillConn")?.remove();
    } catch (e) {}
    loadModem();
    startLogs();
    setInterval(() => { if (document.getElementById("tab-modem").classList.contains("active")) loadModem(); }, 15000);
  }

  return { init, loadModem, loadProfiles, saveProfile, loadSMS, sendSMS, delSMS,
           ussd, dial, loadCalls, hangup, answer, loadSims, addSim, delSim, checkSim,
           loadTunnel, tunnel, loadPorts, runAT, quickAT };
})();

document.addEventListener("DOMContentLoaded", App.init);
