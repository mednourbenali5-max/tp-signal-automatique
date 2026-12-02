/* Comptes rendus de TP : theme, sommaire actif, copie du code, visionneuse, recherche.
   Aucun appel reseau : fonctionne aussi en ouvrant les fichiers en local (file://). */
(function () {
  "use strict";
  var doc = document.documentElement;
  var root = doc.getAttribute("data-root") || ".";
  var $ = function (s, el) { return (el || document).querySelector(s); };
  var $$ = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };

  function norm(s) {
    return (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  /* ------------------------------------------------------------ theme */
  $$('[data-action="theme"]').forEach(function (b) {
    b.addEventListener("click", function () {
      var t = doc.getAttribute("data-theme") === "dark" ? "light" : "dark";
      doc.setAttribute("data-theme", t);
      try { localStorage.setItem("tp-theme", t); } catch (e) { /* stockage indisponible */ }
    });
  });
  $$('[data-action="print"]').forEach(function (b) {
    b.addEventListener("click", function () { window.print(); });
  });

  /* ------------------------------------------------------------ tiroirs (mobile) */
  var scrim = document.createElement("div");
  scrim.className = "scrim";
  document.body.appendChild(scrim);
  function closeDrawers() {
    $$(".sidebar.open, .toc.open").forEach(function (el) { el.classList.remove("open"); });
    scrim.classList.remove("on");
  }
  $$("[data-open]").forEach(function (b) {
    b.addEventListener("click", function () {
      var el = document.getElementById(b.getAttribute("data-open"));
      var opening = !el.classList.contains("open");
      closeDrawers();
      if (opening) { el.classList.add("open"); scrim.classList.add("on"); }
    });
  });
  scrim.addEventListener("click", closeDrawers);
  $$(".toc a, .sidebar a").forEach(function (a) { a.addEventListener("click", closeDrawers); });

  /* ------------------------------------------------------------ sommaire actif */
  var tocLinks = $$(".toc-list a");
  var targets = tocLinks.map(function (a) { return document.getElementById(a.getAttribute("href").slice(1)); });
  var ticking = false;
  function spy() {
    ticking = false;
    var line = window.innerHeight * 0.3;
    var idx = -1;
    targets.forEach(function (el, i) { if (el && el.getBoundingClientRect().top <= line) idx = i; });
    if (window.innerHeight + window.scrollY >= document.body.scrollHeight - 4) idx = targets.length - 1;
    tocLinks.forEach(function (a, i) {
      var li = a.parentElement;
      li.classList.toggle("active", i === idx);
      li.classList.toggle("done", i < idx);
      if (i === idx) a.setAttribute("aria-current", "location"); else a.removeAttribute("aria-current");
    });
  }
  if (tocLinks.length) {
    window.addEventListener("scroll", function () {
      if (!ticking) { ticking = true; window.requestAnimationFrame(spy); }
    }, { passive: true });
    spy();
  }

  /* ------------------------------------------------------------ copie du code */
  $$(".btn-copy").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var code = btn.closest(".code").querySelector("code").textContent.replace(/\n$/, "");
      var label = btn.querySelector("span");
      function done(ok) {
        label.textContent = ok ? "Copié" : "Copie impossible";
        btn.classList.add("done");
        setTimeout(function () { label.textContent = "Copier"; btn.classList.remove("done"); }, 1600);
      }
      function fallback() {
        var ta = document.createElement("textarea");
        ta.value = code;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        var ok = false;
        try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
        ta.remove();
        done(ok);
      }
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(code).then(function () { done(true); }, fallback);
      } else {
        fallback();
      }
    });
  });

  /* ------------------------------------------------------------ visionneuse de figures */
  var lb = $("#lightbox");
  if (lb) {
    var lbImg = $("img", lb), lbCap = $(".lb-cap", lb);
    var zooms = $$("a.zoom");
    var cur = -1;
    var show = function (i) {
      cur = i;
      var a = zooms[i];
      lbImg.src = a.getAttribute("href");
      lbImg.alt = $("img", a).alt;
      lbCap.innerHTML = a.closest("figure").querySelector("figcaption").innerHTML;
      lb.hidden = false;
      lb.classList.remove("zoomed");
      document.body.classList.add("noscroll");
      $(".lb-close", lb).focus();
    };
    var hide = function () {
      lb.hidden = true;
      document.body.classList.remove("noscroll");
      if (cur >= 0) zooms[cur].focus();
    };
    zooms.forEach(function (a, i) {
      a.addEventListener("click", function (e) { e.preventDefault(); show(i); });
    });
    lb.addEventListener("click", function (e) {
      if (e.target === lbImg) { lb.classList.toggle("zoomed"); return; }
      if (e.target === lb || e.target.closest(".lb-close") || e.target.classList.contains("lb-stage")) hide();
    });
    document.addEventListener("keydown", function (e) {
      if (lb.hidden) return;
      if (e.key === "Escape") hide();
      else if (e.key === "ArrowRight" && cur < zooms.length - 1) show(cur + 1);
      else if (e.key === "ArrowLeft" && cur > 0) show(cur - 1);
    });
  }

  /* ------------------------------------------------------------ recherche */
  var INDEX = (window.TP_INDEX || []).map(function (e) {
    e._t = norm(e.title);
    e._n = norm(e.notions);
    e._all = norm([e.title, e.page, e.tp, e.mod, e.text].join(" "));
    return e;
  });
  function search(q) {
    var terms = norm(q).split(/\s+/).filter(Boolean);
    if (!terms.length) return [];
    var out = [];
    INDEX.forEach(function (e) {
      var score = 0;
      for (var i = 0; i < terms.length; i++) {
        var t = terms[i];
        if (e._all.indexOf(t) < 0) return;
        score += 1 + (e._t.indexOf(t) >= 0 ? 3 : 0) + (e._n.indexOf(t) >= 0 ? 1 : 0);
      }
      out.push({ e: e, s: score });
    });
    out.sort(function (a, b) { return b.s - a.s; });
    return out.slice(0, 40).map(function (r) { return r.e; });
  }
  function mark(text, q) {
    var html = esc(text);
    norm(q).split(/\s+/).filter(function (t) { return t.length > 1; }).forEach(function (t) {
      var n = norm(html), out = "", from = 0, k;
      while ((k = n.indexOf(t, from)) >= 0) {
        out += html.slice(from, k) + "<mark>" + html.slice(k, k + t.length) + "</mark>";
        from = k + t.length;
      }
      html = out + html.slice(from);
    });
    return html;
  }
  function snippet(text, q) {
    var t = norm(q).split(/\s+/)[0] || "";
    var k = norm(text).indexOf(t);
    var start = Math.max(0, k - 70);
    var s = (start > 0 ? "… " : "") + text.slice(start, start + 190) + (text.length > start + 190 ? " …" : "");
    return mark(s, q);
  }
  function render(list, el, q) {
    if (!list.length) {
      el.innerHTML = '<li class="r-empty">Aucun résultat pour « ' + esc(q) +
        " ». Essayez une notion : Shannon, FFT, Jury, PID, MCC.</li>";
      return;
    }
    el.innerHTML = list.map(function (e, i) {
      return '<li><a href="' + root + "/" + e.href + '"' + (i === 0 ? ' class="sel"' : "") + ">" +
        '<span class="r-where r-' + esc(e.m) + '">' + esc(e.mod + ", " + e.tp + ", " + e.q) + "</span>" +
        '<span class="r-title">' + mark(e.title, q) + "</span>" +
        '<span class="r-text">' + snippet(e.text, q) + "</span></a></li>";
    }).join("");
  }

  var dlg = $("#search-dlg"), input = $("#sd-input"), results = $("#sd-results");
  function openSearch() {
    if (!dlg) return;
    dlg.hidden = false;
    document.body.classList.add("noscroll");
    input.value = "";
    results.innerHTML = "";
    setTimeout(function () { input.focus(); }, 0);
  }
  function closeSearch() {
    if (!dlg || dlg.hidden) return;
    dlg.hidden = true;
    document.body.classList.remove("noscroll");
  }
  $$('[data-action="search"]').forEach(function (b) {
    b.addEventListener("click", function () {
      var home = $("#home-search");
      if (home) { home.focus(); home.scrollIntoView({ block: "center" }); } else { openSearch(); }
    });
  });
  $$('[data-action="close-search"]').forEach(function (b) { b.addEventListener("click", closeSearch); });
  if (dlg) {
    dlg.addEventListener("click", function (e) { if (e.target === dlg) closeSearch(); });
    input.addEventListener("input", function () { render(search(input.value), results, input.value); });
    input.addEventListener("keydown", function (e) {
      var items = $$("a", results), i = items.indexOf($("a.sel", results));
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        if (!items.length) return;
        var j = e.key === "ArrowDown" ? Math.min(items.length - 1, i + 1) : Math.max(0, i - 1);
        items.forEach(function (a) { a.classList.remove("sel"); });
        items[j].classList.add("sel");
        items[j].scrollIntoView({ block: "nearest" });
      } else if (e.key === "Enter" && i >= 0) {
        e.preventDefault();
        window.location.href = items[i].href;
        closeSearch();
      }
    });
  }
  document.addEventListener("keydown", function (e) {
    var typing = /input|textarea|select/i.test((e.target.tagName || "")) || e.target.isContentEditable;
    if (e.key === "Escape") { closeSearch(); closeDrawers(); return; }
    if ((e.key === "/" && !typing) || (e.key.toLowerCase() === "k" && (e.ctrlKey || e.metaKey))) {
      e.preventDefault();
      var home = $("#home-search");
      if (home) home.focus(); else openSearch();
    }
  });

  /* ------------------------------------------------------------ accueil : filtre par notion */
  var homeInput = $("#home-search"), homeRes = $("#home-results");
  if (homeInput) {
    var rows = $$(".tp-row");
    var blobs = {};
    INDEX.forEach(function (e) {
      var id = e.href.split("/")[1].split(".")[0];
      blobs[id] = (blobs[id] || "") + " " + e._all;
    });
    var chips = $$(".chip");
    var active = "";
    var apply = function () {
      var q = homeInput.value.trim();
      var terms = norm(q).split(/\s+/).filter(Boolean);
      rows.forEach(function (r) {
        var blob = r.getAttribute("data-notions") + " " + r.getAttribute("data-text") + " " + (blobs[r.getAttribute("data-page")] || "");
        var ok = (!active || blob.indexOf(active) >= 0) && terms.every(function (t) { return blob.indexOf(t) >= 0; });
        r.hidden = !ok;
      });
      var query = [active ? $('.chip[aria-pressed="true"]').textContent : "", q].join(" ").trim();
      if (query) { homeRes.hidden = false; render(search(query), homeRes, query); }
      else { homeRes.hidden = true; homeRes.innerHTML = ""; }
    };
    chips.forEach(function (c) {
      c.setAttribute("aria-pressed", "false");
      c.addEventListener("click", function () {
        var on = c.getAttribute("aria-pressed") !== "true";
        chips.forEach(function (o) { o.setAttribute("aria-pressed", "false"); });
        if (on) c.setAttribute("aria-pressed", "true");
        active = on ? c.getAttribute("data-notion") : "";
        apply();
      });
    });
    homeInput.addEventListener("input", apply);
  }

  /* ------------------------------------------------------------ accueil : oscilloscope
     x(t) = sin(2 pi f0 t + phi) echantillonne a fe ; sortie du bloqueur d'ordre zero ;
     si fe <= 2 f0, les echantillons decrivent une sinusoide apparente de frequence |f0 - k fe|. */
  var scope = $("#scope");
  if (scope) {
    var cfg = JSON.parse(scope.getAttribute("data-scope"));
    var W = 600, YC = 150, A = 100, EPS = 1e-9;
    var range = $("#fe-range", scope), out = $("#fe-out", scope), status = $("#scope-status", scope);
    var stemsG = $(".tr2", scope), stair = $(".tr3", scope), apparent = $(".tr4", scope);
    var X = function (t) { return (W * t / cfg.twin).toFixed(1); };
    var Y = function (v) { return (YC - A * v).toFixed(1); };
    var hz = function (v) { return String(Math.round(v * 100) / 100).replace(".", ","); };
    var FE = "f<sub>e</sub>", F0 = "f<sub>0</sub>";
    var draw = function (fe) {
      var f0 = cfg.f0, phi = cfg.phi, n = Math.floor(cfg.twin * fe + EPS), stems = "", d = "";
      for (var k = 0; k <= n; k++) {
        var t = k / fe, y = Y(Math.sin(2 * Math.PI * f0 * t + phi));
        stems += '<line x1="' + X(t) + '" y1="' + YC + '" x2="' + X(t) + '" y2="' + y + '"/>' +
          '<circle cx="' + X(t) + '" cy="' + y + '" r="4.2"/>';
        d += (k ? "H" + X(t) + "V" : "M" + X(t) + ",") + y;
      }
      stemsG.innerHTML = stems;
      stair.setAttribute("d", d + "H" + W);
      var alias = fe <= 2 * f0 + EPS, limit = Math.abs(fe - 2 * f0) < EPS;
      var delta = f0 - Math.round(f0 / fe) * fe, a = "";
      if (alias) {
        for (var i = 0; i <= 400; i++) {
          var tt = cfg.twin * i / 400;
          var v = limit ? Math.sin(phi) * Math.cos(2 * Math.PI * f0 * tt) : Math.sin(2 * Math.PI * delta * tt + phi);
          a += (i ? "L" : "M") + X(tt) + "," + Y(v);
        }
      }
      if (a) apparent.setAttribute("d", a); else apparent.removeAttribute("d");
      scope.classList.toggle("aliasing", alias);
      out.innerHTML = FE + " = " + hz(fe) + " Hz";
      range.setAttribute("aria-valuetext", hz(fe) + " Hz");
      var msg;
      if (!alias) {
        msg = FE + " = " + hz(fe) + " Hz, soit " + hz(fe / f0) + " échantillons par période : la condition de Shannon (" +
          FE + " &gt; 2" + F0 + " = " + hz(2 * f0) + " Hz) est respectée et le bloqueur suit le signal.";
      } else if (limit) {
        msg = FE + " = " + hz(fe) + " Hz = 2" + F0 + " : cas limite. Les échantillons alternent entre ±" + hz(Math.sin(phi)) +
          " ; l'amplitude reconstruite dépend de la phase de l'échantillonnage.";
      } else if (Math.abs(delta) < EPS) {
        msg = FE + " = " + F0 + " = " + hz(f0) + " Hz : tous les échantillons sont égaux, le signal échantillonné paraît constant.";
      } else {
        msg = FE + " = " + hz(fe) + " Hz &lt; 2" + F0 + " : repliement. Les échantillons décrivent une sinusoïde de " +
          hz(Math.abs(delta)) + " Hz au lieu de " + hz(f0) + " Hz.";
      }
      status.innerHTML = msg;
    };
    $(".scope-ctl", scope).hidden = false;
    range.addEventListener("input", function () {
      scope.classList.add("live");
      draw(cfg.fe[+range.value]);
    });
  }
})();
