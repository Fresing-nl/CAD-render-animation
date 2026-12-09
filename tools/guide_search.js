/* Fresing Render user guide – the search (task 0537a). GPL-3.0-or-later, our own code.
   The same rules as fresing_render/core/guide_search.py, line for line: tests/test_guide_search.py runs both on the
   same questions and on ~200 made-up ones and wants the same sections in the same order. Change both together. */
var FRSearch = (function () {
  "use strict";
  var STOP = {};
  "a an the of to in on my i how do does is are where what can it and or with for".split(" ").forEach(function (w) { STOP[w] = 1; });
  var FIELDS = ["t", "k", "o", "x"], WEIGHT = [4, 3, 2, 1];
  var SAME = 10, START = 7, TYPO = 5, START_MIN = 3, TYPO_MIN = 5, TEXT_CAP = 8, COVER = 30, TYPO_GATE = 3, LIMIT = 12;
  var LEVEL = { 2: 30, 3: 15, 4: 5, 5: 0 };
  var BEFORE = 60, LENGTH = 170;

  function norm(text) {
    text = text.normalize("NFD").replace(/[̀-ͯ]/g, "");
    text = text.replace(/[A-Z]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) + 32); });
    return text.replace(/([a-z0-9])-(?=[a-z0-9])/g, "$1");
  }
  function stem(w) {
    if (w.length > 4 && w.slice(-3) === "ies") return w.slice(0, -3) + "y";
    if (w.length > 3 && w.slice(-1) === "s" && w.slice(-2) !== "ss") return w.slice(0, -1);
    return w;
  }
  function words(text) {
    var m = norm(text || "").match(/[a-z0-9]+/g) || [], out = [];
    for (var i = 0; i < m.length; i++) if (!STOP[m[i]]) out.push(stem(m[i]));
    return out;
  }
  function name(title) { return title.split(/: | – /)[0]; }
  function cover(tw, typed) {
    if (!tw.length) return 0;
    var hit = 0;
    tw.forEach(function (w) {
      if (typed.some(function (t) { return w === t || (t.length >= START_MIN && w.indexOf(t) === 0); })) hit++;
    });
    return Math.floor(COVER * hit / tw.length);
  }
  function rarity(found, size) { return found * 12 <= size ? 3 : found * 4 <= size ? 2 : 1; }
  function near(a, b) {
    if (a === b || Math.abs(a.length - b.length) > 1) return false;
    if (a.length === b.length) {
      var d = [];
      for (var i = 0; i < a.length; i++) if (a[i] !== b[i]) d.push(i);
      return d.length === 1 || (d.length === 2 && d[1] === d[0] + 1 && a[d[0]] === b[d[1]] && a[d[1]] === b[d[0]]);
    }
    var s = a.length < b.length ? a : b, lg = a.length < b.length ? b : a, j = 0;
    while (j < s.length && s[j] === lg[j]) j++;
    return s.slice(j) === lg.slice(j + 1);
  }

  function Search(entries) {
    this.entries = entries;
    this.post = Object.create(null);
    this.titleWords = [];
    for (var i = 0; i < entries.length; i++) {
      if (entries[i].alias) { this.titleWords.push([[], []]); continue; }
      for (var f = 0; f < 4; f++) {
        var ws = words(entries[i][FIELDS[f]] || "");
        for (var n = 0; n < ws.length; n++) {
          var p = this.post[ws[n]] || (this.post[ws[n]] = new Map());
          var c = p.get(i);
          if (!c) { c = [0, 0, 0, 0]; p.set(i, c); }
          c[f] += 1;
        }
      }
      this.titleWords.push([uniqSorted(words(entries[i].t)), uniqSorted(words(name(entries[i].t)))]);
    }
    this.vocab = Object.keys(this.post).sort();
    this.size = entries.filter(function (e) { return !e.alias; }).length;
  }
  function uniqSorted(a) {
    var s = a.slice().sort(), out = [];
    for (var i = 0; i < s.length; i++) if (!i || s[i] !== s[i - 1]) out.push(s[i]);
    return out;
  }

  Search.prototype._matches = function (q, typos) {
    var got = new Map(), cands = [], vocab = this.vocab, i;
    if (this.post[q]) cands.push([q, SAME]);
    if (q.length >= START_MIN) for (i = 0; i < vocab.length; i++) if (vocab[i] !== q && vocab[i].indexOf(q) === 0) cands.push([vocab[i], START]);
    if (typos && q.length >= TYPO_MIN) for (i = 0; i < vocab.length; i++) if (vocab[i].length >= TYPO_MIN && near(q, vocab[i])) cands.push([vocab[i], TYPO]);
    for (var k = 0; k < cands.length; k++) {
      var w = cands[k][0], tier = cands[k][1];
      this.post[w].forEach(function (c, e) {
        var g = got.get(e);
        if (!g) { g = [0, 0, [], []]; got.set(e, g); }      // best points, text count, words, typo words
        for (var f = 0; f < 4; f++) if (c[f] && WEIGHT[f] * tier > g[0]) g[0] = WEIGHT[f] * tier;
        if (tier !== TYPO) g[1] += c[3];
        g[2].push(w);
        if (tier === TYPO) g[3].push(w);
      });
    }
    var out = new Map(), rare = rarity(got.size, this.size);
    got.forEach(function (g, e) { out.set(e, [rare * (g[0] + Math.min(g[1], TEXT_CAP)), g[2], g[3]]); });
    return out;
  };

  Search.prototype._score = function (qs, typos) {
    var found = new Map(), self = this;
    qs.forEach(function (q) {
      self._matches(q, typos).forEach(function (m, e) {
        var s = found.get(e);
        if (!s) { s = [0, [], [], 0, []]; found.set(e, s); }
        s[0] += m[0];
        s[1] = s[1].concat(m[1]);
        m[2].forEach(function (w) { if (s[2].indexOf(w) < 0) s[2].push(w); });
        s[3] += 1;
        s[4].push(q);
      });
    });
    var out = [];
    found.forEach(function (s, e) {
      var pts = s[0], tw = self.titleWords[e];
      pts += Math.max(cover(tw[0], s[4]), cover(tw[1], s[4]));
      pts += LEVEL[self.entries[e].l];
      out.push([pts, e, s[1], s[2], s[3]]);
    });
    return out;
  };

  function order(rows) { return rows.sort(function (a, b) { return (b[0] - a[0]) || (a[1] - b[1]); }); }

  Search.prototype.find = function (text, limit) {
    limit = limit || LIMIT;
    var qs = [];
    words(text).forEach(function (q) { if (qs.indexOf(q) < 0) qs.push(q); });
    if (!qs.length) return [];
    var exact = order(this._score(qs, false).filter(function (r) { return r[4] === qs.length; }));
    var rows = exact.map(function (r) { return [r, false, false]; });
    if (exact.length < TYPO_GATE) {
      var seen = {};
      exact.forEach(function (r) { seen[r[1]] = 1; });
      order(this._score(qs, true).filter(function (r) { return r[4] === qs.length && !seen[r[1]]; }))
        .forEach(function (r) { rows.push([r, true, false]); });
    }
    if (!rows.length) {
      rows = this._score(qs, true).sort(function (a, b) { return (b[4] - a[4]) || (b[0] - a[0]) || (a[1] - b[1]); })
        .map(function (r) { return [r, r[3].length > 0, true]; });
    }
    var self = this;
    return rows.slice(0, limit).map(function (x) { return self._result(x[0], x[1], x[2]); });
  };

  Search.prototype._result = function (r, typo, partial) {
    var e = this.entries[r[1]], marked = uniqSorted(r[2]);
    return { id: e.id, title: e.t, path: e.p, line: snippet(e.x || "", marked), img: e.img || "", score: r[0],
             typo: typo, partial: partial, close: typo ? r[3].slice().sort() : [], marked: marked };
  };

  var RAW = /[A-Za-z0-9À-ɏ]+(?:-[A-Za-z0-9À-ɏ]+)*/g;
  function snippet(text, marked) {
    var set = {}, at = 0, m;
    marked.forEach(function (w) { set[w] = 1; });
    RAW.lastIndex = 0;
    while ((m = RAW.exec(text))) {
      if (words(m[0]).some(function (w) { return set[w]; })) { at = m.index; break; }
    }
    var a = Math.max(0, at - BEFORE);
    if (a) { var sp = text.indexOf(" ", a); a = (sp >= 0 && sp < at) ? sp + 1 : a; }
    var end = a + LENGTH;
    if (end < text.length) { var sp2 = text.lastIndexOf(" ", end - 1); end = (sp2 > at && sp2 >= a) ? sp2 : end; }
    return (a ? "… " : "") + text.slice(a, end) + (end < text.length ? " …" : "");
  }

  return { Search: Search, words: words, near: near, norm: norm, snippet: snippet, LIMIT: LIMIT };
})();
if (typeof module !== "undefined") module.exports = FRSearch;
