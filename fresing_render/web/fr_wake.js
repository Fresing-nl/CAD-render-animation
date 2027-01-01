// Fresing Render web 3D page: the water behind the vessel (task 0844a) – only in a page that has it (ST.wake, made by
// core/web3d_wake.py, which says what each number is). The formulas are core/wake.py's as blender/wake.py draws them, in
// the water's own shader: white, the bubbles' turquoise, the calm lane, her waves along the curve, the narrow V of a fast
// boat. Their constants come with the page (ST.wake.k), so only a changed formula needs a change here;
// tests/test_web3d_wake.py reads the shader's numbers back (probe) and compares them with core.wake.fields.
//
// Everything sits behind the define FR_WAKE: switched off, the water's program is the one of a page without a wake.
var FRWake = (function () {
  'use strict';
  var TABLE = 2048, WRAP = 1000;       // the textures' scales are whole thousandths of 1/m: they repeat every 1000 m

  function num(v) { var s = String(+v); return /[.e]/.test(s) ? s : s + '.0'; }
  function consts(k) {
    return Object.keys(k).map(function (n) {
      var v = k[n];
      return Array.isArray(v) ? 'const vec' + v.length + ' K_' + n + ' = vec' + v.length + '(' + v.map(num).join(', ') + ');'
        : 'const float K_' + n + ' = ' + num(v) + ';';
    }).join('\n') + '\n';
  }

  // what core/web3d_wake.pack packed: the points' whole steps, as numbers x step
  function unpack(bytes, from, n, w, step, out, at, stride) {
    var v = new Int32Array(n), i;
    for (i = 0; i < n; i++) {
      var z = (bytes[from + i] | bytes[from + n + i] << 8 | bytes[from + 2 * n + i] << 16 | bytes[from + 3 * n + i] << 24) >>> 0;
      v[i] = z & 1 ? -((z + 1) / 2) : z / 2;
      if (i % w) v[i] += v[i - 1];
    }
    for (i = w; i < n; i++) v[i] += v[i - w];
    for (i = 0; i < n; i++) out[at + i * stride] = v[i] * step;
    return from + 4 * n;
  }

  // a row list ([key, a, b, …], keys going on) read at x, straight lines between; `after`: of two rows at x the later one
  function read(rows, x) {
    var lo = 0, hi = rows.length - 1;
    if (x <= rows[0][0]) return rows[0].slice(1);
    if (x >= rows[hi][0]) return rows[hi].slice(1);
    while (hi - lo > 1) { var m = (lo + hi) >> 1; if (rows[m][0] <= x) lo = m; else hi = m; }
    var a = rows[lo], b = rows[hi], f = (x - a[0]) / Math.max(b[0] - a[0], 1e-9);
    return a.slice(1).map(function (v, i) { return v + (b[i + 1] - v) * f; });
  }

  // ---------------------------------------------------------------- the shader
  var FIELDS = [
    'uniform vec4 uWkHull, uWkNow; uniform float uWkReach, uWkPx;',        // (hb, length, fade, trail), (way, s, knots, -)
    'struct FrWk { float d, age, xs, s, U, beam, lead; vec2 c; };',
    'float wkUp(float a, float b, float x) { float t = clamp((x - a) / max(b - a, 1e-9), 0.0, 1.0); return t * t * (3.0 - 2.0 * t); }',
    'float wkDown(float a, float b, float x) { return 1.0 - wkUp(a, b, x); }',
    'float wkTan(float fr) { return tan(min(K_KELVIN, 0.19947114 / max(fr, 1e-6))); }',         // 1 / (2 sqrt(2 pi) Fr)
    'float wkFr(float U) { return U / sqrt(K_G * uWkHull.y); }',
    // (foam, bubbles, calm lane, the V's foam arms) and how far the lace has opened: core.wake.of_reading
    'vec4 wkBands(FrWk p, float wob, out float late) {',
    '  float hb = uWkHull.x, trail = uWkHull.w, old = max(p.age, 0.0), ad = abs(p.d), kn = p.U / K_KNOT, xe = p.U * old;',
    '  late = 0.0;',
    '  if (p.age <= 0.0 || ad >= uWkReach || kn <= K_SPEED_ON.x) return vec4(0.0);',
    '  float gate = wkUp(0.0, max(p.beam - hb, 0.0) * K_FRONT + 1e-6, xe) * wkDown(K_EDGE * uWkReach, uWkReach, ad) *',
    '               wkUp(K_SPEED_ON.x, K_SPEED_ON.y, kn);',
    '  float wide = p.beam * max(1.0, K_WIDTH_C * pow(max(xe, 1e-3) / p.beam, K_WIDTH_P));',
    '  float at = max(ad + wob * clamp(old / K_WOBBLE.y, 0.0, 1.0), 0.0);',
    '  float tau = (K_FOAM_TAU.x + K_FOAM_TAU.y / max(kn, K_FOAM_TAU.z)) * uWkHull.z / 4.0 * trail;',
    '  float share = hb / max(p.beam, hb), thin = mix(share, 1.0, wkUp(K_ASIDE_FAINT.x, K_ASIDE_FAINT.y, kn));',
    '  float near = mix(K_FOAM_NEAR.x, 1.0, wkUp(0.0, K_FOAM_NEAR.y * hb, xe));',
    '  vec4 f;',
    '  f.x = wkDown(K_FOAM_BAND.x * wide, K_FOAM_BAND.y * wide, at) * thin * near * exp(-old / tau) * gate;',
    '  late = clamp(old / (K_FOAM_LATE.x * tau), 0.0, 1.0) * K_FOAM_LATE.y;',
    '  f.y = wkDown(K_BUB_BAND.x * wide, K_BUB_BAND.y * wide, at) * thin * gate *',
    '        (K_BUB_NEAR.x * exp(-old / (K_BUB_NEAR.y * trail)) + K_BUB_FAR.x * exp(-old / (K_BUB_FAR.y * trail)));',
    '  f.z = K_SLICK_FULL * wkDown(K_SLICK_BAND.x * wide, K_SLICK_BAND.y * wide, at) * exp(-old / (K_SLICK_TAU * trail)) *',
    '        wkDown(K_LIFE.x * trail, K_LIFE.y * trail, p.age) * gate;',
    '#ifdef FR_WAKE_VARIABLE',
    '  f.xy *= wkUp(0.0, 1.6 * hb, p.xs);',
    '#endif',
    '  float fr = wkFr(p.U), xp = max(p.xs, 0.0);',
    '  f.w = p.xs > 0.0 ? wkDown(0.0, K_ARM_WIDTH.x + K_ARM_WIDTH.y * xp, abs(ad - p.beam - xp * wkTan(fr))) *',
    '        exp(-old / (0.7 * tau)) * gate * thin * K_ARM_FOAM * (1.0 + K_FAST_ARMS * wkUp(K_FAST_WHITE.x, K_FAST_WHITE.y, fr)) : 0.0;',
    '  return f;',
    '}',
    // the slope of her waves, in the sea's x and y (Blender's): blender/wake.kelvin_nodes; dist m from the camera (0: all)
    'float wkSteep(float p, float sharp) { return sin(p) * (1.0 + 4.0 * sharp * cos(p)); }',
    'vec2 wkTrain(float xb, float y, float U, float fr, float narrow, float px, float bow) {',   // (aft, away) of one train, x its height
    '  if (xb <= 0.0) return vec2(0.0);',
    '  float xp = max(xb, 1e-3), ta = y / xp, disc = 1.0 - 8.0 * ta * ta;',
    '  if (disc <= 0.0) return vec2(0.0);',
    '  float q = sqrt(disc), tc = max(ta, K_TAN_MIN), tt = 2.0 * tc / (q + 1.0), td = (q + 1.0) / (4.0 * tc);',
    '  float k0 = K_G / (U * U), lam = 6.2831853 / k0, tp = wkTan(fr);',
        '  float wd = K_DIVERGENT * wkUp(K_DIVERGENT_FROM.x, K_DIVERGENT_FROM.y, ta * 2.8284271) * (1.0 - narrow);',
    '  float tv = 1.0 / (K_RIDGE * tp), lv = lam / (1.0 + tv * tv), mid = max(K_RIDGE * tp * xp - 0.5 * lv, tp * xp);',
    '  float z = min(abs(y - mid) / (y < mid ? min(K_FAST_SIGMA.x * tp * xp, K_RIDGE_WIDE.x * lv) : min(K_FAST_SIGMA.y * tp * xp, K_RIDGE_WIDE.y * lv)), 9.0);',
    '  float wv = bow * K_FAST_GAIN * exp(-z * z) * narrow;',
    '  float wt = (1.0 - K_DIVERGENT) * (1.0 - (1.0 - K_FAST_TRANSVERSE) * narrow);',
    '  wt *= clamp((lam / px - K_KELVIN_SEEN.x) / (K_KELVIN_SEEN.y - K_KELVIN_SEEN.x), 0.0, 1.0);',      // a wave only some
    '  wd *= clamp((lam / (1.0 + td * td) / px - K_KELVIN_SEEN.x) / (K_KELVIN_SEEN.y - K_KELVIN_SEEN.x), 0.0, 1.0);',   // pixels long
    '  wv *= clamp((lv / px - K_KELVIN_SEEN.x) / (K_KELVIN_SEEN.y - K_KELVIN_SEEN.x), 0.0, 1.0);',
    '  float size = pow(uWkHull.x + tp * xp, -1.0 / 3.0) * exp(-xp / (K_WAVE_FADE.x + K_WAVE_FADE.y * U / K_KNOT)) *',
    '               wkUp(0.0, K_ONSET * uWkHull.y, xb) * wkUp(0.0, K_KELVIN_EDGE + K_RIM * narrow, disc);',
    '  float kt = k0 * sqrt(1.0 + tt * tt), kd = k0 * sqrt(1.0 + td * td), sharp = mix(K_SHARP.x, K_SHARP.y, narrow);',
    '  float st = wt * kt * wkSteep(kt * (xp - y * tt), sharp), sd = wd * kd * wkSteep(kd * (xp - y * td), sharp);',
    '  float kv = k0 * sqrt(1.0 + tv * tv), sv = wv * kv * wkSteep(kv * (xp - y * tv), sharp);',
    '  return size * vec2(-(st + sd + sv), st * tt + sd * td + sv * tv);',
    '}',
    'vec2 wkWaves(FrWk p, float dist) {',
    '  float xb = p.xs + p.lead, y = abs(p.d), U = p.U, L = uWkHull.y;',
    '  float kn = uWkNow.z, life = 1.0;',
    '#ifdef FR_WAKE_VARIABLE',
    '  xb = mix(p.xs, p.age * U, wkUp(0.0, 0.35, p.age)) + p.lead; kn = U / K_KNOT; life = wkDown(55.0, 100.0, p.age) * uWkNow.w;',
    '#endif',
    '  if (xb <= 0.0 || y >= uWkReach || U <= 0.05) return vec2(0.0);',
    '  float fr = wkFr(U), narrow = wkUp(K_FAST.x, K_FAST.y, fr), px = max(dist * uWkPx, 1e-9);',
    '  float over = max(fr - K_HIGH_SHIP.x, 0.0);',
    '  float ship = mix(K_HIGH_SHIP.y, K_HIGH_SHIP.z, wkUp(K_BLUNT.x, K_BLUNT.y, L)) * over * over * pow(L, 1.0 / 3.0) / K_G;',
    '  float boat = K_HIGH_BOAT.x * pow(U, K_HIGH_BOAT.y) * pow(L, K_HIGH_BOAT.z) * pow(K_DRAUGHT * uWkHull.x, K_HIGH_BOAT.w);',
    '  float amp = 0.5 * min(U * U * max(ship, K_HIGH_LEAST), boat) * mix(mix(K_NEAR.x, K_NEAR.y, wkUp(K_NEAR_FR.x, K_NEAR_FR.y, fr)), K_NEAR.z, narrow) * wkUp(K_KELVIN_NOW.x, K_KELVIN_NOW.y, kn) * life *',
    '              wkDown(K_EDGE * uWkReach, uWkReach, y);',
    '  vec2 s = wkTrain(xb - narrow * K_FAST_FROM * L, y, U, fr, narrow, px, 1.0);',
    '  if (narrow < 1.0) s += K_STERN.y * (1.0 - narrow) * wkTrain(xb - K_STERN.x * L, y, U, fr, narrow, px, 0.0);',
    '  s *= amp;',
    '  return -s.x * p.c + s.y * sign(p.d) * vec2(-p.c.y, p.c.x);',
    '}\n'].join('\n');

  // where a place (the sea's x, y) lies on her way
  var STRAIGHT = [
    'uniform vec4 uWkAt, uWkRun;',                                       // (trail point, course), (speed, U, beam, lead)
    'void wkFind(vec2 at, out FrWk a, out FrWk b) {',
    '  vec2 r = at - uWkAt.xy, c = uWkAt.zw;',
    '  a.xs = -dot(r, c); a.d = c.x * r.y - c.y * r.x; a.age = a.xs / uWkRun.x; a.s = uWkNow.y - a.xs;',
    '  a.U = uWkRun.y; a.beam = uWkRun.z; a.lead = uWkRun.w; a.c = c;',
    '  b = a;',
    '}\n'].join('\n');
  var MAP = [
    'uniform highp sampler2D uWkMap, uWkTab; uniform vec4 uWkGrid, uWkSpan; uniform vec2 uWkTurn, uWkShift;',
    // (x0, y0, m a point, seconds), (way where the table starts, its length, -, -)
    'void wkRow(inout FrWk p) {',                                         // what depends on the way sailed only
    '  float n = float(textureSize(uWkTab, 0).x), f = clamp((p.s - uWkSpan.x) / uWkSpan.y, 0.0, 1.0) * (n - 1.0), i = min(floor(f), n - 2.0);',
    '  vec4 v = mix(texelFetch(uWkTab, ivec2(int(i), 0), 0), texelFetch(uWkTab, ivec2(int(i) + 1, 0), 0), f - i);',
    '  float T = v.x + min(p.s - uWkSpan.x, 0.0) / max(v.y, 1e-3);',        // (before the film: straight, at one speed)
    '  p.age = uWkGrid.w - T; p.U = v.y; p.beam = v.z; p.lead = v.w; p.xs = uWkNow.x - p.s;',
    '}',
    'void wkPick(vec4 d, vec4 s, vec2 f, out FrWk p) {',                  // core.wake.PassageMap.read: smooth, but where two
    '  vec2 g = step(vec2(0.4999999), f);',                               // passages meet the nearest point's own numbers
    '  vec2 one = mix(d.xz, d.yw, f.x), own = mix(d.xz, d.yw, g.x);',
    '  bool meet = abs(mix(one.x, one.y, f.y) - mix(own.x, own.y, g.y)) > K_GUARD * uWkGrid.z;',
    '  vec2 grow = vec2(mix(d.y - d.x, d.w - d.z, f.y), mix(d.z - d.x, d.w - d.y, f.x));',
    '  grow = vec2(grow.x * uWkTurn.x - grow.y * uWkTurn.y, grow.x * uWkTurn.y + grow.y * uWkTurn.x);',
    '  float l = length(grow);',
    '  p.c = meet || l < 1e-6 ? vec2(0.0) : vec2(grow.y, -grow.x) / l;',
    '  if (meet) f = g;',
    '  one = mix(d.xz, d.yw, f.x); p.d = mix(one.x, one.y, f.y);',
    '  one = mix(s.xz, s.yw, f.x); p.s = mix(one.x, one.y, f.y);',
    '  wkRow(p);',
    '}',
    'void wkFind(vec2 at, out FrWk a, out FrWk b) {',
    '  vec2 q = at + uWkShift;',
    '  q = (vec2(q.x * uWkTurn.x + q.y * uWkTurn.y, q.y * uWkTurn.x - q.x * uWkTurn.y) - uWkGrid.xy) / uWkGrid.z - 0.5;',
    '  ivec2 n = textureSize(uWkMap, 0) - 1; vec2 i = floor(q);',
    '  ivec2 lo = clamp(ivec2(clamp(i, vec2(-1.0), vec2(n) + 1.0)), ivec2(0), n), hi = clamp(ivec2(clamp(i, vec2(-1.0), vec2(n) + 1.0)) + 1, ivec2(0), n);',
    '  vec4 p0 = texelFetch(uWkMap, lo, 0), p1 = texelFetch(uWkMap, ivec2(hi.x, lo.y), 0);',
    '  vec4 p2 = texelFetch(uWkMap, ivec2(lo.x, hi.y), 0), p3 = texelFetch(uWkMap, hi, 0);',
    '  wkPick(vec4(p0.x, p1.x, p2.x, p3.x), vec4(p0.y, p1.y, p2.y, p3.y), q - i, a);',
    '#ifdef FR_WAKE_TWO',
    '  wkPick(vec4(p0.z, p1.z, p2.z, p3.z), vec4(p0.w, p1.w, p2.w, p3.w), q - i, b);',
    '#else',
    '  b = a;',
    '#endif',
    '}\n'].join('\n');
  // the larger of two passages; her waves and the streaks of the last one her bow has reached
  var BOTH = [
    '#ifdef FR_WAKE_PACKETS',
    'uniform vec4 uWkPacket[30]; uniform vec2 uWkRelease;',
    '#endif',
    'vec2 wkSlopes(vec2 at, FrWk p, FrWk o, float dist) {',
    '#ifdef FR_WAKE_PACKETS',
    '  vec2 slope = vec2(0.0);',
    '  float hb = uWkHull.x;',
    '  for (int i = 0; i < 10; ++i) {',
    '    vec4 pos = uWkPacket[3*i], s = uWkPacket[3*i+1], w = uWkPacket[3*i+2];',
    '    if (s.z == 0.0 && w.w == 0.0) continue;',
    '    vec2 d = at + uWkShift - pos.xy, normal = vec2(-pos.w, pos.z);',
    '    float age = uWkRelease.x + float(i), u = dot(d, pos.zw), v = dot(d, normal);',
    '    float fade = wkUp(0.0, 0.65, age) * wkDown(6.0, 10.0, age);',
    '    float apex = w.x * age, r = u + w.y*abs(v) - apex, a = u - 0.5*apex/(1.0+w.y*w.y);',
    '    vec2 width = hb + vec2(0.72, 0.6)*w.x, q = vec2(a,r) / width;',
    '    float size = w.w*fade*exp(-dot(q,q))/(1.0+0.23*age), phase = w.z*r;',
    '    float dr = -size*(2.0*q.y/width.y*cos(phase) + w.z*sin(phase));',
    '    vec2 grad = vec2(dr-2.0*size*cos(phase)*q.x/width.x, dr*w.y*sign(v));',
    '    float run = s.x*age, side = length(vec2(v,hb)), along = u+0.55*(side-hb), wide = 2.0*hb+0.28*run;',
    '    q = vec2((along-0.5*run)*s.w, v/wide);',
    '    size = s.z*fade*2.0*hb/wide*exp(-dot(q,q)); phase = s.y*(along-run);',
    '    float du = -size*(2.0*q.x*s.w*cos(phase)+s.y*sin(phase));',
    '    grad += vec2(du, du*0.55*v/side - 2.0*size*cos(phase)*q.y/wide);',
    '    slope += pos.zw*grad.x + normal*grad.y;',
    '  }',
    '  if (uWkRelease.y >= 1.0) return slope;',
    '  vec2 oldWake = wkWaves(p, dist);',
    '#ifdef FR_WAKE_TWO',
    '  oldWake += wkWaves(o, dist);',
    '#endif',
    '  return mix(oldWake, slope, uWkRelease.y);',
    '#elif defined(FR_WAKE_VARIABLE) && defined(FR_WAKE_TWO)',
    '  return wkWaves(p, dist) + wkWaves(o, dist);',
    '#else',
    '  return wkWaves(p, dist);',
    '#endif',
    '}',
    'bool wkNear(FrWk p) { return abs(p.d) < uWkReach && p.xs + p.lead > 0.0; }',
    'vec4 wkAll(inout FrWk p, FrWk o, float wob, out float late) {',
    '  vec4 f = wkBands(p, wob, late);',
    '#ifdef FR_WAKE_TWO',
    '  float late2; vec4 g = wkBands(o, wob, late2);',
    '  if (g.x > f.x) late = late2;',
    '  f = max(f, g);',
    '  if (!wkNear(p)) p = o;',
    '#endif',
    '  return f;',
    '}\n'].join('\n');
  // with the look: the lace, wandering edges, streaks along the way, patches (the page's own noise picture, .a)
  var LOOK = [
    'uniform vec2 uWkWrap; uniform float uWkCell; uniform vec3 uWkMilky, uWkLane;',
    'float wkNoise(vec2 uv, vec2 ax, vec2 ay) { return textureGrad(uRipple, uv, ax, ay).a; }',
    'float wkWhite, wkTurq, wkCalm; vec2 wkSlope;',
    'void frWake(vec2 at, float dist) {',
    '  wkWhite = wkTurq = wkCalm = 0.0; wkSlope = vec2(0.0);',
    '  vec2 ax = dFdx(at), ay = dFdy(at);',                             // (before any place leaves)
    '  FrWk p, o; wkFind(at, p, o);',
    '  wkSlope = wkSlopes(at, p, o, dist);',
    '  if (!wkNear(p) && !wkNear(o)) return;',                       // most of the sea: nothing more to work out
    '  vec2 q = at + uWkWrap;',
    '  float wob = clamp((wkNoise(q * uWkCell, ax * uWkCell, ay * uWkCell) - 0.3) / 0.4, 0.0, 1.0) * 2.0 - 1.0, late;',
    '  vec4 f = wkAll(p, o, wob * uWkHull.x * K_WOBBLE.x, late);',
    '  if (f.x + f.y + f.z + f.w <= 0.0) return;',
    '  float lace = 0.5 * wkNoise(q * 0.017 + vec2(0.003, 0.002) * uTime, ax * 0.017, ay * 0.017) +',
    '               0.5 * wkNoise(q * 0.057 - vec2(0.003, 0.005) * uTime, ax * 0.057, ay * 0.057);',
    '  wkWhite = clamp(f.x / 0.8, 0.0, 1.0) * clamp((lace - late - K_LACE_FROM.x) / (K_LACE_FROM.y - K_LACE_FROM.x), 0.0, 1.0);',
    // the foam lines beside her as loose patches along them (task 0838c's look: blender/wake.py ARM_LACE)
    '  if (f.w > 0.0) {',
    '    vec2 ac = vec2(0.014, 0.045), tx = vec2(dot(ax, p.c), dot(ax, vec2(-p.c.y, p.c.x))) * ac, ty = vec2(dot(ay, p.c), dot(ay, vec2(-p.c.y, p.c.x))) * ac;',
    '    float lines = 0.6 * wkNoise(vec2(p.s, p.d) * ac, tx, ty) + 0.4 * wkNoise(vec2(p.s, p.d) * ac * 3.1, tx * 3.1, ty * 3.1);',
    '    float level = mix(K_ARM_LEVEL.x, K_ARM_LEVEL.y, clamp(f.w / K_ARM_FOAM, 0.0, 1.0));',
    '    wkWhite = max(wkWhite, K_ARM_WHITE * clamp(2.0 * f.w / K_ARM_FOAM, 0.0, 1.0) *',
    '                  clamp((lines - level + K_ARM_EDGE.x) / (K_ARM_EDGE.x + K_ARM_EDGE.y), 0.0, 1.0));',
    '  }',
    '  vec2 sc = vec2(0.001, 0.036), sx = vec2(dot(ax, p.c), dot(ax, vec2(-p.c.y, p.c.x))) * sc, sy = vec2(dot(ay, p.c), dot(ay, vec2(-p.c.y, p.c.x))) * sc;',
    '  float streak = mix(1.0 - K_STREAK, 1.0, clamp((wkNoise(vec2(p.s, p.d) * sc, sx, sy) - 0.3) / 0.4, 0.0, 1.0));',
    '  float spots = mix(1.0 - K_PATCH, 1.0, clamp((wkNoise(q * 0.005, ax * 0.005, ay * 0.005) - 0.3) / 0.4, 0.0, 1.0));',
    '  wkTurq = f.y * spots * (0.5 * streak + 0.5);',
    '  wkCalm = f.z * streak * mix(1.0, K_FAR.z, clamp((dist - K_FAR.x) / (K_FAR.y - K_FAR.x), 0.0, 1.0));',
    '}\n'].join('\n');

  function swap(text, from, to) {
    if (text.split(from).length !== 2) throw new Error('the wake finds no place in the water\u2019s shader: ' + from.slice(0, 40));
    return text.replace(from, function () { return to; });
  }
  var ON = function (a, b) { return '#ifdef FR_WAKE\n' + a + '\n#else\n' + b + '\n#endif\n'; };
  var ONLY = function (a) { return '#ifdef FR_WAKE\n' + a + '\n#endif\n'; };
  var ROUGH = 'roughnessFactor = mix(roughnessFactor, 0.6, foam);';

  // the project's own ocean type (fr_sea.js)
  function intoOcean(t) {
    t = swap(t, 'vec2 g = vGrad; vec3 J = vSqueeze;', 'vec2 g = vGrad; vec3 J = vSqueeze;\n' +
      ONLY('frWake(wkAt, dist); g *= 1.0 - wkCalm * uWkMesh;'));
    t = swap(t, '  f *= fine;', '  f *= fine;\n' + ONLY('  if (wkCalm > 0.0) f *= 1.0 - wkCalm * wkDown(log(uWkDamp.x), log(uWkDamp.y), log(6.2831853 / a.w));'));
    t = swap(t, '  g += at.w * uRipples * (', ON('  g += (1.0 - K_CALM_TILES * wkCalm) * at.w * uRipples * (', '  g += at.w * uRipples * ('));
    t = swap(t, '  g += uRipples * 0.17 * (', ON('  g += (1.0 - K_CALM_RIPPLES * wkCalm) * uRipples * 0.17 * (', '  g += uRipples * 0.17 * ('));
    t = swap(t, 'vec3 tx = vec3(1.0 + J.x, J.y, g.x)', ONLY('g += wkSlope;') + 'vec3 tx = vec3(1.0 + J.x, J.y, g.x)');
    return swap(t, 'diffuseColor.rgb = mix(uDeep + uScatter * 0.55 * smoothstep(uSigma, 3.0 * uSigma, hP), uCapColour, foam);',
      ON(['foam = max(foam * (1.0 - clamp((wkCalm - K_CAPS_GONE.x) / (K_CAPS_GONE.y - K_CAPS_GONE.x), 0.0, 1.0)), wkWhite);',
          'vec3 wkC = mix(uDeep + uScatter * 0.55 * smoothstep(uSigma, 3.0 * uSigma, hP), uWkLane, wkCalm);',
          'diffuseColor.rgb = mix(mix(wkC, uWkMilky, wkTurq), K_FOAM, foam);'].join('\n'),
         'diffuseColor.rgb = mix(uDeep + uScatter * 0.55 * smoothstep(uSigma, 3.0 * uSigma, hP), uCapColour, foam);'));
  }
  // the older sea (Calm, Rough: fr_page.js)
  function intoOld(t) {
    t = swap(t, 'diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.75, 0.78, 0.8), foam);',
      ON(['frWake(wkAt, length(vViewPosition));',
          'foam = max(foam * (1.0 - clamp((wkCalm - K_CAPS_GONE.x) / (K_CAPS_GONE.y - K_CAPS_GONE.x), 0.0, 1.0)), wkWhite);',
          'diffuseColor.rgb = mix(mix(mix(diffuseColor.rgb, uWkLane, wkCalm), uWkMilky, wkTurq), K_FOAM, foam);'].join('\n'),
         'diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.75, 0.78, 0.8), foam);'));
    return swap(t, 'normal = normalize(normal + (viewMatrix * vec4(-dr.x * kR, 0.0, -dr.y * kR, 0.0)).xyz);',
      ONLY(['kR *= 1.0 - K_CALM_RIPPLES * wkCalm;',
            'normal = normalize(normal + (viewMatrix * vec4(-wkSlope.x, 0.0, wkSlope.y, 0.0)).xyz);'].join('\n')) +
      'normal = normalize(normal + (viewMatrix * vec4(-dr.x * kR, 0.0, -dr.y * kR, 0.0)).xyz);');
  }

  // Puts the wake into the page's water. o: {T, wake (its numbers), sea, material, uniforms}
  function setup(o) {
    var T = o.T, W = o.wake, sea = o.sea, map = W.kind === 'MAP', h = W.hull, look = W.look, own = !!sea.rows;
    var v2 = function (a) { return new T.Vector2(a[0], a[1]); }, v3 = function (a) { return new T.Vector3(a[0], a[1], a[2]); };
    var U = {
      uWkHull: { value: new T.Vector4(h.hb, h.length, h.fade, h.trail) }, uWkNow: { value: new T.Vector4() },
      uWkReach: { value: W.reach }, uWkPx: { value: 1e-3 }, uWkWrap: { value: new T.Vector2() },
      uWkCell: { value: Math.max(1, Math.round(1000 * look.cell / h.hb / 8)) / 1000 },
      uWkMilky: { value: v3(look.milky) }, uWkLane: { value: v3(look.lane) }, uWkOrigin: { value: v2(sea.origin) }
    };
    var K = Object.assign({}, W.k, look.k), rows = map ? W.way : null, defs = { FR_WAKE: '' };
    if (map) {
      var s0 = rows.length > 1 && rows[0][0] < 0 ? rows[1][0] : rows[0][0], s1 = rows[rows.length - 1][0];
      var tab = new Float32Array(4 * TABLE);
      for (var i = 0; i < TABLE; i++) tab.set(read(rows, s0 + (s1 - s0) * i / (TABLE - 1)), 4 * i);
      U.uWkTab = { value: floats(tab, TABLE, 1) };
      U.uWkMap = { value: null };
      U.uWkGrid = { value: new T.Vector4(W.x0, W.y0, W.texel, 0) };
      U.uWkSpan = { value: new T.Vector4(s0, Math.max(s1 - s0, 1e-3), 0, 0) };
      U.uWkTurn = { value: new T.Vector2(Math.cos(W.angle), Math.sin(W.angle)) };
      U.uWkShift = { value: new T.Vector2() };
      if (W.variable) defs.FR_WAKE_VARIABLE = '';
      if (W.packets) {
        defs.FR_WAKE_PACKETS = '';
        U.uWkRelease = { value: new T.Vector2() };
        U.uWkPacket = { value: new Float32Array(120) };
      }
      if (W.layers > 1) defs.FR_WAKE_TWO = '';
    } else {
      U.uWkAt = { value: new T.Vector4(W.at[0], W.at[1], W.course[0], W.course[1]) };
      U.uWkRun = { value: new T.Vector4(W.speed, W.U, W.beam, W.lead) };
    }
    // how much the calm lane lays down each wave of the sea: by its length (blender/wake.py's DAMP)
    function damp(row) {
      var x = (Math.log(2 * Math.PI / row[3]) - Math.log(look.damp[0])) / (Math.log(look.damp[1]) - Math.log(look.damp[0]));
      x = Math.min(1, Math.max(0, x));
      return 1 - x * x * (3 - 2 * x);
    }
    if (own) {
      var sum = 0, all = 0;
      sea.rows.forEach(function (r) {                  // the waves the mesh draws come as one slope: their mean
        if (r[8] < 0) return;
        var w = r[0] * r[3] * r[0] * r[3];
        sum += w * damp(r); all += w;
      });
      U.uWkDamp = { value: v2(look.damp) };
      U.uWkMesh = { value: all ? sum / all : 0 };
    }
    var core = consts(K) + FIELDS + (map ? MAP : STRAIGHT) + BOTH;
    var pars = '#ifdef FR_WAKE\n' + core + LOOK + 'uniform vec2 uWkOrigin;\n' +
      (own ? 'uniform vec2 uWkDamp; uniform float uWkMesh;\n' : '') + '#endif\n';
    var out = { kind: W.kind, on: false, ready: !map, points: map ? W.w * W.h * W.layers : 0 };
    var before = o.material.onBeforeCompile, wanted = false;
    o.material.onBeforeCompile = function (sh) {
      before(sh);
      Object.assign(sh.uniforms, U);
      var t = (own ? intoOcean : intoOld)(sh.fragmentShader);
      t = swap(t, ROUGH, ONLY('roughnessFactor *= 1.0 - K_CALM_GLOSS * wkCalm;') + ROUGH);
      t = t.split('wkAt').join('(vec2(vRip.x, -vRip.y) - uWkOrigin)');
      sh.fragmentShader = swap(t, 'void main() {', pars + 'void main() {');
    };

    function floats(data, w, hh) {
      var tex = new T.DataTexture(data, w, hh, T.RGBAFormat, T.FloatType);
      tex.minFilter = tex.magFilter = T.NearestFilter;
      tex.generateMipmaps = false;
      tex.needsUpdate = true;
      return tex;
    }
    function use() {
      var yes = wanted && out.ready;
      if (yes === out.on) return false;
      out.on = yes;
      var d = Object.assign({}, o.material.defines);
      Object.keys(defs).forEach(function (n) { if (yes) d[n] = defs[n]; else delete d[n]; });
      o.material.defines = d;
      o.material.needsUpdate = true;
      return true;
    }
    out.show = function (yes) { wanted = !!yes; return use(); };        // true: another program, to be made first

    // the map's picture, out of its packed bytes (the browser's own gzip, as the model's)
    out.load = function (buf) {
      if (!map || out.ready) return Promise.resolve();
      return new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer().then(function (b) {
        var bytes = new Uint8Array(b), n = W.w * W.h, data = new Float32Array(4 * n), at = 0;
        if (bytes.length !== 8 * n * W.layers) throw new Error('the wake\u2019s picture has another size');
        for (var l = 0; l < W.layers; l++)
          for (var c = 0; c < 2; c++) at = unpack(bytes, at, n, W.w, W.step[c], data, 2 * l + c, 4);
        U.uWkMap.value = floats(data, W.w, W.h);
        out.ready = true;
        use();
      });
    };

    // the moment: `film` s (the film's own clock: a map ends with it and starts again), `water` s (it never stops), and
    // the size of a pixel at 1 m
    out.time = function (film, water, pixel) {
      var x, y;
      if (map) {
        var v = read(W.now, film);
        U.uWkNow.value.set(v[0], v[0], v[3], 0);
        U.uWkGrid.value.w = Math.min(Math.max(film, W.now[0][0]), W.now[W.now.length - 1][0]);
        var clock = U.uWkGrid.value.w;
        var life = W.until == null ? 1 : Math.max(0, Math.min(1, (W.until - clock) / 5));
        U.uWkNow.value.w = life * life * (3 - 2 * life);
        if (W.packets) {
          var phase = clock - W.packets[0], slot = Math.floor(phase), samples = W.packets[1];
          var amount = Math.max(0, Math.min(1, (clock - W.onset) / 1.5));
          U.uWkRelease.value.set(phase - slot, amount * amount * (3 - 2 * amount));
          for (var j = 0; j < 10; j++) U.uWkPacket.value.set(samples[slot - j] || samples[0], 12 * j);
        }
        U.uWkShift.value.set(v[1], v[2]);
        x = v[1]; y = v[2];
      } else {
        var way = W.speed * water;
        U.uWkNow.value.set(0, way % WRAP, W.U / W.k.KNOT, 0);
        x = way * W.course[0]; y = way * W.course[1];
      }
      U.uWkWrap.value.set(x % WRAP, y % WRAP);
      if (pixel) U.uWkPx.value = pixel;
    };
    out.time(map ? W.now[0][0] : 0, 0);

    // tests and the PC check: the fields before the look at places of the sea, by the shader itself:
    // [foam, bubbles, calm lane, arms, slope x, slope y] each
    out.probe = function (renderer, places) {
      if (!out.ready || !renderer.extensions.get('EXT_color_buffer_float')) return null;
      var n = places.length, data = new Float32Array(4 * n), got = [], m;
      places.forEach(function (p, j) { data[4 * j] = p[0]; data[4 * j + 1] = p[1]; });
      var rt = new T.WebGLRenderTarget(n, 1, { type: T.FloatType, format: T.RGBAFormat, minFilter: T.NearestFilter,
                                              magFilter: T.NearestFilter, depthBuffer: false });
      var scene = new T.Scene(), cam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), was = renderer.getRenderTarget();
      var mat = new T.ShaderMaterial({
        uniforms: Object.assign({}, U, { uWkPx: { value: 0 }, uPlaces: { value: floats(data, n, 1) }, uWhat: { value: 0 } }),
        defines: Object.assign({}, defs), depthTest: false, depthWrite: false,
        vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }',
        fragmentShader: core + 'uniform highp sampler2D uPlaces; uniform float uWhat;\nvoid main() {\n' +
          '  vec2 at = texelFetch(uPlaces, ivec2(gl_FragCoord.xy), 0).xy; float late; FrWk p, o; wkFind(at, p, o); vec2 grad = wkSlopes(at, p, o, 0.0); vec4 f = wkAll(p, o, 0.0, late);\n' +
          '  gl_FragColor = uWhat < 0.5 ? f : vec4(grad, 0.0, 0.0);\n}'
      });
      var quad = new T.Mesh(new T.PlaneGeometry(2, 2), mat);
      quad.frustumCulled = false;
      scene.add(quad);
      for (var k = 0; k < 2; k++) {
        mat.uniforms.uWhat.value = k;
        renderer.setRenderTarget(rt);
        renderer.render(scene, cam);
        got.push(m = new Float32Array(4 * n));
        renderer.readRenderTargetPixels(rt, 0, 0, n, 1, m);
      }
      renderer.setRenderTarget(was);
      rt.dispose(); mat.dispose(); quad.geometry.dispose(); mat.uniforms.uPlaces.value.dispose();
      return places.map(function (_p, j) {
        return [got[0][4 * j], got[0][4 * j + 1], got[0][4 * j + 2], got[0][4 * j + 3], got[1][4 * j], got[1][4 * j + 1]];
      });
    };
    return out;
  }

  var api = { setup: setup, unpack: unpack, read: read };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  return api;
})();
