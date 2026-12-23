// Fresing Render web 3D page: the project's own ocean type (task 0407) – only in a page that shows one. The twin of
// core/web3d_sea.py: 64 waves, each with its own period, pushed towards the crests, faded as the app's mesh fades
// them, and the app's white caps and water colours (blender/surroundings._water_shader). The first part is plain
// functions on Blender's world coordinates (metres, z up; also loaded by node in tests/test_web3d_sea.py), the second
// puts the same sums into the water's shaders.
// A row: [a, dx, dy, k, phase, omega, e, f0, f1] (core/web3d_sea.py says what they are), the largest wave first.
var FRSea = (function () {
  'use strict';
  var NEWTON = 4, MAX = 64, TURN = 2 * Math.PI, EXTRA = 10;

  function weight(row, r) {              // a wave's own fade at r metres from the middle
    if (row[8] < 0) return 0;
    if (row[8] === 0) return 1;
    return Math.min(1, Math.max(0, (row[8] - r) / (row[8] - row[7])));
  }
  function whole(sea, r) {
    var x = Math.min(1, Math.max(0, (r - sea.near) / (0.6 * sea.near)));
    return 1 - x * x * (3 - 2 * x);
  }
  // [height, push x, push y, jxx, jxy, jyy] at the rest point (x, y)
  function sum(sea, x, y, t) {
    var out = [0, 0, 0, 0, 0, 0], r = Math.sqrt(x * x + y * y), all = whole(sea, r);
    if (all <= 0) return out;
    for (var i = 0; i < sea.rows.length; i++) {
      var w = sea.rows[i], f = weight(w, r) * all * w[0];
      if (!f) continue;
      var p = w[3] * (w[1] * x + w[2] * y) + w[4] - w[5] * t, s = f * Math.sin(p), c = f * Math.cos(p) * sea.lam;
      var j = -sea.lam * w[3] * s;
      out[0] += s; out[1] += w[1] * c; out[2] += w[2] * c;
      out[3] += w[1] * w[1] * j; out[4] += w[1] * w[2] * j; out[5] += w[2] * w[2] * j;
    }
    return out;
  }
  // where the water that rests at (x, y) is: [x, y, height]
  function surface(sea, x, y, t) {
    var s = sum(sea, x, y, t);
    return [x + s[1], y + s[2], s[0]];
  }
  // height of the water above its level at the place (x, y), metres from the sea's origin, at t (s)
  function height(sea, x, y, t) {
    var x0 = x, y0 = y;
    if (sea.lam) {
      for (var i = 0; i < NEWTON; i++) {
        var s = sum(sea, x0, y0, t), ex = x0 + s[1] - x, ey = y0 + s[2] - y;
        var a = 1 + s[3], d = 1 + s[5], det = a * d - s[4] * s[4];
        x0 -= (d * ex - s[4] * ey) / det;
        y0 -= (a * ey - s[4] * ex) / det;
      }
    }
    return sum(sea, x0, y0, t)[0];
  }
  // the white caps' field at the rest point (x, y): white above sea.caps.at
  function white(sea, x, y, t) {
    var f = 0, i;
    for (i = 0; i < sea.rows.length; i++) {
      var w = sea.rows[i];
      f += w[6] * Math.sin(w[3] * (w[1] * x + w[2] * y) + w[4] - w[5] * t);
    }
    var more = sea.caps ? sea.caps.terms : [];
    for (i = 0; i < more.length; i++) {
      var m = more[i], p = m[0] * x + m[1] * y + m[2] * t + m[3];
      if (m[5]) p += m[5] * Math.sin(m[6] * x + m[7] * y + m[8] * t + m[9]);
      f += m[4] * Math.cos(p);
    }
    return f;
  }

  // ---------------------------------------------------------------- the shaders
  var PIXEL = { PHONE: 8, BALANCED: 24, BEST: 64 };       // waves worked out per pixel (core/web3d_sea.LEVEL_ROWS)
  var FADE = [                                            // a wave's share in the mesh at r metres from the middle
    'float frShare(vec2 f, float r) {',
    '  return f.y < 0.0 ? 0.0 : f.y > 0.0 ? clamp((f.y - r) / (f.y - f.x), 0.0, 1.0) : 1.0;',
    '}\n'].join('\n');
  var VERTEX_PARS = 'uniform vec4 uSA[' + MAX + '], uSB[' + MAX + ']; uniform int uSeaN;\n' +
                    'uniform float uSeaNear, uSeaLam;\n' + FADE;
  // the sums at the rest point `rest`: hW, push, grad, squeeze (jxx, jxy, jyy), caps
  var VERTEX_SUM = [
    'float hW = 0.0, capF = 0.0; vec2 pushW = vec2(0.0), gradW = vec2(0.0); vec3 squW = vec3(0.0);',
    'float rW = length(rest), allW = 1.0 - smoothstep(uSeaNear, 1.6 * uSeaNear, rW);',
    'if (allW > 0.0) for (int i = 0; i < ' + MAX + '; i++) {',
    '  if (i >= uSeaN) break;',
    '  vec4 a = uSA[i], b = uSB[i];',
    '  float f = frShare(b.zw, rW) * allW;',
    '  if (f <= 0.0) continue;',
    '  float ph = a.w * dot(a.yz, rest) + b.x, s = sin(ph) * f, c = cos(ph) * f;',
    '  hW += a.x * s; pushW += a.x * c * a.yz; gradW += a.x * a.w * c * a.yz;',
    '  squW -= a.x * a.w * s * vec3(a.y * a.y, a.y * a.z, a.z * a.z);',
    '  capF += b.y * s;',
    '}',
    'pushW *= uSeaLam; squW *= uSeaLam;'].join('\n');

  // Puts the ocean type into the page's water. o: {T, sea (its numbers), material, uniforms, ready()}
  function setup(o) {
    var T = o.T, sea = o.sea, rows = sea.rows, caps = sea.caps, i;
    var A = [], B = [], P = [], Q = [];
    for (i = 0; i < MAX; i++) {
      var w = rows[i] || [0, 1, 0, 1, 0, 0, 0, 0, -1];
      A.push(new T.Vector4(w[0], w[1], w[2], w[3]));
      B.push(new T.Vector4(w[4], w[6], w[7], w[8]));
    }
    for (i = 0; i < EXTRA; i++) {
      var m = caps && caps.terms[i] || [0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
      P.push(new T.Vector4(m[0], m[1], m[3], m[4]));
      Q.push(new T.Vector4(m[5], m[6], m[7], m[9]));
    }
    var blank = new T.DataArrayTexture(new Uint8Array([128, 128]), 1, 1, 1);
    blank.format = T.RGFormat;
    blank.needsUpdate = true;
    var U = {
      uSA: { value: A }, uSB: { value: B }, uPA: { value: A }, uPB: { value: B },
      uCapP: { value: P }, uCapQ: { value: Q }, uSeaN: { value: Math.min(rows.length, MAX) },
      uSeaNear: { value: sea.near }, uSeaLam: { value: sea.lam },
      uDeep: { value: new T.Vector3().fromArray(sea.deep) }, uScatter: { value: new T.Vector3().fromArray(sea.scatter) },
      uSigma: { value: Math.max(sea.sigma, 1e-4) }, uCap: { value: new T.Vector2(caps ? caps.at : 0, caps ? caps.edge : 1) },
      uCapColour: { value: new T.Vector3().fromArray(caps ? caps.colour : [1, 1, 1]) },
      uRipples: { value: sea.ripples }, uTile: { value: blank }, uTileOn: { value: 0 },
      uTileSize: { value: new T.Vector4(1, 1, 0, 0) }, uTileAt: { value: new T.Vector4() }
    };
    var out = { uniforms: U, waves: U.uSeaN.value, detail: 'none', perPixel: 0 };
    o.uniforms.uAmpOwn.value = Math.max(7 * sea.sigma, 1e-3);      // (rain's spray at the hull: a high wave)

    o.material.roughness = 0.02;
    o.material.onBeforeCompile = function (sh) {
      Object.assign(sh.uniforms, U, { uTime: o.uniforms.uTime, uRipple: o.uniforms.uRipple });
      sh.vertexShader = VERTEX_PARS +
        'varying vec2 vRip, vRest, vGrad; varying vec3 vSqueeze; varying vec2 vWater;\n' + sh.vertexShader
        .replace('#include <beginnormal_vertex>', [
          'vec2 rest = vec2(position.x, -position.z);',
          VERTEX_SUM,
          'vRest = rest; vGrad = gradW; vSqueeze = squW; vWater = vec2(hW, capF);',
          'vec3 objectNormal = vec3(0.0, 1.0, 0.0);'].join('\n'))
        .replace('#include <begin_vertex>', [
          'vec3 transformed = vec3(position.x + pushW.x, position.y + hW, position.z - pushW.y);',
          'vRip = (modelMatrix * vec4(transformed, 1.0)).xz;'].join('\n'));
      sh.fragmentShader = [
        'uniform vec4 uPA[FR_PIXEL], uPB[FR_PIXEL], uCapP[' + EXTRA + '], uCapQ[' + EXTRA + '];',
        'uniform float uTime, uSeaNear, uSeaLam, uSigma, uRipples, uTileOn; uniform vec2 uCap;',
        'uniform vec3 uDeep, uScatter, uCapColour; uniform vec4 uTileSize, uTileAt;',
        'uniform sampler2D uRipple; uniform highp sampler2DArray uTile;',
        'varying vec2 vRip, vRest, vGrad; varying vec3 vSqueeze; varying vec2 vWater;',
        FADE].join('\n') + sh.fragmentShader
        .replace('#include <color_fragment>', [
          '#include <color_fragment>',
          'float foam = 0.0, lost = 0.0; vec3 seaN = vec3(0.0, 1.0, 0.0);',
          '#ifndef FR_BELOW',
          // the waves the mesh has faded out (too fine for it, or too far), at every pixel – until they are smaller
          // than one: what is left out then makes the water rougher instead of sparkling
          'float dist = length(vViewPosition), r = length(vRest);',
          'float allW = 1.0 - smoothstep(uSeaNear, 1.6 * uSeaNear, r);',
          'vec2 dx = dFdx(vRest), dy = dFdy(vRest);',
          'float hP = vWater.x, F = vWater.y; vec2 g = vGrad; vec3 J = vSqueeze;',
          'for (int i = 0; i < FR_PIXEL; i++) {',
          '  vec4 a = uPA[i], b = uPB[i];',
          '  float f = 1.0 - frShare(b.zw, r) * allW;',
          '  if (f <= 0.0) continue;',
          '  vec2 kd = a.w * a.yz;',
          '  float fine = 1.0 - smoothstep(0.8, 3.0, abs(dot(kd, dx)) + abs(dot(kd, dy)));',
          '  lost += 0.5 * a.x * a.x * a.w * a.w * (1.0 - fine * fine) * f;',
          '  f *= fine;',
          '  float ph = dot(kd, vRest) + b.x, s = sin(ph) * f, c = cos(ph) * f;',
          '  hP += a.x * s; F += b.y * s; g += a.x * c * kd;',
          '  J -= uSeaLam * a.x * a.w * s * vec3(a.y * a.y, a.y * a.z, a.z * a.z);',
          '}',
          'if (uTileOn > 0.5) {',                                       // the short waves' loop (core/web3d_sea.detail)
          '  vec2 q = vRest - uTileSize.zw * uTime;',
          '  vec3 u1 = vec3(q / uTileSize.x, 0.0), u2 = vec3(q / uTileSize.y, 0.0);',
          '  vec2 near2 = 1.0 - smoothstep(vec2(7.5 * uTileSize.x, 7.5 * uTileSize.y),',
          '                                vec2(50.0 * uTileSize.x, 50.0 * uTileSize.y), vec2(dist));',
          '  float n = float(textureSize(uTile, 0).z);',
          '  vec4 at = uTileAt, up = mod(floor(at) + 1.0, n);',
          '  vec2 t1 = mix(texture(uTile, vec3(u1.xy, floor(at.x))).rg, texture(uTile, vec3(u1.xy, up.x)).rg, fract(at.x));',
          '  vec2 t2 = mix(texture(uTile, vec3(u2.xy, floor(at.y))).rg, texture(uTile, vec3(u2.xy, up.y)).rg, fract(at.y));',
          '  g += at.w * uRipples * ((t1 - 0.5) * near2.x + (t2 - 0.5) * near2.y);',
          '} else if (dist < 250.0) {',                                 // plain ripples near the camera
          '  vec2 r1 = texture2D(uRipple, vRest * 0.111 + vec2(0.013, 0.007) * uTime).xy;',
          '  vec2 r2 = texture2D(uRipple, vRest * 0.041 + vec2(-0.004, 0.011) * uTime).xy;',
          '  g += uRipples * 0.17 * (1.0 - smoothstep(25.0, 250.0, dist)) * ((r1 * 2.0 - 1.0) + 0.8 * (r2 * 2.0 - 1.0));',
          '}',
          'vec3 tx = vec3(1.0 + J.x, J.y, g.x), ty = vec3(J.y, 1.0 + J.z, g.y);',
          'vec3 nB = normalize(cross(tx, ty));',
          'seaN = vec3(nB.x, nB.z, -nB.y);',
          // a mirror ray that would go down meets the next wave, which shows the sky: it is lifted to the horizon (else
          // steep waves show the dark ground of the light picture as black lines)
          'vec3 toEye = normalize((vec4(vViewPosition, 0.0) * viewMatrix).xyz), mirror = reflect(-toEye, seaN);',
          'if (mirror.y < 0.06) seaN = normalize(toEye + normalize(vec3(mirror.x, 0.06 + 0.1 * max(0.0, mirror.y + 0.4), mirror.z)));',
          '#ifdef FR_CAPS',
          'for (int i = 0; i < ' + EXTRA + '; i++) {',
          '  vec4 p = uCapP[i], q = uCapQ[i];',
          '  F += p.w * (1.0 - smoothstep(0.8, 3.0, abs(dot(p.xy, dx)) + abs(dot(p.xy, dy)))) * cos(dot(p.xy, vRest) + p.z + q.x * sin(dot(q.yz, vRest) + q.w));',
          '}',
          'float lace = 0.5 * texture2D(uRipple, vRest * 0.061 + vec2(0.006, 0.004) * uTime).a',
          '           + 0.5 * texture2D(uRipple, vRest * 0.211 - vec2(0.005, 0.008) * uTime).a;',
          'foam = smoothstep(uCap.x, uCap.x + uCap.y, F) * mix(0.45, 1.0, clamp((lace - 0.32) / 0.36, 0.0, 1.0));',
          '#endif',
          'diffuseColor.rgb = mix(uDeep + uScatter * 0.55 * smoothstep(uSigma, 3.0 * uSigma, hP), uCapColour, foam);',
          '#endif'].join('\n'))
        .replace('#include <roughnessmap_fragment>', [
          '#include <roughnessmap_fragment>',
          '#ifndef FR_BELOW',
          'roughnessFactor = mix(0.02, 0.09, clamp((dist - 20.0) / 2980.0, 0.0, 1.0));',
          'roughnessFactor = min(0.12, sqrt(sqrt(roughnessFactor * roughnessFactor * roughnessFactor * roughnessFactor + 2.0 * lost)));',
          'roughnessFactor = mix(roughnessFactor, 0.6, foam);',
          '#endif'].join('\n'))
        .replace('#include <normal_fragment_maps>', [
          '#include <normal_fragment_maps>',
          'normal = normalize((viewMatrix * vec4(seaN, 0.0)).xyz) * faceDirection;'].join('\n'))
        .replace('#include <lights_physical_fragment>', [
          '#include <lights_physical_fragment>',
          'material.specularColor = mix(vec3(0.0204), vec3(0.04), foam);'].join('\n'));     // water: IOR 1.333
    };

    // the defines of the materials that carry this shader (the page adds its own; the one seen from below is a clone)
    out.materials = [o.material];
    out.setLevel = function (name) {
      out.perPixel = Math.min(PIXEL[name] || 24, MAX);
      out.materials.forEach(function (m) {
        m.defines = Object.assign({}, m.defines, { FR_PIXEL: out.perPixel });
        if (caps) m.defines.FR_CAPS = '';
        m.needsUpdate = true;
      });
    };
    out.setLevel('BALANCED');

    // Auto on a slow machine: fewer waves, the smallest ones first (the ship's motion and the camera keep all 64)
    out.fewer = function () {
      if (U.uSeaN.value <= 16) return false;
      out.waves = U.uSeaN.value = U.uSeaN.value > 32 ? 32 : 16;
      return true;
    };
    out.all = function () { out.waves = U.uSeaN.value = Math.min(rows.length, MAX); };

    // the phases of the moment (worked out here, in full precision: the page may run for hours)
    out.time = function (t) {
      var k;
      for (k = 0; k < rows.length && k < MAX; k++) B[k].x = (rows[k][4] - rows[k][5] * t) % TURN;
      for (k = 0; caps && k < caps.terms.length && k < EXTRA; k++) {
        P[k].z = (caps.terms[k][3] + caps.terms[k][2] * t) % TURN;
        Q[k].w = (caps.terms[k][9] + caps.terms[k][8] * t) % TURN;
      }
      if (sea.detail) {
        var D = sea.detail, f = t / D.loop * D.frames, up = Math.sqrt(D.ratio);
        U.uTileAt.value.x = ((f % D.frames) + D.frames) % D.frames;
        U.uTileAt.value.y = ((f * up % D.frames) + D.frames) % D.frames;
      }
    };
    out.time(0);

    // the cut-away's walls (their top follows the water): the page's own shader with the height at a place
    out.walls = function (mat, origin) {
      Object.assign(mat.uniforms, U);
      mat.vertexShader = VERTEX_PARS + [
        'uniform vec2 uSeaAt; attribute float aTop, aDtop; varying float vDtop;',
        'void main() {',
        '  vec3 p = position;',
        '  if (aTop > 0.5) {',
        '    vec2 at = vec2(p.x, -p.z) - uSeaAt, rest = at; float top = 0.0;',
        '    for (int n = 0; n < 5; n++) {',
        VERTEX_SUM,
        '      top = hW;',
        '      vec2 e = rest + pushW - at; float xx = 1.0 + squW.x, yy = 1.0 + squW.z, det = xx * yy - squW.y * squW.y;',
        '      rest -= vec2(yy * e.x - squW.y * e.y, xx * e.y - squW.y * e.x) / det;',
        '    }',
        '    p.y += top;',
        '  }',
        '  vDtop = aDtop;',
        '  gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(p, 1.0);',
        '}'].join('\n');
      mat.uniforms.uSeaAt = { value: new T.Vector2(origin[0], origin[1]) };
      mat.needsUpdate = true;
    };

    // the short waves' loop: its picture unpacked after the page is in use, only where there is a screen for it
    out.wants = function (w, h, level, software) {
      return !!sea.detail && !software && level !== 'PHONE' && Math.min(w, h) >= 600 && Math.max(w, h) >= 900;
    };
    out.useDetail = function (on) {
      if (U.uTile.value === blank) return;
      U.uTileOn.value = on ? 1 : 0;
      out.detail = on ? 'on' : 'off';
    };
    out.load = function (bytes, type) {
      if (out.detail !== 'none') return Promise.resolve(false);
      var D = sea.detail, n = D.n, N = D.frames;
      out.detail = 'loading';
      return createImageBitmap(new Blob([bytes], { type: type }), { colorSpaceConversion: 'none' }).then(function (img) {
        if (img.width !== D.cols * n || img.height < 2 * N / D.cols * n) throw new Error('the sea picture has another size');
        var c = document.createElement('canvas');
        c.width = img.width; c.height = n;
        var ctx = c.getContext('2d', { willReadFrequently: true }), data = new Uint8Array(n * n * N * 2);
        for (var row = 0; row * D.cols < 2 * N; row++) {
          ctx.drawImage(img, 0, row * n, img.width, n, 0, 0, img.width, n);
          var px = ctx.getImageData(0, 0, img.width, n).data;
          for (var q = 0; q < D.cols && row * D.cols + q < 2 * N; q++) {
            var cell = row * D.cols + q, at = 2 * (cell % N) * n * n + (cell >= N ? 1 : 0);
            for (var y = 0; y < n; y++)
              for (var x = 0; x < n; x++) data[at + 2 * (y * n + x)] = px[4 * (y * img.width + q * n + x)];
          }
        }
        if (img.close) img.close();
        var tex = new T.DataArrayTexture(data, n, n, N);
        tex.format = T.RGFormat;
        tex.type = T.UnsignedByteType;
        tex.wrapS = tex.wrapT = T.RepeatWrapping;
        tex.magFilter = T.LinearFilter;
        tex.minFilter = T.LinearMipmapLinearFilter;
        tex.generateMipmaps = true;
        tex.anisotropy = 4;
        tex.unpackAlignment = 1;
        tex.needsUpdate = true;
        U.uTile.value = tex;
        U.uTileSize.value.set(D.size, D.size / D.ratio, D.drift[0], D.drift[1]);
        U.uTileAt.value.w = 2 * D.scale;
        out.useDetail(true);
        return true;
      }).catch(function (e) { out.detail = 'failed'; throw e; });
    };
    return out;
  }

  var api = { surface: surface, height: height, white: white, setup: setup };
  // the page asks for the water's height through FRMath.seaHeight (the camera, the spray, a cable's end)
  if (typeof FRMath !== 'undefined') {
    var old = FRMath.seaHeight;
    FRMath.seaHeight = function (sea, x, y, t) { return sea.rows ? height(sea, x, y, t) : old(sea, x, y, t); };
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  return api;
})();
