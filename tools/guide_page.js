/* Fresing Render user guide – the search box and the folding contents (task 0537a). GPL-3.0-or-later, our own code.
   The search itself is FRSearch (tools/guide_search.js, the rules of fresing_render/core/guide_search.py). */
(function () {
  "use strict";
  var q = document.getElementById("fr-q"), res = document.getElementById("fr-res"), box = document.getElementById("fr-search");
  if (!q || !res) return;
  var search = null, sel = 0;
  function index() {
    if (!search) {
      var t0 = performance.now();
      search = new FRSearch.Search(JSON.parse(document.getElementById("fr-index").textContent));
      window.FR_INDEX_MS = Math.round(performance.now() - t0);
    }
    return search;
  }
  function esc(s) {
    return s.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  }
  // the words that matched, marked: a word of the line whose search word is one of them
  function marked(line, words) {
    var set = {};
    words.forEach(function (w) { set[w] = 1; });
    return esc(line).replace(/[A-Za-z0-9À-ɏ]+(?:-[A-Za-z0-9À-ɏ]+)*/g, function (w) {
      return FRSearch.words(w).some(function (x) { return set[x]; }) ? "<mark>" + w + "</mark>" : w;
    });
  }
  // the section's first picture is in this page: take it from there (the index holds only its file name)
  var pics = {};
  function picture(id) {
    if (id in pics) return pics[id];
    var el = document.getElementById(id), src = "";
    for (var n = 0; el && n < 80; n++) {
      el = el.nextElementSibling;
      if (!el || (n > 0 && el.tagName === "A" && el.id)) break;
      var img = el.tagName === "IMG" ? el : el.querySelector && el.querySelector("img");
      if (img) { src = img.src; break; }
    }
    return (pics[id] = src);
  }
  function place() {                       // under the box, never over it
    var r = q.getBoundingClientRect();
    res.style.top = Math.round(r.bottom + 6) + "px";
    res.style.left = Math.round(Math.max(16, Math.min(r.left, window.innerWidth - res.offsetWidth - 16))) + "px";
  }
  function row(h, i) {
    var pic = h.img ? picture(h.id) : "";
    return '<a href="#' + esc(h.id) + '" data-id="' + esc(h.id) + '"' + (i === sel ? ' class="sel"' : "") + ">" +
      '<div><div class="p">' + esc(h.path) + '</div><div class="t">' + marked(h.title, h.marked) + "</div>" +
      '<div class="s">' + marked(h.line, h.marked) + "</div></div>" +
      (pic ? '<img src="' + pic + '" alt="">' : "<span></span>") + "</a>";
  }
  function show() {
    var text = q.value.trim();
    if (!text) { res.hidden = true; return; }
    var t0 = performance.now(), hits = index().find(text), ms = Math.round(performance.now() - t0), out = [], also = false;
    window.FR_LAST_MS = ms;
    sel = 0;
    if (!hits.length) {
      res.innerHTML = '<div class="none">Nothing found for “' + esc(text) + '”. Try another word, or fewer words.</div>';
    } else {
      if (hits[0].partial) out.push('<div class="also">No section has all these words – the closest:</div>');
      hits.forEach(function (h, i) {
        if (h.typo && !also && !h.partial) {
          var close = [];
          hits.forEach(function (x) { if (x.typo) x.close.forEach(function (w) { if (close.indexOf(w) < 0) close.push(w); }); });
          out.push('<div class="also">' + (i ? "Also close to: " : "Not found as typed – close to: ") + "<b>" +
                   esc(close.join(", ")) + "</b></div>");
          also = true;
        }
        out.push(row(h, i));
      });
      out.push('<div class="hint">' + hits.length + (hits.length === 1 ? " section" : " sections") +
               " · ↑ ↓ to choose, Enter to open, Esc to close</div>");
      res.innerHTML = out.join("");
    }
    res.hidden = false;
    place();
  }
  function go(id) {
    res.hidden = true;
    location.hash = id;
    var a = document.getElementById(id), h = a && a.nextElementSibling;
    if (h) { h.classList.remove("flash"); void h.offsetWidth; h.classList.add("flash"); }
    follow();
  }
  q.addEventListener("input", show);
  q.addEventListener("focus", function () { index(); if (q.value.trim()) show(); });
  q.addEventListener("keydown", function (e) {
    var items = res.querySelectorAll("a");
    if ((e.key === "ArrowDown" || e.key === "ArrowUp") && !res.hidden) {
      e.preventDefault();
      if (!items.length) return;
      items[sel].classList.remove("sel");
      sel = (sel + (e.key === "ArrowDown" ? 1 : items.length - 1)) % items.length;
      items[sel].classList.add("sel");
      items[sel].scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter" && items.length && !res.hidden) {
      e.preventDefault();
      go(items[sel].dataset.id);
    } else if (e.key === "Escape") {
      if (!res.hidden) res.hidden = true; else q.blur();
      e.stopPropagation();
    }
  });
  res.addEventListener("click", function (e) {
    var a = e.target.closest("a");
    if (!a) return;
    e.preventDefault();
    go(a.dataset.id);
  });
  document.addEventListener("keydown", function (e) {
    var typing = /^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName || "");
    if ((e.key === "k" || e.key === "K") && (e.ctrlKey || e.metaKey) && !e.altKey) {
      e.preventDefault(); q.focus(); q.select();
    } else if (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) {
      e.preventDefault(); q.focus(); q.select();
    } else if (e.key === "Escape" && !res.hidden) {
      res.hidden = true;
    }
  });
  document.addEventListener("click", function (e) {
    if (!e.target.closest("#fr-res") && !e.target.closest("#fr-search")) res.hidden = true;
  });
  window.addEventListener("resize", function () { if (!res.hidden) place(); });
  if (box) box.title = "Search the guide: type a word (Ctrl+K or / jumps here)";

  // the contents: chapters folded, the one you read open, your section marked
  var links = Array.prototype.slice.call(document.querySelectorAll(".toc.fold a[href^='#']"));
  var targets = links.map(function (l) { return document.getElementById(l.getAttribute("href").slice(1)); });
  var current = -1;
  function follow() {
    var best = -1;
    for (var i = 0; i < targets.length; i++) {
      if (!targets[i]) continue;
      if (targets[i].getBoundingClientRect().top < 140) best = i; else break;
    }
    if (best === current) return;
    current = best;
    links.forEach(function (l, i) { l.classList.toggle("here", i === best); });
    if (best < 0) return;
    var d = links[best].closest("details");
    if (d && !d.open) {
      document.querySelectorAll(".toc.fold details[open]").forEach(function (o) { if (o !== d) o.open = false; });
      d.open = true;
    }
    var nav = links[best].closest("nav"), r = links[best].getBoundingClientRect();
    if (nav && (r.top < 0 || r.bottom > window.innerHeight)) links[best].scrollIntoView({ block: "nearest" });
  }
  var ticking = false;
  window.addEventListener("scroll", function () {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () { ticking = false; follow(); });
  }, { passive: true });
  window.addEventListener("hashchange", function () { setTimeout(follow, 0); });
  window.addEventListener("load", follow);
  follow();
  window.FR_FOLLOW = follow;
})();
