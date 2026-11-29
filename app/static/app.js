/* CampusFest Bengaluru Growth Center SPA — Interactive + Data-Grounded */
const state = {
  data: null,
  sessionId: localStorage.getItem("cf_session_id") || `sess-${Math.random().toString(36).slice(2, 10)}`,
  activeTab: "overview",
  overviewSort: { key: "strategy_rank", dir: "asc" },
  histSort: { key: "campaign_id", dir: "asc" },
  aiBusy: false,
  lastAiPrompt: "",
};
localStorage.setItem("cf_session_id", state.sessionId);

const fmtINR = (n) => (n === null || n === undefined ? "—" : `Rs ${Number(n).toLocaleString("en-IN")}`);
const fmtNum = (n) => (n === null || n === undefined ? "—" : Number(n).toLocaleString("en-IN"));
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function signalClass(sig) {
  const s = (sig || "").toLowerCase();
  if (s.includes("scale")) return "tag-scale";
  if (s.includes("stop")) return "tag-stop";
  if (s.includes("pause")) return "tag-paused";
  return "tag-change";
}

function showToast(message, kind = "info") {
  const container = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = `toast toast-${kind}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => { el.remove(); }, 3400);
}

function renderMarkdownLite(txt) {
  let html = esc(txt)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*([^*]+)\*/g, "<em>$1</em>")
    .replace(/`([^`]+)`/g, "<code>$1</code>");
  const lines = html.split("\n");
  const out = [];
  let inList = false;
  for (const line of lines) {
    if (line.trim().startsWith("- ")) {
      if (!inList) { out.push("<ul>"); inList = true; }
      out.push(`<li>${line.trim().slice(2)}</li>`);
    } else {
      if (inList) { out.push("</ul>"); inList = false; }
      if (line.trim()) out.push(`<p>${line}</p>`);
    }
  }
  if (inList) out.push("</ul>");
  return out.join("");
}

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  let data = {};
  try {
    data = await res.json();
  } catch {
    data = {};
  }
  if (!res.ok) throw new Error(data.error || `Request failed (HTTP ${res.status})`);
  return data;
}

async function runAction(fn, successMsg = null) {
  try {
    const out = await fn();
    if (successMsg) showToast(successMsg, "success");
    return out;
  } catch (err) {
    showToast(err.message || "Unexpected error", "error");
    return null;
  }
}

function bindChartTooltips(root) {
  const tip = document.getElementById("chart-tooltip");
  root.querySelectorAll("[data-tip]").forEach((el) => {
    el.style.cursor = "pointer";
    el.addEventListener("mouseenter", (e) => {
      tip.innerHTML = el.getAttribute("data-tip");
      tip.classList.remove("hidden");
      tip.style.left = `${Math.min(window.innerWidth - 275, e.clientX + 12)}px`;
      tip.style.top = `${Math.max(10, e.clientY - 34)}px`;
    });
    el.addEventListener("mousemove", (e) => {
      tip.style.left = `${Math.min(window.innerWidth - 275, e.clientX + 12)}px`;
      tip.style.top = `${Math.max(10, e.clientY - 34)}px`;
    });
    el.addEventListener("mouseleave", () => {
      tip.classList.add("hidden");
    });
  });
}

function downloadCsv(filename, headers, rows) {
  const escapeCell = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const csv = [headers.map(escapeCell).join(","), ...rows.map((r) => r.map(escapeCell).join(","))].join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
  showToast(`Exported ${filename}`, "success");
}

function sortRows(rows, sortState) {
  const { key, dir } = sortState;
  const mul = dir === "asc" ? 1 : -1;
  return [...rows].sort((a, b) => {
    const va = a[key] ?? -Infinity;
    const vb = b[key] ?? -Infinity;
    if (typeof va === "number" && typeof vb === "number") return (va - vb) * mul;
    return String(va).localeCompare(String(vb)) * mul;
  });
}

async function loadDashboard(cutoff = null) {
  const url = cutoff ? `/api/dashboard?cutoff_date=${encodeURIComponent(cutoff)}` : "/api/dashboard";
  state.data = await api(url);
  renderAll();
}

function renderAll() {
  if (!state.data) return;
  renderOverview();
  renderDiagnose();
  renderManageCampaigns();
  renderTasks();
  renderHistorical();
}

