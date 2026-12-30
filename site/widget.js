/* FreeQuota embeddable widget: search box + latest verified changes.
   Usage:
     <div id="freequota-widget"></div>
     <script src="https://freequota.pages.dev/widget.js" async></script>
   Optional: data-limit="5" data-theme="dark" on the div.
   No tracking, no cookies: it only reads the public JSON feed. */
(function () {
  var el = document.getElementById("freequota-widget");
  if (!el || el.dataset.fqDone) return;
  el.dataset.fqDone = "1";
  var limit = Math.min(10, Math.max(1, parseInt(el.dataset.limit || "5", 10) || 5));
  var dark = el.dataset.theme === "dark";
  var fg = dark ? "#e6e6e6" : "#1a1a1a", bg = dark ? "#16181d" : "#ffffff",
      mut = dark ? "#9aa0a6" : "#5f6368", bd = dark ? "#333" : "#ddd";
  el.innerHTML =
    '<div style="font-family:system-ui,sans-serif;border:1px solid ' + bd +
    ';border-radius:10px;padding:14px;background:' + bg + ';color:' + fg + ';max-width:420px">' +
    '<strong>FreeQuota</strong> <span style="color:' + mut + ';font-size:13px">verified free tiers</span>' +
    '<form action="https://freequota.pages.dev/" method="get" style="margin:10px 0">' +
    '<input name="q" type="search" placeholder="Search 628 free tiers…" aria-label="Search FreeQuota" ' +
    'style="width:100%;box-sizing:border-box;padding:8px;border:1px solid ' + bd +
    ';border-radius:6px;background:transparent;color:' + fg + '"></form>' +
    '<div data-fq-changes style="font-size:14px;color:' + mut + '">Loading latest verified changes…</div>' +
    '<div style="margin-top:10px;font-size:13px"><a href="https://freequota.pages.dev/" style="color:inherit">' +
    'freequota.pages.dev</a> · checked against official pages</div></div>';
  fetch("https://freequota.pages.dev/feed.json")
    .then(function (r) { return r.json(); })
    .then(function (feed) {
      var items = (feed.items || []).slice(0, limit);
      var box = el.querySelector("[data-fq-changes]");
      if (!items.length) { box.textContent = "No verified changes yet."; return; }
      box.innerHTML = items.map(function (it) {
        var d = (it.date_published || "").slice(0, 10);
        var t = String(it.title || "").replace(/[<>&"]/g, "");
        var u = /^https:\/\/freequota\.pages\.dev\//.test(it.url || "") ? it.url
          : "https://freequota.pages.dev/changes/";
        return '<div style="margin:6px 0"><span style="color:' + mut + '">' + d +
          '</span> <a href="' + u + '" style="color:inherit">' + t + "</a></div>";
      }).join("");
    })
    .catch(function () {
      el.querySelector("[data-fq-changes]").textContent =
        "Latest verified changes: freequota.pages.dev/changes/";
    });
})();
