const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const short = h => h ? h.slice(0, 8) + "..." + h.slice(-6) : "Not Available";
let selected = null, lastAlert = null, files = [], editing = null;

async function api(url, method = "GET", body) {
  const r = await fetch(url, {method, headers: {"Content-Type": "application/json"}, body: body ? JSON.stringify(body) : undefined});
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.error || "Request failed");
  return d;
}
function toast(title, msg, sev) {
  const t = document.createElement("div");
  t.className = "toast " + sev;
  t.innerHTML = "<b>" + esc(title) + "</b><div>" + esc(msg) + "</div>";
  $("#toasts").appendChild(t);
  setTimeout(() => t.remove(), 6000);
}
async function act(fn) { try { await fn(); await refresh(); } catch (e) { toast("Error", e.message, "high"); } }

function render(s) {
  $("#sTotal").textContent = s.stats.total; $("#sSafe").textContent = s.stats.safe;
  $("#sMod").textContent = s.stats.modified; $("#sDel").textContent = s.stats.deleted;
  $("#sAlert").textContent = s.stats.alerts;
  $("#monPill").className = "pill " + (s.monitoring ? "on" : "");
  $("#monText").textContent = s.monitoring ? "Live Monitoring: ACTIVE" : "Live Monitoring: STOPPED";
  $("#folder").textContent = s.folder;
  files = s.files;
  $("#noFiles").style.display = files.length ? "none" : "block";
  $("#fileBody").innerHTML = files.map(f => `<tr class="row ${f.name === selected ? "sel" : ""}" data-name="${esc(f.name)}">
    <td>${esc(f.name)}</td><td class="hash">${esc(short(f.status === "deleted" ? null : f.current_hash))}</td>
    <td><span class="badge b-${f.status}">${f.status.toUpperCase()}</span></td><td>${esc(f.last_checked)}</td>
    <td>${f.status === "deleted"
      ? `<button class="btn sm" data-act="forget" data-name="${esc(f.name)}">Remove</button>`
      : `<button class="btn sm" data-act="edit" data-name="${esc(f.name)}">Edit</button>
         <button class="btn sm" data-act="del" data-name="${esc(f.name)}">Delete</button>` +
         (f.status === "modified" ? `<button class="btn sm" data-act="trust" data-name="${esc(f.name)}">Trust</button>` : "")}</td></tr>`).join("");
  renderDetails();
  $("#alertList").innerHTML = s.alerts.map(a => `<div class="item ${a.severity} ${a.acknowledged ? "ack" : ""}">
    <b>${esc(a.title)} <small>[${a.severity.toUpperCase()}]</small></b>${esc(a.message)}<br><small>${esc(a.ts)}</small></div>`).join("")
    || '<div class="empty">No alerts yet.</div>';
  $("#eventList").innerHTML = s.events.map(e => `<div class="item ${e.event_type === "DELETED" ? "high" : e.event_type === "MODIFIED" ? "medium" : ""}">
    <b>${esc(e.event_type)} &middot; ${esc(e.file_name)}</b><small>${esc(e.ts)} &mdash; ${esc(e.details)}</small></div>`).join("")
    || '<div class="empty">No activity yet.</div>';
  const ids = s.alerts.map(a => a.id);
  if (ids.length) {
    const max = Math.max(...ids);
    if (lastAlert !== null) s.alerts.filter(a => a.id > lastAlert).reverse().forEach(a => toast(a.title, a.message, a.severity));
    lastAlert = max;
  } else if (lastAlert === null) lastAlert = 0;
}
function renderDetails() {
  const f = files.find(x => x.name === selected);
  if (!f) { $("#details").innerHTML = '<div class="empty">Click a file row to see its hashes.</div>'; return; }
  const d = (l, v) => `<div class="det"><label>${l}</label><div>${esc(v ?? "Not Available")}</div></div>`;
  $("#details").innerHTML = d("File", f.name) + d("Path", f.path) + d("Size", f.size + " bytes") + d("Status", f.status.toUpperCase()) +
    d("Original (trusted baseline) SHA-256", f.baseline_hash) +
    d("Current SHA-256", f.status === "deleted" ? null : f.current_hash) + d("Last checked", f.last_checked);
}
async function refresh() { try { render(await api("/api/state")); } catch (e) { $("#monText").textContent = "Server not reachable"; } }

$("#fileBody").addEventListener("click", e => {
  const b = e.target.closest("button"), tr = e.target.closest("tr");
  if (!tr) return;
  const name = tr.dataset.name;
  if (!b) { selected = name; renderDetails(); document.querySelectorAll("tr.row").forEach(r => r.classList.toggle("sel", r.dataset.name === name)); return; }
  const a = b.dataset.act;
  if (a === "edit") openEditor(name);
  if (a === "del" && confirm("Delete " + name + " from disk?")) act(() => api("/api/files/" + encodeURIComponent(name), "DELETE"));
  if (a === "forget") act(() => api("/api/files/" + encodeURIComponent(name), "DELETE"));
  if (a === "trust") act(() => api("/api/baseline", "POST", {name}));
});
$("#bStart").onclick = () => act(() => api("/api/monitor/start", "POST"));
$("#bStop").onclick = () => act(() => api("/api/monitor/stop", "POST"));
$("#bScan").onclick = () => act(async () => { await api("/api/scan", "POST"); toast("Scan complete", "Manual integrity scan finished.", "low"); });
$("#bBase").onclick = () => confirm("Accept ALL current changes as the new trusted baseline?") && act(() => api("/api/baseline", "POST", {}));
$("#bClear").onclick = () => act(() => api("/api/alerts/clear", "POST"));
$("#bNew").onclick = () => openEditor(null);
$("#mCancel").onclick = () => $("#modal").classList.remove("show");

async function openEditor(name) {
  editing = name;
  $("#mTitle").textContent = name ? "Edit: " + name : "Create new file";
  $("#mName").value = name || ""; $("#mName").disabled = !!name; $("#mContent").value = "";
  if (name) { try { $("#mContent").value = (await api("/api/files/" + encodeURIComponent(name))).content; } catch (e) { return toast("Error", e.message, "high"); } }
  $("#modal").classList.add("show");
}
$("#mSave").onclick = () => act(async () => {
  const content = $("#mContent").value;
  if (editing) await api("/api/files/" + encodeURIComponent(editing), "PUT", {content});
  else await api("/api/files", "POST", {name: $("#mName").value.trim(), content});
  $("#modal").classList.remove("show");
});
refresh(); setInterval(refresh, 1500);