function renderOverview() {
  const { live } = state.data;
  const s = live.summary;
  const cfg = live.config;

  const cards = [
    { label: "Verified Visitors (Live)", val: fmtNum(s.total_visitors), sub: `Attributed: ${fmtNum(s.attributed_visitors)} · Walk-in: ${fmtNum(s.walkin_visitors)}` },
    { label: "Projected End-of-Cycle", val: fmtNum(s.projected_total_visitors), sub: `Base: ${fmtNum(s.base_visitor_target)} (${s.projected_achievement_pct}%) · Stretch: ${fmtNum(s.stretch_visitor_target)}` },
    { label: "Completed Registrations", val: fmtNum(s.total_registrations), sub: `Confirmed: ${fmtNum(s.total_confirmed)} · Show-up: ${s.blended_show_up_pct}%` },
    { label: "Net Spend vs Approved", val: fmtINR(s.total_spend_inr), sub: `Cap: ${fmtINR(s.approved_budget_inr)} (${s.budget_util_pct}% used)` },
    { label: "Attributed CPA / CPR", val: fmtINR(s.attributed_cpa_inr), sub: `CPR: ${fmtINR(s.blended_cpr_inr)} · Overall CPA: ${fmtINR(s.overall_cpa_inr)}` },
    { label: "Execution Tasks", val: `${s.open_tasks} Open`, sub: `${s.done_tasks} Done · ${live.campaigns.length} Campaigns` },
  ];
  document.getElementById("live-kpi-cards").innerHTML = cards.map((c) => `
    <div class="kpi-card">
      <div class="kpi-label">${esc(c.label)}</div>
      <div class="kpi-val">${esc(c.val)}</div>
      <div class="kpi-sub">${esc(c.sub)}</div>
    </div>
  `).join("");

  // Funnel SVG (Warm Gold + Emerald Palette)
  const stages = [
    { name: "Identified Leads", val: s.total_leads, color: "#78716C" },
    { name: "Completed Regs", val: s.total_registrations, color: "#C9A227" },
    { name: "Confirmed Status", val: s.total_confirmed, color: "#A87B1F" },
    { name: "Attributed Visitors", val: s.attributed_visitors, color: "#8C6516" },
    { name: "Total Visitors (+Walk-in)", val: s.total_visitors, color: "#047857" },
  ];
  const maxV = Math.max(...stages.map((x) => x.val), 1);
  const svgH = 205;
  const bars = stages.map((st, idx) => {
    const y = 10 + idx * 38;
    const w = Math.max(8, Math.round((st.val / maxV) * 280));
    const pct = idx === 0 ? "100%" : `${((st.val / Math.max(1, stages[0].val)) * 100).toFixed(1)}% of leads`;
    const tip = `<strong>${esc(st.name)}</strong><br/>Count: ${fmtNum(st.val)}<br/>Lead Conversion: ${pct}`;
    return `
      <g data-tip="${esc(tip)}">
        <text x="4" y="${y + 17}" font-size="11.5" font-weight="600" fill="#374151">${esc(st.name)}</text>
        <rect x="170" y="${y}" width="${w}" height="25" rx="6" fill="${st.color}" />
        <text x="${178 + w}" y="${y + 17}" font-size="11.5" font-weight="700" fill="#111827">${fmtNum(st.val)} (${pct})</text>
      </g>
    `;
  }).join("");
  const funnelBox = document.getElementById("live-funnel-chart");
  funnelBox.innerHTML = `<svg viewBox="0 0 600 ${svgH}" width="100%" height="${svgH}">${bars}</svg>`;
  bindChartTooltips(funnelBox);

  const l2r = s.total_leads ? ((s.total_registrations / s.total_leads) * 100).toFixed(1) : 0;
  document.getElementById("funnel-formulas-note").innerHTML = `
    <strong>KPI Formulas:</strong> Lead→Reg = ${l2r}% (${fmtNum(s.total_registrations)}/${fmtNum(s.total_leads)}) ·
    Reg→Show-up = ${s.blended_show_up_pct}% (${fmtNum(s.attributed_visitors)}/${fmtNum(s.total_registrations)}) ·
    Attributed CPA = ${fmtINR(s.attributed_cpa_inr)}.
  `;

  // Target Pacing SVG
  const tBars = [
    { name: "Current Live", val: s.total_visitors, color: "#78716C" },
    { name: "Projected EOY", val: s.projected_total_visitors, color: "#A87B1F" },
    { name: "Base Target", val: s.base_visitor_target, color: "#047857" },
    { name: "Stretch Target", val: s.stretch_visitor_target, color: "#0F766E" },
    { name: "Venue 2-Day Cap", val: Number(cfg.venue_unique_cap || 4000), color: "#BE123C" },
  ];
  const maxT = Math.max(...tBars.map((x) => x.val), 1);
  const tSvg = tBars.map((b, i) => {
    const y = 10 + i * 38;
    const w = Math.max(8, Math.round((b.val / maxT) * 305));
    const tip = `<strong>${esc(b.name)}</strong><br/>Visitors: ${fmtNum(b.val)}`;
    return `
      <g data-tip="${esc(tip)}">
        <text x="4" y="${y + 17}" font-size="11.5" font-weight="600" fill="#374151">${esc(b.name)}</text>
        <rect x="135" y="${y}" width="${w}" height="24" rx="6" fill="${b.color}" />
        <text x="${143 + w}" y="${y + 17}" font-size="11.5" font-weight="700" fill="#111827">${fmtNum(b.val)}</text>
      </g>
    `;
  }).join("");
  const targetBox = document.getElementById("target-pacing-chart");
  targetBox.innerHTML = `<svg viewBox="0 0 560 205" width="100%" height="205">${tSvg}</svg>`;
  bindChartTooltips(targetBox);

  const capPct = ((s.projected_total_visitors / Number(cfg.venue_unique_cap || 4000)) * 100).toFixed(1);
  const gapBase = s.projected_total_visitors - s.base_visitor_target;
  document.getElementById("capacity-check-box").innerHTML = `
    <strong>Capacity Check:</strong> Projected outcome is <strong>${fmtNum(s.projected_total_visitors)}</strong> visitors
    (${gapBase >= 0 ? `+${fmtNum(gapBase)} above` : `${fmtNum(Math.abs(gapBase))} short of`} Base Target ${fmtNum(s.base_visitor_target)}),
    at <strong>${capPct}%</strong> of ${fmtNum(cfg.venue_unique_cap)} unique capacity (daily cap: ${fmtNum(cfg.venue_daily_cap)}).
  `;

  // Filter + Sort Overview Table
  const q = (document.getElementById("overview-search").value || "").toLowerCase().trim();
  const sigFilter = document.getElementById("overview-signal-filter").value;
  let camps = live.campaigns.filter((c) => {
    const matchQ = !q || c.id.toLowerCase().includes(q) || c.name.toLowerCase().includes(q) || c.owner.toLowerCase().includes(q);
    const matchSig = sigFilter === "all" || c.auto_signal === sigFilter;
    return matchQ && matchSig;
  });
  camps = sortRows(camps, state.overviewSort);
  document.getElementById("overview-count-label").textContent = `Showing ${camps.length} of ${live.campaigns.length} campaigns`;

  const sortIcon = (k) => state.overviewSort.key === k ? (state.overviewSort.dir === "asc" ? " ↑" : " ↓") : "";
  const rows = camps.map((c) => `
    <tr>
      <td><strong>${esc(c.id)}</strong></td>
      <td>${esc(c.name)}</td>
      <td>${esc(c.owner)}</td>
      <td><span class="tag ${signalClass(c.auto_signal)}">${esc(c.auto_signal)}</span></td>
      <td>${fmtINR(c.actual_spend_inr)} / ${fmtINR(c.budget_inr)}</td>
      <td>${fmtNum(c.actual_registrations)}</td>
      <td><strong>${fmtNum(c.actual_visitors)}</strong> / ${fmtNum(c.target_visitors)}</td>
      <td>${c.show_up_pct}%</td>
      <td><strong>${fmtINR(c.cpa_inr)}</strong></td>
      <td>${c.opt_out_pct}%</td>
      <td>${fmtNum(c.projected_visitors)}</td>
    </tr>
  `).join("");
  document.getElementById("overview-campaign-table").innerHTML = `
    <thead><tr>
      <th class="sortable" data-sort="id">ID${sortIcon("id")}</th>
      <th class="sortable" data-sort="name">Campaign${sortIcon("name")}</th>
      <th>Owner</th>
      <th>Signal</th>
      <th class="sortable" data-sort="actual_spend_inr">Spend / Budget${sortIcon("actual_spend_inr")}</th>
      <th class="sortable" data-sort="actual_registrations">Regs${sortIcon("actual_registrations")}</th>
      <th class="sortable" data-sort="actual_visitors">Visitors / Target${sortIcon("actual_visitors")}</th>
      <th class="sortable" data-sort="show_up_pct">Show-Up${sortIcon("show_up_pct")}</th>
      <th class="sortable" data-sort="cpa_inr">CPA${sortIcon("cpa_inr")}</th>
      <th class="sortable" data-sort="opt_out_pct">Opt-Out${sortIcon("opt_out_pct")}</th>
      <th class="sortable" data-sort="projected_visitors">Projected${sortIcon("projected_visitors")}</th>
    </tr></thead>
    <tbody>${rows || '<tr><td colspan="11">No campaigns match current search/filter.</td></tr>'}</tbody>
  `;
}

