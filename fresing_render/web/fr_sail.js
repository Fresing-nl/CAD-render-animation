// Fresing Render web 3D page: vessels that sail and things that float (task 0844b) – in a page only when it holds one
// (core/web3d_env.page_script). ST.sail (core/web3d_sail.py says what is in it) gives every group of parts its matrix at a
// second of the film; ``matrix`` is the twin of core/web3d_sail.matrix (the tests compare them: change both).
//
// The first part is plain JavaScript (node runs it in the tests); ``setup`` hangs the groups in the page's scene, moves them,
// carries the view along with a vessel and lets the sea draw its waves round the place where the app drew them.
(function (root) {
  'use strict';
  var A = {};
  var ONE = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];

  // ---------------------------------------------------------------- the numbers
  function table(t) {                        // steps from key to key -> frames and values
    var k = [], a = 0, i;
    for (i = 0; i < t.k.length; i++) k.push(a += t.k[i]);
    return { k: k, v: t.v.map(function (col, c) {
      var out = new Float64Array(col.length), sum = 0;
      for (var j = 0; j < col.length; j++) out[j] = (sum += col[j]) * t.s[c];
      return out;
    }) };
  }
  function seek(t, x) {                      // [kept frame before, after, share of the later one]
    var k = t.k, m = k.length;
    if (m < 2 || x <= k[0]) return [0, 0, 0];
    var lo = 0, hi = m - 1;
    while (lo < hi) { var mid = (lo + hi + 1) >> 1; if (k[mid] <= x) lo = mid; else hi = mid - 1; }
    lo = Math.min(lo, m - 2);
    return [lo, lo + 1, Math.min(Math.max((x - k[lo]) / (k[lo + 1] - k[lo]), 0), 1)];
  }
  function blend(t, x) {
    var s = seek(t, x);
    return t.v.map(function (c) { return c[s[0]] * (1 - s[2]) + c[s[1]] * s[2]; });
  }
  function slerp(qa, qb, w) {
    var cos = 0, i, n = 0, out = [0, 0, 0, 0], sa = 1 - w, sb = w;
    function unit(q) { var l = Math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]); return q.map(function (v) { return v / l; }); }
    qa = unit(qa); qb = unit(qb);
    for (i = 0; i < 4; i++) cos += qa[i] * qb[i];
    var dir = cos >= 0 ? 1 : -1, sin2 = 1 - cos * cos;
    if (sin2 > 2.3e-16) {
      var sn = Math.sqrt(sin2), len = Math.atan2(sn, cos * dir);
      sa = Math.sin(sa * len) / sn; sb = Math.sin(sb * len) / sn;
    }
    for (i = 0; i < 4; i++) out[i] = qa[i] * sa + qb[i] * sb * dir;
    return unit(out);
  }
  function shipMatrix(p, psi, way, ride, kind) {
    var h = kind === 'S' ? 0 : ride[0], r = kind === 'R' ? ride[1] : 0, t = kind === 'R' ? ride[2] : 0;
    var c = Math.cos(way[2]), s = Math.sin(way[2]), cr = Math.cos(r), sr = Math.sin(r), cp = Math.cos(t), sp = Math.sin(t);
    // Rz(turn) Ry(pitch) Rx(roll), rows
    var m = [[c * cp, c * sp * sr - s * cr, c * sp * cr + s * sr], [s * cp, s * sp * sr + c * cr, s * sp * cr - c * sr],
             [-sp, cp * sr, cp * cr]];
    var c0 = Math.cos(psi), s0 = Math.sin(psi), out = [], at = [way[0], way[1], p[2] + h], i;
    for (i = 0; i < 3; i++) m[i] = [m[i][0] * c0 - m[i][1] * s0, m[i][0] * s0 + m[i][1] * c0, m[i][2]];     // . Rz(-psi)
    for (i = 0; i < 3; i++) { out[i] = m[i][0]; out[4 + i] = m[i][1]; out[8 + i] = m[i][2];
                              out[12 + i] = at[i] - m[i][0] * p[0] - m[i][1] * p[1] - m[i][2] * p[2]; }
    out[3] = out[7] = out[11] = 0; out[15] = 1;
    return out;
  }

  // the block read; matrix(group's name, second of the film, sails, moves, the sea's second) -> 16 numbers, column by column
  A.read = function (block, vessel, M) {
    var fps = block.fps;
    var ships = block.ships.map(function (h) {
      return { name: h.name, sails: h.sails, pivot: h.pivot, psi: h.psi, live: h.live, way: table(h.way), ride: table(h.ride) };
    });
    var floats = block.floats.map(function (f) {
      return { before: f['with'], from: f.from, c: f.c, d: table(f.d), q: table(f.q) };
    });
    function shipOf(name) {                  // [R | L | S, number], null: no ship's
      if (name === '') return ['R', 0];
      if (name === 'LEVEL') return ['L', 0];
      return name === 'STILL' || name[0] === 'F' ? null : [name[0], +name.slice(1)];
    }
    function matrix(name, s, sails, moves, sea) {
      if (name === 'STILL') return ONE.slice();
      if (name[0] === 'F') {
        var f = floats[+name.slice(1)], x = s * fps - f.from, i;
        if (!sails || x < 0) return matrix(f.before, s, sails, moves, sea);
        var k = seek(f.q, x), q = slerp([0, 1, 2, 3].map(function (c) { return f.q.v[c][k[0]]; }),
                                        [0, 1, 2, 3].map(function (c) { return f.q.v[c][k[1]]; }), k[2]);
        var d = blend(f.d, x), a = q[0], b = q[1], c = q[2], w = q[3];
        var o = [1 - 2 * (b * b + c * c), 2 * (a * b + w * c), 2 * (a * c - w * b), 0,
                 2 * (a * b - w * c), 1 - 2 * (a * a + c * c), 2 * (b * c + w * a), 0,
                 2 * (a * c + w * b), 2 * (b * c - w * a), 1 - 2 * (a * a + b * b), 0, 0, 0, 0, 1];
        for (i = 0; i < 3; i++) o[12 + i] = f.c[i] + d[i] - o[i] * f.c[0] - o[4 + i] * f.c[1] - o[8 + i] * f.c[2];
        return o;
      }
      if (!ships.length) return vessel && moves ? M.vesselMatrix(vessel, sea, name) : ONE.slice();
      var g = shipOf(name), h = ships[g[1]], way, ride;
      if (sails) { way = blend(h.way, s * fps); ride = blend(h.ride, s * fps); }
      else { way = [h.pivot[0], h.pivot[1], h.psi];
             ride = [M.channel(h.live.heave, sea), M.channel(h.live.roll, sea), M.channel(h.live.pitch, sea)]; }
      return shipMatrix(h.pivot, h.psi, way, moves ? ride : [0, 0, 0], g[0]);
    }
    var mid = block.mid ? table(block.mid) : null;
    return { ships: ships, floats: floats, matrix: matrix, fps: fps, mid: mid,
             // how far vessel k's pivot is from where she was put [x, y]
             gone: function (k, s) { var h = ships[k], w = blend(h.way, s * fps); return [w[0] - h.pivot[0], w[1] - h.pivot[1]]; },
             middle: function (s) { return mid ? blend(mid, s * fps) : [0, 0]; } };
  };

  // ---------------------------------------------------------------- on the page
  // o: {T, M, ST, toThree, page, on()} – on(): [sails, moves] as the visitor has switched them
  A.setup = function (o) {
    var T = o.T, ST = o.ST, page = o.page, X = A.read(ST.sail, ST.vessel, o.M);
    var groups = {}, top = null;
    var now = { s: 0, sails: true, moves: true, sea: 0 }, uMid = { value: new T.Vector2() };
    var follow = -1, at = new T.Vector3(), step = new T.Vector3();
    var S = { ships: X.ships, read: X, seen: ST.sail.far || 0 };

    S.hang = function (parent, main, level, still) {      // the page's own three groups and what they hang from
      top = parent;
      groups[''] = main; groups.LEVEL = level; groups.STILL = still;
    };
    S.group = function (name) {              // the group of that name, made when it is asked for
      if (!groups[name]) {
        var g = groups[name] = new T.Group();
        g.name = 'fr-sail-' + name;
        g.matrixAutoUpdate = false;
        top.add(g);
      }
      return groups[name];
    };
    S.others = function () {                 // the groups the page does not know itself
      return Object.keys(groups).filter(function (n) { return n && n !== 'LEVEL' && n !== 'STILL'; })
        .map(function (n) { return groups[n]; });
    };
    // the moment: s = second of the film, own = the sea's own clock (sails off). Gives the second the sea shows: with vessels
    // that sail it is the film's, so each lies on the water it was worked out on, also when the film starts again
    S.time = function (s, own) {
      var w = o.on();
      now = { s: s, sails: w[0], moves: w[1], sea: w[0] ? ST.time.start + s : own };
      var m = now.sails ? X.middle(s) : [0, 0];
      uMid.value.set(m[0], m[1]);
      return now.sea;
    };
    S.matrix = function (name) { return X.matrix(name, now.s, now.sails, now.moves, now.sea); };
    S.move = function () {
      Object.keys(groups).forEach(function (n) {
        if (n === 'STILL') return;
        groups[n].matrix.copy(o.toThree(S.matrix(n)));
        groups[n].matrixWorldNeedsUpdate = true;
      });
    };
    // what fr_ride.js asks for: a group's matrix now, or as the file has it at a moment of the film (a number)
    S.forRides = { vesselMatrix: function (_v, t, name) {
      return t === now ? S.matrix(name) : X.matrix(name, t - ST.time.start, true, true, t);
    } };
    S.now = function () { return now; };

    // ---- the view: it stays where it is (-1) or goes with vessel k: her way, never her heave, roll or turn
    function gone(k, out) {
      if (!X.ships[k] || !now.sails) return out.set(0, 0, 0);
      var g = X.gone(k, now.s);
      return out.set(g[0], 0, -g[1]);
    }
    S.at = at;                               // how far the view has gone along: a saved view's place is this much on
    S.following = function () { return follow; };
    S.carry = function (points) {            // before a picture: the view's points moved on
      gone(follow, step);
      step.sub(at);
      if (!step.lengthSq()) return false;
      at.add(step);
      points.forEach(function (p) { if (p) p.add(step); });
      return true;
    };
    S.along = function (v) {                 // a view as it was made (every vessel where it was put), where the view is now
      return { pos: v.pos.clone().add(at), target: v.target.clone().add(at), fov: v.fov };
    };
    // vessel k's middle now (three), and how long she is
    S.place = function (k, out) {
      gone(k, out);
      if (!X.ships[k]) return out;
      var p = X.ships[k].pivot;
      return out.add(new T.Vector3(p[0], p[2], -p[1]));
    };
    S.follow = function (k) {                // no camera is moved here (fr_page.js)
      follow = X.ships[k] ? k : -1;
      gone(follow, at);
      if (page.three) page.three.vessel = S.group(follow > 0 ? 'R' + follow : '');      // the part tools measure and cut in her coordinates
    };
    S.state = function () {                  // tests, the PC check
      return { sails: now.sails, moves: now.moves, time: now.s, sea: now.sea, follow: follow, at: at.toArray(),
               groups: Object.keys(groups), middle: uMid.value.toArray(),
               ships: X.ships.map(function (h, k) { return { name: h.name, at: X.matrix(k ? 'R' + k : '', now.s, now.sails, now.moves, now.sea) }; }) };
    };

    // ---- the sea: its waves fade out round the place the app drew them round (its camera's), as the vessels' own motion has it
    S.sea = function (material) {
      if (!X.mid) return;
      var before = material.onBeforeCompile;
      function swap(text, pairs) {
        pairs.forEach(function (p) {
          if (text.indexOf(p[0]) < 0) { page.errors.push('sail: the water\'s shader has changed (' + p[0] + ')'); return; }
          text = text.split(p[0]).join(p[1]);
        });
        return text;
      }
      material.onBeforeCompile = function (sh, r) {
        before.call(material, sh, r);
        sh.uniforms.uSailMid = uMid;
        var own = !!(ST.sea.rows && ST.sea.rows.length);
        sh.vertexShader = 'uniform vec2 uSailMid;\n' + swap(sh.vertexShader, own ? [['length(rest)', 'length(rest - uSailMid)']]
          : [['length(bxy)', 'length(bxy - uSailMid)']]);
        if (own) sh.fragmentShader = 'uniform vec2 uSailMid;\n' + swap(sh.fragmentShader, [['r = length(vRest)', 'r = length(vRest - uSailMid)']]);
      };
    };
    return S;
  };

  root.FRSail = A;
  if (typeof module !== 'undefined' && module.exports) module.exports = A;
})(typeof window !== 'undefined' ? window : globalThis);
