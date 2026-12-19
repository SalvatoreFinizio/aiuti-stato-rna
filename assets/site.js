/* Small page behaviours, no build step: CSV downloads, the in-page contents bar,
   long tables and the mobile menu. Charts are in charts.js. */
(function () {
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  // CSV of the table behind a figure. Numbers come from data-v, so they keep all their decimals.
  function csv(table) {
    return $$("tr", table).map(function (tr) {
      return $$("th,td", tr).map(function (c) {
        var v = c.hasAttribute("data-v") ? c.getAttribute("data-v") : c.textContent.trim();
        return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
      }).join(",");
    }).join("\r\n");
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest(".csv");
    if (b) {
      var table = b.closest("figure, section").querySelector("table[data-name]");
      var a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob(["\ufeff" + csv(table)], { type: "text/csv;charset=utf-8" }));
      a.download = table.getAttribute("data-name") + ".csv";
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
      return;
    }
    var more = e.target.closest("[data-all]");
    if (more) {                              // the button goes away: keyboard focus moves to the list it opened
      var list = document.getElementById(more.getAttribute("data-all"));
      list.classList.add("all"); list.tabIndex = -1; list.focus({ preventScroll: true }); more.remove();
      return;
    }
    var menu = document.querySelector(".menu[open]");
    if (menu && !menu.contains(e.target)) menu.open = false;
  });
  document.addEventListener("keydown", function (e) {
    var menu = document.querySelector(".menu[open]");
    if (e.key === "Escape" && menu) { menu.open = false; menu.querySelector("summary").focus(); }
  });

  // Charts keep their screen size on paper, so print the whole figure as it is on screen, scaled to fit.
  addEventListener("beforeprint", function () {
    $$(".fig").forEach(function (f) { f.style.setProperty("--w", f.offsetWidth); });
    $$(".drill, .map").forEach(function (g) { g.style.gridTemplateColumns = getComputedStyle(g).gridTemplateColumns; });
  });
  addEventListener("afterprint", function () { $$(".drill, .map").forEach(function (g) { g.style.gridTemplateColumns = ""; }); });

  // The language link keeps the reader at the same section.
  var lang = document.querySelector(".lang");
  if (lang) lang.addEventListener("click", function () { lang.hash = location.hash; });

  // Mark the section being read in the contents bar: the last one that starts above a third of the window.
  var toc = document.querySelector(".toc");
  if (toc) {
    var items = $$("a", toc).map(function (a) { return { a: a, s: document.getElementById(a.hash.slice(1)) }; }).filter(function (x) { return x.s; });
    var was = null, waiting = false;
    var mark = function () {
      waiting = false;
      var now = null, line = Math.max(innerHeight * 0.3, 160), end = innerHeight + scrollY >= document.documentElement.scrollHeight - 2;
      items.forEach(function (x) { if (end || x.s.getBoundingClientRect().top < line) now = x.a; });
      if (now === was) return;
      if (was) was.removeAttribute("aria-current");
      was = now;
      if (!now) return;
      now.setAttribute("aria-current", "true");
      var bar = now.parentNode;
      if (bar.scrollWidth > bar.clientWidth) bar.scrollTo({ left: now.offsetLeft - 32 });
    };
    addEventListener("scroll", function () { if (!waiting) { waiting = true; requestAnimationFrame(mark); } }, { passive: true });
    mark();
  }
})();