function renderDiagnose() {
  const camps = state.data.live.campaigns;
  const valid = camps.filter((c) => c.cpa_inr !== null);
  const maxCpa = Math.max(400, ...valid.map((c) => c.cpa_inr * 1.12));
  const W = 540, H = 245, padL = 46, padB = 30, padT = 18, padR = 24;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const xMap = (cpa) => padL + (cpa / maxCpa) * plotW;
  const yMap = (su) => padT + ((100 - su) / 65) * plotH;

  const dots = valid.map((c) => {
    const cx = xMap(c.cpa_inr);
    const cy = Math.max(padT + 8, Math.min(padT + plotH - 8, yMap(c.show_up_pct)));
    const col = c.auto_signal === "Scale" ? "#047857" : c.auto_signal === "Stop" ? "#BE123C" : "#B45309";
    const tip = `<strong>${esc(c.id)}: ${esc(c.name)}</strong><br/>CPA: ${fmtINR(c.cpa_inr)} | Show-Up: ${c.show_up_pct}%<br/>Signal: ${esc(c.auto_signal)} (${esc(c.signal_reason)})`;
    return `
      <g data-tip="${esc(tip)}">
        <circle cx="${cx}" cy="${cy}" r="9" fill="${col}" opacity="0.9" stroke="#111827" stroke-width="1.2" />
        <text x="${cx + 12}" y="${cy + 4}" font-size="10.5" font-weight="700" fill="#111827">${esc(c.id)} (Rs ${Math.round(c.cpa_inr)}, ${c.show_up_pct}%)</text>
      </g>
    `;
  }).join("");

  const xThresh = xMap(240);
  const yThresh = yMap(75);
  const diagBox = document.getElementById("diag-scatter-chart");
  diagBox.innerHTML = `
    <svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}">
      <line x1="${padL}" y1="${padT + plotH}" x2="${W - padR}" y2="${padT + plotH}" stroke="#D1D5DB" />
      <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + plotH}" stroke="#D1D5DB" />
      <line x1="${xThresh}" y1="${padT}" x2="${xThresh}" y2="${padT + plotH}" stroke="#BE123C" stroke-dasharray="4,3" />
      <line x1="${padL}" y1="${yThresh}" x2="${W - padR}" y2="${yThresh}" stroke="#A87B1F" stroke-dasharray="4,3" />
      <text x="${xThresh + 4}" y="${padT + 11}" font-size="9.5" fill="#BE123C" font-weight="600">Stop CPA (Rs 240)</text>
      <text x="${padL + 5}" y="${yThresh - 5}" font-size="9.5" fill="#8C6516" font-weight="600">75% Show-Up Target</text>
      ${dots}
      <text x="${W / 2}" y="${H - 5}" font-size="10.5" text-anchor="middle" fill="#6B7280">CPA (INR) →</text>
      <text x="12" y="${H / 2}" font-size="10.5" text-anchor="middle" fill="#6B7280" transform="rotate(-90 12 ${H / 2})">Show-Up %</text>
    </svg>
  `;
  bindChartTooltips(diagBox);

  const fromSel = document.getElementById("sim-from");
  const toSel = document.getElementById("sim-to");
  const prevFrom = fromSel.value || (camps.find((c) => c.auto_signal === "Stop")?.id || camps[camps.length - 1]?.id);
  const prevTo = toSel.value || (camps.find((c) => c.auto_signal === "Scale")?.id || camps[0]?.id);
  const optsHtml = camps.map((c) => `<option value="${esc(c.id)}">${esc(c.id)} — ${esc(c.name.slice(0, 26))} (${fmtINR(c.cpa_inr)})</option>`).join("");
  fromSel.innerHTML = optsHtml;
  toSel.innerHTML = optsHtml;
  if (camps.some((c) => c.id === prevFrom)) fromSel.value = prevFrom;
  if (camps.some((c) => c.id === prevTo)) toSel.value = prevTo;
  updateSimulatorOutput();

  document.getElementById("decision-cards").innerHTML = camps.map((c) => `
    <div class="dec-card">
      <div>
        <h4>
          <span>${esc(c.id)}: ${esc(c.name.slice(0, 28))}</span>
          <span class="tag ${signalClass(c.auto_signal)}">${esc(c.auto_signal)}</span>
        </h4>
        <p><strong>Diagnosis:</strong> ${esc(c.signal_reason)}</p>
        <p><strong>RICE:</strong> ${c.rice_score} · <strong>Show-up:</strong> ${c.show_up_pct}% · <strong>CPA:</strong> ${fmtINR(c.cpa_inr)}</p>
        <p><strong>Scale:</strong> ${esc(c.scale_threshold)}</p>
        <p><strong>Stop:</strong> ${esc(c.stop_threshold)}</p>
      </div>
      <div class="dec-card-foot">
        <button type="button" class="btn-xs btn-outline btn-draft-from-card" data-cid="${esc(c.id)}">Draft AI Task →</button>
      </div>
    </div>
  `).join("");
}

