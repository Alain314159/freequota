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


const SYN = {
  foto:["images","image"], fotos:["images","image"], imagen:["images","image"], imagenes:["images","image"],
  picture:["images"], pictures:["images"], photo:["images"], photos:["images"], draw:["images"], dibujar:["images"],
  video:["video"], videos:["video"], musica:["music"], music:["music"], song:["music"], cancion:["music"], canciones:["music"],
  voz:["voice","speech"], voice:["voice","speech"], audio:["voice","music"], hablar:["voice","chat"],
  codigo:["code","coding"], code:["code","coding"], programar:["code"], programming:["code"],
  escribir:["write","writing"], write:["write","writing"], texto:["write"], essay:["write"], redaccion:["write"],
  chat:["chat"], conversar:["chat"], chatbot:["chat"],
  investigar:["research","search"], research:["research"], buscar:["search","research"], search:["search"],
  estudiar:["study","education"], study:["study"], aprender:["study"], learn:["study"], escuela:["study"],
  diseno:["design"], design:["design"], logo:["design","images"],
  agente:["agents"], agentes:["agents"], agent:["agents"], automatizar:["automation","agents"],
  marketing:["marketing"], anuncios:["marketing"], publicidad:["marketing"],
  gratis:["free"], free:["free"], barato:["free"], cheap:["free"],
  traducir:["translate","translation"], translate:["translate"],
  presentacion:["presentations"], presentaciones:["presentations"], slides:["presentations"],
  reunion:["meetings","productivity"], reuniones:["meetings"], meeting:["meetings"],
  curriculum:["resume","career"], empleo:["career","resume"], trabajo:["career"],
  tienda:["ecommerce"], vender:["ecommerce","marketing"], shop:["ecommerce"],
  datos:["data"], data:["data"], base:["database"], database:["database"],
  alojar:["hosting"], hosting:["hosting"], web:["hosting","app"], pagina:["hosting","design"],
  correo:["email"], email:["email"], mensajes:["chat","email"],
  salud:["health"], legal:["legal"], abogado:["legal"], finanzas:["finance"], dinero:["finance","payments"],
};
const norm = (t) => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
function edit1(a, b) { // typo tolerance: distance <=1 for words 4+ chars
  if (Math.abs(a.length - b.length) > 1) return false;
  let i = 0, j = 0, diff = 0;
  while (i < a.length && j < b.length) {
    if (a[i] === b[j]) { i++; j++; }
    else { diff++; if (diff > 1) return false; if (a.length > b.length) i++; else if (b.length > a.length) j++; else { i++; j++; } }
  }
  return diff + (a.length - i) + (b.length - j) <= 1;
}
function matchesQuery(s, q) {
  const qn = norm(q || "");
  if (/(^|\s)(gratis|free)(\s|$)/.test(qn) && !s.has_free_tier) return false;
  if (/sin tarjeta|no card|no credit/.test(qn) && s.card_required !== false) return false;
  if (!q) return true;
  const hay = norm([s.name, s.tagline, s.category, (s.use_cases||[]).join(" "), s.specialty, s.free_tier, s.free_models||"", s.paid_models||"", s.best_for||"", s.regions||""].join(" "));
  const words = hay.split(/[^a-z0-9]+/).filter(Boolean);
  const tokens = norm(q).split(/[^a-z0-9]+/).filter((t) => t.length > 1 && !["crear","hacer","make","create","para","con","the","for","una","uno","que","como","quiero","necesito","mejor","best","gratis","free","sin","tarjeta","card","credit","no"].includes(t));
  if (!tokens.length) return true;
  return tokens.every((t) => {
    const alts = [t, ...(SYN[t] || [])];
    return alts.some((a) => hay.includes(a) || (a.length >= 4 && words.some((w) => edit1(a, w))));
  });
}

function filtered() {
  const q = state.q;
  return state.services.filter((s) => {
    if (state.cat !== "all" && s.category !== state.cat) return false;
    if (state.nocard && s.card_required !== false) return false;
    if (state.noexpire && !/never|no expir|permanent/i.test(s.expires || "")) return false;
    if (state.free === "yes" && s.has_free_tier === false) return false;
    if (state.free === "no" && s.has_free_tier !== false) return false;
    if (state.access !== "all" && (s.access_type || "api") !== state.access) return false;
    if (state.use !== "all" && !(s.use_cases || []).includes(state.use)) return false;
    if (!matchesQuery(s, q)) return false;
    return true;
  });
}

function score(s){const q=norm(state.q||"");if(!q)return s.has_free_tier?1:0;const n=norm(s.name);let v=0;if(n===q)v+=100;else if(n.startsWith(q))v+=50;else if(n.includes(q))v+=30;if((s.use_cases||[]).some(u=>q.includes(u)))v+=10;if(s.has_free_tier)v+=5;if(s.quality_tier==="frontier")v+=3;return v;}
function render() {
  const list = filtered().sort((a,b)=>score(b)-score(a));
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
      <h3><a href="/services/${esc(s.id)}/" rel="noopener">${esc(s.name)}</a></h3>
      <p class="tagline">${esc(s.tagline)}</p>
      <p class="limit">${esc(s.free_tier)}</p>
      ${s.free_models ? `<p class="notes">🆓 Models: ${esc(s.free_models)}</p>` : ""}
      ${s.paid_models ? `<p class="notes">💳 Paid unlocks: ${esc(s.paid_models)}</p>` : ""}
      ${s.benchmark ? `<p class="notes">📊 ${esc(s.benchmark)}${s.best_for ? " · Best for: " + esc(s.best_for) : ""}</p>` : ""}
      ${s.regions ? `<p class="notes">🌍 ${esc(s.regions)}</p>` : ""}
      <div class="badges">${badges(s)}</div>
      ${s.notes ? `<p class="notes">${esc(s.notes)}</p>` : ""}
      <p class="verified">Verified ${esc(s.verified_at)} · <a href="${esc(s.source_url || s.url)}" rel="noopener">official source</a></p>
    </article>`).join("");
}

async function init() {
  const res = await fetch("data/services.json");
  state.services = await res.json();
  const latest = state.services.map((s) => s.verified_at).sort().at(-1);
  const free = state.services.filter((s) => s.has_free_tier !== false).length;
  $("#meta").textContent = `${state.services.length} services · ${free} with a free tier · last verified ${latest} · pricing pages checked daily for changes`;
  let _t; $("#q").addEventListener("input", (e) => { clearTimeout(_t); _t=setTimeout(()=>{state.q=e.target.value;render();},120); });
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
