const state = { services: [], cat: "all", q: "", nocard: false, noexpire: false, free: "all", access: "all", table: false, use: "all" };

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const accessLabel = (s) => ({ api: "API", app: "App / web", both: "API + app" }[s.access_type] || "API");

function badges(s) {
  const b = [`<span class="badge">${esc(s.category)}</span>`, `<span class="badge">${accessLabel(s)}</span>`,
    `<span class="badge">${s.specialty === "generalist" ? "Generalist" : "Specialist"}</span>`];
  if (s.quality_tier) b.push(`<span class="badge good">${esc(s.quality_tier)}</span>`);
  b.push(s.has_free_tier === false
    ? '<span class="badge warn">No free tier</span>'
    : '<span class="badge good">Free tier</span>');
  if (s.card_required === false) b.push('<span class="badge good">No card</span>');
  else if (s.card_required === true) b.push('<span class="badge warn">Card required</span>');
  if (s.expires) {
    const never = /never|no expir|permanent/i.test(s.expires);
    b.push(`<span class="badge ${never ? "good" : "warn"}">${esc(s.expires)}</span>`);
  }
  if (s.paid_from) b.push(`<span class="badge">Paid: ${esc(s.paid_from)}</span>`);
  return b.join("");
}

function filtered() {
  const q = state.q.toLowerCase();
  return state.services.filter((s) => {
    if (state.cat !== "all" && s.category !== state.cat) return false;
    if (state.nocard && s.card_required !== false) return false;
    if (state.noexpire && !/never|no expir|permanent/i.test(s.expires || "")) return false;
    if (state.free === "yes" && s.has_free_tier === false) return false;
    if (state.free === "no" && s.has_free_tier !== false) return false;
    if (state.access !== "all" && (s.access_type || "api") !== state.access) return false;
    if (state.use !== "all" && !(s.use_cases || []).includes(state.use)) return false;
    if (q && !JSON.stringify(s).toLowerCase().includes(q)) return false;
    return true;
  });
}

function render() {
  const list = filtered();
  $("#results-title").textContent = `Services (${list.length})`;
  $("#empty").hidden = list.length > 0;
  $("#grid").hidden = state.table;
  $("#tablewrap").hidden = !state.table;
  if (state.table) {
    document.querySelector("#compare tbody").innerHTML = list.map((s) => `
      <tr>
        <td><a href="${esc(s.url)}" rel="noopener">${esc(s.name)}</a></td>
        <td>${esc(s.category)}</td>
        <td>${s.has_free_tier === false ? "❌ " : "✅ "}${esc(s.free_tier)}</td>
        <td>${accessLabel(s)}</td>
        <td>${s.card_required === false ? "No" : s.card_required === true ? "Yes" : "?"}</td>
        <td>${esc(s.paid_from || "—")}</td>
        <td>${esc(s.free_models || "—")}</td>
        <td>${esc(s.benchmark || "—")}</td>
      </tr>`).join("");
    return;
  }
  $("#grid").innerHTML = list.map((s) => `
    <article class="card">
      <h3><a href="${esc(s.url)}" rel="noopener">${esc(s.name)}</a></h3>
      <p class="tagline">${esc(s.tagline)}</p>
      <p class="limit">${esc(s.free_tier)}</p>
      ${s.free_models ? `<p class="notes">🆓 Models: ${esc(s.free_models)}</p>` : ""}
      ${s.paid_models ? `<p class="notes">💳 Paid unlocks: ${esc(s.paid_models)}</p>` : ""}
      ${s.benchmark ? `<p class="notes">📊 ${esc(s.benchmark)}${s.best_for ? " · Best for: " + esc(s.best_for) : ""}</p>` : ""}
      <div class="badges">${badges(s)}</div>
      ${s.notes ? `<p class="notes">${esc(s.notes)}</p>` : ""}
      <p class="verified">Verified ${esc(s.verified_at)} · <a href="${esc(s.source_url || s.url)}" rel="noopener">official source</a></p>
    </article>`).join("");
}

async function init() {
  const res = await fetch("data/services.json");
  state.services = await res.json();
  const cats = ["all", ...new Set(state.services.map((s) => s.category))].sort();
  $("#cats").innerHTML = cats.map((c) =>
    `<button class="chip ${c === "all" ? "active" : ""}" data-cat="${esc(c)}">${esc(c)}</button>`).join("");
  $("#cats").addEventListener("click", (e) => {
    const btn = e.target.closest(".chip");
    if (!btn) return;
    state.cat = btn.dataset.cat;
    document.querySelectorAll("#cats .chip").forEach((el) => el.classList.toggle("active", el === btn));
    render();
  });
  const latest = state.services.map((s) => s.verified_at).sort().at(-1);
  const free = state.services.filter((s) => s.has_free_tier !== false).length;
  $("#meta").textContent = `${state.services.length} services · ${free} with a free tier · last verified ${latest} · re-checked daily by a bot`;
  const uses = [["all","All uses"],["images","🖼 Create images"],["video","🎬 Video"],["music","🎵 Music"],["voice","🎙 Voice"],["code","💻 Code"],["write","✍️ Write"],["chat","💬 Chat"],["research","🔎 Research"],["study","🎓 Study"],["design","🎨 Design"],["agents","🤖 Agents"],["marketing","📣 Marketing"],["productivity","🗂 Productivity"]];
  $("#uses").innerHTML = uses.map(([v,l]) => `<button class="chip ${v==="all"?"active":""}" data-use="${v}">${l}</button>`).join("");
  $("#uses").addEventListener("click", (e) => {
    const btn = e.target.closest(".chip"); if (!btn) return;
    state.use = btn.dataset.use;
    document.querySelectorAll("#uses .chip").forEach((el) => el.classList.toggle("active", el === btn));
    render();
  });
  $("#q").addEventListener("input", (e) => { state.q = e.target.value; render(); });
  $("#nocard").addEventListener("change", (e) => { state.nocard = e.target.checked; render(); });
  $("#noexpire").addEventListener("change", (e) => { state.noexpire = e.target.checked; render(); });
  $("#freefilter").addEventListener("change", (e) => { state.free = e.target.value; render(); });
  $("#accessfilter").addEventListener("change", (e) => { state.access = e.target.value; render(); });
  $("#viewtoggle").addEventListener("click", (e) => {
    state.table = !state.table;
    e.target.textContent = state.table ? "View as cards" : "Compare as table";
    render();
  });
  render();

  try {
    const ch = await (await fetch("data/changes.json")).json();
    if (Array.isArray(ch) && ch.length) {
      $("#changes").hidden = false;
      $("#changes-list").innerHTML = ch.slice(0, 10).map((c) =>
        `<li><strong>${esc(c.date)}</strong> — ${esc(c.service)}: ${esc(c.summary)}</li>`).join("");
    }
  } catch { /* no changes yet */ }
}

init();