function updateSimulatorOutput() {
  if (!state.data) return;
  const camps = state.data.live.campaigns;
  const fromId = document.getElementById("sim-from").value;
  const toId = document.getElementById("sim-to").value;
  const amt = Number(document.getElementById("sim-amount").value);
  document.getElementById("sim-amt-label").textContent = fmtINR(amt);

  const fc = camps.find((c) => c.id === fromId);
  const tc = camps.find((c) => c.id === toId);
  if (!fc || !tc || fc.id === tc.id) {
    document.getElementById("sim-output").innerHTML = "Select two different campaigns to simulate budget reallocation.";
    return;
  }
  const loss = fc.cpa_inr ? Math.round(amt / fc.cpa_inr) : 0;
  const gain = tc.cpa_inr ? Math.round(amt / tc.cpa_inr) : 0;
  const net = gain - loss;
  document.getElementById("sim-output").innerHTML = `
    Shifting <strong>${fmtINR(amt)}</strong> from <strong>${esc(fc.id)}</strong> (CPA ${fmtINR(fc.cpa_inr)}) to <strong>${esc(tc.id)}</strong> (CPA ${fmtINR(tc.cpa_inr)}):<br/>
    • Marginal visitors lost on ${esc(fc.id)}: <strong>-${loss}</strong><br/>
    • Marginal visitors gained on ${esc(tc.id)}: <strong>+${gain}</strong><br/>
    • <strong>Net Projected Lift: ${net >= 0 ? "+" : ""}${net} attendees</strong> on the exact same spend.
  `;
}

function renderManageCampaigns() {
  const all = state.data.live.campaigns;
  const q = (document.getElementById("manage-camp-search").value || "").toLowerCase().trim();
  const st = document.getElementById("manage-camp-status-filter").value;
  const camps = all.filter((c) => {
    const mq = !q || c.id.toLowerCase().includes(q) || c.name.toLowerCase().includes(q) || c.owner.toLowerCase().includes(q);
    const ms = st === "all" || c.status === st;
    return mq && ms;
  });
  document.getElementById("manage-camp-count").textContent = `Showing ${camps.length} of ${all.length} campaigns`;

  const rows = camps.map((c) => `
    <tr data-cid="${esc(c.id)}">
      <td><strong>${esc(c.id)}</strong></td>
      <td><input type="text" class="edit-c-name" value="${esc(c.name)}" style="width:190px" aria-label="Campaign name" /></td>
      <td><input type="text" class="edit-c-owner" value="${esc(c.owner)}" style="width:98px" aria-label="Owner" /></td>
      <td>
        <select class="cell-select edit-c-status" aria-label="Status">
          ${["active", "paused", "stopped", "completed"].map((sOpt) => `<option value="${sOpt}" ${c.status === sOpt ? "selected" : ""}>${sOpt}</option>`).join("")}
        </select>
      </td>
      <td><input type="number" class="cell-input edit-c-budget" value="${c.budget_inr}" min="0" aria-label="Budget" /></td>
      <td><input type="number" class="cell-input edit-c-spend" value="${c.actual_spend_inr}" min="0" aria-label="Spend" /></td>
      <td><input type="number" class="cell-input edit-c-regs" value="${c.actual_registrations}" min="0" aria-label="Registrations" /></td>
      <td><input type="number" class="cell-input edit-c-vis" value="${c.actual_visitors}" min="0" aria-label="Visitors" /></td>
      <td><input type="number" class="cell-input edit-c-tvis" value="${c.target_visitors}" min="1" aria-label="Target visitors" /></td>
      <td><input type="text" class="cell-notes edit-c-notes" value="${esc(c.notes)}" aria-label="Notes" /></td>
      <td>${fmtINR(c.cpa_inr)}</td>
      <td>
        <button type="button" class="btn-xs btn-primary btn-save-camp">Save</button>
        <button type="button" class="btn-xs btn-danger btn-del-camp">Del</button>
      </td>
    </tr>
  `).join("");
  document.getElementById("manage-campaigns-table").innerHTML = `
    <thead><tr>
      <th>ID</th><th>Name</th><th>Owner</th><th>Status</th><th>Budget (INR)</th>
      <th>Actual Spend</th><th>Regs</th><th>Visitors</th><th>Target Vis</th><th>Notes</th><th>Live CPA</th><th>Actions</th>
    </tr></thead>
    <tbody>${rows || '<tr><td colspan="12">No campaigns match filter.</td></tr>'}</tbody>
  `;
}

function renderTasks() {
  const { campaigns, tasks, audit_log } = state.data.live;
  const cSel = document.getElementById("new-t-campaign");
  const curVal = cSel.value;
  cSel.innerHTML = `<option value="">General</option>` + campaigns.map((c) => `<option value="${esc(c.id)}">${esc(c.id)} — ${esc(c.name.slice(0, 26))}</option>`).join("");
  if (curVal) cSel.value = curVal;

  const q = (document.getElementById("task-search").value || "").toLowerCase().trim();
  const filterSt = document.getElementById("filter-task-status").value;
  const filterPr = document.getElementById("filter-task-priority").value;

  const filtered = tasks.filter((t) => {
    const mq = !q || t.title.toLowerCase().includes(q) || t.owner.toLowerCase().includes(q) || (t.campaign_id || "").toLowerCase().includes(q);
    const ms = filterSt === "all" || t.status === filterSt;
    const mp = filterPr === "all" || t.priority === filterPr;
    return mq && ms && mp;
  });
  document.getElementById("tasks-count-label").textContent = `Showing ${filtered.length} of ${tasks.length} tasks`;

  const rows = filtered.map((t) => `
    <tr data-tid="${t.id}">
      <td>#${t.id}</td>
      <td>
        <input type="text" class="edit-t-title" value="${esc(t.title)}" style="width:240px;font-weight:600" aria-label="Task title" />
        <div class="tiny-note">${esc(t.description)}</div>
      </td>
      <td>${esc(t.campaign_id || "General")}</td>
      <td><input type="text" class="edit-t-owner" value="${esc(t.owner)}" style="width:100px" aria-label="Task owner" /></td>
      <td>
        <select class="cell-select edit-t-prio" aria-label="Task priority">
          ${["high", "medium", "low"].map((p) => `<option value="${p}" ${t.priority === p ? "selected" : ""}>${p}</option>`).join("")}
        </select>
      </td>
      <td>
        <select class="cell-select edit-t-status" aria-label="Task status">
          ${["todo", "in_progress", "blocked", "done"].map((st) => `<option value="${st}" ${t.status === st ? "selected" : ""}>${st}</option>`).join("")}
        </select>
      </td>
      <td><input type="date" class="edit-t-deadline" value="${esc(t.deadline)}" aria-label="Task deadline" /></td>
      <td>${esc(t.created_by)}</td>
      <td>
        <button type="button" class="btn-xs btn-primary btn-save-task">Save</button>
        <button type="button" class="btn-xs btn-danger btn-del-task">Del</button>
      </td>
    </tr>
  `).join("");
  document.getElementById("tasks-table").innerHTML = `
    <thead><tr>
      <th>ID</th><th>Title &amp; Rationale</th><th>Campaign</th><th>Owner</th>
      <th>Priority</th><th>Status</th><th>Deadline</th><th>Source</th><th>Actions</th>
    </tr></thead>
    <tbody>${rows || '<tr><td colspan="9">No tasks match current filters.</td></tr>'}</tbody>
  `;

  document.getElementById("audit-log-list").innerHTML = audit_log.map((a) => `
    <div class="audit-item">
      <span><strong>[${esc(a.entity_type)}:${esc(a.entity_id)}]</strong> ${esc(a.action)} — ${esc(a.details_json)}</span>
      <span>${esc(a.created_at)}</span>
    </div>
  `).join("");
}

