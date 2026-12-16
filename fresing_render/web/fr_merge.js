// Fresing Render web 3D page: big models drawn in few calls (task 0734).
//
// Without this every mesh of every part is one draw call (and one more for the shadow): a ship of 23,840 parts took
// 47,680 calls a picture. Here the parts that stand still are drawn together: one three.js BatchedMesh per kind of
// look (material, the mesh's attributes, the group the part hangs in, mirrored or not). A BatchedMesh keeps each
// shape once (copies are instances, each with its own matrix) and draws all of them in one call (WEBGL_multi_draw);
// each part can be hidden in it alone (setVisibleAt).
//
// The parts' own meshes stay in the scene, on layer 1: the camera (layer 0) and the shadow pass never draw them, but
// everything else works on them as before – a click's ray (the part tools enable every layer), the hover and pick
// highlights (their overlays are children of the part's mesh, on layer 0), Measure's face data, the Film's labels,
// the parts' places. A part that must be drawn by itself LEAVES the batch (``out``): it is hidden in the batch and its
// own meshes go back to layer 0 – the part kept solid by Fade the rest, a part a lead motion or an exploded view moves
// (``sync`` after the sliders' pose; it comes back when it stands at its place in the file again). A part the
// animation moves, a drawn cable or hose, the milled block, a decal, see-through looks, welds' heat zones and
// anything with its own draw order are never in a batch.
//
// Small pages are left alone: below FRMerge.MIN_MESHES meshes nothing is batched (measured in task 0734), and so is a
// page drawn without a graphics card (software drawing pays for the triangles, not the calls, and a batch's points
// look up their part's place: 10 – 20 % slower there). The query ``merge=1`` batches any page (tests), ``merge=0`` none.
(function () {
  'use strict';
  var T = window.FRTHREE;
  if (!T) return;
  var MERGE = {};
  window.FRMerge = MERGE;
  MERGE.MIN_MESHES = 600;           // meshes drawn: below this a page draws every part by itself (task 0734)
  MERGE.LAYER = 1;                  // the layer the batched parts' own meshes are put on
  function DROP() { this.array = new this.array.constructor(this.itemSize); }   // (three still reads its type)

  function attrKey(g) {
    var names = Object.keys(g.attributes).sort();
    return names.map(function (n) {
      var a = g.attributes[n], arr = a.array;
      return n + ':' + a.itemSize + ':' + (a.normalized ? 1 : 0) + ':' + (arr && arr.constructor.name);
    }).join(',') + (g.index ? '|i' : '|n');
  }
  // can this mesh be drawn in a batch? (its part may still be)
  function batchable(o) {
    if (!o.isMesh || o.isInstancedMesh || o.isSkinnedMesh || o.isBatchedMesh) return false;
    if (o.userData.frOverlay || o.userData.frMerged) return false;
    var m = o.material, g = o.geometry;
    if (!m || Array.isArray(m) || !g || !g.attributes.position) return false;
    if (m.transparent || m.opacity < 1 || m.transmission > 0 || m.alphaHash) return false;   // see-through: own order
    if (o.renderOrder !== 0 || o.onBeforeRender !== T.Object3D.prototype.onBeforeRender) return false;
    if (g.morphAttributes && Object.keys(g.morphAttributes).length) return false;
    if (g.groups && g.groups.length > 1) return false;
    var n = g.index ? g.index.count : g.attributes.position.count;
    if (g.drawRange.start !== 0 || (g.drawRange.count !== Infinity && g.drawRange.count < n)) return false;
    return true;
  }

  // opt: {root: the model's top group, parts: [part nodes], animations: gltf.animations, lead: {clip index: true},
  //       find(trackName) -> node, want: 'auto' | 'on' | 'off', software: drawn without a graphics card}
  MERGE.build = function (opt) {
    var t0 = performance.now();
    var parts = opt.parts || [];
    var fixed = new Set(), led = new Set();
    (opt.animations || []).forEach(function (clip, ci) {
      clip.tracks.forEach(function (tr) {
        var n = opt.find(tr.name);
        if (n) (opt.lead && opt.lead[ci] ? led : fixed).add(n);
      });
    });
    // every mesh of every part that can be batched, and the parts that never can
    var count = 0, cand = [];
    parts.forEach(function (p) {
      var never = false, moves = [], meshes = [];
      p.traverse(function (o) {
        if (fixed.has(o)) never = true;
        var u = o.userData || {};
        if (u.fr_tube || u.fr_stock || u.fr_decal) never = true;
        if (led.has(o)) moves.push(o);
        if (o.isMesh && !u.frOverlay) { count++; meshes.push(o); }
      });
      for (var a = p.parent; a && a !== opt.root; a = a.parent) if (fixed.has(a)) never = true;
      if (!never) cand.push({ part: p, meshes: meshes, moves: moves });
    });
    var info = { meshes: count, parts: parts.length, batched: 0, partsIn: 0, batches: 0, shapes: 0, ms: 0, why: '' };
    var want = opt.want || 'auto';
    if (want === 'off' || (want === 'auto' && (count < MERGE.MIN_MESHES || opt.software))) {
      info.why = want === 'off' ? 'off by the address' : opt.software ? 'drawn without a graphics card'
        : 'a small model (' + count + ' meshes)';
      return { info: info, active: false, sync: function () {}, out: function () {}, back: function () {},
               isIn: function () { return false; }, state: function () { return info; } };
    }
    var root = opt.root;
    root.updateMatrixWorld(true);
    var groups = new Map(), inv = new T.Matrix4(), mtx = new T.Matrix4(), MIRROR = new T.Matrix4().makeScale(-1, 1, 1);
    cand.forEach(function (c) {
      c.slots = [];
      c.meshes.forEach(function (o) {
        if (!batchable(o)) return;
        var holder = c.part.parent;
        inv.copy(holder.matrixWorld).invert();
        mtx.multiplyMatrices(inv, o.matrixWorld);
        var mirror = mtx.determinant() < 0;
        if (mirror) mtx.premultiply(MIRROR);          // the batch itself mirrored: three turns its faces round
        var key = holder.uuid + '|' + o.material.uuid + '|' + attrKey(o.geometry) + '|' + (mirror ? 'm' : '') +
                  (o.castShadow ? 'c' : '') + (o.receiveShadow ? 'r' : '');
        var g = groups.get(key);
        if (!g) {
          g = { holder: holder, material: o.material, mirror: mirror, cast: o.castShadow, receive: o.receiveShadow,
                items: [], shapes: new Map(), verts: 0, idx: 0 };
          groups.set(key, g);
        }
        if (!g.shapes.has(o.geometry)) {
          g.shapes.set(o.geometry, -1);
          g.verts += o.geometry.attributes.position.count;
          g.idx += o.geometry.index ? o.geometry.index.count : 0;
        }
        g.items.push({ c: c, o: o, m: mtx.clone() });
      });
    });
    var batches = [];
    groups.forEach(function (g) {
      if (g.items.length < 2) return;               // one mesh: nothing to gain
      var bm = new T.BatchedMesh(g.items.length, Math.max(g.verts, 1), Math.max(g.idx, 1), g.material);
      bm.userData.frMerged = true;
      bm.castShadow = g.cast; bm.receiveShadow = g.receive;
      bm.matrixAutoUpdate = false;
      if (g.mirror) bm.matrix.copy(MIRROR);
      g.shapes.forEach(function (_v, geo) { g.shapes.set(geo, bm.addGeometry(geo)); info.shapes++; });
      g.items.forEach(function (it) {
        var id = bm.addInstance(g.shapes.get(it.o.geometry));
        bm.setMatrixAt(id, it.m);
        it.c.slots.push({ bm: bm, id: id, o: it.o });
        it.o.layers.set(MERGE.LAYER);
        info.batched++;
      });
      // the first upload sends each buffer whole (not one range per shape); the points' arrays are not kept after it
      // (the index is: the batch reads it at every draw)
      var geo = bm.geometry;
      Object.keys(geo.attributes).forEach(function (n) {
        geo.attributes[n].clearUpdateRanges();
        geo.attributes[n].onUpload(DROP);
      });
      if (geo.index) geo.index.clearUpdateRanges();
      bm.computeBoundingBox(); bm.computeBoundingSphere();
      g.holder.add(bm);
      batches.push(bm);
    });
    var byPart = new Map();
    cand.forEach(function (c) {
      if (!c.slots.length) return;
      c.out = new Set();
      c.rest = c.moves.map(function (o) { return [o, o.position.clone(), o.quaternion.clone(), o.scale.clone()]; });
      byPart.set(c.part, c);
      info.partsIn++;
    });
    info.batches = batches.length;
    info.ms = Math.round(performance.now() - t0);

    function apply(c) {
      var inB = c.out.size === 0;
      c.slots.forEach(function (s) {
        s.bm.setVisibleAt(s.id, inB);
        if (inB) s.o.layers.set(MERGE.LAYER); else s.o.layers.set(0);
      });
    }
    function out(part, why) {             // the part drawn by itself (why: 'fade', 'moved' …)
      var c = byPart.get(part);
      if (!c || c.out.has(why)) return false;
      c.out.add(why);
      if (c.out.size === 1) apply(c);
      return true;
    }
    function back(part, why) {
      var c = byPart.get(part);
      if (!c || !c.out.has(why)) return false;
      c.out.delete(why);
      if (c.out.size === 0) apply(c);
      return true;
    }
    var moving = [];
    byPart.forEach(function (c) { if (c.rest.length) moving.push(c); });
    var EPS = 1e-7;
    function atRest(r) {
      var o = r[0];
      return o.position.distanceToSquared(r[1]) <= EPS * EPS * Math.max(1, r[1].lengthSq()) &&
        Math.abs(o.quaternion.dot(r[2])) >= 1 - 1e-9 && o.scale.distanceToSquared(r[3]) <= 1e-12;
    }
    // after the lead motions' pose: a part away from its place in the file leaves its batch, one back at it returns
    function sync() {
      var changed = 0;
      for (var i = 0; i < moving.length; i++) {
        var c = moving[i], still = true;
        for (var k = 0; k < c.rest.length && still; k++) still = atRest(c.rest[k]);
        if (still ? back(c.part, 'moved') : out(c.part, 'moved')) changed++;
      }
      return changed;
    }
    function state() {
      var outN = 0, shown = 0;           // shown: the copies the batches draw now (tests)
      byPart.forEach(function (c) {
        if (c.out.size) outN++;
        c.slots.forEach(function (s) { if (s.bm.getVisibleAt(s.id)) shown++; });
      });
      return Object.assign({}, info, { out: outN, movable: moving.length, shown: shown });
    }
    return { info: info, active: batches.length > 0, batches: batches, sync: sync, out: out, back: back,
             isIn: function (part) { var c = byPart.get(part); return !!(c && !c.out.size); }, state: state };
  };
})();
