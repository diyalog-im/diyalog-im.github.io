/* Diyalog site behaviour: theme, menus, code copy, docs TOC and search. No dependencies. */
(function () {
  "use strict";
  var root = document.documentElement;

  /* ---------- Theme (same localStorage key the old Docusaurus site used) ---------- */
  function currentTheme() {
    var set = root.getAttribute("data-theme");
    if (set) return set;
    return window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) {}
    });
  });

  /* ---------- Disclosure helpers ---------- */
  function wireToggle(btn, panel, onOpen) {
    if (!btn || !panel) return;
    btn.addEventListener("click", function () {
      var open = panel.classList.toggle("open");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      if (open && onOpen) onOpen();
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && panel.classList.contains("open")) {
        panel.classList.remove("open");
        btn.setAttribute("aria-expanded", "false");
        btn.focus();
      }
    });
  }
  wireToggle(document.querySelector("[data-menu-toggle]"), document.getElementById("drawer"));
  var side = document.getElementById("docSide");
  wireToggle(document.querySelector("[data-docs-toggle]"), side);

  /* Keep the active sidebar link in view on long docs menus. */
  if (side) {
    var active = side.querySelector("a.on");
    if (active && side.scrollHeight > side.clientHeight) {
      side.scrollTop = Math.max(0, active.offsetTop - side.clientHeight / 3);
    }
  }

  /* ---------- Code blocks: language label + copy ---------- */
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    return new Promise(function (resolve, reject) {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand("copy") ? resolve() : reject(); } catch (e) { reject(e); }
      document.body.removeChild(ta);
    });
  }
  document.querySelectorAll(".codeblock").forEach(function (block) {
    var pre = block.querySelector("pre");
    if (!pre) return;
    var lang = pre.getAttribute("data-lang");
    if (lang && lang !== "text") block.setAttribute("data-lang", lang);
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "copy-btn";
    btn.textContent = "Copy";
    btn.setAttribute("aria-label", "Copy code to clipboard");
    btn.addEventListener("click", function () {
      copyText(pre.innerText.replace(/\n$/, "")).then(function () {
        btn.textContent = "Copied";
      }, function () {
        btn.textContent = "Press Ctrl+C";
      });
      setTimeout(function () { btn.textContent = "Copy"; }, 1800);
    });
    block.appendChild(btn);
  });

  /* ---------- "On this page" highlight ---------- */
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll(".toc a[href^='#']"));
  if (tocLinks.length && "IntersectionObserver" in window) {
    var byId = {};
    var heads = tocLinks.map(function (a) {
      var id = decodeURIComponent(a.getAttribute("href").slice(1));
      byId[id] = a;
      return document.getElementById(id);
    }).filter(Boolean);
    var visible = {};
    function mark() {
      var current = null;
      for (var i = 0; i < heads.length; i++) {
        if (visible[heads[i].id]) { current = heads[i].id; break; }
      }
      if (!current) {
        // Nothing in view: use the last heading above the viewport.
        for (var j = heads.length - 1; j >= 0; j--) {
          if (heads[j].getBoundingClientRect().top < 120) { current = heads[j].id; break; }
        }
      }
      tocLinks.forEach(function (a) { a.classList.remove("on"); });
      if (current && byId[current]) byId[current].classList.add("on");
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { visible[en.target.id] = en.isIntersecting; });
      mark();
    }, { rootMargin: "-70px 0px -60% 0px" });
    heads.forEach(function (h) { io.observe(h); });
  }

  /* ---------- Docs search ---------- */
  var dlg = document.getElementById("searchDlg");
  if (!dlg || typeof dlg.showModal !== "function") {
    document.querySelectorAll("[data-search-open]").forEach(function (b) { b.hidden = true; });
    return;
  }
  var input = dlg.querySelector("[data-search-input]");
  var list = dlg.querySelector("[data-search-results]");
  var lang = dlg.getAttribute("data-lang") || "en";
  var index = null;
  var results = [];
  var selected = 0;
  var labels = lang === "tr"
    ? { empty: "Sonuç bulunamadı.", hint: "Aramak için yazın." }
    : { empty: "No results.", hint: "Type to search the docs." };

  function load() {
    if (index) return Promise.resolve(index);
    return fetch("/assets/site/search-index.json").then(function (r) { return r.json(); }).then(function (data) {
      index = data.map(function (d) {
        return { d: d, t: d.t.toLowerCase(), h: d.h.join(" • ").toLowerCase(), x: d.x.toLowerCase() };
      });
      return index;
    });
  }

  function escapeHtml(s) {
    return s.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  }
  function highlight(text, terms) {
    var out = escapeHtml(text);
    terms.forEach(function (t) {
      if (!t) return;
      out = out.replace(new RegExp("(" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "ig"), "<mark>$1</mark>");
    });
    return out;
  }
  function snippet(item, terms) {
    var src = item.d.x;
    var low = item.x;
    var at = low.indexOf(terms[0]);
    if (at < 0) {
      var hi = item.h.indexOf(terms[0]);
      if (hi >= 0) return item.d.h.join(" • ");
      return src.slice(0, 120);
    }
    var start = Math.max(0, at - 40);
    return (start ? "…" : "") + src.slice(start, start + 140);
  }

  function search(q) {
    var terms = q.toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) return [];
    var scored = [];
    index.forEach(function (item) {
      var score = 0;
      for (var i = 0; i < terms.length; i++) {
        var t = terms[i], s = 0;
        if (item.t.indexOf(t) >= 0) s += item.t.indexOf(t) === 0 ? 12 : 8;
        if (item.h.indexOf(t) >= 0) s += 4;
        if (item.x.indexOf(t) >= 0) s += 1;
        if (!s) return;
        score += s;
      }
      if (item.d.l === lang) score += 3;
      scored.push({ item: item, score: score });
    });
    scored.sort(function (a, b) { return b.score - a.score; });
    return scored.slice(0, 12).map(function (s) { return s.item; });
  }

  function render() {
    var q = input.value.trim();
    var terms = q.toLowerCase().split(/\s+/).filter(Boolean);
    results = q ? search(q) : [];
    selected = 0;
    if (!q) { list.innerHTML = '<li class="empty">' + labels.hint + "</li>"; return; }
    if (!results.length) { list.innerHTML = '<li class="empty">' + labels.empty + "</li>"; return; }
    list.innerHTML = results.map(function (r, i) {
      var tag = r.d.l === "tr" ? " (TR)" : "";
      return '<li><a role="option" id="sr-' + i + '" href="' + r.d.u + '"' + (i === 0 ? ' aria-selected="true"' : "") + ">" +
        "<b>" + highlight(r.d.t, terms) + tag + "</b><span>" + highlight(snippet(r, terms), terms) + "</span></a></li>";
    }).join("");
    input.setAttribute("aria-activedescendant", "sr-0");
  }

  function move(delta) {
    var links = list.querySelectorAll("a");
    if (!links.length) return;
    links[selected].removeAttribute("aria-selected");
    selected = (selected + delta + links.length) % links.length;
    links[selected].setAttribute("aria-selected", "true");
    links[selected].scrollIntoView({ block: "nearest" });
    input.setAttribute("aria-activedescendant", links[selected].id);
  }

  function open() {
    if (dlg.open) return;
    dlg.showModal();
    input.focus();
    input.select();
    load().then(render, function () { list.innerHTML = '<li class="empty">Search is unavailable right now.</li>'; });
  }

  document.querySelectorAll("[data-search-open]").forEach(function (b) { b.addEventListener("click", open); });
  input.addEventListener("input", function () { if (index) render(); });
  input.addEventListener("keydown", function (e) {
    if (e.key === "ArrowDown") { e.preventDefault(); move(1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); move(-1); }
    else if (e.key === "Enter" && results[selected]) { e.preventDefault(); location.href = results[selected].d.u; }
  });
  dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
  document.addEventListener("keydown", function (e) {
    var typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement && document.activeElement.tagName);
    if ((e.key === "k" || e.key === "K") && (e.ctrlKey || e.metaKey)) { e.preventDefault(); open(); }
    else if (e.key === "/" && !typing && !dlg.open) { e.preventDefault(); open(); }
  });
})();