function renderHistorical() {
  const h = state.data.historical_2025;
  const diag = state.data.diagnostics;
  const ov = h.overall;
  const tgt = h.active_target;

  const cards = [
    { label: "Identified External People", val: fmtNum(ov.identified_external_people), sub: `Goal: ${fmtNum(tgt.identified_external_people_goal)} (Excludes 60 non-ext)` },
    { label: "External Registrations", val: fmtNum(ov.external_registrations), sub: `Goal: ${fmtNum(tgt.registration_goal)} · Confirmed: ${fmtNum(ov.confirmed_registrations)}` },
    { label: "Verified External Visitors", val: fmtNum(ov.unique_verified_external_visitors), sub: `Goal: ${fmtNum(tgt.unique_external_visitors_goal)} (${ov.attributed_verified_visitors} attr + ${ov.unattributed_walkin_visitors} walk-in)` },
    { label: "Net Spend (Debits - Credits)", val: fmtINR(ov.net_spend_inr), sub: `Gross: ${fmtINR(ov.gross_spend_inr)} · Credits: ${fmtINR(ov.credits_inr)}` },
    { label: "Attributed CPA / CPR", val: fmtINR(ov.cost_per_attributed_attendee_inr), sub: `CPR: ${fmtINR(ov.cost_per_registration_inr)} · Show-up: ${ov.reg_to_attendance_pct}%` },
    { label: "C01 Gate Friction", val: `${ov.gate_friction.unique_blocked_never_admitted} Blocked`, sub: `${ov.gate_friction.denied_events} denied + ${ov.gate_friction.pending_events} pending` },
  ];
  document.getElementById("hist-kpi-cards").innerHTML = cards.map((c) => `
    <div class="kpi-card"><div class="kpi-label">${esc(c.label)}</div><div class="kpi-val">${esc(c.val)}</div><div class="kpi-sub">${esc(c.sub)}</div></div>
  `).join("");

  const ts = h.daily_timeseries || [];
  const maxR = Math.max(1, ...ts.map((d) => d.registrations));
  const stepX = 520 / Math.max(1, ts.length);
  const bars = ts.map((d, i) => {
    const bh = Math.round((d.registrations / maxR) * 148);
    const tip = `<strong>${d.date}</strong><br/>Registrations: ${d.registrations}<br/>Net Spend: ${fmtINR(d.marketing_spend_inr)}`;
    return `<rect x="${30 + i * stepX}" y="${170 - bh}" width="${Math.max(2, stepX - 1)}" height="${bh}" fill="#A87B1F" opacity="0.88" data-tip="${esc(tip)}" />`;
  }).join("");
  const trendBox = document.getElementById("hist-trend-chart");
  trendBox.innerHTML = `
    <svg viewBox="0 0 560 195" width="100%" height="195">
      <line x1="28" y1="170" x2="552" y2="170" stroke="#D1D5DB" />
      ${bars}
      <text x="30" y="188" font-size="10" fill="#6B7280">${ts[0]?.date || ""}</text>
      <text x="485" y="188" font-size="10" fill="#6B7280">${ts[ts.length - 1]?.date || ""}</text>
    </svg>
  `;
  bindChartTooltips(trendBox);

  document.getElementById("hist-signals-box").innerHTML = `
    <table>
      <thead><tr><th>Engagement Signal</th><th>With Signal</th><th>Without</th><th>Lift</th><th>p-value</th></tr></thead>
      <tbody>
        ${diag.engagement_signal_tests.map((s) => `
          <tr>
            <td><strong>${esc(s.label)}</strong></td>
            <td>${s.show_up_with_pct}%</td>
            <td>${s.show_up_without_pct}%</td>
            <td><span class="tag ${s.statistically_significant ? "tag-scale" : "tag-paused"}">${s.lift_pp >= 0 ? "+" : ""}${s.lift_pp}pp</span></td>
            <td>${s.p_value.toExponential(2)}</td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;

  const sortedHist = sortRows(h.campaigns, state.histSort);
  const hIcon = (k) => state.histSort.key === k ? (state.histSort.dir === "asc" ? " ↑" : " ↓") : "";
  document.getElementById("hist-campaign-table").innerHTML = `
    <thead><tr>
      <th class="sortable" data-hsort="campaign_id">ID${hIcon("campaign_id")}</th>
      <th class="sortable" data-hsort="campaign_name">Campaign${hIcon("campaign_name")}</th>
      <th class="sortable" data-hsort="net_spend_inr">Net Spend${hIcon("net_spend_inr")}</th>
      <th class="sortable" data-hsort="identified_leads">Leads${hIcon("identified_leads")}</th>
      <th class="sortable" data-hsort="registrations">Regs${hIcon("registrations")}</th>
      <th class="sortable" data-hsort="confirmed">Confirmed${hIcon("confirmed")}</th>
      <th class="sortable" data-hsort="verified_visitors">Visitors${hIcon("verified_visitors")}</th>
      <th class="sortable" data-hsort="show_up_of_regs_pct">Show-Up${hIcon("show_up_of_regs_pct")}</th>
      <th class="sortable" data-hsort="cpr_inr">CPR${hIcon("cpr_inr")}</th>
      <th class="sortable" data-hsort="cpa_inr">CPA${hIcon("cpa_inr")}</th>
      <th class="sortable" data-hsort="opt_out_rate_pct">Opt-Out${hIcon("opt_out_rate_pct")}</th>
    </tr></thead>
    <tbody>
      ${sortedHist.map((c) => `
        <tr>
          <td><strong>${esc(c.campaign_id)}</strong></td>
          <td>${esc(c.campaign_name)}</td>
          <td>${fmtINR(c.net_spend_inr)}</td>
          <td>${fmtNum(c.identified_leads)}</td>
          <td>${fmtNum(c.registrations)}</td>
          <td>${fmtNum(c.confirmed)}</td>
          <td><strong>${fmtNum(c.verified_visitors)}</strong></td>
          <td>${c.show_up_of_regs_pct}%</td>
          <td>${fmtINR(c.cpr_inr)}</td>
          <td><strong>${fmtINR(c.cpa_inr)}</strong></td>
          <td>${c.opt_out_rate_pct}%</td>
        </tr>
      `).join("")}
    </tbody>
  `;
}

