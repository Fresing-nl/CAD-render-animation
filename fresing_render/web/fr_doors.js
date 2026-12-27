// Fresing Render web 3D page: a workshop's roller and sectional doors, an overhead crane's hoist rope (task 0736) and
// trailing cable (task 0831a).
//
// Only in a page that holds such a part. A node with userData.bend is bent by the page: every point carries where
// it stands when the door is shut (_fr_door: metres across, up from the sill, its panel's lower edge); how far the door
// is open is read from the place of the joint's node (moved by a slider, the animation or the Film). The twin of
// core/workshop_doors.py curtain_point / panel_place (the app's Geometry Nodes), core/web3d_doors.py.
(function () {
  'use strict';
  var DOORS = {}, list = [], TWO_PI = 2 * Math.PI, CHORD_STEPS = 2;
  window.FRDoors = DOORS;

  // ---- the curtain: in the guides, on the free run, wound on the roll -> [y, z, dy, dz] of the row m up when shut
  function rollRows(n, lift) {
    var G = n.guide, core = n.core, layer = n.layer, ay = n.axle_y, az = n.axle_z;
    function theta(a) { return TWO_PI / layer * (Math.sqrt(core * core + layer * Math.max(a, 0) / Math.PI) - core); }
    function radius(t) { return core + layer * t / TWO_PI; }
    var vy = -ay, vz = G - az, d = Math.sqrt(vy * vy + vz * vz);
    function span(r) { return Math.sqrt(Math.max(d * d - r * r, 0)); }
    var s0 = span(core), on = lift;
    for (var i = 0; i < 2; i++) on = Math.max(lift + s0 - span(radius(theta(on))), 0);
    var tw = theta(on), rw = radius(tw), sp = span(rw), pt = Math.atan2(vz, vy) - Math.acos(Math.min(rw / d, 1));
    var dy = (ay + rw * Math.cos(pt)) / sp, dz = (az + rw * Math.sin(pt) - G) / sp;
    return function (m) {
      var mm = m + lift, k = mm - G;
      if (k <= 0) return [0, mm, 0, 1];
      if (k <= sp) return [dy * k, G + dz * k, dy, dz];
      var t = theta(on - (k - sp)), r = radius(t), phi = pt - (tw - t), c = Math.cos(phi), s = Math.sin(phi);
      return [ay + r * c, az + r * s, s, -c];
    };
  }

  // ---- the panels: the two rollers of each on the track, one panel's length apart
  function panelRows(n, lift) {
    var rise = n.rise, rad = n.radius, pitch = n.pitch, kept = {};
    function point(s) {
      var u = Math.min(Math.max((s - rise) / rad, 0), Math.PI / 2);
      return [rad * (1 - Math.cos(u)) + Math.max(s - rise - rad * Math.PI / 2, 0), Math.min(s, rise) + rad * Math.sin(u)];
    }
    function panel(low) {
      var b = point(low + lift);
      function chord(x) { var p = point(x); return Math.hypot(p[0] - b[0], p[1] - b[1]); }
      var s1 = low + lift + pitch, c1 = chord(s1), s2 = s1 + pitch - c1, c2 = chord(s2);
      for (var i = 0; i < CHORD_STEPS; i++) {
        var by = c2 - c1, step = by === 0 ? 0 : (pitch - c2) * (s2 - s1) / by;
        s1 = s2; c1 = c2; s2 += step; c2 = chord(s2);
      }
      var t = point(s2), ln = Math.hypot(t[0] - b[0], t[1] - b[1]) || 1;
      return [b[0], b[1], (t[0] - b[0]) / ln, (t[1] - b[1]) / ln];
    }
    return function (m, low) {
      var p = kept[low] || (kept[low] = panel(low)), u = m - low;
      return [p[0] + u * p[2], p[1] + u * p[3], p[2], p[3]];
    };
  }
  // ---- an overhead crane's hoist rope: its lower ends (low = 1) go down with the hook (and lean with it: lean)
  function fallRows(n, lift) { return function (m, low) { return [0, m - low * (lift + n.short), 0, 1]; }; }
  DOORS.rows = function (kind, n, lift) {
    if (kind === 'fall') return fallRows(n, lift);
    return kind === 'roll' ? rollRows(n, lift) : panelRows(n, lift);
  };

  // ---- the page's meshes: a mesh of the page's own beside the file's (its shape at the frame shown, not drawn)
  DOORS.setup = function (T, scene, nodes, meshes) {
    var holders = [];
    function copyNormals(from, to) {
      for (var i = 0; i < from.count; i++) { to[3 * i] = from.getX(i); to[3 * i + 1] = from.getY(i); to[3 * i + 2] = from.getZ(i); }
      return to;
    }
    function addMesh(o, c, pos, nrm, old) {
      var g = new T.BufferGeometry();
      Object.keys(old.attributes).forEach(function (name) {
        if (name !== 'position' && name !== 'normal' && name !== '_fr_door') g.setAttribute(name, old.attributes[name]);
      });
      g.setAttribute('position', new T.BufferAttribute(pos, 3));
      g.setAttribute('normal', new T.BufferAttribute(nrm, 3));
      if (old.index) g.setIndex(old.index);
      var mesh = new T.Mesh(g, c.material);
      mesh.castShadow = c.castShadow; mesh.receiveShadow = c.receiveShadow;
      mesh.onBeforeRender = function () {};         // its points move: never in a batch (fr_merge.js)
      mesh.userData.frDoor = true;
      o.add(mesh);
      old.setDrawRange(0, 0);
      c.castShadow = false;
      meshes.push(mesh);
      return mesh;
    }
    scene.traverse(function (o) { if (o.userData && o.userData.bend) holders.push(o); });
    holders.forEach(function (o) {
      var spec = o.userData.bend, src = [];
      var by = nodes[spec.node];
      if (!by) return;
      by.userData.frPart = false;                  // the joint's node: a place, not a part
      o.traverse(function (c) { if (c.isMesh && c.geometry.getAttribute('_fr_door')) src.push(c); });
      src.forEach(function (c) {
        var old = c.geometry, rest = old.getAttribute('_fr_door'), i;
        var count = rest.count, pos = new Float32Array(3 * count), nrm = new Float32Array(3 * count);
        var v = new T.Vector3(), oldP = old.getAttribute('position'), oldN = old.getAttribute('normal');
        c.updateMatrix();
        var toNode = c === o ? new T.Matrix4() : c.matrix;       // 16-bit points -> metres in the door's own frame
        var w = new Float64Array(count), row = new Int32Array(count), rows = [], seen = {}, nw = new Float32Array(count);
        for (i = 0; i < count; i++) {
          v.fromBufferAttribute(oldP, i).applyMatrix4(toNode);
          pos[3 * i] = v.x;
          w[i] = rest.getX(i);
          var m = rest.getY(i), low = rest.getZ(i), key = m + '|' + low;
          if (!(key in seen)) { seen[key] = rows.length; rows.push([m, low]); }
          row[i] = seen[key];
        }
        if (spec.k === 'feed') {                    // task 0831a: a trailing cable, its carriers – as drawn, moved along
          for (i = 0; i < count; i++) {
            v.fromBufferAttribute(oldP, i).applyMatrix4(toNode);
            pos[3 * i + 1] = v.y; pos[3 * i + 2] = v.z;
          }
          var far = addMesh(o, c, pos, copyNormals(oldN, nrm), old);
          list.push({ mesh: far, spec: spec, by: by, feed: o, base: pos.slice(), t: w, rows: rows, row: row, lift: null, name: o.name,
            v: new T.Vector3(), q: new T.Quaternion() });
          return;
        }
        // the shut door's own normals: read back from the frame shown (turned by the same rows)
        var at = DOORS.rows(spec.k, spec, spec.lift), nx = nrm, nu = new Float32Array(count);
        for (i = 0; i < count; i++) {
          v.fromBufferAttribute(oldN, i);
          var f = at(rows[row[i]][0], rows[row[i]][1]);
          nx[3 * i] = v.x;
          nw[i] = v.y * f[3] - v.z * f[2];
          nu[i] = v.y * f[2] + v.z * f[3];
          if (spec.k === 'roll' && Math.abs(v.x) < 0.5) { nw[i] = w[i] < 0 ? -1 : 1; nu[i] = 0; nx[3 * i] = 0; }   // smooth
        }
        var mesh = addMesh(o, c, pos, nrm, old);
        var item = { mesh: mesh, spec: spec, by: by, w: w, row: row, rows: rows, nw: nw, nu: nu, lift: null, name: o.name };
        if (spec.q) {                               // task 0803c: a rope that leans with its hook
          item.on = o;
          item.x = new Float32Array(count);
          for (i = 0; i < count; i++) item.x[i] = pos[3 * i];
          item.rest = new T.Quaternion(-spec.q[1], -spec.q[2], -spec.q[3], spec.q[0]);      // (turned back)
          item.Q = new T.Quaternion();
          item.was = new T.Quaternion(0, 0, 0, 0);
          item.v = new T.Vector3();
        }
        list.push(item);
      });
    });
    DOORS.update();
    return list.length;
  };

  // how deep the loops of a trailing cable hang (core/web3d_doors.py sag)
  function sag(s, lift) { var w = (s.long + lift) / s.n; return s.sag * Math.sqrt(Math.max(s.cable * s.cable - w * w, 0)); }
  function feedUpdate(d) {
    var s = d.spec, lift = DOORS.liftOf(d);
    if (d.lift !== null && Math.abs(lift - d.lift) < 1e-6) return;
    d.lift = lift;
    var go = lift - s.lift, deep = s.n ? sag(s, lift) - sag(s, s.lift) : 0;
    var g = d.mesh.geometry, P = g.attributes.position, p = P.array, b = d.base;
    for (var i = 0; i < d.t.length; i++) {
      var k = go * d.t[i];
      p[3 * i] = b[3 * i] + k * s.way[0];
      p[3 * i + 1] = b[3 * i + 1] + k * s.way[1];
      p[3 * i + 2] = b[3 * i + 2] + k * s.way[2] - deep * d.rows[d.row[i]][0];
    }
    P.needsUpdate = true;
    g.computeBoundingBox();
    g.computeBoundingSphere();
  }
  DOORS.liftOf = function (d) {
    var p = d.by.position, s = d.spec;
    if (d.feed) {                                   // the joint's place on the crane's part the cable is on
      d.v.copy(p).sub(d.feed.position).applyQuaternion(d.q.copy(d.feed.quaternion).invert());
      return s.lift + (d.v.x - s.p0[0]) * s.way[0] + (d.v.y - s.p0[1]) * s.way[1] + (d.v.z - s.p0[2]) * s.way[2];
    }
    return s.lift + (p.x - s.p0[0]) * s.ax[0] + (p.y - s.p0[1]) * s.ax[1] + (p.z - s.p0[2]) * s.ax[2];
  };
  // the turn by which the hook leans, in the rope's own coordinates (core/web3d_doors.py lean): 1 when it changed
  function lean(d) {
    d.Q.copy(d.on.quaternion).invert().multiply(d.by.quaternion).multiply(d.rest);
    var a = d.Q, b = d.was;
    var same = Math.abs(Math.abs(a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w) - 1) < 1e-12;
    b.copy(a);
    return !same;
  }
  DOORS.update = function () {
    list.forEach(function (d) {
      if (d.feed) { feedUpdate(d); return; }
      var lift = DOORS.liftOf(d), turned = d.on ? lean(d) : false, s = d.spec;
      if (d.on) {                                   // as long as it is, along the way it hangs
        d.v.set(s.dn[0], s.dn[1], s.dn[2]).applyQuaternion(d.Q);
        lift = (lift + s.top) / (d.v.x * s.dn[0] + d.v.y * s.dn[1] + d.v.z * s.dn[2]) - s.top;
      }
      if (!turned && d.lift !== null && Math.abs(lift - d.lift) < 1e-6) return;
      d.lift = lift;
      var at = DOORS.rows(d.spec.k, d.spec, lift);
      var fr = d.rows.map(function (r) { return at(r[0], r[1]); });
      var g = d.mesh.geometry, P = g.attributes.position, N = g.attributes.normal, p = P.array, n = N.array;
      for (var i = 0; i < d.w.length; i++) {
        var f = fr[d.row[i]], w = d.w[i];
        p[3 * i + 1] = f[0] + w * f[3];
        p[3 * i + 2] = f[1] - w * f[2];
        n[3 * i + 1] = d.nu[i] * f[2] + d.nw[i] * f[3];
        n[3 * i + 2] = d.nu[i] * f[3] - d.nw[i] * f[2];
        if (d.on && d.rows[d.row[i]][1] > 0.5) {
          d.v.set(d.x[i] - s.piv[0], p[3 * i + 1] - s.piv[1], p[3 * i + 2] - s.piv[2]).applyQuaternion(d.Q);
          p[3 * i] = d.v.x + s.piv[0]; p[3 * i + 1] = d.v.y + s.piv[1]; p[3 * i + 2] = d.v.z + s.piv[2];
        }
      }
      P.needsUpdate = N.needsUpdate = true;
      g.computeBoundingBox();
      g.computeBoundingSphere();
    });
  };
  DOORS.list = list;
})();
