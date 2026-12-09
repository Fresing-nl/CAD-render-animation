// Fresing Render web 3D page: the milled block (task 0575).
//
// A workpiece the app mills carries extras.fr_stock in the file (core/web3d_stock.py, blender/web3d_stock.py): a grid
// of points over the block's outline (nx x ny, from x0 y0 to x1 y1 in the block's own coordinates), the height of the
// block's top at each point at the first frame (h0: 14-bit over z0 … z1) and, frame by frame, the points whose height
// the program changed (ev: point << 14 | height, the changes of frame k are ev[fo[k] … fo[k + 1]]).
// FRStock.make(spec, arrays) gives an object whose seek(k) brings the heights to frame k – the same as
// core.web3d_stock.heights_at in Python, which the tests compare with the app. fr_page.js builds the grid as a mesh and
// moves its points. Plain JavaScript, no three.js: node runs this file in the tests.
(function (root) {
  'use strict';

  var HEIGHT_BITS = 14, HEIGHT_MAX = (1 << HEIGHT_BITS) - 1;

  function Stock(spec, a) {
    this.spec = spec;
    this.nx = spec.nx | 0;
    this.ny = spec.ny | 0;
    this.n = Math.max(spec.n | 0, 1);
    this.fps = +spec.fps || 25;
    this.z0 = +spec.z0;
    this.z1 = +spec.z1;
    this.h0 = a.h0;
    this.ev = a.ev;
    this.fo = a.fo;
    this.h = new Uint16Array(this.h0);
    this.k = 0;
    this.duration = (this.n - 1) / this.fps;
  }

  // the frame shown at the time t (s): the last frame started, never ahead of the tool
  Stock.prototype.frameAt = function (t) {
    var k = Math.floor(t * this.fps + 1e-6);
    return Math.min(Math.max(k, 0), this.n - 1);
  };

  // brings the heights to frame k. Returns the points that changed, or null after a step back (all may have)
  Stock.prototype.seek = function (k) {
    k = Math.min(Math.max(k | 0, 0), this.n - 1);
    if (k === this.k) return [];
    var back = k < this.k;
    if (back) { this.h.set(this.h0); this.k = 0; }
    var a = this.fo[this.k + 1], b = this.fo[k + 1], ev = this.ev, h = this.h, out = back ? null : [];
    for (var i = a; i < b; i++) {
      var e = ev[i], c = e >>> HEIGHT_BITS;
      h[c] = e & HEIGHT_MAX;
      if (out) out.push(c);
    }
    this.k = k;
    return out;
  };

  // the height (the block's coordinates) of point c now
  Stock.prototype.z = function (c) {
    return this.z0 + this.h[c] / HEIGHT_MAX * (this.z1 - this.z0);
  };

  Stock.prototype.x = function (i) { return +this.spec.x0 + (+this.spec.x1 - +this.spec.x0) * i / Math.max(this.nx - 1, 1); };
  Stock.prototype.y = function (j) { return +this.spec.y0 + (+this.spec.y1 - +this.spec.y0) * j / Math.max(this.ny - 1, 1); };

  // a point lower than at the first frame: the program cut it
  Stock.prototype.isCut = function (c) { return this.h[c] + 1 < this.h0[c]; };

  var FRStock = {
    KEYS: ['h0', 'ev', 'fo'],
    HEIGHT_BITS: HEIGHT_BITS,
    make: function (spec, arrays) { return new Stock(spec, arrays); }
  };
  root.FRStock = FRStock;
  if (typeof module !== 'undefined' && module.exports) module.exports = FRStock;
})(typeof window !== 'undefined' ? window : globalThis);