// AI Chat Handling (Idle, Loading, Error + Retry, History, Confirmation Gate)
function setAiBusy(busy) {
  state.aiBusy = busy;
  document.getElementById("btn-ai-send").disabled = busy;
  document.getElementById("ai-input").disabled = busy;
  document.querySelectorAll(".chip").forEach((c) => { c.disabled = busy; });
}

async function loadChatHistory() {
  const res = await api(`/api/ai/history?session_id=${encodeURIComponent(state.sessionId)}`);
  const box = document.getElementById("ai-messages");
  if (!res.messages.length) {
    box.innerHTML = `
      <div class="msg msg-assistant">
        <p><strong>AI Growth Analyst Ready</strong></p>
        <p>Grounded on live SQLite campaigns/tasks and the preserved 2025 <code>Attendee Dataset.xlsx</code>. Ask me to diagnose bottlenecks, compare campaigns, run what-if shifts, or create tasks (with confirmation).</p>
      </div>
    `;
  } else {
    box.innerHTML = res.messages.map((m) => {
      const warn = m.metadata?.gemini_warning ? `<div class="msg-warn">Note: ${esc(m.metadata.gemini_warning)}</div>` : "";
      return `
        <div class="msg msg-${m.role === "user" ? "user" : "assistant"}">
          ${m.role === "user" ? esc(m.content) : renderMarkdownLite(m.content) + warn}
        </div>
      `;
    }).join("");
  }
  renderPendingAction(res.pending_action);
  box.scrollTop = box.scrollHeight;
}

function renderPendingAction(pa) {
  const slot = document.getElementById("pending-action-slot");
  if (!pa) { slot.innerHTML = ""; return; }
  slot.innerHTML = `
    <div class="pending-card">
      <h4>Action Awaiting Your Confirmation</h4>
      <div>${esc(pa.summary)}</div>
      <div class="pending-btns">
        <button type="button" class="btn-xs btn-success" id="btn-confirm-pa">Confirm &amp; Execute</button>
        <button type="button" class="btn-xs btn-outline" id="btn-cancel-pa">Cancel</button>
      </div>
    </div>
  `;
  document.getElementById("btn-confirm-pa").onclick = () => resolvePending(pa.id, true);
  document.getElementById("btn-cancel-pa").onclick = () => resolvePending(pa.id, false);
}

async function resolvePending(actionId, confirm) {
  setAiBusy(true);
  await runAction(async () => {
    const res = await api("/api/ai/confirm", {
      method: "POST",
      body: JSON.stringify({ action_id: actionId, confirm }),
    });
    state.data.live = res.live;
    renderAll();
    await loadChatHistory();
  }, confirm ? "Confirmed and saved to Growth Center." : "Action cancelled.");
  setAiBusy(false);
}

async function sendAiMessage(text) {
  const clean = (text || "").trim();
  if (!clean) {
    showToast("Please enter a question for the AI Analyst.", "info");
    return;
  }
  if (state.aiBusy) return;

  state.lastAiPrompt = clean;
  setAiBusy(true);
  const box = document.getElementById("ai-messages");
  box.innerHTML += `<div class="msg msg-user">${esc(clean)}</div>`;
  const loadingEl = document.createElement("div");
  loadingEl.className = "msg msg-assistant";
  loadingEl.id = "ai-loading-bubble";
  loadingEl.innerHTML = `<div class="typing-dots"><span></span><span></span><span></span></div> <span class="tiny-note">Analyzing live SQLite &amp; 2025 data...</span>`;
  box.appendChild(loadingEl);
  box.scrollTop = box.scrollHeight;

  try {
    const key = document.getElementById("gemini-key-input").value.trim();
    const res = await api("/api/ai/chat", {
      method: "POST",
      body: JSON.stringify({ session_id: state.sessionId, message: clean, gemini_api_key: key }),
    });
    state.data.live = res.live;
    renderAll();
    await loadChatHistory();
    document.getElementById("ai-engine-badge").textContent =
      res.engine_mode === "gemini_plus_deterministic_grounding" ? "Gemini + Live Deterministic DB" : "Grounded: Live SQLite + 2025 Excel";
    if (res.gemini_warning) showToast(res.gemini_warning, "info");
  } catch (err) {
    loadingEl.remove();
    const errDiv = document.createElement("div");
    errDiv.className = "msg msg-error";
    errDiv.innerHTML = `<p><strong>Request failed:</strong> ${esc(err.message)}</p><button type="button" class="btn-xs btn-outline btn-retry-ai">Retry</button>`;
    errDiv.querySelector(".btn-retry-ai").onclick = () => {
      errDiv.remove();
      sendAiMessage(state.lastAiPrompt);
    };
    box.appendChild(errDiv);
    box.scrollTop = box.scrollHeight;
  } finally {
    setAiBusy(false);
  }
}

