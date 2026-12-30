"use strict";
/* FreeQuota analytics + rotating sponsor card.
   Daily IP-hash uniques for everyone except DNT/opt-out: a bare
   pageview (path only) is sent before any consent choice so the
   Worker can hash the IP with a daily-rotating salt (IP never raw,
   never sent by this script). Cookie ID only after consent, for
   new-vs-returning; stored only as a salted hash. No fingerprint,
   no cross-site tracking. See /privacy/. */
(function () {
  var WORKER = "https://free-tier-radar-donations.tienda-ul5r2q.workers.dev";
  var ES = (document.documentElement.lang || "").toLowerCase().indexOf("es") === 0;
  var dnt = navigator.doNotTrack === "1" || window.doNotTrack === "1" ||
    navigator.msDoNotTrack === "1";
  function cookie(name) {
    var m = document.cookie.match(new RegExp("(?:^|; )" + name + "=([^;]*)"));
    return m ? decodeURIComponent(m[1]) : null;
  }
  function setCookie(name, value, days) {
    document.cookie = name + "=" + encodeURIComponent(value) +
      "; Max-Age=" + Math.floor(days * 86400) + "; Path=/; SameSite=Lax; Secure";
  }
  function delCookie(name) {
    document.cookie = name + "=; Max-Age=0; Path=/; SameSite=Lax; Secure";
  }
  function uuid() {
    if (crypto.randomUUID) return crypto.randomUUID();
    var b = crypto.getRandomValues(new Uint8Array(16));
    b[6] = (b[6] & 15) | 64; b[8] = (b[8] & 63) | 128;
    var h = Array.from(b, function (x) { return x.toString(16).padStart(2, "0"); }).join("");
    return h.slice(0, 8) + "-" + h.slice(8, 12) + "-" + h.slice(12, 16) + "-" +
      h.slice(16, 20) + "-" + h.slice(20);
  }
  var consent = dnt ? "denied" : cookie("fq_consent"); // granted | denied | null
  function visitorId() {
    if (consent !== "granted") return null;
    var id = cookie("fq_id");
    if (!id) { id = uuid(); setCookie("fq_id", id, 395); } // max 13 months
    return id;
  }
  function sessionId() {
    if (consent !== "granted") return null;
    try {
      var id = sessionStorage.getItem("fq_session");
      if (!id) { id = uuid(); sessionStorage.setItem("fq_session", id); }
      return id;
    } catch (e) { return null; }
  }
  function device() {
    var w = window.innerWidth || 0;
    return w && w < 768 ? "mobile" : w && w < 1100 ? "tablet" : "desktop";
  }
  function referrerHost() {
    try { return document.referrer ? new URL(document.referrer).hostname : ""; }
    catch (e) { return ""; }
  }
  function send(type, extra) {
    try {
      var body = Object.assign({ type: type, path: location.pathname }, extra || {});
      if (type === "sponsor_card_click" || type === "sponsor_card_view") {
        body.dnt = dnt; body.opt_out = consent === "denied";
        if (consent === "granted") body.visitor_id = visitorId();
      } else if (type === "pageview" && consent !== "granted") {
        if (dnt || consent === "denied") return; // DNT/opt-out: never
        body.consent = false; // bare pageview: daily IP-hash unique only
      } else {
        if (dnt || consent !== "granted") return; // other events: consent only
        body.consent = true;
        body.visitor_id = visitorId();
        body.session_id = sessionId();
        if (type === "pageview") {
          body.referrer_host = referrerHost();
          body.language = navigator.language || "";
          body.device = device();
        }
      }
      fetch(WORKER + "/api/event", { method: "POST", mode: "cors", keepalive: true,
        headers: { "Content-Type": "text/plain" }, body: JSON.stringify(body) }).catch(function () {});
    } catch (e) { /* analytics must never break the page */ }
  }
  window.FQTrack = send;
  window.FQAnalyticsOptOut = function () {
    consent = "denied"; setCookie("fq_consent", "denied", 395); delCookie("fq_id");
    try { sessionStorage.removeItem("fq_session"); } catch (e) {}
    var b = document.getElementById("fq-consent"); if (b) b.remove();
  };

  var pageviewSent = false;
  function pageview() {
    if (!pageviewSent) { pageviewSent = true; send("pageview"); }
    if (location.hash === "#support") send("support_click");
  }

  function banner() {
    if (dnt || consent || document.getElementById("fq-consent")) return;
    var el = document.createElement("div");
    el.id = "fq-consent"; el.className = "fq-consent"; el.setAttribute("role", "region");
    el.setAttribute("aria-label", ES ? "Analítica" : "Analytics");
    el.innerHTML = "<span>" + (ES
      ? "Únicos diarios por hash de IP (IP nunca en claro). Cookie aleatoria solo si aceptas, para saber quién vuelve. Sin huella digital ni rastreo entre sitios. "
      : "Daily uniques by IP hash (IP never stored raw). Random cookie only if you accept, to tell who returns. No fingerprinting or cross-site tracking. ") +
      '<a href="' + (ES ? "/es/privacy/" : "/privacy/") + '">' + (ES ? "Privacidad" : "Privacy") + "</a></span>" +
      '<button type="button" class="btn" data-fq="grant">' + (ES ? "Aceptar" : "Accept") + "</button>" +
      '<button type="button" class="btn btn-secondary" data-fq="deny">' + (ES ? "No, gracias" : "No thanks") + "</button>";
    document.body.appendChild(el);
    el.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest("[data-fq]") : null;
      if (!b) return;
      if (b.dataset.fq === "grant") {
        consent = "granted"; setCookie("fq_consent", "granted", 395); visitorId();
        el.remove(); pageview(); sponsorView();
      } else { window.FQAnalyticsOptOut(); }
    });
  }

  /* Rotating sponsor card: one of up to 3 live sponsors per pageview. */
  var pendingSponsor = null, sponsorViewSent = false;
  function sponsorView() {
    if (pendingSponsor && !sponsorViewSent) {
      sponsorViewSent = true;
      send("sponsor_card_view", { sponsor_id: pendingSponsor });
    }
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }
  function renderSponsors(data) {
    var currents = (data && data.currents) || [];
    var byCategory = (data && data.category_sponsors) || {};
    document.querySelectorAll("[data-sponsor-slot],[data-sponsor-category]").forEach(function (slot) {
      var cat = slot.getAttribute("data-sponsor-category");
      var s = cat ? byCategory[cat]
        : currents.length ? currents[Math.floor(Math.random() * currents.length)] : null;
      if (!s) { slot.hidden = true; return; }
      var logo = s.logo_url && s.logo_url.indexOf("/sponsors/") === 0
        ? '<img class="sponsor-logo" src="' + esc(s.logo_url) + '" alt="" loading="lazy">' : "";
      slot.innerHTML = '<p class="sponsor-label">' + (ES ? "Patrocinado" : "Sponsored") + "</p>" +
        '<a class="sponsor-card" data-sponsor-id="' + Number(s.id) + '" href="' + esc(s.link) +
        '" rel="sponsored nofollow noopener">' + logo + "<strong>" + esc(s.name) + "</strong>" +
        "<span>" + esc(s.tagline) + "</span></a>" +
        '<p class="sponsor-note">' + (ES
          ? "El pago nunca afecta la clasificación. "
          : "Payment never affects ranking. ") +
        '<a href="' + (ES ? "/es/sponsor/" : "/sponsor/") + '">' +
        (ES ? "Patrocinar" : "Become a sponsor") + "</a></p>";
      slot.hidden = false;
      pendingSponsor = s.id;
    });
    document.querySelectorAll("[data-sponsor-archive]").forEach(function (box) {
      var rows = (data && data.archive) || [];
      if (!rows.length) return;
      box.innerHTML = "<ul>" + rows.map(function (s) {
        var logo = s.logo_url && s.logo_url.indexOf("/sponsors/") === 0
          ? '<img class="sponsor-logo" src="' + esc(s.logo_url) + '" alt="" loading="lazy"> ' : "";
        var period = s.starts_at ? " (" + esc(s.starts_at.slice(0, 10)) + " – " +
          esc((s.extension_ends_at || s.ends_at || "").slice(0, 10)) + ")" : "";
        return "<li>" + logo + '<a href="' + esc(s.link) +
          '" rel="sponsored nofollow noopener">' + esc(s.name) + "</a>" + period + "</li>";
      }).join("") + "</ul>";
    });
    document.querySelectorAll("[data-sponsor-inventory]").forEach(function (box) {
      if (!data) return;
      var rows = "";
      for (var i = 0; i < data.slots_total; i++) {
        var live = (data.currents || [])[i];
        rows += "<tr><td>" + (ES ? "Espacio " : "Slot ") + (i + 1) + "</td><td>" +
          (live ? (ES ? "En vivo: " : "Live: ") + esc(live.name) +
            " (" + esc((live.starts_at || "").slice(0, 10)) + " – " +
            esc((live.extension_ends_at || live.ends_at || "").slice(0, 10)) + ")"
            : i < data.slots_used ? (ES ? "Reservado" : "Reserved")
            : (ES ? "Abierto" : "Open")) + "</td></tr>";
      }
      var cats = data.category_sponsors || {};
      Object.keys(cats).sort().forEach(function (cat) {
        rows += "<tr><td>" + (ES ? "Categoría: " : "Category: ") + esc(cat) +
          "</td><td>" + (ES ? "En vivo: " : "Live: ") + esc(cats[cat].name) + "</td></tr>";
      });
      if (!Object.keys(cats).length)
        rows += "<tr><td>" + (ES ? "Categorías" : "Categories") + "</td><td>" +
          (ES ? "Sin patrocinador de categoría en vivo" : "No live category sponsor") + "</td></tr>";
      box.innerHTML = "<table><thead><tr><th>" + (ES ? "Inventario" : "Inventory") +
        "</th><th>" + (ES ? "Estado (en vivo)" : "Status (live)") +
        "</th></tr></thead><tbody>" + rows + "</tbody></table>";
    });
    var status = document.querySelector("[data-sponsor-status]");
    if (status && data) {
      status.textContent = ES
        ? data.slots_available + " de " + data.slots_total + " espacios fundadores disponibles."
        : data.slots_available + " of " + data.slots_total + " founding slots available.";
    }
    sponsorView();
  }
  function sponsorFailed() {
    // API failure must not leave "checking slots..."/"Loading live
    // inventory..." forever or render undefined counts: say so.
    var status = document.querySelector("[data-sponsor-status]");
    if (status) status.textContent = ES
      ? "no se pudo comprobar ahora (error de la API); abre un issue en GitHub para confirmar disponibilidad."
      : "could not be checked right now (API error); open a GitHub issue to confirm availability.";
    document.querySelectorAll("[data-sponsor-inventory]").forEach(function (box) {
      box.innerHTML = "<p>" + (ES
        ? "Inventario en vivo no disponible ahora (error de la API). Las condiciones de arriba siguen valiendo; confirma disponibilidad en un issue de GitHub antes de pagar."
        : "Live inventory unavailable right now (API error). The terms above still apply; confirm availability in a GitHub issue before paying.") + "</p>";
    });
    document.querySelectorAll("[data-sponsor-slot],[data-sponsor-category]").forEach(function (slot) { slot.hidden = true; });
  }
  function loadSponsors() {
    if (!document.querySelector("[data-sponsor-slot],[data-sponsor-category],[data-sponsor-archive],[data-sponsor-status],[data-sponsor-inventory]")) return;
    fetch(WORKER + "/api/sponsor/status").then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      }).then(function (data) {
        if (!data || typeof data.slots_total !== "number" ||
            typeof data.slots_available !== "number") throw new Error("bad sponsor payload");
        renderSponsors(data);
      }).catch(function () { send("error", { key: "sponsor_load" }); sponsorFailed(); });
  }

  document.addEventListener("click", function (e) {
    var opt = e.target.closest ? e.target.closest("[data-analytics-optout]") : null;
    if (opt) {
      e.preventDefault(); window.FQAnalyticsOptOut();
      var st = document.querySelector("[data-analytics-status]");
      if (st) st.textContent = ES ? "Analítica desactivada en este navegador."
        : "Analytics is off in this browser.";
      return;
    }
    var a = e.target.closest ? e.target.closest("a[href]") : null;
    if (!a) return;
    var href = a.getAttribute("href") || "";
    if (a.dataset && a.dataset.sponsorId) {
      send("sponsor_card_click", { sponsor_id: Number(a.dataset.sponsorId) }); return;
    }
    if (href === "#support" || href === "/#support") send("support_click");
    else if (href === "/sponsor/" || href === "/es/sponsor/") send("sponsor_click");
    else if (/github\.com\/Alain314159\/freequota\/issues\/new/.test(href)) {
      send("github_click", { key: "new_issue" });
      if (/sponsor/i.test(location.pathname)) send("sponsor_issue_click");
    } else if (/github\.com/.test(href)) {
      send("github_click", { key: /issues/.test(href) ? "issues" : "repo" });
      if (a.closest && a.closest("#support")) send("star_click");
    } else if (/services\.(json|csv)|schema\.md/.test(href)) {
      send("dataset_click", { key: href.indexOf(".csv") >= 0 ? "csv" : href.indexOf("schema") >= 0 ? "schema" : "json" });
    } else if (href === "/data/" || href === "data/services.json") send("dataset_click", { key: "page" });
    else if (href === "/badge/") send("badge_click", { key: "page" });
    else if (/^https?:\/\//.test(href)) {
      try {
        var host = new URL(href).hostname;
        if (host !== location.hostname) send("outbound_click", { host: host });
      } catch (err) {}
    }
  });
  window.addEventListener("error", function () { send("error", { key: "js_error" }); });

  // Follow a service: verified-change alerts (email double opt-in or
  // webhook). Consent checkbox is required; nothing is sent without it.
  document.addEventListener("submit", function (e) {
    var form = e.target.closest ? e.target.closest("[data-follow-form]") : null;
    if (!form) return;
    e.preventDefault();
    var out = form.querySelector("[data-follow-status]");
    var channel = form.querySelector("[name=channel]").value;
    var target = form.querySelector("[name=target]").value.trim();
    var consent = form.querySelector("[name=consent]").checked;
    if (!consent) { out.textContent = ES ? "Marca el consentimiento primero." : "Tick the consent box first."; return; }
    out.textContent = ES ? "Enviando…" : "Sending…";
    fetch(WORKER + "/api/follow", { method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ service_id: form.dataset.service, channel: channel,
        target: target, consent: true }) })
      .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
      .then(function (res) {
        if (!res.ok) { out.textContent = res.d.error || "Error"; return; }
        send("feature_use", { key: "follow_" + channel });
        out.textContent = res.d.status === "active"
          ? (ES ? "Activo: alerta solo si cambia de forma verificada. Baja en cada aviso."
                : "Active: alert only on a verified change. Unsubscribe in every alert.")
          : (ES ? "Revisa tu correo y confirma: sin ese clic no empieza nada."
                : "Check your email and confirm: nothing starts without that click.");
        form.reset();
      }).catch(function () { out.textContent = ES ? "Error de red, inténtalo otra vez." : "Network error, try again."; });
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { banner(); pageview(); loadSponsors(); });
  } else { banner(); pageview(); loadSponsors(); }
})();
