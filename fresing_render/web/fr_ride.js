// Fresing Render web 3D page: a cable, hose or chain between two things that move apart (task 0866a) – a lay cable from the
// ship to the seabed, a hose from the ship to the quay. In a page only when it holds one (core/web3d_env.page_script).
//
// The page moves everything in the ship's group with the ship. Such a line hangs in one group (extras rb) and carries,
// per point and kept moment, how much of it goes with each other group (rw, 0 … 65535 of rg's groups). Its points stand
// as in the app while the sea's clock and the animation's agree; the animation starts again, stands or follows a
// slider while the ship goes on – then each point is moved by the difference, its share of each group's: it stays on its
// wheels and on the seabed. core/web3d_ride.py ``matrices`` and ``ride`` are the twin of this in Python (the tests compare them).
// Plain JavaScript without three.js but for ``node`` (parts that move as one piece); node runs this file in the tests.
(function (root) {
  'use strict';

  function mul(a, b) {                       // 4x4, column-major
    var o = new Array(16), r, c;
    for (c = 0; c < 4; c++) for (r = 0; r < 4; r++)
      o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
    return o;
  }

  function inv(m) {                          // of an affine matrix
    var a = m[0], b = m[4], c = m[8], d = m[1], e = m[5], f = m[9], g = m[2], h = m[6], i = m[10];
    var A = e * i - f * h, B = f * g - d * i, C = d * h - e * g, det = a * A + b * B + c * C;
    var o = [A / det, B / det, C / det, 0, (c * h - b * i) / det, (a * i - c * g) / det, (b * g - a * h) / det, 0,
             (b * f - c * e) / det, (c * d - a * f) / det, (a * e - b * d) / det, 0, 0, 0, 0, 1];
    for (var r = 0; r < 3; r++) o[12 + r] = -(o[r] * m[12] + o[4 + r] * m[13] + o[8 + r] * m[14]);
    return o;
  }

  var ONE = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  var R = { clock: null, nodes: [] };

  // [D per group]: what a point that goes with each of ``groups`` is moved by, in the node's parent (Blender's axes)
  R.matrices = function (M, vessel, on, ts, ta, base, groups) {
    function g(t, mode) { return vessel ? M.vesselMatrix(vessel, t, mode) : ONE; }
    var back = inv(on ? g(ts, base) : ONE), then = g(ta, base);
    return groups.map(function (m) { return mul(mul(back, on ? g(ts, m) : ONE), mul(inv(g(ta, m)), then)); });
  };

  // the moment now: the ship's motion shown, the sea's second, the animation's second (from its start and as the sea's)
  R.now = function (M, vessel, on, ts, t, start) {
    R.clock = { M: M, vessel: vessel, on: !!on, ts: ts, t: t, ta: start + t };
  };

  function now(spec, node) {                 // the groups' moves in the node's own coordinates, and what they hang from
    var c = R.clock;
    var D = R.matrices(c.M, c.vessel, c.on, c.ts, c.ta, spec.rb || '', spec.rg);
    if (!node) return D;
    var back = inv(node);
    return D.map(function (d) { return mul(mul(back, d), node); });
  }

  // the points ``cp`` (n of them) of a line, moved: w = how much of each point goes with each group, at two kept moments
  R.points = function (cp, n, D, w, ka, kb, u) {
    var G = D.length, i, g, c;
    for (i = 0; i < n; i++) {
      var x = cp[i * 3], y = cp[i * 3 + 1], z = cp[i * 3 + 2], o = [0, 0, 0], left = 1;
      for (g = 0; g < G; g++) {
        var s = (w[(ka * n + i) * G + g] * (1 - u) + w[(kb * n + i) * G + g] * u) / 65535, m = D[g];
        if (!s) continue;
        left -= s;
        for (c = 0; c < 3; c++) o[c] += s * (m[c] * x + m[4 + c] * y + m[8 + c] * z + m[12 + c]);
      }
      if (left === 1) continue;
      cp[i * 3] = o[0] + left * x; cp[i * 3 + 1] = o[1] + left * y; cp[i * 3 + 2] = o[2] + left * z;
    }
  };

  // a drawn tube (fr_tubes.js) that goes with more than one group: its points are moved before its directions are worked out
  R.tube = function (tb, spec, weights) {
    var plain = Object.getPrototypeOf(tb)._tangents;
    tb.ride = { spec: spec, w: weights, t: 0, D: null, key: '' };
    tb._tangents = function (m) {
      var r = this.ride;
      if (r.D) {
        var sk = root.FRTubes.seek(this.k > 1 ? this.a.times : null, r.t);
        R.points(this.cp, m, r.D, r.w, sk[0], sk[1], sk[2]);
      }
      plain.call(this, m);
    };
  };

  // before a tube is worked out for ``t``: true when it has to be, though its own shape is the one shown
  R.due = function (tb, t) {
    var r = tb.ride;
    r.t = t;
    if (!R.clock) return false;
    var D = now(r.spec, tb.node ? place(tb.node) : null), key = D.join(',');
    r.D = D;
    if (key === r.key) return false;
    r.key = key;
    return true;
  };

  function place(o) {
    if (o.matrixAutoUpdate) o.updateMatrix();
    return o.matrix.elements;
  }

  // a part that moves as one piece (a chain's link, a thing fitted on the cable): held by a place of its own
  R.node = function (T, o, spec, a) {
    var holder = new T.Group();
    holder.matrixAutoUpdate = false;
    o.parent.add(holder);
    holder.add(o);
    o.userData.fr_tube = {};                 // (never drawn together with the still parts: fr_merge.js)
    R.nodes.push({ holder: holder, spec: spec, times: a.times || null, w: a.rw || null });
  };

  R.update = function () {
    if (!R.clock) return;
    R.nodes.forEach(function (n) {
      var D = now(n.spec, null), G = D.length, o = new Array(16).fill(0), left = 1, i, g, s;
      var sk = n.times ? root.FRTubes.seek(n.times, R.clock.t) : null;
      for (g = 0; g < G; g++) {
        s = sk ? (n.w[sk[0] * G + g] * (1 - sk[2]) + n.w[sk[1] * G + g] * sk[2]) / 65535 : n.spec.w[g];
        left -= s;
        for (i = 0; i < 16; i++) o[i] += s * D[g][i];
      }
      for (i = 0; i < 16; i++) o[i] += left * ONE[i];
      n.holder.matrix.fromArray(o);
      n.holder.matrixWorldNeedsUpdate = true;
    });
  };

  root.FRRide = R;
  if (typeof module !== 'undefined' && module.exports) module.exports = R;
})(typeof window !== 'undefined' ? window : globalThis);