// Event Wiring
document.addEventListener("DOMContentLoaded", async () => {
  await runAction(async () => {
    await loadDashboard();
    await loadChatHistory();
  });

  // Tabs
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll(".tab").forEach((b) => { b.classList.remove("active"); b.setAttribute("aria-selected", "false"); });
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
      state.activeTab = btn.dataset.tab;
    };
  });

  // Header controls
  document.getElementById("btn-toggle-ai").onclick = () => {
    const grid = document.getElementById("main-grid");
    const collapsed = grid.classList.toggle("ai-collapsed");
    document.getElementById("btn-toggle-ai").setAttribute("aria-expanded", String(!collapsed));
  };
  document.getElementById("btn-refresh-all").onclick = () => runAction(() => loadDashboard(), "Dashboard refreshed.");
  document.getElementById("btn-reset-workspace").onclick = async () => {
    if (!confirm("Reset simulated 2026 campaigns & tasks back to initial seed? (2025 Excel data is never altered.)")) return;
    await runAction(async () => {
      await api("/api/workspace/reset", { method: "POST" });
      await loadDashboard();
    }, "Workspace reset to initial seed.");
  };

  // Overview search, filter, sort, export
  document.getElementById("overview-search").oninput = renderOverview;
  document.getElementById("overview-signal-filter").onchange = renderOverview;
  document.getElementById("overview-campaign-table").onclick = (e) => {
    const th = e.target.closest("th.sortable");
    if (!th) return;
    const k = th.dataset.sort;
    state.overviewSort = { key: k, dir: state.overviewSort.key === k && state.overviewSort.dir === "asc" ? "desc" : "asc" };
    renderOverview();
  };
  document.getElementById("btn-export-overview").onclick = () => {
    const camps = state.data?.live?.campaigns || [];
    downloadCsv(
      "campusfest_2026_campaigns.csv",
      ["ID", "Name", "Owner", "Status", "Signal", "Budget_INR", "Spend_INR", "Regs", "Visitors", "Target_Visitors", "ShowUp_Pct", "CPA_INR"],
      camps.map((c) => [c.id, c.name, c.owner, c.status, c.auto_signal, c.budget_inr, c.actual_spend_inr, c.actual_registrations, c.actual_visitors, c.target_visitors, c.show_up_pct, c.cpa_inr ?? ""])
    );
  };

  // Diagnose simulator & card actions
  document.getElementById("sim-from").onchange = updateSimulatorOutput;
  document.getElementById("sim-to").onchange = updateSimulatorOutput;
  document.getElementById("sim-amount").oninput = updateSimulatorOutput;
  document.getElementById("btn-apply-sim").onclick = async () => {
    const fromId = document.getElementById("sim-from").value;
    const toId = document.getElementById("sim-to").value;
    const amt = Number(document.getElementById("sim-amount").value);
    if (fromId === toId) { showToast("Pick two different campaigns to shift budget.", "error"); return; }
    const fc = state.data.live.campaigns.find((c) => c.id === fromId);
    const tc = state.data.live.campaigns.find((c) => c.id === toId);
    await runAction(async () => {
      await api(`/api/campaigns/${fromId}`, { method: "PATCH", body: JSON.stringify({ budget_inr: Math.max(0, fc.budget_inr - amt) }) });
      await api(`/api/campaigns/${toId}`, { method: "PATCH", body: JSON.stringify({ budget_inr: tc.budget_inr + amt }) });
      await loadDashboard();
    }, `Moved ${fmtINR(amt)} from ${fromId} to ${toId}.`);
  };
  document.getElementById("btn-ask-ai-sim").onclick = () => {
    const fromId = document.getElementById("sim-from").value;
    const toId = document.getElementById("sim-to").value;
    const amt = Number(document.getElementById("sim-amount").value);
    sendAiMessage(`Shift Rs ${amt} from ${fromId} to ${toId} and execute it`);
  };
  document.getElementById("decision-cards").onclick = (e) => {
    const btn = e.target.closest(".btn-draft-from-card");
    if (!btn) return;
    sendAiMessage(`Create a task for ${btn.dataset.cid} based on its current signal`);
  };

  // Manage Campaigns CRUD + filters
  document.getElementById("manage-camp-search").oninput = renderManageCampaigns;
  document.getElementById("manage-camp-status-filter").onchange = renderManageCampaigns;
  document.getElementById("create-campaign-form").onsubmit = async (e) => {
    e.preventDefault();
    const btn = document.getElementById("btn-create-camp");
    btn.disabled = true;
    await runAction(async () => {
      await api("/api/campaigns", {
        method: "POST",
        body: JSON.stringify({
          name: document.getElementById("new-c-name").value.trim(),
          channel: document.getElementById("new-c-channel").value,
          owner: document.getElementById("new-c-owner").value.trim(),
          budget_inr: Number(document.getElementById("new-c-budget").value),
          target_visitors: Number(document.getElementById("new-c-target-vis").value),
        }),
      });
      e.target.reset();
      await loadDashboard();
    }, "Campaign created and persisted.");
    btn.disabled = false;
  };

  document.getElementById("manage-campaigns-table").onclick = async (e) => {
    const tr = e.target.closest("tr");
    if (!tr) return;
    const cid = tr.dataset.cid;
    if (e.target.classList.contains("btn-save-camp")) {
      e.target.disabled = true;
      await runAction(async () => {
        await api(`/api/campaigns/${cid}`, {
          method: "PATCH",
          body: JSON.stringify({
            name: tr.querySelector(".edit-c-name").value.trim(),
            owner: tr.querySelector(".edit-c-owner").value.trim(),
            status: tr.querySelector(".edit-c-status").value,
            budget_inr: Number(tr.querySelector(".edit-c-budget").value),
            actual_spend_inr: Number(tr.querySelector(".edit-c-spend").value),
            actual_registrations: Number(tr.querySelector(".edit-c-regs").value),
            actual_visitors: Number(tr.querySelector(".edit-c-vis").value),
            target_visitors: Number(tr.querySelector(".edit-c-tvis").value),
            notes: tr.querySelector(".edit-c-notes").value,
          }),
        });
        await loadDashboard();
      }, `Saved changes to ${cid}.`);
      e.target.disabled = false;
    } else if (e.target.classList.contains("btn-del-camp")) {
      if (!confirm(`Delete campaign ${cid}?`)) return;
      await runAction(async () => {
        await api(`/api/campaigns/${cid}`, { method: "DELETE" });
        await loadDashboard();
      }, `Deleted campaign ${cid}.`);
    }
  };

  // Tasks CRUD + filters + export
  document.getElementById("create-task-form").onsubmit = async (e) => {
    e.preventDefault();
    const btn = document.getElementById("btn-create-task");
    btn.disabled = true;
    await runAction(async () => {
      await api("/api/tasks", {
        method: "POST",
        body: JSON.stringify({
          title: document.getElementById("new-t-title").value.trim(),
          campaign_id: document.getElementById("new-t-campaign").value || null,
          owner: document.getElementById("new-t-owner").value.trim(),
          priority: document.getElementById("new-t-priority").value,
          deadline: document.getElementById("new-t-deadline").value,
        }),
      });
      document.getElementById("new-t-title").value = "";
      await loadDashboard();
    }, "Task created.");
    btn.disabled = false;
  };

  document.getElementById("tasks-table").onclick = async (e) => {
    const tr = e.target.closest("tr");
    if (!tr) return;
    const tid = tr.dataset.tid;
    if (e.target.classList.contains("btn-save-task")) {
      e.target.disabled = true;
      await runAction(async () => {
        await api(`/api/tasks/${tid}`, {
          method: "PATCH",
          body: JSON.stringify({
            title: tr.querySelector(".edit-t-title").value.trim(),
            owner: tr.querySelector(".edit-t-owner").value.trim(),
            priority: tr.querySelector(".edit-t-prio").value,
            status: tr.querySelector(".edit-t-status").value,
            deadline: tr.querySelector(".edit-t-deadline").value,
          }),
        });
        await loadDashboard();
      }, `Task #${tid} updated.`);
      e.target.disabled = false;
    } else if (e.target.classList.contains("btn-del-task")) {
      await runAction(async () => {
        await api(`/api/tasks/${tid}`, { method: "DELETE" });
        await loadDashboard();
      }, `Task #${tid} deleted.`);
    }
  };
  document.getElementById("task-search").oninput = renderTasks;
  document.getElementById("filter-task-status").onchange = renderTasks;
  document.getElementById("filter-task-priority").onchange = renderTasks;
  document.getElementById("btn-clear-task-filters").onclick = () => {
    document.getElementById("task-search").value = "";
    document.getElementById("filter-task-status").value = "all";
    document.getElementById("filter-task-priority").value = "all";
    renderTasks();
  };
  document.getElementById("btn-export-tasks").onclick = () => {
    const tasks = state.data?.live?.tasks || [];
    downloadCsv(
      "campusfest_tasks.csv",
      ["ID", "Campaign", "Title", "Owner", "Priority", "Status", "Deadline", "Created_By"],
      tasks.map((t) => [t.id, t.campaign_id || "General", t.title, t.owner, t.priority, t.status, t.deadline, t.created_by])
    );
  };

  // Targets modal
  document.getElementById("btn-edit-targets").onclick = () => {
    const cfg = state.data.live.config;
    document.getElementById("cfg-base-target").value = cfg.base_visitor_target;
    document.getElementById("cfg-stretch-target").value = cfg.stretch_visitor_target;
    document.getElementById("cfg-budget").value = cfg.approved_budget_inr;
    document.getElementById("cfg-walkin-actual").value = cfg.walkin_actual;
    document.getElementById("target-modal").classList.remove("hidden");
  };
  document.getElementById("btn-close-modal").onclick = () => {
    document.getElementById("target-modal").classList.add("hidden");
  };
  document.getElementById("target-form").onsubmit = async (e) => {
    e.preventDefault();
    await runAction(async () => {
      await api("/api/config", {
        method: "PATCH",
        body: JSON.stringify({
          base_visitor_target: document.getElementById("cfg-base-target").value,
          stretch_visitor_target: document.getElementById("cfg-stretch-target").value,
          approved_budget_inr: document.getElementById("cfg-budget").value,
          walkin_actual: document.getElementById("cfg-walkin-actual").value,
        }),
      });
      document.getElementById("target-modal").classList.add("hidden");
      await loadDashboard();
    }, "Targets updated.");
  };

  // 2025 Historical cutoff, sorting, export
  document.getElementById("btn-apply-cutoff").onclick = () => {
    const dt = document.getElementById("hist-cutoff").value;
    runAction(() => loadDashboard(dt), `Loaded 2025 snapshot as of ${dt}.`);
  };
  document.getElementById("btn-reset-cutoff").onclick = () => {
    document.getElementById("hist-cutoff").value = "2025-04-20";
    runAction(() => loadDashboard(), "Restored full 2025 range.");
  };
  document.getElementById("hist-campaign-table").onclick = (e) => {
    const th = e.target.closest("th.sortable");
    if (!th) return;
    const k = th.dataset.hsort;
    state.histSort = { key: k, dir: state.histSort.key === k && state.histSort.dir === "asc" ? "desc" : "asc" };
    renderHistorical();
  };
  document.getElementById("btn-export-hist").onclick = () => {
    const camps = state.data?.historical_2025?.campaigns || [];
    downloadCsv(
      "campusfest_2025_historical_reconciliation.csv",
      ["Campaign_ID", "Campaign_Name", "Net_Spend_INR", "Leads", "Registrations", "Confirmed", "Verified_Visitors", "ShowUp_Pct", "CPR_INR", "CPA_INR", "OptOut_Pct"],
      camps.map((c) => [c.campaign_id, c.campaign_name, c.net_spend_inr, c.identified_leads, c.registrations, c.confirmed, c.verified_visitors, c.show_up_of_regs_pct, c.cpr_inr ?? "", c.cpa_inr ?? "", c.opt_out_rate_pct])
    );
  };

  // AI settings, clear, submit, quick chips
  document.getElementById("btn-ai-settings").onclick = () => {
    document.getElementById("ai-key-box").classList.toggle("hidden");
  };
  document.getElementById("btn-ai-clear").onclick = async () => {
    await runAction(async () => {
      await api("/api/ai/clear", { method: "POST", body: JSON.stringify({ session_id: state.sessionId }) });
      await loadChatHistory();
    }, "Conversation cleared.");
  };
  document.getElementById("ai-chat-form").onsubmit = async (e) => {
    e.preventDefault();
    const inp = document.getElementById("ai-input");
    const txt = inp.value;
    if (!txt.trim()) { showToast("Enter a question before sending.", "info"); return; }
    inp.value = "";
    await sendAiMessage(txt);
  };
  document.querySelectorAll(".chip").forEach((ch) => {
    ch.onclick = () => sendAiMessage(ch.dataset.prompt);
  });
});
