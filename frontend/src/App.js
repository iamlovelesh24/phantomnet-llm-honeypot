const $ = (id) => document.getElementById(id);
const state = { events: [], totalEvents: 0, socket: null, reconnectTimer: null };
const activityLabels = {
  port_scan: "Port scan", host_discovery: "Host discovery", file_discovery: "File discovery",
  service_enumeration: "Service enumeration", credential_probing: "Credential probing",
  secret_key_discovery: "Secret key discovery", ransomware_activity: "Ransomware activity"
};
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
  "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
}[char]));
const shortSession = (value) => value.length > 17 ? value.slice(0, 8) + "…" + value.slice(-5) : value;
function render() {
  const events = state.events;
  $("metric-events").textContent = state.totalEvents;
  $("metric-high").textContent = events.filter(e => ["high","critical"].includes(String(e.risk_level).toLowerCase())).length;
  $("metric-sessions").textContent = new Set(events.map(e => e.session_id)).size;
  $("event-count").textContent = `${events.length} events shown`;
  $("events-body").innerHTML = events.length ? events.map(event => {
    const risk = String(event.risk_level || "unknown").toLowerCase();
    const time = event.timestamp ? new Date(event.timestamp).toLocaleTimeString([], {hour:"2-digit",minute:"2-digit",second:"2-digit",timeZone:"UTC"}) : "—";
    const behavior = event.metadata?.behavior || {};
    return `<tr><td>${escapeHtml(time)}</td><td>${escapeHtml(activityLabels[event.action] || event.action || event.event_type)}</td><td title="${escapeHtml(event.session_id)}">${escapeHtml(shortSession(event.session_id || ""))}</td><td><span class="risk risk-${escapeHtml(risk)}">${escapeHtml(risk)}</span></td><td>${escapeHtml(event.risk_score ?? "—")}</td><td>${escapeHtml(behavior.skill_level || "—")}</td><td>${escapeHtml(behavior.likely_objective || "—")}</td></tr>`;
  }).join("") : '<tr><td colspan="7" class="empty">No telemetry yet. Record a synthetic demo event above.</td></tr>';
}
async function loadSnapshot() {
  const [healthResponse, eventsResponse] = await Promise.all([fetch("/api/health"), fetch("/api/events?limit=100")]);
  if (!healthResponse.ok || !eventsResponse.ok) throw new Error("Dashboard API is unavailable");
  const health = await healthResponse.json(), payload = await eventsResponse.json();
  state.events = payload.events || [];
  state.totalEvents = health.event_count ?? state.events.length;
  $("metric-status").textContent = health.status === "ready" ? "READY" : "CHECK";
  $("metric-database").textContent = health.database || "SQLite";
  render();
}
function connectLive() {
  if (state.socket && [WebSocket.OPEN, WebSocket.CONNECTING].includes(state.socket.readyState)) return;
  const scheme = location.protocol === "https:" ? "wss:" : "ws:";
  const socket = new WebSocket(`${scheme}//${location.hostname}:8766/ws`);
  state.socket = socket;
  socket.addEventListener("open", () => {
    $("connection-dot").parentElement.classList.add("online");
    $("connection-label").textContent = "Live connection";
  });
  socket.addEventListener("message", (message) => {
    try {
      const packet = JSON.parse(message.data);
      if (packet.type === "snapshot") state.events = packet.events || [];
      if (packet.type === "event") {
        const isNew = !state.events.some(e => e.event_id === packet.event.event_id);
        state.events = [packet.event, ...state.events.filter(e => e.event_id !== packet.event.event_id)].slice(0, 100);
        if (isNew) state.totalEvents += 1;
      }
      render();
    } catch (error) { console.warn("Ignored malformed telemetry message", error); }
  });
  socket.addEventListener("close", () => {
    $("connection-dot").parentElement.classList.remove("online");
    $("connection-label").textContent = "Reconnecting…";
    clearTimeout(state.reconnectTimer);
    state.reconnectTimer = setTimeout(connectLive, 2500);
  });
  socket.addEventListener("error", () => socket.close());
}
$("event-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = $("submit-event"), message = $("form-message");
  button.disabled = true; message.classList.remove("error"); message.textContent = "Recording synthetic event…";
  try {
    const response = await fetch("/api/demo/event", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({
      activity:$("activity").value, session_id:$("session-id").value.trim(), action:$("action").value.trim()
    })});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not record event");
    message.textContent = `Recorded ${result.event.risk_level} risk event · ${result.event.event_id.slice(0,8)}`;
    await loadSnapshot();
  } catch (error) { message.classList.add("error"); message.textContent = error.message; }
  finally { button.disabled = false; }
});
$("refresh").addEventListener("click", () => loadSnapshot().catch(error => {
  $("form-message").classList.add("error"); $("form-message").textContent = error.message;
}));
$("session-id").value = `demo-${crypto.randomUUID().slice(0,8)}`;
loadSnapshot().then(connectLive).catch(error => {
  $("metric-status").textContent = "OFFLINE"; $("connection-label").textContent = "API unavailable";
  $("form-message").classList.add("error"); $("form-message").textContent = error.message;
});
