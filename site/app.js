const state = { services: [], cat: "all", q: "", nocard: false, noexpire: false };

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

function badges(s) {
  const b = [`<span class="badge">${esc(s.category)}</span>`];
  if (s.card_required === false) b.push('<span class="badge good">No card</span>');
  else if (s.card_required === true) b.push('<span class="badge warn">Card required</span>');
  if (s.expires) {
    const never = /never|no expir|permanent/i.test(s.expires);
    b.push(`<span class="badge ${never ? "good" : "warn"}">${esc(s.expires)}</span>`);
  }
  return b.join("");
}

function render() {
  const q = state.q.toLowerCase();
  const list = state.services.filter((s) => {
    if (state.cat !== "all" && s.category !== state.cat) return false;
    if (state.nocard && s.card_required !== false) return false;
    if (state.noexpire && !/never|no expir|permanent/i.test(s.expires || "")) return false;
    if (q && !JSON.stringify(s).toLowerCase().includes(q)) return false;
    return true;
  });
  $("#results-title").textContent = `Services (${list.length})`;
  $("#empty").hidden = list.length > 0;
  $("#grid").innerHTML = list.map((s) => `
    <article class="card">
      <h3><a href="${esc(s.url)}" rel="noopener">${esc(s.name)}</a></h3>
      <p class="tagline">${esc(s.tagline)}</p>
      <p class="limit">${esc(s.free_tier)}</p>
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
    document.querySelectorAll(".chip").forEach((el) => el.classList.toggle("active", el === btn));
    render();
  });
  const latest = state.services.map((s) => s.verified_at).sort().at(-1);
  $("#meta").textContent = `${state.services.length} services · last verified ${latest} · re-checked weekly by a bot`;
  $("#q").addEventListener("input", (e) => { state.q = e.target.value; render(); });
  $("#nocard").addEventListener("change", (e) => { state.nocard = e.target.checked; render(); });
  $("#noexpire").addEventListener("change", (e) => { state.noexpire = e.target.checked; render(); });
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
