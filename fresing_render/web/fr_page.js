// Fresing Render web 3D page with surroundings (task 0106). Reads the settings block (#fr-env), the model (#fr-glb)
// and the pictures (#fr-pic-*) written by core/web3d_env.py, and shows the machine with its sea, vessel motion,
// sky, clouds, haze, rain, spray and a live sun – each only when the settings ask for it. Uses FRTHREE (three.js
// r180, three-viewer.min.js) and FRMath (fr_math.js). Nothing is fetched from the internet.
//
// URL options (for tests and for looking): ?quality=PHONE|BALANCED|BEST  ?auto=0  ?t=<seconds> (time stands still)
// ?orbit=<theta deg>,<phi deg>,<distance in model radii>  ?probe=<x>,<y>;<x>,<y>… (screen places 0 … 1 from the top
// left: their pixel colours after each frame go into data-fr-probe on <html>, for tests)
// Task 0134 (the player; fr_player.js draws its controls): ?at=<x>,<y>,<z> (the point the view turns about, three's
// coordinates, m) ?time=<s> (the moment to start at) ?paused=1 ?speed=0.5|1|2 ?off=sea,haze,… (items switched off)
// ?turn=1 (auto-turn) ?soft=0 (tests: never judge the browser as drawing without a graphics card) ?fov=<deg>.
// Task 0175: ?places=1 (the animated nodes' places into data-fr-places).
// Task 0142: ?tubes=1 (the drawn cables' centre lines after each frame into data-fr-tubes, Blender world, for tests).
// Task 0310: ?lead=<k>:<%>,… (lead motion k's slider at that position, as a link to it; the list order of ST.lead,
// also for a lead motion that is not in the menu – task 0572e).
//
// Drawing (task 0134): at most 60 pictures a second (30 without a graphics card); a picture only when something
// changed – the view moves, the animation, sea, vessel or rain plays, a menu choice, the window's size – and none
// while the tab is hidden. Auto quality judges only pictures drawn one after the other (a pause, a hidden tab or a
// frozen page is not a slow picture: before 0134 the time a tab spent hidden counted as one long frame, and Auto
// lowered the quality when the visitor came back) and steps up again when there is room.
//
// Baked light (task 0107, settings ``light`` = {light: SOFT | ALL, scale, curve}): parts whose material has an
// occlusion map read through UV channel 1, or whose mesh has the attribute _FR_LIGHT, get their matte sky light
// from it (bakedLight below). ``plain``: Surroundings None with baked light – no sky drawn, the light background
// of the model-viewer page; the sky or the light picture still lights the model.
(function () {
  'use strict';
  var T = window.FRTHREE, M = window.FRMath;
  var ST = JSON.parse(document.getElementById('fr-env').textContent);
  var Q = new URLSearchParams(location.search);
  var LEVELS = ['PHONE', 'BALANCED', 'BEST'];
  var plain = !!ST.plain;
  var probes = (Q.get('probe') || '').split(';').map(function (p) { return p.split(',').map(parseFloat); })
    .filter(function (p) { return p.length === 2 && isFinite(p[0]) && isFinite(p[1]); });
  var page = window.frPage = { ready: false, settings: ST, level: null, fps: 0, frames: 0, renderMs: 0, errors: [], lowered: 0,
                               info: {}, light: { light: null, materials: 0, meshes: 0, plain: plain },
                               paused: false, time: 0,     // task 0111: a page around it may pause the motion
                               // task 0134: the player (fr_player.js reads and sets these)
                               raised: 0, speed: 1, duration: 0, animated: false, auto: false, quality: 'AUTO',
                               warned: '', gpu: '', cap: 60, items: [], on: {}, views: [], turn: false,
                               turning: false, sunLive: false, sunHour: 13, sunWhy: '', listeners: [],
                               beforeDraw: [],     // task 0135: the part tools' work before each picture
                               afterDraw: [] };    // task 0252: the Film's labels, drawn over each picture
  // task 0353: the page's format number (core/outputs.py, docs/OUTPUT-FORMATS.md). This code reads up to READS; an older
  // or missing number is read as it is, a newer one shows what it can and says so once, in the same words as
  // ``outputs.newer()``. The model's own number (asset.extras.fresing_format) is judged when it is parsed.
  var READS = 1;
  READS = 2;                             // [sea]
  var NEWER = 'Made by a newer Fresing Render \u2013 update to open it fully.';
  function fmtNumber(v) { return v == null ? 1 : (typeof v === 'number' && isFinite(v) && v >= 1 && Math.floor(v) === v) ? v : null; }
  function fmtJudge(v) { var n = fmtNumber(v); return n === null ? 'bad' : n < READS ? 'older' : n === READS ? 'same' : 'newer'; }
  page.format = fmtNumber(ST.v) || 1;
  page.formatState = fmtJudge(ST.v);
  page.newerText = page.formatState === 'newer' ? NEWER : '';
  // task 0536i: the project's "Units for outputs" (``ST.units``, core/web3d_env.units_block): the measure tool, part
  // cards and slice fields write their numbers in them (fr_units.js, fr_measure.js). The viewer may switch to Metric
  // or Imperial on the Measure panel's unit button for this visit (kept for this view only; the export's decimal sign
  // and knot symbol stay). The page's data stays SI. A page without the block keeps its old mm texts.
  page.unitsExported = window.FRUnits && ST.units && typeof ST.units === 'object' ? window.FRUnits.choice(ST.units) : null;
  page.unitMode = 'exported';
  page.unitChoice = function () {
    if (!page.unitsExported) return null;
    return page.unitMode === 'exported' ? page.unitsExported : window.FRUnits.builtin(page.unitMode, ST.units);
  };
  page.setUnitMode = function (mode) {
    if (!page.unitsExported) return;
    page.unitMode = mode === 'metric' || mode === 'imperial' || mode === 'feet' ? mode : 'exported';
    if (window.FRMeasure && window.FRMeasure.setUnits) window.FRMeasure.setUnits(page.unitChoice());
  };
  page.setUnitMode('exported');
  function judgeModel(gltf) {            // the model's number: the page keeps the highest of the two
    var ex = gltf && gltf.asset && gltf.asset.extras, n = fmtNumber(ex && ex.fresing_format);
    if (n && n > page.format) page.format = n;
    page.formatState = fmtJudge(page.format);
    if (page.formatState === 'newer') page.newerText = NEWER;
  }
  // what the visitor chose last time on this page (fr_player.js writes it; the link's own choices come first)
  var PREF_KEY = 'fresing-player:' + (location.pathname || document.title);
  var PREF = {};
  try { PREF = JSON.parse(window.localStorage.getItem(PREF_KEY) || '{}') || {}; } catch (e) { PREF = {}; }
  // 0147 row 16: a remembered field of the wrong type (a corrupt write, another version under the same key) stopped
  // the page for good – every field is checked and a bad one dropped
  PREF = (function (p) {
    var ok = {};
    if (!p || typeof p !== 'object' || Array.isArray(p)) return ok;
    if (typeof p.quality === 'string') ok.quality = p.quality;
    if (Array.isArray(p.off)) ok.off = p.off.filter(function (x) { return typeof x === 'string'; });
    if (Array.isArray(p.chose)) ok.chose = p.chose.filter(function (x) { return typeof x === 'string'; });
    if (typeof p.turn === 'boolean') ok.turn = p.turn;
    if (typeof p.speed === 'number' && isFinite(p.speed)) ok.speed = p.speed;
    if (p.tools && typeof p.tools === 'object' && !Array.isArray(p.tools)) ok.tools = p.tools;   // task 0135
    return ok;
  })(PREF);
  page.prefKey = PREF_KEY;
  page.pref = PREF;
  function changed(what) {                  // tell the player (menu, time line) that something changed
    for (var i = 0; i < page.listeners.length; i++) {
      try { page.listeners[i](what); } catch (e) { /* a broken listener never stops the page */ }
    }
  }
  // the page's state in its own HTML (data-fr-state on <html>): the PC check reads it with a headless browser
  function mark() {
    var root = document.documentElement.dataset;
    root.frState = page.errors.length ? 'error: ' + page.errors.join(' | ').slice(0, 300)
      : page.ready ? 'ready ' + page.level + ' frames ' + page.frames : 'loading';
    if (ST.light || plain) root.frLight = JSON.stringify(page.light);
    root.frPlayer = JSON.stringify({ warned: page.warned, gpu: page.gpu, level: page.level, auto: page.auto,
                                     paused: page.paused, duration: page.duration, views: page.views.length,
                                     items: page.items, fps: Math.round(page.fps * 10) / 10, raised: page.raised,
                                     lowered: page.lowered, frames: page.frames,
                                     under: page.underState ? page.underState() : null,
                                     film: page.filmState ? page.filmState() : null,
                                     lead: page.leadState ? page.leadState() : null,
                                     welds: page.welds || null, tone: page.tone || null,
                                     sunLight: page.sunLight ? page.sunLight() : null,
                                     format: page.format, formatState: page.formatState, newer: page.newerText,
                                     merge: page.merge ? page.merge.state() : null,   // task 0734
                                     calls: renderer ? renderer.info.render.calls : 0,
                                     renderMs: Math.round(page.renderMs * 10) / 10 });
  }
  page.mark = mark;
  window.addEventListener('error', function (e) { page.errors.push(String(e.message || e)); mark(); });
  window.addEventListener('unhandledrejection', function (e) {
    fail('The 3D model in this page could not be shown.', String(e.reason && e.reason.message || e.reason));
  });

  // what went wrong: shown on the page (``text``; default: no WebGL) and kept in frPage.errors / data-fr-state
  function fail(text, why) {
    document.getElementById('loading').style.display = 'none';
    var f = document.getElementById('fail');
    if (text) f.textContent = text;
    f.style.display = 'flex';
    page.errors.push(String(why || text));
    mark();
  }

  // Blender world (x, y, z up) -> three (x, y up, z = -y)
  function b2t(v) { return new T.Vector3(v[0], v[2], -v[1]); }
  var B2T = new T.Matrix4().set(1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1);
  var T2B = B2T.clone().invert();

  // ---------------------------------------------------------------- renderer, scene, camera
  var canvas = document.getElementById('view');
  var renderer;
  try {
    // plain form: a see-through canvas over the page's light background (as the model-viewer page)
    renderer = new T.WebGLRenderer({ canvas: canvas, antialias: true, powerPreference: 'high-performance',
                                     alpha: plain, preserveDrawingBuffer: probes.length > 0 });
  } catch (e) {              // no WebGL: the page says so; the PC check does not count it as the page's fault
    fail('', 'no-webgl: ' + e);
    document.documentElement.dataset.frState = 'no-webgl';
    return;
  }
  renderer.outputColorSpace = T.SRGBColorSpace;
  // task 0369: the app's look – Blender's AgX with "Medium High Contrast" – as three's custom tone mapping, three's own
  // AgX form with numbers fitted to Blender's (core/web3d_env.TONE, tools/fit_page_tone.py; a test compares them).
  // three's AgX drew dark warm colours greyer and lighter than the app (rust 152/98/67 where the app shows 137/68/20)
  var FR_TONE = {"m_in": [[0.181849799, 0.0369311203, 0.0294012135], [0.0891217618, 0.229309746, 0.0517804392], [0.0343371944, 0.0405300169, 0.215755379]], "m_out": [[1.66983733, -0.162872274, -0.304075463], [0.135658601, 1.9236367, -0.186468688], [-0.123551921, -0.0820026042, 2.19637448]], "poly": [0.000264423659, 6.38711728e-06, 1.49435877, -10.7505043, 33.2986118, -38.014579, 14.5647625], "lo": -9.15020301, "span": 9.94289478, "gamma": 1.26151539};
  var toneChunk = T.ShaderChunk.tonemapping_pars_fragment;
  var toneStub = 'vec3 CustomToneMapping( vec3 color ) { return color; }';
  if (toneChunk.indexOf(toneStub) >= 0) {
    var v3 = function (r) { return 'vec3(' + r.map(function (x) { return x.toPrecision(9); }).join(', ') + ')'; };
    var m3 = function (m) { return 'mat3(' + m.map(v3).join(', ') + ')'; };
    var p = FR_TONE.poly.map(function (x) { return x.toPrecision(9); });
    T.ShaderChunk.tonemapping_pars_fragment = toneChunk.replace(toneStub, [
      'vec3 CustomToneMapping( vec3 color ) {',
      '  color = ' + m3(FR_TONE.m_in) + ' * (color * toneMappingExposure);',
      '  color = clamp((log2(max(color, vec3(1e-10))) - (' + FR_TONE.lo.toPrecision(9) + ')) / ' +
        FR_TONE.span.toPrecision(9) + ', 0.0, 1.0);',
      '  vec3 x = color;',
      '  color = ' + p[0] + ' + x * (' + p[1] + ' + x * (' + p[2] + ' + x * (' + p[3] + ' + x * (' + p[4] +
        ' + x * (' + p[5] + ' + x * ' + p[6] + ')))));',
      '  color = ' + m3(FR_TONE.m_out) + ' * color;',
      '  color = pow(max(vec3(0.0), color), vec3(' + FR_TONE.gamma.toPrecision(9) + '));',
      '  return clamp(LINEAR_REC2020_TO_LINEAR_SRGB * color, 0.0, 1.0);',
      '}'].join('\n'));
    renderer.toneMapping = T.CustomToneMapping;
  } else {
    renderer.toneMapping = T.AgXToneMapping;     // another three.js: its own AgX
  }
  page.tone = renderer.toneMapping === T.CustomToneMapping ? 'app' : 'three';
  // task 0855a: a project with the new colours – three's Khronos PBR Neutral is the app's (core/view_colours.neutral) // [true]
  if (ST.sky.colours && T.NeutralToneMapping) { renderer.toneMapping = T.NeutralToneMapping; page.tone = 'app'; }       // [true]
  renderer.toneMappingExposure = Math.pow(2, ST.sky.exposure || 0) * 1.15;
  renderer.shadowMap.enabled = !!ST.shadows;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  if (plain) renderer.setClearColor(0x000000, 0);
  // a shader that does not compile is the page's fault: say so (three only writes it to the console)
  renderer.debug.onShaderError = function (g, program, vs, fs) {
    var log = [vs, fs].map(function (sh) { return g.getShaderInfoLog(sh) || ''; }).join(' ').trim();
    page.errors.push('shader: ' + (log || g.getProgramInfoLog(program) || 'did not compile').slice(0, 200));
    mark();
  };
  var gl = renderer.getContext();
  var dbg = gl.getExtension('WEBGL_debug_renderer_info');
  page.info.webgl = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'webgl';
  // task 0134: a browser that draws without the graphics card (Chrome after a graphics-card reset: "Microsoft Basic
  // Render Driver", WARP; headless browsers: SwiftShader; Linux without a driver: llvmpipe) – say so, draw lightly
  page.gpu = dbg ? String(page.info.webgl || '') : '';
  var SOFTWARE = /basic render|warp|swiftshader|llvmpipe|softpipe|software/i;
  if (page.gpu && SOFTWARE.test(page.gpu) && Q.get('soft') !== '0') page.warned = 'software';

  var scene = new T.Scene();
  var mn = b2t(ST.model.min), mx = b2t(ST.model.max);
  var box = new T.Box3().setFromPoints([mn, mx]);
  var centre = box.getCenter(new T.Vector3());
  var R = Math.max(box.getSize(new T.Vector3()).length() / 2, 0.05);
  var floorY = ST.floor != null ? ST.floor : ST.model.min[2];
  var hasSea = !!ST.sea;
  var camera = new T.PerspectiveCamera(30, 1, R * 0.01, hasSea ? 30000 : R * 400);
  camera.far = 30000;            // task 0852n: the ground, the quay reach further than a small machine's own distance // [around]

  // ---------------------------------------------------------------- under the sea (task 0143)
  // ST.under (the open sea only): the seabed, the cut-away box behind the stern (a box of water taken away, from the
  // sky down to the seabed), the soil section under it (0148) and the water's clarity. What the camera sees through
  // water fades into the water's colour as in the app (core/sea.py): seen = behind x T + colour x (1 - T),
  // T = e^(-sigma d), d = the metres of the straight line from the camera that lie under the water's level and
  // outside the box. Every material gets that through three's fog chunks (USE_FOG): with ST.under the page's fog is
  // a plain Fog whose ``near`` carries the haze's density (0: none) and ``far`` the water's light (0: off), so the
  // menu switches it without compiling a program again. The numbers of the box and the water are written into the
  // shader as constants (one page = one project).
  var UW = hasSea && ST.under ? ST.under : null;
  var uwLevel = UW ? UW.bed + UW.depth : 0;              // three y of the water's level and of the seabed
  var uwBed = UW ? UW.bed : 0;
  var uwCut = UW && UW.cut ? UW.cut : null, uwGround = uwCut && UW.ground ? UW.ground : null;
  var uwO = uwCut ? new T.Vector2(uwCut.origin[0], -uwCut.origin[1]) : null;     // three (x, z) of the box's front
  var uwU = uwCut ? new T.Vector2(uwCut.dir[0], -uwCut.dir[1]) : null;           // aft
  var uwV = uwCut ? new T.Vector2(-uwU.y, uwU.x) : null;                          // across
  function inBox(x, z) {                  // a three (x, z) inside the cut-away box
    if (!uwCut) return false;
    var dx = x - uwO.x, dz = z - uwO.y, a = dx * uwU.x + dz * uwU.y, b = dx * uwV.x + dz * uwV.y;
    return a > 0 && a < uwCut.length && Math.abs(b) < uwCut.width / 2;
  }
  function glf(v) { v = +v; return isFinite(v) ? (Math.abs(v - Math.round(v)) < 1e-9 ? v.toFixed(1) : String(v)) : '0.0'; }
  var UW_GLSL = '';
  if (UW) {
    var wc = UW.colour;
    UW_GLSL = [
      '#ifndef FR_UW_GLSL', '#define FR_UW_GLSL',
      '#define FR_LEVEL ' + glf(uwLevel),
      '#define FR_SIGMA ' + glf(UW.sigma),
      '#define FR_WATER vec3(' + glf(wc[0]) + ', ' + glf(wc[1]) + ', ' + glf(wc[2]) + ')',
      uwCut ? '#define FR_CUT' : '',
      uwCut ? '#define FR_CUT_O vec2(' + glf(uwO.x) + ', ' + glf(uwO.y) + ')' : '',
      uwCut ? '#define FR_CUT_U vec2(' + glf(uwU.x) + ', ' + glf(uwU.y) + ')' : '',
      uwCut ? '#define FR_CUT_V vec2(' + glf(uwV.x) + ', ' + glf(uwV.y) + ')' : '',
      uwCut ? '#define FR_CUT_L ' + glf(uwCut.length) : '',
      uwCut ? '#define FR_CUT_W ' + glf(uwCut.width / 2) : '',
      // the water's colour (core.sea.UNDERWATER) a little lighter looking up, darker looking down
      'vec3 frWaterColour(vec3 dir) { return FR_WATER * (0.75 + 0.5 * smoothstep(-1.0, 1.0, dir.y)); }',
      'bool frInBox(vec2 p) {',
      '#ifdef FR_CUT',
      '  vec2 d = p - FR_CUT_O; float a = dot(d, FR_CUT_U), b = dot(d, FR_CUT_V);',
      '  return a > 0.0 && a < FR_CUT_L && abs(b) < FR_CUT_W;',
      '#else',
      '  return false;',
      '#endif',
      '}',
      'void frSlab(float p0, float dp, float mn, float mx, inout float lo, inout float hi) {',
      '  if (abs(dp) < 1e-6) { if (p0 <= mn || p0 >= mx) { lo = 1.0; hi = 0.0; } return; }',
      '  float ta = (mn - p0) / dp, tb = (mx - p0) / dp;',
      '  lo = max(lo, min(ta, tb)); hi = min(hi, max(ta, tb));',
      '}',
      // metres of water on the straight line a -> b (three's coordinates): under the level, outside the box
      'float frWaterLen(vec3 a, vec3 b) {',
      '  vec3 d = b - a; float n = length(d);',
      '  if (n < 1e-5) return 0.0;',
      '  float t0 = 0.0, t1 = 1.0, za = a.y - FR_LEVEL;',
      '  if (abs(d.y) < 1e-6) { if (za >= 0.0) return 0.0; }',
      '  else { float tc = -za / d.y; if (d.y < 0.0) t0 = max(t0, tc); else t1 = min(t1, tc); }',
      '  if (t1 <= t0) return 0.0;',
      '  float total = (t1 - t0) * n;',
      '#ifdef FR_CUT',
      '  float lo = t0, hi = t1; vec2 a2 = a.xz - FR_CUT_O;',
      '  frSlab(dot(a2, FR_CUT_U), dot(d.xz, FR_CUT_U), 0.0, FR_CUT_L, lo, hi);',
      '  frSlab(dot(a2, FR_CUT_V), dot(d.xz, FR_CUT_V), -FR_CUT_W, FR_CUT_W, lo, hi);',
      '  if (hi > lo) total -= (hi - lo) * n;',
      '#endif',
      '  return max(total, 0.0);',
      '}', '#endif'].filter(Boolean).join('\n') + '\n';
    var C = T.ShaderChunk;
    C.fog_pars_vertex = C.fog_pars_vertex + '\n#ifdef USE_FOG\nvarying vec3 vFrW;\n#endif\n';
    C.fog_vertex = C.fog_vertex + '\n#ifdef USE_FOG\n' +
      'vFrW = transpose(mat3(viewMatrix)) * (mvPosition.xyz - viewMatrix[3].xyz);\n#endif\n';
    C.fog_pars_fragment = C.fog_pars_fragment + '\n#if defined(USE_FOG) && !defined(FOG_EXP2)\n' +
      'varying vec3 vFrW;\nfloat frL = 0.0;\n' + UW_GLSL +
      'vec3 frWaterMix(vec3 c) {\n' +
      '  if (fogFar <= 0.0) return c;\n' +
      '  frL = frWaterLen(cameraPosition, vFrW);\n' +
      '  float tr = exp(-FR_SIGMA * frL);\n' +
      '  return c * tr + frWaterColour(normalize(vFrW - cameraPosition)) * fogFar * (1.0 - tr);\n}\n#endif\n';
    C.opaque_fragment = C.opaque_fragment + '\n#if defined(USE_FOG) && !defined(FOG_EXP2) && !defined(FR_NO_WATER)\n' +
      'gl_FragColor.rgb = frWaterMix(gl_FragColor.rgb);\n#endif\n';      // (the sea seen from above: its own look)
    // the haze (three's FogExp2) over the stretch in air only
    C.fog_fragment = '#ifdef USE_FOG\n#ifdef FOG_EXP2\n' +
      'float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );\n#else\n' +
      'float frAir = vFogDepth * max(0.0, 1.0 - frL / max(length(vFrW - cameraPosition), 1e-5));\n' +
      'float fogFactor = 1.0 - exp( - fogNear * fogNear * frAir * frAir );\n#endif\n' +
      'gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor );\n#endif\n';
  }

  // ---------------------------------------------------------------- level of quality
  // the order: the link (?quality=, ?auto=), else the visitor's own choice last time (menu), else the export's
  var urlQ = Q.get('quality') && LEVELS.indexOf(Q.get('quality').toUpperCase()) >= 0 ? Q.get('quality').toUpperCase()
    : null;
  var prefQ = PREF.quality === 'AUTO' || LEVELS.indexOf(PREF.quality) >= 0 ? PREF.quality : null;
  var level = urlQ || (prefQ && prefQ !== 'AUTO' ? prefQ : ST.quality);
  var auto = Q.has('auto') ? Q.get('auto') !== '0' : prefQ ? prefQ === 'AUTO' : !!ST.auto;
  var topLevel = level;                    // Auto steps up again, never above where it started
  var chosen = !!(urlQ || (prefQ && prefQ !== 'AUTO'));
  if (page.warned && !chosen) { level = 'PHONE'; }   // no graphics card: the lightest settings
  page.cap = page.warned ? 30 : 60;
  page.auto = auto;
  page.quality = auto ? 'AUTO' : level;
  var frozen = Q.has('t') && isFinite(parseFloat(Q.get('t'))) ? parseFloat(Q.get('t')) : null;
  var maxFrames = Q.has('frames') ? parseInt(Q.get('frames'), 10) || 0 : 0;
  var wantTubes = Q.get('tubes') === '1';      // tests: the drawn tubes' centre lines into data-fr-tubes (task 0142)
  var wantPlaces = Q.get('places') === '1';    // tests: the animated nodes' places into data-fr-places (task 0175)
  function L() { return ST.levels[level]; }

  // ---------------------------------------------------------------- the sun
  var sunDir = b2t(ST.sky.sun).normalize();
  var elev = ST.sky.elevation;
  var clouds = ST.sky.clouds || 'NONE';
  var photo = ST.sky.kind === 'PHOTO';
  var strength = ST.sky.strength == null ? 1 : ST.sky.strength;
  var low, sunColour, sunPower, horizon, skyBright, ground;
  var floorOn = false, floorSky = new T.Color(0, 0, 0), floorSun = new T.Color(0, 0, 0), floorShade = 1;   // 0382
  // task 0369: the light the sun and the sky give the parts, as the app's (core/web3d_env.SKY_SUN, measured against
  // Cycles: the app's sun at sea is about 4 x the page's old one and warmer, its sky about 0.7 x) – the sky's picture
  // keeps sunColour. A photo's sun takes the picture's own colour (ST.sky.sun_colour)
  var sunLight, sunLightPower, skyLight = 1;
  var SKY_SUN = ST.sky.sun_table || null;
  // task 0382: an overcast sky from the project carries the app's overcast picture (light only, the page draws its
  // clouds); Some clouds scale the clear sky's sun and sky (measured against the app's weather, tools/
  // measure_page_light.py); OVERCAST without a picture (a sky chosen by the clock) keeps 0369's factor
  var skyPicture = !photo && !!ST.sky.light && ST.sky.sun_power != null;
  var CLOUD_SUN = { SOME: 0.8, OVERCAST: 0.12 }, CLOUD_SKY = { SOME: 1 };
  var FLOOR_SKY = 2.0, FLOOR_SUN = 0.85;    // the drawn sky's own light on a floor at environment strength 1; the sun's
  function skySun(e) {                  // [r, g, b, sky light] at sun height e (degrees), between the table's rows
    var t = SKY_SUN, k = 0;
    if (e <= t[0][0]) return t[0].slice(1);
    while (k < t.length - 2 && t[k + 1][0] < e) k++;
    var a = t[k], b = t[k + 1], f = T.MathUtils.clamp((e - a[0]) / Math.max(b[0] - a[0], 1e-6), 0, 1);
    return [1, 2, 3, 4].map(function (i) { return a[i] + (b[i] - a[i]) * f; });
  }
  function sunLook() {                  // the sun's colour and strength, the haze and the ground for its height
    low = 1 - T.MathUtils.smoothstep(elev, 2, 35);             // 1 at sunrise, 0 above 35 degrees
    sunColour = new T.Color(1.0, 0.96, 0.9).lerp(new T.Color(1.0, 0.62, 0.36), low);
    // task 0382: a photo's sun took its light out of the picture (sun_power); older pages: a share on top of it
    sunPower = photo ? (ST.sky.sun_power != null ? Math.max(+ST.sky.sun_power || 0, 0)
                                                 : T.MathUtils.clamp(ST.sky.sun_share || 1, 0.3, 3.0))
                     : 3.2 * T.MathUtils.clamp(Math.sin(elev * Math.PI / 180) * 4, 0.05, 1);
    if (!photo && clouds === 'SOME') sunPower *= 0.8;
    if (!photo && clouds === 'OVERCAST') sunPower *= 0.12;
    sunLight = photo && ST.sky.sun_colour ? new T.Color().fromArray(ST.sky.sun_colour) : sunColour.clone();
    sunLightPower = sunPower;
    skyLight = 1;
    if (!photo && SKY_SUN) {
      var tb = skySun(elev), mx = Math.max(tb[0], tb[1], tb[2], 1e-6);
      sunLight = new T.Color(tb[0] / mx, tb[1] / mx, tb[2] / mx);
      sunLightPower = mx * (clouds === 'SOME' ? CLOUD_SUN.SOME : clouds === 'OVERCAST' ? CLOUD_SUN.OVERCAST : 1);
      skyLight = tb[3] * (clouds === 'SOME' ? CLOUD_SKY.SOME : 1);
    }
    if (skyPicture) {                   // task 0382: an overcast sky lit by the app's own picture and its soft sun
      sunLight = ST.sky.sun_colour ? new T.Color().fromArray(ST.sky.sun_colour) : new T.Color(1, 1, 1);
      sunLightPower = Math.max(+ST.sky.sun_power || 0, 0);
      skyLight = 1;
    }
    // colours of the far distance (haze) and the ground below the horizon
    horizon = ST.sky.horizon ? new T.Color().fromArray(ST.sky.horizon)
      : new T.Color(0.55, 0.64, 0.76).lerp(new T.Color(0.86, 0.6, 0.45), low * 0.8);
    if (!photo && clouds === 'OVERCAST') horizon = new T.Color(0.52, 0.55, 0.58);
    skyBright = photo ? 1 : (0.35 + 0.65 * T.MathUtils.smoothstep(elev, -2, 25));
    if (!ST.sky.horizon) horizon.multiplyScalar(skyBright);
    ground = hasSea ? new T.Color(0.012, 0.045, 0.055) : new T.Color(0.33, 0.32, 0.30).multiplyScalar(skyBright);
    floorOn = !!(ST.sky.floor && !hasSea && !photo && !skyPicture);
    if (floorOn) {
      // task 0382: the app's floor under a drawn sky (Shadow / Visible floor in the project's colour), lit by the
      // sun and the sky: the ground of the sky's LIGHT below the horizon (the drawn ground stays as it was) – it
      // lights the parts from below and shows in polished metal (fronts at a clear sky were 36 of 255 too dark). The
      // floor beyond a part, seen away from the sun, lies in the part's shadow: the sun's share there is less
      // (the dome's shader), as in core/web3d_env.floor_fill. In the environment's units (x skyLight on the page).
      var se = Math.max(Math.sin(elev * Math.PI / 180), 0), f = new T.Color(ST.sky.floor[0], ST.sky.floor[1], ST.sky.floor[2]);
      floorSky = f.clone().multiplyScalar(FLOOR_SKY * skyBright / Math.PI);      // the drawn sky dims at a low sun
      floorSun = sunLight.clone().multiply(f).multiplyScalar(FLOOR_SUN * sunLightPower * se / Math.max(skyLight, 1e-3) / Math.PI);
      // how much of the floor a part's side sees lies in the part's shadow: its shadow is long at a low sun
      var ce = Math.cos(elev * Math.PI / 180);
      floorShade = ce * ce;
    }
  }
  sunLook();
  var sun = new T.DirectionalLight(sunLight, sunLightPower * strength);
  scene.add(sun, sun.target);
  sun.position.copy(sunDir);          // the light comes from here (fitShadow moves both with shadows on); without this
                                      // three's default put the sun straight overhead when shadows were off
  sun.castShadow = !!ST.shadows;
  sun.shadow.bias = -0.0004;
  // a studio's or a photo's main light is broad, an overcast sun weak: lighter shadows than a clear sun's
  // task 0382: what lights the parts, for tests: the sun's strength and shadow, the environment's source
  page.sunLight = function () {
    return { sun: Math.round(sun.intensity * 1000) / 1000, shadow: Math.round(sun.shadow.intensity * 1000) / 1000,
             env: photo || skyPicture ? 'picture' : 'sky', floor: floorOn, live: !!page.sunLive };
  };
  sun.shadow.intensity = ST.sky.shadow != null ? T.MathUtils.clamp(+ST.sky.shadow || 0, 0, 1)   // task 0382: the
    : photo ? 0.65 : clouds === 'OVERCAST' ? 0.4 : 1.0;           // sun's share of the light on the floor

  // ---------------------------------------------------------------- the sky (procedural) and the dome
  var skyMesh = null, dome = null;
  var envScene = new T.Scene();
  var domeUniforms = {
    uCover: { value: clouds === 'OVERCAST' ? 1.0 : clouds === 'SOME' ? 0.45 : 0.0 },
    uTime: { value: 0 }, uHaze: { value: ST.haze ? Math.min(1, ST.haze.strength * 1.4) : 0 },
    uSunDir: { value: sunDir.clone() }, uSunCol: { value: sunColour.clone().multiplyScalar(skyBright) },
    uHazeCol: { value: horizon.clone() }, uGround: { value: ground.clone() },
    uEnv: { value: 0 }, uFloorOn: { value: floorOn ? 1 : 0 }, uFloorSky: { value: floorSky.clone() },
    uFloorSun: { value: floorSun.clone() }, uFloorShade: { value: floorShade },
    uCloudCol: { value: (clouds === 'OVERCAST' ? new T.Color(0.42, 0.44, 0.46) : new T.Color(0.95, 0.95, 0.97))
                         .multiplyScalar(skyBright) },
    uSky: { value: photo ? 0 : 1 }
  };
  var domeMat = new T.ShaderMaterial({
    uniforms: domeUniforms, transparent: true, depthWrite: false, side: T.BackSide, toneMapped: false,
    vertexShader: [
      'varying vec3 vDir;',
      'void main() {',
      '  vDir = normalize((modelMatrix * vec4(position, 0.0)).xyz);',
      '  gl_Position = projectionMatrix * viewMatrix * vec4((modelMatrix * vec4(position, 1.0)).xyz, 1.0);',
      '  gl_Position.z = gl_Position.w;',
      '}'].join('\n'),
    fragmentShader: [
      'varying vec3 vDir;',
      'uniform float uCover, uTime, uHaze, uSky; uniform vec3 uSunDir, uSunCol, uHazeCol, uGround, uCloudCol;',
      'uniform float uEnv, uFloorOn, uFloorShade; uniform vec3 uFloorSky, uFloorSun;',
      'float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }',
      'float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);',
      '  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }',
      'float fbm(vec2 p) { float v = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { v += a * noise(p); p = p * 2.03 + 7.1; a *= 0.5; } return v; }',
      'void main() {',
      '  vec3 d = normalize(vDir);',
      '  vec4 col = vec4(0.0);',
      '  if (d.y > 0.0) {',
      '    if (uCover > 0.0) {',
      '      vec2 p = d.xz / (d.y + 0.12) * 1.6 + vec2(0.011, 0.004) * uTime;',
      '      float n = fbm(p);',
      '      float c = smoothstep(1.05 - uCover * 0.75, 1.25 - uCover * 0.75, n + 0.2) * smoothstep(0.0, 0.08, d.y);',
      '      if (uCover >= 1.0) c = max(c, 0.92 * smoothstep(0.0, 0.05, d.y));',
      '      float lit = 0.75 + 0.25 * fbm(p * 2.0 + 3.0) + 0.35 * pow(max(dot(d, uSunDir), 0.0), 8.0);',
      '      col = vec4(uCloudCol * lit, c);',
      '    }',
      '    float h = uHaze * (1.0 - smoothstep(0.0, 0.25 + 0.3 * uHaze, d.y));',
      '    col.rgb = mix(col.rgb, uHazeCol, h); col.a = col.a + h * (1.0 - col.a);',
      '    if (uSky < 0.5) col.a *= step(0.001, uCover + uHaze);',
      '  } else {',
      '    float k = smoothstep(0.0, 0.06, -d.y);',
      '    vec3 g = uGround;',
      '    if (uEnv > 0.5 && uFloorOn > 0.5) {',
      '      vec2 fh = normalize(d.xz + vec2(1e-6, 0.0)), sh = normalize(uSunDir.xz + vec2(1e-6, 0.0));',
      '      g = uFloorSky + uFloorSun * (1.0 - uFloorShade * clamp(-dot(fh, sh), 0.0, 1.0));',
      '      k = 1.0;',
      '    }',
      '    col = vec4(mix(uHazeCol, g, k), uEnv > 0.5 ? 1.0 : uSky);',
      '  }',
      '  gl_FragColor = col;',
      '  #include <colorspace_fragment>',
      '}'].join('\n')
  });
  function makeDome() {
    var m = new T.Mesh(new T.SphereGeometry(1, 48, 24), domeMat);
    m.scale.setScalar(900);
    m.frustumCulled = false;
    m.renderOrder = -1;
    return m;
  }
  if (!photo) {
    skyMesh = new T.Sky();
    skyMesh.scale.setScalar(1000);
    skyMesh.frustumCulled = false;
    var su = skyMesh.material.uniforms;
    su.turbidity.value = clouds === 'OVERCAST' ? 10 : clouds === 'SOME' ? 5 : 3;
    su.rayleigh.value = clouds === 'OVERCAST' ? 0.6 : 1.4 + low;
    su.mieCoefficient.value = 0.004;
    su.mieDirectionalG.value = 0.8;
    su.sunPosition.value.copy(sunDir);
    // three's sky is drawn as it is (AgX turns its blue grey) at half its strength; the light it gives is the same
    su.uSkyGain = { value: 0.5 };
    skyMesh.material.onBeforeCompile = function (sh) {
      sh.uniforms.uSkyGain = su.uSkyGain;
      sh.fragmentShader = 'uniform float uSkyGain;\n' + sh.fragmentShader.replace('#include <tonemapping_fragment>',
        'gl_FragColor.rgb *= uSkyGain;');
    };
    skyMesh.material.toneMapped = false;
    skyMesh.renderOrder = -2;
    if (!plain) scene.add(skyMesh);
    var envSky = new T.Sky();
    envSky.material = skyMesh.material;
    envSky.scale.setScalar(1000);
    envScene.add(envSky);
  }
  dome = makeDome();
  if (!plain) scene.add(dome);
  var envDome = makeDome();
  envScene.add(envDome);
  // task 0382: one material, two uses – the environment's dome carries the floor's light, the drawn one does not
  envDome.onBeforeRender = function () { domeUniforms.uEnv.value = 1; };
  envDome.onAfterRender = function () { domeUniforms.uEnv.value = 0; };
  if (plain) {                                        // the model-viewer page's look: dark text on a light ground
    var css = document.documentElement.style;
    css.setProperty('--bg', '#F1F3F5'); css.setProperty('--ink', '#252E36'); css.setProperty('--muted', '#5B6670');
    document.body.style.background = 'radial-gradient(#ffffff, #F1F3F5)';
    [].forEach.call(document.querySelectorAll('header, .note'), function (el) { el.style.textShadow = 'none'; });
    page.light.background = getComputedStyle(document.body).backgroundImage;
  }

  // ---------------------------------------------------------------- light from the sky or the picture
  var pmrem = new T.PMREMGenerator(renderer);
  function picture(id) {
    var el = document.getElementById('fr-pic-' + id);
    if (!el) return null;
    var s = atob(el.textContent.trim()), a = new Uint8Array(s.length);
    for (var i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
    return URL.createObjectURL(new Blob([a], { type: el.dataset.type || 'application/octet-stream' }));
  }
  var waiting = 1;                                    // the model; pictures add theirs
  function oneLess() { if (--waiting === 0) start(); }
  if (photo) {
    var bgUrl = ST.sky.photo && !plain ? picture(ST.sky.photo) : null;
    if (bgUrl) {
      waiting++;
      new T.TextureLoader().load(bgUrl, function (tex) {
        tex.mapping = T.EquirectangularReflectionMapping;
        tex.colorSpace = T.SRGBColorSpace;
        scene.background = tex;
        oneLess();
      }, undefined, function (e) { page.errors.push('background picture: ' + e); oneLess(); });
    }
    var lightUrl = ST.sky.light ? picture(ST.sky.light) : null;
    if (lightUrl) {
      waiting++;
      new T.HDRLoader().setDataType(T.HalfFloatType).load(lightUrl, function (tex) {
        tex.mapping = T.EquirectangularReflectionMapping;
        scene.environment = pmrem.fromEquirectangular(tex).texture;
        scene.environmentIntensity = strength;
        tex.dispose();
        oneLess();
      }, undefined, function (e) { page.errors.push('light picture: ' + e); oneLess(); });
    }
    if (!bgUrl && !plain) {
      scene.background = ST.sky.background ? new T.Color().fromArray(ST.sky.background) : horizon.clone();
    }
  } else if (skyPicture) {             // task 0382: the overcast sky's light from the app's own picture
    var envTarget = null, skyUrl = picture(ST.sky.light);
    if (skyUrl) {
      waiting++;
      new T.HDRLoader().setDataType(T.HalfFloatType).load(skyUrl, function (tex) {
        tex.mapping = T.EquirectangularReflectionMapping;
        scene.environment = pmrem.fromEquirectangular(tex).texture;
        scene.environmentIntensity = strength;
        tex.dispose();
        oneLess();
      }, undefined, function (e) { page.errors.push('light picture: ' + e); oneLess(); });
    }
  } else {
    var envTarget = pmrem.fromScene(envScene, 0, 0.1, 5000);
    scene.environment = envTarget.texture;
    scene.environmentIntensity = strength * skyLight;
  }

  // ---------------------------------------------------------------- haze
  var fog = ST.haze ? new T.FogExp2(horizon.clone(), ST.haze.density) : null;
  var waterFog = UW ? new T.Fog(horizon.clone(), ST.haze ? ST.haze.density : 0, UW.light) : null;   // task 0143
  scene.fog = waterFog || fog;

  // ---------------------------------------------------------------- the sea
  var sea = null, seaUniforms = null, rippleTex = null;
  var ocean = null;                      // [sea] task 0407: the project's own ocean type (fr_sea.js)
  var trail = null;                      // [wake] task 0844a: the water behind the vessel (fr_wake.js)
  // task 0844b: vessels that sail, things that float (fr_sail.js)                                // [sail]
  var SAIL = window.FRSail.setup({ T: T, M: M, ST: ST, page: page, toThree: toThree,              // [sail]
    on: function () { return [on.sail !== false || filmOn, on.vessel !== false]; } });            // [sail]
  function rippleTexture(n) {
    // tileable ripples: sums of sines with whole wave numbers (so the picture wraps); xy = slope, a = foam noise
    var rnd = mulberry(7), waves = [], foamW = [];
    for (var i = 0; i < 28; i++) {
      var kx = Math.round((rnd() * 2 - 1) * (4 + i)), ky = Math.round((rnd() * 2 - 1) * (4 + i));
      if (!kx && !ky) kx = 3;
      waves.push([kx, ky, rnd() * 6.283, 1 / Math.sqrt(kx * kx + ky * ky)]);
    }
    for (i = 0; i < 40; i++) {           // foam: a fractal noise (big patches broken up into streaks), as the app's
      var span = 3 + Math.pow(i / 39, 1.6) * 70;
      kx = Math.round((rnd() * 2 - 1) * span); ky = Math.round((rnd() * 2 - 1) * span);
      if (!kx && !ky) ky = 2;
      foamW.push([kx, ky, rnd() * 6.283, Math.pow(kx * kx + ky * ky, -0.42)]);
    }
    var gx = new Float32Array(n * n), gy = new Float32Array(n * n), f = new Float32Array(n * n);
    var sx = new Float32Array(n), cx = new Float32Array(n), sy = new Float32Array(n), cy = new Float32Array(n);
    function add(list, slope) {
      for (var w = 0; w < list.length; w++) {
        var W = list[w];
        for (var j = 0; j < n; j++) {
          var ax = 6.283185 * W[0] * j / n, ay = 6.283185 * W[1] * j / n;
          sx[j] = Math.sin(ax); cx[j] = Math.cos(ax);
          sy[j] = Math.sin(ay + W[2]); cy[j] = Math.cos(ay + W[2]);
        }
        for (var y = 0; y < n; y++) {
          for (var x = 0; x < n; x++) {
            var c = cx[x] * cy[y] - sx[x] * sy[y];          // cos(ax + ay + phase)
            var k = y * n + x;
            if (slope) { gx[k] += W[0] * W[3] * c; gy[k] += W[1] * W[3] * c; }
            else f[k] += W[3] * (sx[x] * cy[y] + cx[x] * sy[y]);
          }
        }
      }
    }
    add(waves, true); add(foamW, false);
    var data = new Uint8Array(n * n * 4), gs = 0, fs = 0;
    for (k = 0; k < n * n; k++) { gs = Math.max(gs, Math.abs(gx[k]), Math.abs(gy[k])); fs = Math.max(fs, Math.abs(f[k])); }
    for (var k = 0; k < n * n; k++) {
      data[4 * k] = 127.5 + 127 * gx[k] / gs;
      data[4 * k + 1] = 127.5 + 127 * gy[k] / gs;
      data[4 * k + 2] = 255;
      data[4 * k + 3] = 127.5 + 110 * f[k] / fs;
    }
    var tex = new T.DataTexture(data, n, n, T.RGBAFormat);
    tex.wrapS = tex.wrapT = T.RepeatWrapping;
    tex.magFilter = T.LinearFilter;
    tex.minFilter = T.LinearMipmapLinearFilter;
    tex.generateMipmaps = true;
    tex.anisotropy = 4;
    tex.needsUpdate = true;
    return tex;
  }
  function mulberry(a) {
    return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }
  function seaGeometry(seg) {
    var S = ST.sea, rings = [], r = Math.max(0.4, S.near * 0.004), step = 1 + 2 * Math.PI / seg;
    while (r < S.near * 1.6) { rings.push(r); r *= step; }
    while (r < S.radius) { r = Math.min(S.radius, r * 1.45); rings.push(r); }
    var pos = new Float32Array((1 + rings.length * seg) * 3), idx = [];
    for (var j = 0; j < rings.length; j++) {
      var rim = T.MathUtils.clamp((rings[j] - 0.75 * S.radius) / (0.25 * S.radius), 0, 1);
      for (var i = 0; i < seg; i++) {
        var a = 2 * Math.PI * i / seg, o = 3 * (1 + j * seg + i);
        pos[o] = rings[j] * Math.cos(a); pos[o + 1] = S.rim * rim * rim; pos[o + 2] = -rings[j] * Math.sin(a);
      }
    }
    for (i = 0; i < seg; i++) idx.push(0, 1 + i, 1 + (i + 1) % seg);
    for (j = 0; j < rings.length - 1; j++) {
      var a0 = 1 + j * seg, b0 = 1 + (j + 1) * seg;
      for (i = 0; i < seg; i++) {
        var i1 = (i + 1) % seg;
        idx.push(a0 + i, b0 + i, b0 + i1, a0 + i, b0 + i1, a0 + i1);
      }
    }
    var g = new T.BufferGeometry();
    g.setAttribute('position', new T.BufferAttribute(pos, 3));
    g.setIndex(idx);
    return g;
  }
  var MAXW = 16;
  if (hasSea) {
    var S = ST.sea, waves = [], phases = [], ampOwn = 0; var fadeR = [];
    for (var i = 0; i < MAXW; i++) {
      var w = S.waves[i];
      waves.push(w ? new T.Vector4(w[0], w[1], w[2], w[3]) : new T.Vector4(0, 1, 0, 0.01));
      phases.push(w ? w[4] : 0);
      var fd = (w && S.fade) ? S.fade[i] : null;
      fadeR.push(fd ? new T.Vector2(fd[0], fd[1]) : new T.Vector2(0, 0));
      if (w && i < S.own) ampOwn += w[0];
    }
    seaUniforms = {
      uTime: { value: 0 }, uWave: { value: waves }, uPhase: { value: phases }, uFadeR: { value: fadeR },
      uCount: { value: Math.min(S.waves.length, MAXW) }, uOwn: { value: S.own }, uNear: { value: S.near },
      uAmpOwn: { value: Math.max(ampOwn, 1e-3) }, uRipple: { value: null }, uBump: { value: S.bump * 2.2 },
      uFoamAt: { value: S.foam == null ? -1 : S.foam }, uRipScale: { value: 1 / 9 },
      uFoamMax: { value: S.state === 'ROUGH' ? 0.85 : 0.4 }
    };
    var seaMat = new T.MeshStandardMaterial({ color: new T.Color(0.006, 0.03, 0.035), roughness: 0.035,
                                              metalness: 0.0 });
    seaMat.onBeforeCompile = function (sh) {
      Object.assign(sh.uniforms, seaUniforms);
      var pars = 'uniform float uTime, uNear, uAmpOwn, uBump, uFoamAt, uRipScale, uFoamMax; uniform vec4 uWave[' + MAXW + '];' +
                 ' uniform float uPhase[' + MAXW + ']; uniform vec2 uFadeR[' + MAXW + '];' +
                 ' uniform int uCount, uOwn; uniform sampler2D uRipple;' +
                 ' varying float vCrest; varying vec2 vRip;\n';
      sh.vertexShader = pars + sh.vertexShader
        .replace('#include <beginnormal_vertex>', [
          'vec2 bxy = vec2(position.x, -position.z);',
          'float fadeW = 1.0 - smoothstep(uNear, 1.6 * uNear, length(bxy));',
          'float hW = 0.0, hx = 0.0, hy = 0.0, cr = 0.0;',
          'for (int i = 0; i < ' + MAXW + '; i++) {',
          '  if (i >= uCount) break;',
          '  vec4 w = uWave[i];',
          '  float ph = w.w * (w.y * bxy.x + w.z * bxy.y) + uPhase[i] - sqrt(9.81 * w.w) * uTime;',
          '  float wf = uFadeR[i].y > 0.0 ? clamp((uFadeR[i].y - length(bxy)) / (uFadeR[i].y - uFadeR[i].x), 0.0, 1.0) : 1.0;',
          '  float s = sin(ph) * wf, c = cos(ph) * wf;',
          '  hW += w.x * s; hx += w.x * w.w * w.y * c; hy += w.x * w.w * w.z * c;',
          '  if (i < uOwn) cr += w.x * s;',
          '}',
          'vCrest = cr * fadeW / uAmpOwn;',
          'vec3 objectNormal = normalize(vec3(-hx * fadeW, 1.0, hy * fadeW));'].join('\n'))
        .replace('#include <begin_vertex>', [
          'vec3 transformed = vec3(position.x, position.y + hW * fadeW, position.z);',
          'vRip = (modelMatrix * vec4(transformed, 1.0)).xz;'].join('\n'));
      sh.fragmentShader = pars + sh.fragmentShader
        .replace('#include <color_fragment>', [
          '#include <color_fragment>',
          'float foam = 0.0;',
          'if (uFoamAt > 0.0) {',
          '  float fn = 0.6 * texture2D(uRipple, vRip * uRipScale * 0.55 + vec2(0.021, 0.013) * uTime).a',
          '           + 0.4 * texture2D(uRipple, vRip * uRipScale * 1.9 - vec2(0.017, 0.029) * uTime).a;',
          '  foam = uFoamMax * smoothstep(uFoamAt - 0.04, uFoamAt + 0.16, vCrest + 0.35 * fn);',
          '}',
          'diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.75, 0.78, 0.8), foam);'].join('\n'))
        .replace('#include <roughnessmap_fragment>',
                 '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.6, foam);')
        .replace('#include <normal_fragment_maps>', [
          '#include <normal_fragment_maps>',
          'vec4 r1 = texture2D(uRipple, vRip * uRipScale + vec2(0.013, 0.007) * uTime);',
          'vec4 r2 = texture2D(uRipple, vRip * uRipScale * 0.37 + vec2(-0.004, 0.011) * uTime);',
          'vec2 dr = (r1.xy * 2.0 - 1.0) + 0.8 * (r2.xy * 2.0 - 1.0);',
          'float kR = uBump / (1.0 + length(vViewPosition) * 0.004);',
          'normal = normalize(normal + (viewMatrix * vec4(-dr.x * kR, 0.0, -dr.y * kR, 0.0)).xyz);'].join('\n'));
    };
    ocean = window.FRSea.setup({ T: T, sea: S, material: seaMat, uniforms: seaUniforms });   // [sea]
    trail = window.FRWake.setup({ T: T, wake: ST.wake, sea: S, material: seaMat });                // [wake]
    SAIL.sea(seaMat);                                                                             // [sail]
    var seaBelow = null;
    if (UW) {                              // task 0143: open inside the cut-away box; seen from below too
      seaUniforms.uCutOn = { value: 0 };
      seaUniforms.uBelow = { value: new T.Color().fromArray(UW.colour).multiplyScalar(3.0 * UW.light) };
      var seaCompile = seaMat.onBeforeCompile;
      var underCompile = function (sh) {
        seaCompile(sh);
        sh.uniforms.uCutOn = seaUniforms.uCutOn;
        sh.uniforms.uBelow = seaUniforms.uBelow;
        sh.fragmentShader = UW_GLSL + 'uniform float uCutOn; uniform vec3 uBelow;\n' + sh.fragmentShader
          .replace('#include <color_fragment>', '#include <color_fragment>\n' +
                   'if (uCutOn > 0.5 && frInBox(vRip)) discard;')
          // from below: the surface lit through (lighter than the water far away, which the fade gives)
          .replace('#include <opaque_fragment>', '#ifdef FR_BELOW\noutgoingLight = uBelow;\n#endif\n' +
                   '#include <opaque_fragment>');
      };
      // the side seen from above carries no water code (it covers most of the screen: without a graphics card the
      // fade's code alone cost half the pictures a second); the side seen from below is a second mesh
      var belowMat = seaMat.clone();
      seaMat.defines = { FR_NO_WATER: '' };
      seaMat.onBeforeCompile = underCompile;
      seaMat.customProgramCacheKey = function () { return 'fr-sea-above'; };
      belowMat.side = T.BackSide;
      belowMat.defines = { FR_BELOW: '' };
      belowMat.onBeforeCompile = underCompile;
      belowMat.customProgramCacheKey = function () { return 'fr-sea-below'; };
      ocean.materials.push(belowMat);                                                          // [sea]
      seaBelow = new T.Mesh(new T.BufferGeometry(), belowMat);
      seaBelow.frustumCulled = false;
    }
    sea = new T.Mesh(seaGeometry(L().seg), seaMat);
    sea.position.copy(b2t([S.origin[0], S.origin[1], S.level]));
    sea.frustumCulled = false;
    sea.receiveShadow = !!ST.shadows;
    scene.add(sea);
    if (seaBelow) { seaBelow.position.copy(sea.position); scene.add(seaBelow); }
  }

  // ---------------------------------------------------------------- the seabed, the box's walls, the soil (0143)
  var seabed = null, bedAround = null, cutWalls = null, soil = null, bedUniforms = null;
  var BED_REACH = 6;                       // x the clarity: how far the seabed is drawn round the box and the camera
  if (UW) {
    var sand = UW.sand, rp = UW.ripple;
    bedUniforms = { uBedOff: { value: new T.Vector2(UW.bed_xy[0], UW.bed_xy[1]) }, uGroundOn: { value: 0 } };
    var bedMat = new T.MeshStandardMaterial({ color: 0xffffff, roughness: 0.92, metalness: 0.0 });
    bedMat.onBeforeCompile = function (sh) {
      Object.assign(sh.uniforms, bedUniforms);
      sh.vertexShader = 'varying vec3 vBedW;\n' + sh.vertexShader.replace('#include <worldpos_vertex>',
        '#include <worldpos_vertex>\nvBedW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      var v3 = function (c) { return 'vec3(' + glf(c[0]) + ', ' + glf(c[1]) + ', ' + glf(c[2]) + ')'; };
      sh.fragmentShader = [UW_GLSL + 'varying vec3 vBedW; uniform vec2 uBedOff; uniform float uGroundOn;',
        'float frHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }',
        'float frNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);',
        '  return mix(mix(frHash(i), frHash(i + vec2(1, 0)), f.x), mix(frHash(i + vec2(0, 1)), frHash(i + vec2(1, 1)), f.x), f.y); }',
        'float frFbm(vec2 p) { return 0.5 * frNoise(p) + 0.3 * frNoise(p * 2.1 + 5.3) + 0.2 * frNoise(p * 4.3 + 1.7); }',
        ''].join('\n') + sh.fragmentShader
        .replace('#include <color_fragment>', ['#include <color_fragment>',
          'if (uGroundOn > 0.5 && frInBox(vBedW.xz)) discard;',       // the seabed is open over the soil section
          // core.sea.seabed_ripples in the seabed's own coordinates (Blender x, y), and its slope
          'vec2 bp = vec2(vBedW.x, -vBedW.z) - uBedOff;',
          'float rk = 6.2831853 / ' + glf(rp[0]) + ';',
          'float s1 = 0.13 * bp.x - 0.07 * bp.y, s2 = 0.21 * bp.y + 0.4;',
          'float ph = rk * (0.96 * bp.x + 0.28 * bp.y) + 0.9 * sin(s2) + 0.5 * sin(s1);',
          'float rr = sin(ph);',
          'float phx = rk * 0.96 + 0.5 * 0.13 * cos(s1), phy = rk * 0.28 + 0.9 * 0.21 * cos(s2) - 0.5 * 0.07 * cos(s1);',
          'float fw = clamp(1.5 - fwidth(ph), 0.0, 1.0);',       // far away the ripples are finer than a pixel
          'float hx = ' + glf(rp[1]) + ' * cos(ph) * phx * fw + 0.12 * 0.23 * cos(0.23 * bp.x + 0.9) * sin(0.17 * bp.y + 0.3);',
          'float hy = ' + glf(rp[1]) + ' * cos(ph) * phy * fw + 0.12 * 0.17 * sin(0.23 * bp.x + 0.9) * cos(0.17 * bp.y + 0.3);',
          'float patches = frFbm(bp * 0.04);',
          'vec3 sandC = mix(' + v3(sand[1]) + ', ' + v3(sand[0]) + ', smoothstep(0.35, 0.7, patches));',
          'sandC = mix(sandC, ' + v3(sand[1]) + ' * 0.7, (1.0 - smoothstep(-1.0, 0.2, rr)) * 0.35 * fw);',
          'float grain = frNoise(bp * 9.0);',
          'sandC = mix(sandC, ' + v3(sand[0]) + ' * 0.75, smoothstep(0.3, 0.7, grain) * 0.25 * clamp(1.0 - fwidth(bp.x * 9.0), 0.0, 1.0));',
          'diffuseColor.rgb = sandC;'].join('\n'))
        .replace('#include <normal_fragment_maps>', ['#include <normal_fragment_maps>',
          'normal = normalize((viewMatrix * vec4(-hx, 1.0, hy, 0.0)).xyz);'].join('\n'));
    };
    bedMat.customProgramCacheKey = function () { return 'fr-seabed'; };
    // only where it can be seen: beyond BED_REACH x the clarity of water nothing is left of it (e^-18), and the
    // water's colour behind (waterDome) is what the camera sees there. A patch round the box (seen from above) and
    // one that follows the camera under water: a plane under the whole sea cost its shader on every pixel of the sea
    // without a graphics card
    var reach = BED_REACH * UW.clarity;
    seabed = new T.Group();
    var patch = function (w, h) {
      var m = new T.Mesh(new T.PlaneGeometry(w, h, 4, 4), bedMat);
      m.rotation.x = -Math.PI / 2;
      m.receiveShadow = !!ST.shadows;
      m.frustumCulled = false;
      m.renderOrder = 1;                   // after the sea: where the sea hides it, its shader need not run
      seabed.add(m);
      return m;
    };
    if (uwCut) {
      var bx = [0, 1].map(function (a) { return [-1, 1].map(function (b) {
        return uwO.clone().addScaledVector(uwU, a * uwCut.length).addScaledVector(uwV, b * uwCut.width / 2); }); });
      var flat = [].concat(bx[0], bx[1]);
      var x0 = Math.min.apply(null, flat.map(function (p) { return p.x; })) - reach;
      var x1 = Math.max.apply(null, flat.map(function (p) { return p.x; })) + reach;
      var z0 = Math.min.apply(null, flat.map(function (p) { return p.y; })) - reach;
      var z1 = Math.max.apply(null, flat.map(function (p) { return p.y; })) + reach;
      patch(x1 - x0, z1 - z0).position.set((x0 + x1) / 2, uwBed, (z0 + z1) / 2);
    }
    bedAround = patch(2 * reach, 2 * reach);
    bedAround.visible = false;
    bedAround.position.y = uwBed;
    scene.add(seabed);
    page.info.under = { seabed: true, cut: !!uwCut, ground: !!uwGround };
  }
  if (uwCut) {
    // the walls of the box (faces into it): the bright line along their top where the water was cut, darker with
    // depth (core.sea.CUT_EDGE, CUT_DARK); the top follows the waves (the sea's own sum)
    var wallBottom = uwGround ? uwBed + uwGround.top : uwBed - 2.0;
    var corners = [[0, -1], [1, -1], [1, 1], [0, 1]].map(function (c) {
      return uwO.clone().addScaledVector(uwU, c[0] * uwCut.length).addScaledVector(uwV, c[1] * uwCut.width / 2);
    });
    var wp = [], wtop = [], wd = [], widx = [], topY = uwLevel - uwCut.top;
    for (var c = 0; c < 4; c++) {
      var ca = corners[c], cb = corners[(c + 1) % 4], nseg = Math.max(1, Math.ceil(ca.distanceTo(cb) / 1.0));
      for (var q = 0; q <= nseg; q++) {
        var pq = ca.clone().lerp(cb, q / nseg), base = wp.length / 3;
        wp.push(pq.x, topY, pq.y, pq.x, wallBottom, pq.y);
        wtop.push(1, 0);
        wd.push(0, topY - wallBottom);
        if (q < nseg) widx.push(base, base + 1, base + 3, base, base + 3, base + 2);
      }
    }
    var wg = new T.BufferGeometry();
    wg.setAttribute('position', new T.BufferAttribute(new Float32Array(wp), 3));
    wg.setAttribute('aTop', new T.BufferAttribute(new Float32Array(wtop), 1));
    wg.setAttribute('aDtop', new T.BufferAttribute(new Float32Array(wd), 1));
    wg.setIndex(widx);
    // which way the faces look: into the box (the box's middle on their front side)
    var mid = uwO.clone().addScaledVector(uwU, uwCut.length / 2), pa = corners[0], pb = corners[1];
    var nrm = new T.Vector3(-(pb.y - pa.y), 0, pb.x - pa.x);      // (top -> bottom) x (top -> next bottom)
    var inward = nrm.x * (mid.x - pa.x) + nrm.z * (mid.y - pa.y) > 0;
    var wl = UW.light, dark = uwCut.dark;
    var wallUniforms = { uTime: seaUniforms.uTime, uWave: seaUniforms.uWave, uPhase: seaUniforms.uPhase,
                         uFadeR: seaUniforms.uFadeR, uCount: seaUniforms.uCount, uNear: seaUniforms.uNear,
                         uLight: { value: wl } };
    var so = ST.sea.origin;
    cutWalls = new T.Mesh(wg, new T.ShaderMaterial({
      uniforms: wallUniforms, transparent: true, depthWrite: false, side: inward ? T.FrontSide : T.BackSide,
      vertexShader: ['uniform float uTime, uNear; uniform vec4 uWave[' + MAXW + ']; uniform float uPhase[' + MAXW + '];',
        'uniform vec2 uFadeR[' + MAXW + ']; uniform int uCount; attribute float aTop, aDtop; varying float vDtop;',
        'void main() {',
        '  vec3 p = position;',
        '  if (aTop > 0.5) {',
        '    vec2 bxy = vec2(p.x - ' + glf(so[0]) + ', -p.z - ' + glf(so[1]) + ');',
        '    float fadeW = 1.0 - smoothstep(uNear, 1.6 * uNear, length(bxy)), hW = 0.0;',
        '    for (int i = 0; i < ' + MAXW + '; i++) {',
        '      if (i >= uCount) break;',
        '      vec4 w = uWave[i];',
        '      float ph = w.w * (w.y * bxy.x + w.z * bxy.y) + uPhase[i] - sqrt(9.81 * w.w) * uTime;',
        '      float wf = uFadeR[i].y > 0.0 ? clamp((uFadeR[i].y - length(bxy)) / (uFadeR[i].y - uFadeR[i].x), 0.0, 1.0) : 1.0;',
        '      hW += w.x * sin(ph) * wf;',
        '    }',
        '    p.y += hW * fadeW;',
        '  }',
        '  vDtop = aDtop;',
        '  gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(p, 1.0);',
        '}'].join('\n'),
      fragmentShader: ['uniform float uLight; varying float vDtop;',
        'void main() {',
        '  float line = (1.0 - smoothstep(0.0, ' + glf(uwCut.edge) + ', vDtop)) * 0.85;',
        '  float dim = smoothstep(0.0, ' + glf(dark[1]) + ', vDtop) * ' + glf(dark[0]) + ';',
        '  vec3 shade = vec3(' + glf(wc[0] * 0.25) + ', ' + glf(wc[1] * 0.25) + ', ' + glf(wc[2] * 0.25) + ') * uLight;',
        '  vec3 edge = vec3(0.55, 0.80, 0.78) * uLight * 1.4;',
        '  float a = 1.0 - (1.0 - dim) * (1.0 - line);',
        '  vec3 col = (shade * dim * (1.0 - line) + edge * line) / max(a, 1e-4);',
        '  gl_FragColor = vec4(col, a);',
        '  #include <tonemapping_fragment>',
        '  #include <colorspace_fragment>',
        '}'].join('\n')
    }));
    cutWalls.frustumCulled = false;
    ocean.walls(cutWalls.material, so);                                                        // [sea]
    scene.add(cutWalls);
  }
  if (uwGround) {
    // the soil section (task 0148): the box's walls from just over the seabed down to the pit's floor, and the
    // floor, faces into the box; layers from sand to clay by the depth under the seabed (core.sea.SOIL_LAYERS)
    var gTop = uwBed + uwGround.top, gBot = uwBed - uwGround.depth;
    var sp = [], sidx = [];
    var gc = [[0, -1], [1, -1], [1, 1], [0, 1]].map(function (c) {
      return uwO.clone().addScaledVector(uwU, c[0] * uwCut.length).addScaledVector(uwV, c[1] * uwCut.width / 2);
    });
    gc.forEach(function (pc) { sp.push(pc.x, gTop, pc.y); });
    gc.forEach(function (pc) { sp.push(pc.x, gBot, pc.y); });
    for (var gi = 0; gi < 4; gi++) { var gj = (gi + 1) % 4; sidx.push(gi, gj, 4 + gj, gi, 4 + gj, 4 + gi); }
    sidx.push(4, 5, 6, 4, 6, 7);
    var sg2 = new T.BufferGeometry();
    sg2.setAttribute('position', new T.BufferAttribute(new Float32Array(sp), 3));
    sg2.setIndex(sidx);
    sg2 = sg2.toNonIndexed();
    sg2.computeVertexNormals();
    var layers = uwGround.layers, soilMat = new T.MeshStandardMaterial({ color: 0xffffff, roughness: 0.95,
                                                                           side: T.DoubleSide });
    soilMat.onBeforeCompile = function (sh) {
      sh.vertexShader = 'varying vec3 vSoilW;\n' + sh.vertexShader.replace('#include <worldpos_vertex>',
        '#include <worldpos_vertex>\nvSoilW = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      var steps = ['vec3 sc = vec3(' + layers[0][1].map(glf).join(', ') + ');'];
      for (var li = 1; li < layers.length; li++) {
        steps.push('sc = mix(sc, vec3(' + layers[li][1].map(glf).join(', ') + '), smoothstep(' +
                   glf(layers[li][0] - 0.12) + ', ' + glf(layers[li][0] + 0.12) + ', sd));');
      }
      sh.fragmentShader = ['varying vec3 vSoilW;',
        'float sHash(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }',
        'float sNoise(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);',
        '  return mix(mix(mix(sHash(i), sHash(i + vec3(1,0,0)), f.x), mix(sHash(i + vec3(0,1,0)), sHash(i + vec3(1,1,0)), f.x), f.y),',
        '             mix(mix(sHash(i + vec3(0,0,1)), sHash(i + vec3(1,0,1)), f.x), mix(sHash(i + vec3(0,1,1)), sHash(i + vec3(1,1,1)), f.x), f.y), f.z); }',
        ''].join('\n') + sh.fragmentShader.replace('#include <color_fragment>', ['#include <color_fragment>',
          'float sd = ' + glf(uwBed) + ' - vSoilW.y + (sNoise(vSoilW * 0.12) - 0.5) * ' + glf(2 * uwGround.wobble) + ';']
          .concat(steps).concat([
          'sc = mix(sc, vec3(0.0), smoothstep(0.3, 0.7, sNoise(vSoilW * 7.0)) * 0.2);',
          'diffuseColor.rgb = sc;']).join('\n'));
    };
    soilMat.customProgramCacheKey = function () { return 'fr-soil'; };
    soil = new T.Mesh(sg2, soilMat);
    soil.receiveShadow = !!ST.shadows;
    soil.renderOrder = 1;
    scene.add(soil);
  }
  // the water seen from under it where nothing is in the way (the sky does not show through water)
  var waterDome = null;
  if (UW) {
    // at the far plane, after the sky (transparent, drawn where nothing else is): below the horizon only while the
    // camera is above the water (seen through the cut-away's walls), all round under it
    waterDome = new T.Mesh(new T.SphereGeometry(1, 24, 12), new T.ShaderMaterial({
      uniforms: { uLight: { value: UW.light }, uFull: { value: 0 } }, side: T.BackSide, depthWrite: false,
      transparent: true,
      vertexShader: 'varying vec3 vDir;\nvoid main() { vDir = position;\n' +
        '  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);\n' +
        '  gl_Position.z = gl_Position.w; }',
      fragmentShader: UW_GLSL + 'uniform float uLight, uFull; varying vec3 vDir;\nvoid main() {\n' +
        '  vec3 d = normalize(vDir);\n  if (uFull < 0.5 && d.y > 0.0) discard;\n' +
        '  gl_FragColor = vec4(frWaterColour(d) * uLight, 1.0);\n' +
        '  #include <tonemapping_fragment>\n  #include <colorspace_fragment>\n}' }));
    waterDome.scale.setScalar(800);
    waterDome.renderOrder = -0.5;          // after the sky's dome (-1), before the box's walls
    waterDome.frustumCulled = false;
    waterDome.visible = false;
    scene.add(waterDome);
  }

  // a floor that only shows the shadow (no sea)
  var catcher = null;
  if (!hasSea && ST.shadows) {
    catcher = new T.Mesh(new T.PlaneGeometry(R * 16, R * 16), new T.ShadowMaterial({ opacity: 0.35 }));
    catcher.rotation.x = -Math.PI / 2;
    catcher.position.set(centre.x, floorY - R * 0.0005, centre.z);
    catcher.receiveShadow = true;
    scene.add(catcher);
    if (ST.around.floor) { scene.remove(catcher); catcher = null; }    // a real floor takes the shadows // [around]
  }

  // ---------------------------------------------------------------- rain and spray (moved on the graphics card)
  var rain = null, rainUniforms = null, spray = null, sprayUniforms = null;
  var RAIN_MAX = ST.levels.BEST.rain, SPRAY_BURSTS = 4, SPRAY_MAX = ST.levels.BEST.spray;
  if (ST.rain) {
    var rr = mulberry(11), seeds = new Float32Array(RAIN_MAX * 2 * 3), ends = new Float32Array(RAIN_MAX * 2);
    for (i = 0; i < RAIN_MAX; i++) {
      var a = rr(), b = rr(), c = rr();
      for (var e = 0; e < 2; e++) { seeds.set([a, b, c], (2 * i + e) * 3); ends[2 * i + e] = e; }
    }
    var rg = new T.BufferGeometry();
    rg.setAttribute('position', new T.BufferAttribute(new Float32Array(RAIN_MAX * 2 * 3), 3));
    rg.setAttribute('aSeed', new T.BufferAttribute(seeds, 3));
    rg.setAttribute('aEnd', new T.BufferAttribute(ends, 1));
    rainUniforms = { uTime: { value: 0 }, uBox: { value: 20 }, uCentre: { value: new T.Vector3() },
                     uSpeed: { value: 9 }, uLen: { value: 0.35 }, uAlpha: { value: 0.25 + 0.35 * ST.rain.strength },
                     uColour: { value: horizon.clone().lerp(new T.Color(0.9, 0.92, 0.95), 0.5) } };
    rain = new T.LineSegments(rg, new T.ShaderMaterial({
      uniforms: rainUniforms, transparent: true, depthWrite: false,
      vertexShader: [
        'attribute vec3 aSeed; attribute float aEnd; uniform float uTime, uBox, uSpeed, uLen; uniform vec3 uCentre;',
        'varying float vA;',
        'void main() {',
        '  vec3 p;',
        '  p.xz = mod(aSeed.xz * uBox - uCentre.xz, uBox) - 0.5 * uBox + uCentre.xz;',
        '  p.y = mod(aSeed.y * uBox - uTime * uSpeed - uCentre.y, uBox) - 0.5 * uBox + uCentre.y;',
        '  p += aEnd * vec3(0.12, 1.0, 0.05) * uLen;',
        '  vA = 1.0 - abs(p.y - uCentre.y) / (0.5 * uBox);',
        '  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);',
        '}'].join('\n'),
      fragmentShader: 'uniform float uAlpha; uniform vec3 uColour; varying float vA;\n' +
        'void main() { gl_FragColor = vec4(uColour, uAlpha * clamp(vA * 2.0, 0.0, 1.0));\n' +
        '#include <colorspace_fragment>\n}'
    }));
    rain.frustumCulled = false;
    scene.add(rain);
    if (ST.rain.spray && hasSea) {
      var sr = mulberry(23), sb = new Float32Array(SPRAY_MAX * SPRAY_BURSTS), sd = new Float32Array(SPRAY_MAX * SPRAY_BURSTS * 3);
      for (i = 0; i < SPRAY_MAX * SPRAY_BURSTS; i++) {
        sb[i] = i % SPRAY_BURSTS;
        sd.set([sr() * 2 - 1, sr(), sr() * 2 - 1], 3 * i);
      }
      var sg = new T.BufferGeometry();
      sg.setAttribute('position', new T.BufferAttribute(new Float32Array(SPRAY_MAX * SPRAY_BURSTS * 3), 3));
      sg.setAttribute('aBurst', new T.BufferAttribute(sb, 1));
      sg.setAttribute('aRand', new T.BufferAttribute(sd, 3));
      var origins = [], starts = [];
      for (i = 0; i < SPRAY_BURSTS; i++) { origins.push(new T.Vector3()); starts.push(-100); }
      sprayUniforms = { uTime: { value: 0 }, uOrigin: { value: origins }, uStart: { value: starts },
                        uScale: { value: 1 }, uPix: { value: 1 } };
      spray = new T.Points(sg, new T.ShaderMaterial({
        uniforms: sprayUniforms, transparent: true, depthWrite: false,
        vertexShader: [
          'attribute float aBurst; attribute vec3 aRand; uniform float uTime, uScale, uPix;',
          'uniform vec3 uOrigin[' + SPRAY_BURSTS + ']; uniform float uStart[' + SPRAY_BURSTS + ']; varying float vA;',
          'void main() {',
          '  int b = int(aBurst + 0.5); vec3 o = uOrigin[0]; float s = uStart[0];',
          '  for (int i = 1; i < ' + SPRAY_BURSTS + '; i++) if (i == b) { o = uOrigin[i]; s = uStart[i]; }',
          '  float age = uTime - s;',
          '  if (age < 0.0 || age > 2.2) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; vA = 0.0; return; }',
          '  vec3 v = vec3(aRand.x * 3.5, 3.0 + 7.0 * aRand.y, aRand.z * 3.5) * uScale;',
          '  vec3 p = o + v * age + vec3(0.0, -4.9 * uScale, 0.0) * age * age;',
          '  vec4 mv = viewMatrix * vec4(p, 1.0);',
          '  gl_Position = projectionMatrix * mv;',
          '  gl_PointSize = uPix * uScale * (0.25 + 0.5 * aRand.y) * 320.0 / max(-mv.z, 0.1);',
          '  vA = 0.75 * (1.0 - age / 2.2);',
          '}'].join('\n'),
        fragmentShader: 'varying float vA;\nvoid main() { vec2 c = gl_PointCoord - 0.5; float r = dot(c, c);\n' +
          '  if (r > 0.25) discard; gl_FragColor = vec4(0.92, 0.95, 0.97, vA * (1.0 - 4.0 * r));\n' +
          '#include <colorspace_fragment>\n}'
      }));
      spray.frustumCulled = false;
      scene.add(spray);
    }
  }

  // ---------------------------------------------------------------- the model
  var top = new T.Group();          // everything the animation may move
  var vesselGroup = new T.Group(), levelGroup = new T.Group(), stillGroup = new T.Group();
  vesselGroup.matrixAutoUpdate = levelGroup.matrixAutoUpdate = false;
  top.add(vesselGroup, levelGroup, stillGroup);
  SAIL.hang(top, vesselGroup, levelGroup, stillGroup);                                            // [sail]
  scene.add(top);
  var mixer = null, meshes = [], baked = null, wet = [];

  // ---------------------------------------------------------------- baked light (task 0107)
  // Light factor F = scale * texel ^ curve (texel: the occlusion map read through UV channel 1, or the mesh's
  // _FR_LIGHT attribute, linear 0 … 1): the light a white matte surface gets there, divided by the light on an open
  // up-facing surface. The page multiplies it by its OWN sky light on an up-facing surface (getIBLIrradiance(up) x
  // environment intensity, in place of the environment's own matte light iblIrradiance). With ALL that reference
  // also held Cycles' sun: ST.light.sun = Cycles' sun / sky on an up-facing surface, so the page uses
  // (1 + sun) x its sky – the baked parts keep the render's balance of sun and sky light, and a shaded wall gets
  // the same light as with SOFT. Reflections stay, dimmed by min(1, luminance F / (1 + sun)) in corners. ALL: the
  // live sun gives no matte light on baked surfaces (it is in the bake), only its highlight. A 360° photo or studio
  // light has no sun of its own: both choices bake all of it (sun 0), so they work as ALL. three's own occlusion
  // map (which multiplies) is not used on these materials.
  var BAKED_GLOBAL = [
    'uniform float uFrScale;',
    'uniform float uFrCurve;',
    'uniform float uFrSun;'].join('\n');
  var BAKED_NO_SUN = [                    // the sun's matte light off, its highlight kept
    'void RE_Direct_FrBaked( const in IncidentLight directLight, const in vec3 geometryPosition,',
    '    const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal,',
    '    const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {',
    '  vec3 frKeep = reflectedLight.directDiffuse;',
    '  RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal,',
    '                      material, reflectedLight );',
    '  reflectedLight.directDiffuse = frKeep;',
    '}',
    '#undef RE_Direct',
    '#define RE_Direct RE_Direct_FrBaked'].join('\n');
  var IBL_DIFFUSE = 'iblIrradiance += getIBLIrradiance( geometryNormal );';

  function bakedLight(list) {
    var all = ST.light.light === 'ALL' || photo;
    var uniforms = { uFrScale: { value: +ST.light.scale || 1 }, uFrCurve: { value: +ST.light.curve || 2 },
                     uFrSun: { value: all && !photo ? Math.max(0, +ST.light.sun || 0) : 0 } };
    var patches = {};
    function patch(kind) {                 // one function per kind: three shares the programs of a kind
      if (patches[kind]) return patches[kind];
      var maps = T.ShaderChunk.lights_fragment_maps;
      var problem = function (what) {
        page.errors.push('baked light: three.js shader has changed (' + what + ')'); mark();
      };
      if (maps.indexOf(IBL_DIFFUSE) < 0) problem('lights_fragment_maps');
      var texel = kind === 'map' ? 'texture2D( aoMap, vAoMapUv ).rgb' : 'vFrLight';
      var lights = [
        'vec3 frF = uFrScale * pow( max( ' + texel + ', vec3( 0.0 ) ), vec3( uFrCurve ) );',
        maps.replace(IBL_DIFFUSE,
          'iblIrradiance += frF * ( 1.0 + uFrSun ) * ' +
          'getIBLIrradiance( normalize( ( viewMatrix * vec4( 0.0, 1.0, 0.0, 0.0 ) ).xyz ) );'),
        '#if defined( RE_IndirectSpecular )',
        '  float frOcc = min( 1.0, dot( frF, vec3( 0.2126, 0.7152, 0.0722 ) ) * ( 1.0 + uFrSun ) );',
        '  radiance *= frOcc;',
        '  clearcoatRadiance *= frOcc;',
        '#endif'].join('\n');
      var fn = function (sh) {
        Object.assign(sh.uniforms, uniforms);
        var f = sh.fragmentShader;
        ['#include <lights_physical_pars_fragment>', '#include <lights_fragment_maps>', '#include <aomap_fragment>']
          .forEach(function (inc) { if (f.indexOf(inc) < 0) problem(inc); });
        f = f.replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\n' +
                      BAKED_GLOBAL + (kind === 'vtx' ? '\nvarying vec3 vFrLight;' : '') + (all ? '\n' + BAKED_NO_SUN : ''))
             .replace('#include <lights_fragment_maps>', lights)
             .replace('#include <aomap_fragment>', '');
        sh.fragmentShader = f;
        if (kind === 'vtx') {
          sh.vertexShader = 'attribute vec3 frLight;\nvarying vec3 vFrLight;\n' +
            sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvFrLight = frLight;');
        }
      };
      var key = 'fr-baked-' + kind + (all ? '-all' : '-soft');
      patches[kind] = { fn: fn, key: function () { return key; } };
      return patches[kind];
    }
    // which meshes: a vertex light first, else an occlusion map on UV channel 1 (with the mesh's UV1)
    var kindOf = function (o, m) {
      var g = o.geometry;
      if (!m || !m.isMeshStandardMaterial) return null;
      if (m.transmission > 0 || (m.transparent && m.opacity < 0.5)) return null;   // glass keeps its live light
      if (g.getAttribute('_fr_light')) return 'vtx';
      if (m.aoMap && m.aoMap.channel === 1 && g.getAttribute('uv1')) return 'map';
      return null;
    };
    var uses = new Map();                  // material -> {kind: count}, so one shared with unbaked parts is copied
    list.forEach(function (o) {
      (Array.isArray(o.material) ? o.material : [o.material]).forEach(function (m) {
        var u = uses.get(m) || {};
        var k = kindOf(o, m) || 'none';
        u[k] = (u[k] || 0) + 1;
        uses.set(m, u);
      });
    });
    var made = new Map(), count = 0;
    function bakedMaterial(m, kind) {
      var id = m.uuid + kind;
      if (made.has(id)) return made.get(id);
      var only = Object.keys(uses.get(m)).length === 1;
      var b = only ? m : m.clone();      // shared with another kind of part: its own copy (textures stay shared)
      var p = patch(kind);
      b.onBeforeCompile = p.fn;
      b.customProgramCacheKey = p.key;
      b.needsUpdate = true;
      made.set(id, b);
      return b;
    }
    list.forEach(function (o) {
      var arr = Array.isArray(o.material), mats = arr ? o.material.slice() : [o.material], hit = false;
      for (var i = 0; i < mats.length; i++) {
        var kind = kindOf(o, mats[i]);
        if (!kind) continue;
        if (kind === 'vtx' && !o.geometry.getAttribute('frLight')) {
          o.geometry.setAttribute('frLight', o.geometry.getAttribute('_fr_light'));
        }
        mats[i] = bakedMaterial(mats[i], kind);
        hit = true;
      }
      if (!hit) return;
      o.material = arr ? mats : mats[0];
      count++;
    });
    page.light.light = ST.light.light;
    page.light.materials = made.size;
    page.light.meshes = count;
    page.light.sunMatte = !all;
    page.light.sun = uniforms.uFrSun.value;
    return {};
  }

  // ---------------------------------------------------------------- moving cables, ropes, hoses (task 0142)
  // A part with userData.fr_tube is drawn by the page: fr_tubes.js works out its rings at the time shown, a float
  // texture (3 texels a ring) carries them to the vertex shader, which builds each ring (Blender's: ring point j at
  // angle 2πj/sides, centre + r (cos N + sin (T x N))). The file's own mesh of it (the frame shown) is not drawn. The
  // cable looks (cable_looks.py) are a patch of the part's own material: the power cable's stripes, the wire rope's
  // strands, wires and grease, the served cable's yarn and marker bands (task 0158), from s (metres along the cable),
  // the angle round it and the metres paid out.
  var tubes = [];
  var TUBE_HEAD = [
    'uniform highp sampler2D uFrTube;',
    'uniform int uFrW;',
    'uniform float uFrR;',
    'uniform float uFrSides;',
    'uniform float uFrLast;',
    'attribute vec3 frRing;',
    'varying vec2 vFrSt;',
    'vec4 frTex( int i ) { return texelFetch( uFrTube, ivec2( i % uFrW, i / uFrW ), 0 ); }',
    'void frTubePoint( out vec3 p, out vec3 n ) {',
    '  int ri = int( frRing.x + 0.5 );',
    '  vec4 a = frTex( ri * 3 );',
    '  vec3 N = frTex( ri * 3 + 1 ).xyz;',
    '  vec3 Tg = frTex( ri * 3 + 2 ).xyz;',
    '  vec3 B = cross( Tg, N );',
    '  float th = frRing.y / uFrSides;',
    '  float ph = 6.283185307179586 * th;',
    '  vec3 radial = cos( ph ) * N + sin( ph ) * B;',
    '  p = a.xyz + ( frRing.z > 1.5 ? vec3( 0.0 ) : uFrR * radial );',
    '  n = frRing.z > 0.5 ? ( frRing.x < 0.5 ? -Tg : Tg ) : radial;',
    '  vFrSt = vec2( a.w, th );',
    '}'].join('\n');
  var LOOK_HEAD = [
    'varying vec2 vFrSt;',
    'uniform float uFrPay;',
    'uniform float uFrPitch;',
    'uniform float uFrStarts;',
    'uniform float uFrWidth;',
    'uniform vec3 uFrStripe;',
    'uniform float uFrStripeRough;',
    'uniform float uFrEdge;',
    'uniform float uFrWires;',
    'uniform float uFrSlant;',
    'uniform vec3 uFrGrease;',
    'uniform float uFrGreaseAmount;',
    'uniform float uFrGreaseMetal;',
    'uniform float uFrGreaseRough;',
    'uniform float uFrWireDark;',
    'uniform float uFrStrandR;',
    'uniform float uFrWireH;',
    'uniform float uFrBump;',
    // the served cable (task 0158)
    'uniform float uFrCount;',
    'uniform float uFrGap;',
    'uniform float uFrYarnPitch;',
    'uniform float uFrYarnStarts;',
    'uniform float uFrRadius;',
    'uniform float uFrWear;',
    'uniform float uFrBandWear;',
    'uniform float uFrBandStarts;',
    'uniform vec3 uFrYarn;',
    'uniform vec3 uFrBand;',
    'uniform vec3 uFrDust;',
    'uniform float uFrVariation;',
    'uniform float uFrFibres;',
    'uniform float uFrRag;',
    'uniform float uFrStrandH;',
    'uniform float uFrYarnRough;',
    'uniform float uFrPaintRough;',
    // value noise 0 … 1 (not Blender's numbers, the same kind of look)
    'float frHash( vec3 p ) { p = fract( p * 0.3183099 + 0.1 ); p *= 17.0;',
    '  return fract( p.x * p.y * p.z * ( p.x + p.y + p.z ) ); }',
    'float frNoise( vec3 x ) { vec3 i = floor( x ), f = fract( x ); f = f * f * ( 3.0 - 2.0 * f );',
    '  return mix( mix( mix( frHash( i ), frHash( i + vec3( 1, 0, 0 ) ), f.x ),',
    '                   mix( frHash( i + vec3( 0, 1, 0 ) ), frHash( i + vec3( 1, 1, 0 ) ), f.x ), f.y ),',
    '              mix( mix( frHash( i + vec3( 0, 0, 1 ) ), frHash( i + vec3( 1, 0, 1 ) ), f.x ),',
    '                   mix( frHash( i + vec3( 0, 1, 1 ) ), frHash( i + vec3( 1, 1, 1 ) ), f.x ), f.y ), f.z ); }',
    'float frFbm( vec3 x ) { return 0.5 * frNoise( x ) + 0.3 * frNoise( 2.03 * x ) + 0.2 * frNoise( 4.01 * x ); }',
    'float frBand( float x, float c, float hw, float px ) {',
    '  float d = min( abs( x - c ), min( abs( x - c + uFrPitch ), abs( x - c - uFrPitch ) ) );',
    '  return clamp( ( hw - d ) / px + 0.5, 0.0, 1.0 ); }',
    // a height (m) on the surface -> the normal it gives (screen-space derivatives, like a Bump node)
    'vec3 frBumped( vec3 pos, vec3 nrm, float h, float strength ) {',
    '  vec3 sx = dFdx( pos ), sy = dFdy( pos );',
    '  vec3 r1 = cross( sy, nrm ), r2 = cross( nrm, sx );',
    '  float det = dot( sx, r1 );',
    '  vec3 grad = sign( det ) * ( dFdx( h ) * r1 + dFdy( h ) * r2 );',
    '  vec3 bumped = normalize( abs( det ) * nrm - grad );',
    '  return normalize( mix( nrm, bumped, strength ) );',
    '}'].join('\n');
  var POWER_COLOR = [
    '  float frU = ( vFrSt.x - uFrPay ) / uFrPitch;',
    '  float frPh = frU + floor( uFrStarts + 0.5 ) * vFrSt.y;',
    '  float frHalf = 0.5 * uFrWidth;',
    '  float frDist = abs( fract( frPh - frHalf + 0.5 ) - 0.5 );',
    '  float frE = max( max( min( uFrEdge, min( uFrWidth, 1.0 - uFrWidth ) ), 1e-6 ), 0.75 * fwidth( frPh ) );',
    '  float frLook = clamp( ( frHalf - frDist ) / frE + 0.5, 0.0, 1.0 );',
    '  diffuseColor.rgb = mix( diffuseColor.rgb, uFrStripe, frLook );'].join('\n');
  var ROPE_COLOR = [
    '  float frN = max( abs( floor( uFrStarts + 0.5 ) ), 1.0 );',
    '  float frU = ( vFrSt.x - uFrPay ) / uFrPitch;',
    '  float frNu = frN * frU;',
    '  float frPh = frNu + floor( uFrStarts + 0.5 ) * vFrSt.y;',
    '  float frF = fract( frPh );',
    '  float frX = 2.0 * frF - 1.0;',
    '  float frH = sqrt( max( 1.0 - frX * frX, 0.0 ) );',
    '  float frWire = abs( sin( ( frF - frNu * ( 1.0 + uFrSlant ) ) * uFrWires * 3.141592653589793 ) );',
    '  float frPx = 1.0 / max( fwidth( frPh ), 1e-6 );',                // pixels per strand
    '  float frFadeS = smoothstep( 1.5, 4.0, frPx );',
    '  float frFadeW = smoothstep( 1.5, 4.0, frPx / max( uFrWires, 1.0 ) );',
    '  float frGreaseK = clamp( clamp( ( 0.7 - frH ) / 0.5, 0.0, 1.0 ) * uFrGreaseAmount, 0.0, 1.0 );',
    '  float frLine = clamp( ( 1.0 - frWire ) * frFadeW * uFrWireDark, 0.0, 1.0 );',
    '  diffuseColor.rgb = mix( mix( diffuseColor.rgb, vec3( 0.0 ), frLine ), uFrGrease, frGreaseK );',
    '  float frLook = frGreaseK;',
    '  float frRelief = ( frH * frFadeS + frWire * frFadeW * uFrWireH ) * uFrPitch * uFrStrandR;'].join('\n');

  var SERVED_COLOR = [
    '  float frSp = vFrSt.x - uFrPay;',
    '  float frTh = 6.283185307179586 * vFrSt.y;',
    '  vec2 frCs = vec2( cos( frTh ), sin( frTh ) );',
    '  float frG = frSp / uFrYarnPitch + floor( uFrYarnStarts + 0.5 ) * vFrSt.y;',
    '  float frX = 2.0 * fract( frG ) - 1.0;',
    '  float frH = sqrt( max( 1.0 - frX * frX, 0.0 ) );',
    '  float frNa = abs( floor( uFrYarnStarts + 0.5 ) );',
    '  float frStrand = mod( floor( frG ), frNa > 0.5 ? frNa : 1.0e7 );',   // round the serving: no seam
    '  float frGm = fract( frG ) + frStrand;',
    '  float frShade = 1.0 + ( frHash( vec3( frStrand, 0.37, 1.7 ) ) - 0.5 ) * 2.0 * uFrVariation;',
    '  float frAlong = uFrRadius / ( 4.0 * uFrYarnPitch );',
    '  float frFibre = clamp( ( frNoise( vec3( frGm * uFrFibres, frCs * frAlong ) ) - 0.3 ) / 0.4, 0.0, 1.0 );',
    '  vec3 frWhere = vec3( frSp, frCs * uFrRadius );',
    '  float frLo = 0.75 - 0.3 * uFrWear;',
    '  float frDust = clamp( clamp( ( frFbm( frWhere * 14.0 ) - frLo ) / max( 0.8 - frLo, 1e-3 ), 0.0, 1.0 )',
    '                        * ( 1.2 - frH ) * ( 0.8 * uFrWear + 0.1 ), 0.0, 1.0 );',
    '  float frPx = max( length( fwidth( vec2( frSp, frCs.x * uFrRadius ) ) ), 1e-5 );',
    '  float frHalf = 0.5 * uFrWidth;',
    '  float frXb = mod( frSp + floor( uFrBandStarts + 0.5 ) * uFrPitch * vFrSt.y, uFrPitch );',
    '  float frJag = ( frFbm( frWhere * 40.0 ) - 0.5 ) * 1.4 + ( frHash( vec3( frStrand, 5.1, 0.3 ) ) - 0.5 ) * 0.6;',
    '  float frXr = frXb + frJag * 2.0 * uFrRag * ( 0.33 + 0.67 * uFrBandWear );',
    '  float frC2 = uFrWidth + uFrGap + frHalf;',
    '  float frDrawn = max( frBand( frXr, frHalf, frHalf, frPx ),',
    '                       uFrCount > 1.5 ? frBand( frXr, frC2, frHalf, frPx ) : 0.0 );',
    '  float frSLo = 0.62 - 0.18 * uFrBandWear;',
    '  float frSmudge = clamp( clamp( ( frFbm( frWhere * 6.0 ) - frSLo ) / 0.12, 0.0, 1.0 ) * ( 0.8 * uFrBandWear + 0.1 ), 0.0, 1.0 );',
    '  float frThin = ( 1.0 - frH ) * ( 1.0 - frH ) * uFrBandWear;',
    '  float frLook = frDrawn * ( 1.0 - max( frSmudge, frThin ) );',
    '  float frK = frShade * ( 1.0 + ( frFibre - 0.5 ) * 0.5 ) * ( 0.55 + 0.45 * frH );',
    '  vec3 frYarnC = mix( uFrYarn * frK, uFrDust, frDust );',
    '  diffuseColor.rgb = mix( frYarnC, uFrBand * ( 0.75 + 0.25 * frH ), frLook );',
    '  float frFade = smoothstep( 1.5, 4.0, uFrYarnPitch / frPx );',
    '  float frRelief = ( 0.85 * frH + 0.15 * frFibre ) * frFade * uFrYarnPitch * uFrStrandH;'].join('\n');

  function tubeMaterial(src, tb) {
    var look = tb.spec.look || null, kind = look ? look.kind : 'PLAIN';
    var m = src.clone();
    if (src.userData && src.userData.frWet) {          // rain on/off in the menu reaches the copy too
      m.userData.frWet = true;
      m.userData.frDry = { roughness: src.userData.frDry.roughness, color: src.userData.frDry.color.clone() };
      wet.push(m);
    }
    var u = tb.uniforms;
    m.onBeforeCompile = function (sh) {
      Object.assign(sh.uniforms, u);
      var v = sh.vertexShader;
      if (v.indexOf('#include <beginnormal_vertex>') < 0 || v.indexOf('#include <begin_vertex>') < 0) {
        page.errors.push('tubes: three.js shader has changed (vertex)'); mark();
      }
      sh.vertexShader = TUBE_HEAD + '\n' + v
        .replace('#include <beginnormal_vertex>', 'vec3 frP; vec3 frNr; frTubePoint( frP, frNr );\nvec3 objectNormal = frNr;')
        .replace('#include <begin_vertex>', 'vec3 transformed = frP;');
      if (kind === 'PLAIN') return;
      var f = sh.fragmentShader;
      ['#include <color_fragment>', '#include <roughnessmap_fragment>', '#include <metalnessmap_fragment>',
       '#include <normal_fragment_maps>'].forEach(function (inc) {
        if (f.indexOf(inc) < 0) { page.errors.push('tubes: three.js shader has changed (' + inc + ')'); mark(); }
      });
      f = LOOK_HEAD + '\n' + f.replace('#include <color_fragment>', '#include <color_fragment>\n' +
                                       (kind === 'ROPE' ? ROPE_COLOR : kind === 'SERVED' ? SERVED_COLOR : POWER_COLOR));
      if (kind === 'SERVED') {
        f = f.replace('#include <roughnessmap_fragment>',
                      '#include <roughnessmap_fragment>\nroughnessFactor = mix( uFrYarnRough, uFrPaintRough, frLook );')
             .replace('#include <metalnessmap_fragment>',
                      '#include <metalnessmap_fragment>\nmetalnessFactor = 0.0;')
             .replace('#include <normal_fragment_maps>',
                      '#include <normal_fragment_maps>\nnormal = frBumped( - vViewPosition, normal, frRelief, uFrBump );');
      } else if (kind === 'ROPE') {
        f = f.replace('#include <roughnessmap_fragment>',
                      '#include <roughnessmap_fragment>\nroughnessFactor = mix( roughnessFactor, uFrGreaseRough, frLook );')
             .replace('#include <metalnessmap_fragment>',
                      '#include <metalnessmap_fragment>\nmetalnessFactor = mix( metalnessFactor, uFrGreaseMetal, frLook );')
             .replace('#include <normal_fragment_maps>',
                      '#include <normal_fragment_maps>\nnormal = frBumped( - vViewPosition, normal, frRelief, uFrBump );');
      } else {
        f = f.replace('#include <roughnessmap_fragment>',
                      '#include <roughnessmap_fragment>\nroughnessFactor = mix( roughnessFactor, uFrStripeRough, frLook );');
      }
      sh.fragmentShader = f;
    };
    m.customProgramCacheKey = function () { return 'fr-tube-' + kind; };
    m.needsUpdate = true;
    return m;
  }

  function depthMaterial(tb) {
    var d = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking });
    d.onBeforeCompile = function (sh) {
      Object.assign(sh.uniforms, tb.uniforms);
      sh.vertexShader = TUBE_HEAD + '\n' + sh.vertexShader.replace('#include <begin_vertex>',
        'vec3 frP; vec3 frNr; frTubePoint( frP, frNr );\nvec3 transformed = frP;');
    };
    d.customProgramCacheKey = function () { return 'fr-tube-depth'; };
    return d;
  }

  // the tube's triangles: (sides + 1) points a ring (the seam twice: the angle runs 0 … 1), a cap at both ends
  function tubeGeometry(rings, sides) {
    var wall = rings * (sides + 1), cap = sides + 2, nv = wall + 2 * cap;
    var ring = new Float32Array(nv * 3), idx = [], r, j, o;
    for (r = 0; r < rings; r++) {
      for (j = 0; j <= sides; j++) { o = (r * (sides + 1) + j) * 3; ring[o] = r; ring[o + 1] = j; ring[o + 2] = 0; }
    }
    for (r = 0; r < rings - 1; r++) {
      for (j = 0; j < sides; j++) {
        var a = r * (sides + 1) + j, b = a + 1, c = a + sides + 1, d = c + 1;
        idx.push(a, c, b, b, c, d);
      }
    }
    [0, rings - 1].forEach(function (rr, e) {
      var base = wall + e * cap;
      o = base * 3; ring[o] = rr; ring[o + 1] = 0; ring[o + 2] = 2;               // the cap's middle
      for (j = 0; j <= sides; j++) { o = (base + 1 + j) * 3; ring[o] = rr; ring[o + 1] = j; ring[o + 2] = 1; }
      for (j = 0; j < sides; j++) {
        if (e === 0) idx.push(base, base + 2 + j, base + 1 + j); else idx.push(base, base + 1 + j, base + 2 + j);
      }
    });
    var g = new T.BufferGeometry();
    g.setAttribute('position', new T.BufferAttribute(new Float32Array(nv * 3), 3));
    g.setAttribute('frRing', new T.BufferAttribute(ring, 3));
    g.setIndex(idx);
    return g;
  }

  function lookUniforms(look) {
    var L0 = look || {};
    var c = function (v) { return new T.Vector3(v[0], v[1], v[2]); };
    return {
      uFrPay: { value: 0 }, uFrPitch: { value: +L0.pitch || 1 }, uFrStarts: { value: +L0.starts || 0 },
      uFrWidth: { value: +L0.width || 0 }, uFrStripe: { value: c(L0.stripe || [1, 1, 0]) },
      uFrStripeRough: { value: L0.stripe_rough != null ? +L0.stripe_rough : 0.4 }, uFrEdge: { value: +L0.edge || 0.01 },
      uFrWires: { value: +L0.wires || 6 }, uFrSlant: { value: +L0.slant || 0 }, uFrGrease: { value: c(L0.grease || [0, 0, 0]) },
      uFrGreaseAmount: { value: +L0.grease_amount || 0 }, uFrGreaseMetal: { value: +L0.grease_metallic || 0 },
      uFrGreaseRough: { value: +L0.grease_rough || 0.5 }, uFrWireDark: { value: +L0.wire_dark || 0 },
      uFrStrandR: { value: +L0.strand_radius || 0 }, uFrWireH: { value: +L0.wire_height || 0 },
      uFrBump: { value: +L0.bump || 0 },
      uFrCount: { value: +L0.count || 1 }, uFrGap: { value: +L0.gap || 0 },
      uFrYarnPitch: { value: +L0.yarn_pitch || 0.0025 }, uFrYarnStarts: { value: +L0.yarn_starts || 0 },
      uFrRadius: { value: +L0.radius || 0.15 }, uFrWear: { value: +L0.wear || 0 },
      uFrBandWear: { value: +L0.band_wear || 0 }, uFrBandStarts: { value: +L0.band_starts || 0 }, uFrYarn: { value: c(L0.yarn || [0.005, 0.005, 0.005]) },
      uFrBand: { value: c(L0.band || [0.88, 0.55, 0]) }, uFrDust: { value: c(L0.dust || [0.1, 0.1, 0.09]) },
      uFrVariation: { value: +L0.variation || 0 }, uFrFibres: { value: +L0.fibres || 5 },
      uFrRag: { value: +L0.rag || 0 }, uFrStrandH: { value: +L0.strand_height || 0 },
      uFrYarnRough: { value: L0.yarn_rough != null ? +L0.yarn_rough : 0.8 },
      uFrPaintRough: { value: L0.paint_rough != null ? +L0.paint_rough : 0.6 } };
  }

  // a drawn tube put under ``o``: its rings' texture, its triangles, its look on a copy of ``src``
  function drawTube(tb, spec, src, o) {
    var w = Math.min(tb.rings * 3, 2048), h = Math.ceil(tb.rings * 3 / w);
    var buf = new Float32Array(w * h * 4);
    var tex = new T.DataTexture(buf, w, h, T.RGBAFormat, T.FloatType);
    tex.minFilter = tex.magFilter = T.NearestFilter;
    tex.generateMipmaps = false;
    tb.texture = tex;
    tb.buffer = buf;
    tb.uniforms = Object.assign({ uFrTube: { value: tex }, uFrW: { value: w }, uFrR: { value: +spec.r || 0.01 },
                                  uFrSides: { value: +spec.sides || 12 }, uFrLast: { value: tb.rings - 1 } },
                                lookUniforms(spec.look));
    var mesh = new T.Mesh(tubeGeometry(tb.rings, +spec.sides || 12), tubeMaterial(src, tb));
    mesh.userData.frTube = true;
    mesh.frustumCulled = false;
    mesh.castShadow = mesh.receiveShadow = !!ST.shadows;
    mesh.customDepthMaterial = depthMaterial(tb);
    mesh.name = (o.name || 'tube') + ' (drawn)';
    o.add(mesh);
    tb.mesh = mesh;
    tb.node = o;
    tb.last = null;
    tubes.push(tb);
  }

  // the parts with extras.fr_tube: their arrays read from the file, then the drawn tube put in place of the mesh
  function setupTubes(gltf) {
    var holders = [];
    gltf.scene.traverse(function (o) { if (o.userData && o.userData.fr_tube) holders.push(o); });
    [stillGroup, levelGroup].forEach(function (g) {       // [ride] and those that stand still, or stay level
      g.traverse(function (o) { if (o.userData && o.userData.fr_tube) holders.push(o); });     // [ride]
    });                                                                                        // [ride]
    SAIL.others().forEach(function (g) {                                                          // [sail]
      g.traverse(function (o) { if (o.userData && o.userData.fr_tube) holders.push(o); });        // [sail]
    });                                                                                           // [sail]
    if (!holders.length || !window.FRTubes) return Promise.resolve();
    var parser = gltf.parser;
    return Promise.all(holders.map(function (o) {
      var spec = o.userData.fr_tube, keys = window.FRTubes.KEYS.filter(function (k) {
        return typeof spec[k] === 'number' && spec[k] === Math.floor(spec[k]) && (k !== 'pay' || spec.pay_t != null);
      });
      if (spec.rw != null) keys.push('rw');                                                    // [ride] task 0866a
      return Promise.all(keys.map(function (k) { return parser.getDependency('accessor', spec[k]); })).then(function (got) {
        var a = {};
        keys.forEach(function (k, i) { a[k] = got[i].array; });
        var tb = window.FRTubes.make(spec, a);
        if (a.rw) window.FRRide.tube(tb, spec, a.rw);                                          // [ride]
        var src = null;
        o.traverse(function (c) {
          if (c.isMesh && !c.userData.frTube) {
            if (!src) src = Array.isArray(c.material) ? c.material[0] : c.material;
            c.geometry.setDrawRange(0, 0);          // the file's own shape of it (the frame shown): not drawn
            c.castShadow = false;
          }
        });
        drawTube(tb, spec, src || new T.MeshStandardMaterial({ color: 0x222222 }), o);
      });
    })).then(function () {
      page.info.tubes = tubes.length;
      tubes.forEach(function (tb) { page.duration = Math.max(page.duration, tb.duration); });
      page.animated = !!ST.animated && page.duration > 0;
      updateTubes(0);
    });
  }

  // task 0613c: a crane's reeved hoist rope (ST.ropes, core/web3d_rope.py): each point of its line rides on one of a few
  // parts of the crane (drum, boom head, hook block), in that part's coordinates. Wherever the sliders, the animation
  // or the Film put those parts, the line is joined again and drawn as a tube – the falls get longer and shorter. The
  // line is in the coordinates of the parts' parent (Blender's world); core.web3d_rope.points is its twin.
  function setupRopes() {
    if (!ST.ropes || !window.FRTubes) return;
    ST.ropes.forEach(function (rd) {
      var on = rd.nodes.map(function (n) { return page.nodes[n]; }), n = rd.p.length / 3, at = [];
      if (on.some(function (o) { return !o; })) { page.errors.push('ropes: a part the rope rides on is missing'); mark(); return; }
      rd.runs.forEach(function (r) { for (var i = 0; i < r[1]; i++) at.push(r[0]); });
      var spec = { n: n, k: 1, r: +rd.r, sides: +rd.sides || 8, unit: 1 };
      var tb = window.FRTubes.make(spec, { lo: new Float64Array(n * 3), n0: [0, 0, 1], s0: [0] });
      tb.rope = { rd: rd, on: on, at: at, p: rd.p, m: on.map(function () { return new T.Matrix4(); }), key: null };
      var src = new T.MeshStandardMaterial({ metalness: +rd.metal, roughness: +rd.rough });
      src.color.setRGB(rd.color[0], rd.color[1], rd.color[2]);
      if (ST.rain) {                       // as prepare() makes the file's own looks wet
        src.userData.frWet = true;
        src.userData.frDry = { roughness: src.roughness, color: src.color.clone() };
        src.roughness *= 1 - 0.45 * ST.rain.strength;
        src.color.multiplyScalar(1 - 0.25 * ST.rain.strength);
      }
      var holder = new T.Group();
      holder.name = 'Hoist rope';
      holder.userData.frPart = true;       // a click picks it, the menu hides it like a part
      holder.userData.fr_tube = {};        // (never drawn together with the still parts: fr_merge.js)
      on[0].parent.add(holder);
      drawTube(tb, spec, src, holder);
    });
    page.info.tubes = tubes.length;
    page.info.ropes = tubes.filter(function (tb) { return tb.rope; }).length;
    updateTubes(0);
  }
  var rides = !!ST.ride && !!window.FRRide;                                                    // [ride]
  function rideNow(t, tScene) {                                                                // [ride]
    var tt = leadOn ? LEAD.t : ST.animated ? t : 0;                                            // [ride]
    if (page.duration > 0) tt = tt % page.duration;                                            // [ride]
    window.FRRide.now(M, ST.vessel, on.vessel !== false, tScene, tt, ST.time.start);           // [ride]
    window.FRRide.now(SAIL.forRides, SAIL, true, SAIL.now(), tt, ST.time.start);           // [ride] // [sail]
    window.FRRide.update();                                                                    // [ride]
  }                                                                                            // [ride]
  function setupRides(gltf) {      // [ride] the parts that move as one piece: their shares read from the file
    var all = [];                                                                              // [ride]
    top.traverse(function (o) { if (o.userData && o.userData.fr_ride) all.push(o); });         // [ride]
    return Promise.all(all.map(function (o) {                                                  // [ride]
      if (o.userData.fr_ride.line) { window.FRRide.shape(T, o, o.userData.fr_ride); return null; }           // [ride]
      var spec = o.userData.fr_ride, keys = ['times', 'rw'].filter(function (k) { return spec[k] != null; });  // [ride]
      return Promise.all(keys.map(function (k) { return gltf.parser.getDependency('accessor', spec[k]); }))    // [ride]
        .then(function (got) {                                                                 // [ride]
          var a = {};                                                                          // [ride]
          keys.forEach(function (k, i) { a[k] = got[i].array; });                              // [ride]
          window.FRRide.node(T, o, spec, a);                                                   // [ride]
        });                                                                                    // [ride]
    }));                                                                                       // [ride]
  }                                                                                            // [ride]
  var ropeInv = new T.Matrix4();
  // 1023j: common tangents in the head's XZ plane, including rollers the rope passes under
  // (negative pitch radius). Each row is [carrier, vertex count, centre, radius, lane] in rope order.
  function ropeLead(rd, matrices, lo) {
    var wheels = rd.wheels, last = wheels.length - 1, head = matrices[wheels[last][0]];
    var x = new T.Vector3().fromArray(rd.plumb).transformDirection(head);
    var axis = new T.Vector3().fromArray(rd.axis).transformDirection(head);
    var z = new T.Vector3().crossVectors(x, axis).normalize();
    var centres = wheels.map(function (w) { return new T.Vector3().fromArray(w[2]).applyMatrix4(matrices[w[0]]); });
    var coil = matrices[matrices.length - 1].elements;
    var drum = Math.max(wheels[0][3], Math.hypot(coil[0], coil[1], coil[2]) - rd.r);
    var delta = new T.Vector3(), point = new T.Vector3(), previous, offset = 0;
    for (var i = 0; i <= last; i++) {
      var w = wheels[i], radius = i ? w[3] : drum, end = 0;  // leave the head vertically
      if (i < last) {
        delta.subVectors(centres[i + 1], centres[i]);
        var dx = delta.dot(x), dz = delta.dot(z);
        var cosine = (radius - wheels[i + 1][3]) / Math.hypot(dx, dz);
        end = Math.atan2(dz, dx) + Math.acos(Math.max(-1, Math.min(1, cosine)));
      }
      var turn = i ? previous - end : 0;
      var sweep = Math.atan2(Math.sin(turn), Math.cos(turn));   // short arc across the angle seam
      for (var j = 0; j < w[1]; j++) {
        var a = end + (i ? sweep * (1 - j / (w[1] - 1)) : 0);
        point.copy(centres[i]).addScaledVector(axis, w[4]).addScaledVector(x, radius * Math.cos(a))
             .addScaledVector(z, radius * Math.sin(a)).toArray(lo, offset);
        offset += 3;
      }
      previous = end;
    }
  }

  function updateRope(tb) {
    var R0 = tb.rope, lo = tb.a.lo, key = [], gone = false, i, c;
    tb.node.parent.updateWorldMatrix(true, false);
    ropeInv.copy(tb.node.parent.matrixWorld).invert();
    for (i = 0; i < R0.on.length; i++) {
      R0.on[i].updateWorldMatrix(true, false);
      R0.m[i].multiplyMatrices(ropeInv, R0.on[i].matrixWorld);
      if (Math.abs(R0.m[i].determinant()) < 1e-12) gone = true;     // the animation hides that part (scale 0)
      for (c = 0; c < 16; c++) key.push(R0.m[i].elements[c]);
    }
    if (R0.key && key.every(function (v, j) { return v === R0.key[j]; })) return;
    R0.key = key;
    tb.mesh.visible = !gone;
    if (gone) return;
    for (i = 0; i < R0.at.length; i++) {
      var e = R0.m[R0.at[i]].elements, x = R0.p[i * 3], y = R0.p[i * 3 + 1], z = R0.p[i * 3 + 2];
      for (c = 0; c < 3; c++) lo[i * 3 + c] = e[c] * x + e[4 + c] * y + e[8 + c] * z + e[12 + c];
    }
    if (R0.rd.wheels) ropeLead(R0.rd, R0.m, lo);
    var d = [Math.abs(lo[3] - lo[0]), Math.abs(lo[4] - lo[1]), Math.abs(lo[5] - lo[2])];   // the first ring's turn:
    var k = d[0] <= d[1] && d[0] <= d[2] ? 0 : d[1] <= d[2] ? 1 : 2;                       // the axis most across it
    tb.a.n0 = [+(k === 0), +(k === 1), +(k === 2)];
    tb.at(0);
    tb.buffer.set(tb.fill());
    tb.texture.needsUpdate = true;
  }

  function updateTubes(t) {
    for (var i = 0; i < tubes.length; i++) {
      var tb = tubes[i];
      if (tb.rope) { updateRope(tb); continue; }
      if (tb.ride && window.FRRide.due(tb, t)) tb.last = null;      // [ride] the ship has moved on: its points too
      if (tb.last !== null && (!tb.moves || tb.last === t)) continue;
      tb.at(t);
      var d = tb.fill();
      tb.mesh.visible = !tb.empty;
      if (!tb.empty) { tb.buffer.set(d); tb.texture.needsUpdate = true; }
      tb.uniforms.uFrPay.value = tb.pay;
      tb.last = t;
    }
  }

  // task 0135: the drawn tubes' centre lines for the part tools (their shape is made on the graphics card: a ray
  // cannot hit their triangles); cp in the node's coordinates (three's axes), r in metres
  page.tubeLines = function () {
    return tubes.map(function (tb) {
      return { node: tb.node, mesh: tb.mesh, cp: tb.cp, count: tb.count, r: tb.uniforms.uFrR.value, shown: tb.mesh.visible };
    });
  };

  // tests (?tubes=1): every drawn tube's centre line now, Blender world coordinates (m), at most 64 points each
  function tubeProbe() {
    var out = [], v = new T.Vector3();
    tubes.forEach(function (tb) {
      tb.node.updateWorldMatrix(true, false);
      var pts = [], step = Math.max(1, Math.ceil(tb.count / 64));
      for (var i = 0; i < tb.count; i += step) {
        v.set(tb.cp[i * 3], tb.cp[i * 3 + 1], tb.cp[i * 3 + 2]).applyMatrix4(tb.node.matrixWorld);
        pts.push([+v.x.toFixed(5), +(-v.z).toFixed(5), +v.y.toFixed(5)]);
      }
      out.push({ name: tb.node.name, count: tb.count, pay: tb.pay, points: pts });
    });
    document.documentElement.dataset.frTubes = JSON.stringify(out);
  }

  // ---------------------------------------------------------------- the milled block (task 0575)
  // A workpiece with userData.fr_stock is drawn by the page: fr_stock.js keeps the heights of its top on a grid (the
  // app's own cut, read at every frame of the export) and plays the program's changes up to the frame shown. The grid
  // is one mesh of points that move up and down (the top, a skirt down the block's sides, its bottom), drawn twice
  // with the same points: the block's own look where it is not cut, the cut look where a corner of the cell was cut.
  // The file's own mesh of the block (the frame shown) is not drawn.
  var doorsBent = 0;                         // [bent] task 0736: fr_doors.js (roller and sectional doors)
  var stocks = [];
  var wantStock = Q.get('stock') === '1';      // tests: the milled blocks' heights into data-fr-stock (task 0575)
  function setupStock(gltf) {
    var holders = [];
    gltf.scene.traverse(function (o) { if (o.userData && o.userData.fr_stock) holders.push(o); });
    if (!holders.length || !window.FRStock) return Promise.resolve();
    var parser = gltf.parser;
    return Promise.all(holders.map(function (o) {
      var spec = o.userData.fr_stock;
      var keys = window.FRStock.KEYS;
      var deps = keys.map(function (k) { return parser.getDependency('accessor', spec[k]); });
      deps.push(typeof spec.cut === 'number' && spec.cut >= 0 ? parser.getDependency('material', spec.cut) : null);
      return Promise.all(deps).then(function (got) {
        var a = {};
        keys.forEach(function (k, i) { a[k] = got[i].array; });
        var st = window.FRStock.make(spec, a);
        var src = null, srcGeo = null;
        o.traverse(function (c) {
          if (c.isMesh && !c.userData.frStock) {
            if (!src) { src = Array.isArray(c.material) ? c.material[0] : c.material; srcGeo = c.geometry; }
            c.geometry.setDrawRange(0, 0);          // the file's own shape of it (the frame shown): not drawn
            c.castShadow = false;
            c.userData.frStockHidden = true;
          }
        });
        src = src || new T.MeshStandardMaterial({ color: 0xb8bcc0, metalness: 0.6, roughness: 0.45 });
        var look = stockLook(src, src);           // a copy: the block's look may be shared with other parts
        var cut = got[keys.length] ? stockLook(got[keys.length], src) : look;
        buildStock(st, o, look, cut, srcGeo);
        stocks.push(st);
      });
    })).then(function () {
      page.info.stocks = stocks.length;
      stocks.forEach(function (st) { page.duration = Math.max(page.duration, st.duration); });
      page.animated = !!ST.animated && page.duration > 0;
      updateStock(0);
    });
  }

  // a look for the drawn block: a copy of m (the block's or the cut look) with the block's baked light (bakedLight
  // patched the block's own material) and the block's shade: its indirect light times frOcc per point. The baked
  // light holds no direction (it lights a pocket's floor as the top), so without it a cut hardly shows in the soft
  // light; frOcc darkens what lies deeper than the block's first top and what faces sideways (stockShade).
  function stockLook(m, src) {
    var c = m.clone();
    var base = null, key = null;
    if (src.onBeforeCompile && src.customProgramCacheKey) {
      if (src.aoMap && src.aoMap.channel === 1) { c.aoMap = src.aoMap; }
      base = src.onBeforeCompile;
      key = src.customProgramCacheKey;
    }
    c.onBeforeCompile = function (sh, r) {
      if (base) base.call(this, sh, r);
      var f = sh.fragmentShader;
      if (f.indexOf('vec3 frF = uFrScale * ') >= 0) {        // the baked light: its light (and reflections) shaded
        f = f.replace('vec3 frF = uFrScale * ', 'vec3 frF = vFrOcc * uFrScale * ');
      } else {                                               // live light: the sky's light and reflections
        f = f.replace('#include <lights_fragment_maps>', T.ShaderChunk.lights_fragment_maps.replace(
          IBL_DIFFUSE, 'iblIrradiance += vFrOcc * getIBLIrradiance( geometryNormal );') +
          '\n#if defined( RE_IndirectSpecular )\n  radiance *= vFrOcc;\n#endif');
      }
      sh.fragmentShader = 'varying float vFrOcc;\n' + f;
      sh.vertexShader = 'attribute float frOcc;\nvarying float vFrOcc;\n' +
        sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvFrOcc = frOcc;');
    };
    c.customProgramCacheKey = function () { return (key ? key.call(this) : '') + '-fr-stock'; };
    c.needsUpdate = true;
    return c;
  }

  // the shade of top point c: deeper than the block's first top (up to 8 mm: x 0.6) and facing sideways (x 0.5)
  var STOCK_DEEP = 0.008;
  function stockShade(st, c) {
    var depth = (st.h0[c] - st.h[c]) / ((1 << window.FRStock.HEIGHT_BITS) - 1) * (st.z1 - st.z0);
    var up = st.nrm.array[c * 3 + 2];
    st.occ.array[c] = (1 - 0.4 * Math.min(Math.max(depth / STOCK_DEEP, 0), 1)) * (0.5 + 0.5 * up);
  }

  function buildStock(st, node, look, cutLook, srcGeo) {
    var nx = st.nx, ny = st.ny, G = nx * ny, i, j, c;
    var ring = [];                                 // the outline's points in order (the skirt)
    for (i = 0; i < nx; i++) ring.push(i);
    for (j = 1; j < ny; j++) ring.push(j * nx + nx - 1);
    for (i = nx - 2; i >= 0; i--) ring.push((ny - 1) * nx + i);
    for (j = ny - 2; j > 0; j--) ring.push(j * nx);
    var P = ring.length, V = G + 2 * P + 4;
    var pos = new Float32Array(V * 3), nrm = new Float32Array(V * 3), uv = new Float32Array(V * 2);
    var TILE = 0.2;
    for (j = 0; j < ny; j++) {
      for (i = 0; i < nx; i++) {
        c = j * nx + i;
        pos[c * 3] = st.x(i); pos[c * 3 + 1] = st.y(j); pos[c * 3 + 2] = st.z(c);
        uv[c * 2] = pos[c * 3] / TILE; uv[c * 2 + 1] = -pos[c * 3 + 1] / TILE;
      }
    }
    var cx = (st.x(0) + st.x(nx - 1)) / 2, cy = (st.y(0) + st.y(ny - 1)) / 2;
    var along = 0;
    for (var r = 0; r < P; r++) {                 // the skirt: a point at the top (moves) and one at the bottom
      c = ring[r];
      var x = pos[c * 3], y = pos[c * 3 + 1];
      if (r) along += Math.hypot(x - pos[ring[r - 1] * 3], y - pos[ring[r - 1] * 3 + 1]);
      var ex = 0, ey = 0;
      var ci = c % nx, cj = (c - ci) / nx;
      if (ci === 0) ex = -1; else if (ci === nx - 1) ex = 1;
      if (cj === 0) ey = -1; else if (cj === ny - 1) ey = 1;
      var el = Math.hypot(ex, ey) || 1;
      for (var k = 0; k < 2; k++) {
        var v = G + 2 * r + k;
        pos[v * 3] = x; pos[v * 3 + 1] = y; pos[v * 3 + 2] = k ? st.z0 : st.z(c);
        nrm[v * 3] = ex / el; nrm[v * 3 + 1] = ey / el;
        uv[v * 2] = along / TILE; uv[v * 2 + 1] = -pos[v * 3 + 2] / TILE;
      }
    }
    var B = G + 2 * P, corners = [0, nx - 1, G - 1, G - nx];
    for (k = 0; k < 4; k++) {                      // the bottom
      pos[(B + k) * 3] = pos[corners[k] * 3]; pos[(B + k) * 3 + 1] = pos[corners[k] * 3 + 1];
      pos[(B + k) * 3 + 2] = st.z0; nrm[(B + k) * 3 + 2] = -1;
      uv[(B + k) * 2] = pos[corners[k] * 3] / TILE; uv[(B + k) * 2 + 1] = pos[corners[k] * 3 + 1] / TILE;
    }
    var Q4 = (nx - 1) * (ny - 1);
    var IdxT = V > 65535 ? Uint32Array : Uint16Array;
    var top = new IdxT(Q4 * 6), topCut = new IdxT(Q4 * 6);
    var rest = new IdxT(P * 6 + 6), n = 0;
    for (r = 0; r < P; r++) {
      var a0 = G + 2 * r, b0 = G + 2 * ((r + 1) % P);
      rest[n++] = a0; rest[n++] = a0 + 1; rest[n++] = b0 + 1;
      rest[n++] = a0; rest[n++] = b0 + 1; rest[n++] = b0;
    }
    rest[n++] = B; rest[n++] = B + 2; rest[n++] = B + 1; rest[n++] = B; rest[n++] = B + 3; rest[n++] = B + 2;
    var posA = new T.BufferAttribute(pos, 3), nrmA = new T.BufferAttribute(nrm, 3), uvA = new T.BufferAttribute(uv, 2);
    posA.setUsage(T.DynamicDrawUsage); nrmA.setUsage(T.DynamicDrawUsage);
    var occA = new T.BufferAttribute(new Float32Array(V).fill(1), 1);
    occA.setUsage(T.DynamicDrawUsage);
    var extra = { frOcc: occA };
    if (srcGeo && srcGeo.getAttribute('frLight')) {     // a baked light on the block: its mean on every point
      var fl = srcGeo.getAttribute('frLight'), m3 = [0, 0, 0];
      for (k = 0; k < fl.count; k++) { m3[0] += fl.getX(k); m3[1] += fl.getY(k); m3[2] += fl.getZ(k); }
      var lt = new Float32Array(V * 3);
      for (k = 0; k < V; k++) { lt[k * 3] = m3[0] / fl.count; lt[k * 3 + 1] = m3[1] / fl.count; lt[k * 3 + 2] = m3[2] / fl.count; }
      extra.frLight = new T.BufferAttribute(lt, 3);
    } else if (srcGeo && srcGeo.getAttribute('uv1')) {   // ... or a light map: its middle texel
      var u1 = srcGeo.getAttribute('uv1'), mu = [0, 0];
      for (k = 0; k < u1.count; k++) { mu[0] += u1.getX(k); mu[1] += u1.getY(k); }
      var uv1 = new Float32Array(V * 2);
      for (k = 0; k < V; k++) { uv1[k * 2] = mu[0] / u1.count; uv1[k * 2 + 1] = mu[1] / u1.count; }
      extra.uv1 = new T.BufferAttribute(uv1, 2);
    }
    function geo(index) {
      var g = new T.BufferGeometry();
      g.setAttribute('position', posA); g.setAttribute('normal', nrmA); g.setAttribute('uv', uvA);
      Object.keys(extra).forEach(function (key) { g.setAttribute(key, extra[key]); });
      g.setIndex(new T.BufferAttribute(index, 1));
      g.computeBoundingBox(); g.computeBoundingSphere();
      return g;
    }
    var gTop = geo(top), gCut = geo(topCut), gRest = geo(rest);
    st.index = [gTop.index, gCut.index];
    var made = [[gTop, look, 'top'], [gCut, cutLook, 'cut'], [gRest, look, 'sides']].map(function (it) {
      var mesh = new T.Mesh(it[0], it[1]);
      mesh.userData.frStock = true;
      mesh.name = (node.name || 'block') + ' (' + it[2] + ')';
      mesh.castShadow = mesh.receiveShadow = !!ST.shadows;
      node.add(mesh);
      meshes.push(mesh);
      return mesh;
    });
    st.meshes = made;
    st.node = node;
    st.pos = posA; st.nrm = nrmA; st.occ = occA;
    st.ringOf = new Int32Array(G).fill(-1);
    for (r = 0; r < P; r++) st.ringOf[ring[r]] = r;
    st.G = G;
    st.shown = -1;
    for (c = 0; c < G; c++) { stockNormal(st, c); stockShade(st, c); }
    for (j = 0; j < ny - 1; j++) for (i = 0; i < nx - 1; i++) stockQuad(st, j * (nx - 1) + i);
  }

  // the normal of point c from its neighbours' heights (one-sided at the outline)
  function stockNormal(st, c) {
    var nx = st.nx, ny = st.ny, i = c % nx, j = (c - i) / nx, p = st.pos.array, n = st.nrm.array;
    var a = i > 0 ? c - 1 : c, b = i < nx - 1 ? c + 1 : c, d = j > 0 ? c - nx : c, e = j < ny - 1 ? c + nx : c;
    var gx = (p[b * 3 + 2] - p[a * 3 + 2]) / Math.max(p[b * 3] - p[a * 3], 1e-12);
    var gy = (p[e * 3 + 2] - p[d * 3 + 2]) / Math.max(p[e * 3 + 1] - p[d * 3 + 1], 1e-12);
    var l = Math.sqrt(gx * gx + gy * gy + 1);
    n[c * 3] = -gx / l; n[c * 3 + 1] = -gy / l; n[c * 3 + 2] = 1 / l;
  }

  // quad q (its lower left point (i, j)): in the cut look's index when a corner of it was cut, else in the block's
  function stockQuad(st, q) {
    var nx = st.nx, w = nx - 1, i = q % w, j = (q - i) / w, c = j * nx + i;
    var a = c, b = c + 1, d = c + nx + 1, e = c + nx;
    var cut = st.isCut(a) || st.isCut(b) || st.isCut(d) || st.isCut(e);
    var on = st.index[cut ? 1 : 0].array, off = st.index[cut ? 0 : 1].array, o = q * 6;
    on[o] = a; on[o + 1] = b; on[o + 2] = d; on[o + 3] = a; on[o + 4] = d; on[o + 5] = e;
    off[o] = off[o + 1] = off[o + 2] = off[o + 3] = off[o + 4] = off[o + 5] = 0;
  }

  function updateStock(t) {
    for (var s = 0; s < stocks.length; s++) {
      var st = stocks[s], k = st.frameAt(t);
      if (k === st.shown) continue;
      var list = st.seek(k), nx = st.nx, ny = st.ny, p = st.pos.array, G = st.G, i, c;
      if (list === null) {                          // a step back: every point again
        list = [];
        for (c = 0; c < G; c++) if (p[c * 3 + 2] !== Math.fround(st.z(c))) list.push(c);
      }
      st.shown = k;
      if (!list.length) continue;
      var touched = new Set(), quads = new Set();
      for (i = 0; i < list.length; i++) {
        c = list[i];
        p[c * 3 + 2] = st.z(c);
        var r = st.ringOf[c];
        if (r >= 0) p[(G + 2 * r) * 3 + 2] = st.z(c);
        var ci = c % nx, cj = (c - ci) / nx;
        for (var dj = -1; dj <= 1; dj++) {
          for (var di = -1; di <= 1; di++) {
            var ii = ci + di, jj = cj + dj;
            if (ii < 0 || jj < 0 || ii >= nx || jj >= ny) continue;
            touched.add(jj * nx + ii);
            if (di <= 0 && dj <= 0 && ii < nx - 1 && jj < ny - 1) quads.add(jj * (nx - 1) + ii);
          }
        }
      }
      touched.forEach(function (cc) { stockNormal(st, cc); stockShade(st, cc); });
      quads.forEach(function (q) { stockQuad(st, q); });
      st.pos.needsUpdate = true; st.nrm.needsUpdate = true; st.occ.needsUpdate = true;
      st.index[0].needsUpdate = true; st.index[1].needsUpdate = true;
    }
  }

  // tests (?stock=1): each milled block's frame shown, its height sum (quantised units) and its cut points
  function stockProbe() {
    document.documentElement.dataset.frStock = JSON.stringify(stocks.map(function (st) {
      var sum = 0, cut = 0;
      for (var c = 0; c < st.G; c++) { sum += st.h[c]; if (st.isCut(c)) cut++; }
      return { name: st.node.name, frame: st.k, sum: sum, cut: cut };
    }));
  }

  // ?places=1 (task 0175): every animated node's place as three.js plays it – {node index: [x y z, qx qy qz qw,
  // sx sy sz]} in the file's own coordinates – so the tests compare the packed keys with the app's frames
  var placed = null;
  function placeProbe() {
    var gltf = page.gltf;
    if (!gltf) return;
    if (!placed) {
      placed = [];
      gltf.scene.traverse(function (o) {
        var as = gltf.parser.associations.get(o);
        if (as && as.nodes != null) placed.push([as.nodes, o]);
      });
    }
    var out = {};
    placed.forEach(function (p) {
      var o = p[1];
      out[p[0]] = [o.position.x, o.position.y, o.position.z, o.quaternion.x, o.quaternion.y, o.quaternion.z,
                   o.quaternion.w, o.scale.x, o.scale.y, o.scale.z];
    });
    document.documentElement.dataset.frPlaces = JSON.stringify(out);
  }

  // ?probe=: the colours of a few pixels of the frame just drawn (tests)
  function probe() {
    var w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(4);
    var out = probes.map(function (p) {
      var x = Math.round(T.MathUtils.clamp(p[0], 0, 1) * (w - 1));
      var y = Math.round((1 - T.MathUtils.clamp(p[1], 0, 1)) * (h - 1));
      gl.readPixels(x, y, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      return [px[0], px[1], px[2], px[3]];
    });
    page.probe = out;
    document.documentElement.dataset.frProbe = JSON.stringify(out);
  }

  // task 0852n: the quay, the ground, a hall round the machine. A hall's walls are seen from inside only (their looks are // [around]
  // one-sided) and "cut" things are left out where they stand between the camera and the machine, or are the roof's while // [around]
  // the camera is above it: surroundings._cutaway in the app                                       // [around]
  var arMats = {};                                                                                  // [around]
  function around(o) {                                                                              // [around]
    var n = o;                                                                                      // [around]
    while (n && !(n.userData && n.userData.fr_ar)) n = n.parent;                                    // [around]
    if (!n) return;                                                                                 // [around]
    var how = n.userData.fr_ar, cut = ST.around.cut;                                                // [around]
    if (how !== 'still') o.castShadow = false;                                                      // [around]
    if (how !== 'cut' || !cut || Array.isArray(o.material) || o.material.userData.fr_keep) return;                                 // [around]
    if (arMats[o.material.uuid]) { o.material = arMats[o.material.uuid]; return; }                  // [around]
    var m = arMats[o.material.uuid] = o.material.clone();                                           // [around]
    arMats[m.uuid] = m;                                                                             // [around]
    o.material = m;                                                                                 // [around]
    m.onBeforeCompile = function (sh) {                                                             // [around]
      sh.uniforms.uArC = { value: b2t(cut.c) };                                                     // [around]
      sh.vertexShader = 'varying vec3 vArP;\n' + sh.vertexShader.replace('#include <project_vertex>', // [around]
        '#include <project_vertex>\n  vArP = (modelMatrix * vec4(transformed, 1.0)).xyz;');         // [around]
      sh.fragmentShader = 'uniform vec3 uArC;\nvarying vec3 vArP;\n' + sh.fragmentShader.replace(   // [around]
        '#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' +            // [around]
        '  { vec3 d = vArP - cameraPosition, m = uArC - cameraPosition; float a = length(m), l = length(d);\n' + // [around]
        '    float q = dot(d, m) / max(a * l, 1e-6), s = sqrt(max(1.0 - q * q, 0.0));\n' +          // [around]
        '    if (s * a < ' + glf(cut.r * 1.15 + 0.3) + ' * q && l * q < a) discard;\n' +            // [around]
        (cut.roof != null ? '    if (cameraPosition.y > ' + glf(cut.roof) + ' && vArP.y > ' + glf(cut.roof - 0.01) + ') discard;\n' : '') + // [around]
        '  }');                                                                                     // [around]
    };                                                                                              // [around]
    m.customProgramCacheKey = function () { return 'fr-around'; };                                  // [around]
  }                                                                                                 // [around]
  function prepare(gltf) {
    var root = gltf.scene;
    vesselGroup.add(root);
    root.updateMatrixWorld(true);
    var model = root.getObjectByName('Model') || root;
    page.gltf = gltf;                  // task 0135: the part tools read the file's face data and its meshes
    model.children.forEach(function (c) { c.userData.frPart = true; });    // a part's node: what a click picks
    model.children.forEach(function (c) { if (c.userData.fr_ar) c.userData.frPart = false; });   // no part of the machine // [around]
    var moves = [];
    var welds = { beads: 0, heat: 0 };
    model.traverse(function (o) {
      if (o.isMesh) {
        o.castShadow = !!ST.shadows; o.receiveShadow = !!ST.shadows;
        around(o);                                                                                  // [around]
        meshes.push(o);
        // task 0369: a weld's heat zone is a see-through strip 0.05 mm over its part: drawn over it, no shadow
        var wk = !Array.isArray(o.material) && o.material.userData && o.material.userData.fr_weld;
        if (wk === 'heat') {
          o.castShadow = false;
          o.material.polygonOffset = true; o.material.polygonOffsetFactor = -1; o.material.polygonOffsetUnits = -4;
          o.material.depthWrite = false;
          o.renderOrder = 2;
          welds.heat++;
          // task 0382: fade out over the last fr_fade metres of an open seam (the app's look does; _FR_END = metres
          // from the seam piece's start and to its end)
          var fade = +o.material.userData.fr_fade || 0, fe = o.geometry.getAttribute('_fr_end');
          if (fade > 0) {
            if (!fe) {                         // (a mesh without the ends shares the material: never faded)
              var far = new Float32Array(o.geometry.getAttribute('position').count * 2).fill(1000);
              fe = new T.BufferAttribute(far, 2);
            }
            o.geometry.setAttribute('frEnd', fe);
            if (!o.material.userData.frFade) {
              o.material.userData.frFade = true;
              o.material.onBeforeCompile = function (sh) {
                sh.uniforms.uFrFade = { value: fade };
                sh.vertexShader = 'attribute vec2 frEnd;\nvarying vec2 vFrEnd;\n' +
                  sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n  vFrEnd = frEnd;');
                sh.fragmentShader = 'uniform float uFrFade;\nvarying vec2 vFrEnd;\n' +
                  sh.fragmentShader.replace('#include <alphamap_fragment>',
                    '#include <alphamap_fragment>\n  diffuseColor.a *= clamp(min(vFrEnd.x, vFrEnd.y) / uFrFade, 0.0, 1.0);');
              };
              o.material.customProgramCacheKey = function () { return 'frEnd'; };
              o.material.needsUpdate = true;
            }
            welds.faded = (welds.faded || 0) + 1;
          }
        } else if (wk === 'bead') {
          welds.beads++;
        }
        if (ST.rain) {
          var mats = Array.isArray(o.material) ? o.material : [o.material];
          mats.forEach(function (m) {
            if (m.userData.frWet || m.roughness === undefined) return;
            m.userData.frWet = true;
            m.userData.frDry = { roughness: m.roughness, color: m.color.clone() };   // rain off in the menu
            wet.push(m);
            var s = ST.rain.strength;
            m.roughness = m.roughness * (1 - 0.45 * s);
            m.color.multiplyScalar(1 - 0.25 * s);
          });
        }
      }
      var vm = o.userData && o.userData.fr_vm;
      if (vm === 'STILL' || vm === 'LEVEL') moves.push([o, vm]);
      if (vm && vm !== 'STILL' && vm !== 'LEVEL') moves.push([o, vm]);                            // [sail]
    });
    page.welds = welds.beads || welds.heat ? welds : null;
    if (ST.light) { baked = bakedLight(meshes); }
    moves.forEach(function (pair) {   // parts that keep their place in the world (or stay level)
      var g = pair[1] === 'STILL' ? stillGroup : levelGroup;
      g = SAIL.group(pair[1]);                                                                    // [sail]
      var holder = g.getObjectByName('fr-holder');
      if (!holder) {
        holder = new T.Group();
        holder.name = 'fr-holder';
        holder.quaternion.copy(model.quaternion);
        g.add(holder);
      }
      holder.add(pair[0]);
    });
    if (gltf.animations && gltf.animations.length) {
      mixer = new T.AnimationMixer(top);
      gltf.animations.forEach(function (clip, ci) {
        if (LEAD_CLIPS[ci]) return;          // task 0310: a lead motion's clip is played by its own slider
        mixer.clipAction(clip).play();
        page.duration = Math.max(page.duration, clip.duration);
      });
      page.animated = !!ST.animated && page.duration > 0;
    }
    // task 0252: the glTF node of each object (the Film's labels ride on their part's node)
    page.nodes = {};
    var assoc = gltf.parser && gltf.parser.associations;
    if (assoc) root.traverse(function (o) {
      var a = assoc.get(o);
      if (a && a.nodes !== undefined && !(a.nodes in page.nodes)) page.nodes[a.nodes] = o;
    });
    if (LEAD) prepareLead(gltf);      // task 0310
    page.duration = Math.max(page.duration, (ST.sail.n - 1) / ST.sail.fps);                       // [sail]
    page.animated = !!ST.animated && page.duration > 0;                                           // [sail]
    if (FILM) {                       // a film whose camera moves round a machine that stands still plays too
      page.duration = Math.max(page.duration, FILM.duration);
      page.animated = !!ST.animated && page.duration > 0;
    }
  }

  // ---------------------------------------------------------------- task 0734: still parts drawn together
  // fr_merge.js: big models draw their still parts in a few BatchedMeshes (the parts' own meshes stay for the tools)
  var merged = null;
  function batchParts(gltf) {
    if (!window.FRMerge) return;
    var t0 = performance.now(), parts = [];
    top.traverse(function (o) { if (o.userData && o.userData.frPart) parts.push(o); });
    var q = Q.get('merge');
    merged = window.FRMerge.build({ root: top, parts: parts, animations: gltf.animations, lead: LEAD_CLIPS,
                                    find: function (name) { return nodeOf({ name: name }).o; },
                                    want: q === '1' ? 'on' : q === '0' ? 'off' : 'auto', software: page.warned === 'software' });
    page.merge = merged;
    if (page.loadTimes) page.loadTimes.merge = performance.now() - t0;
  }

  // ---------------------------------------------------------------- controls and the first view
  var controls = new T.OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.screenSpacePanning = true;
  controls.target.copy(centre);
  controls.minDistance = R * 0.05;
  controls.maxDistance = hasSea ? Math.min(12000, R * 60) : R * 30;
  var MAX_DIST = controls.maxDistance;      // task 0252: a Film shot from further away lifts it (see setFilm)
  var HORIZON = Math.PI * 0.497;
  if (hasSea) controls.maxPolarAngle = HORIZON;
  if (!hasSea && ST.around.floor) controls.maxPolarAngle = HORIZON;                                 // [around]
  // task 0143: the camera may dive (Camera under water); 0147 row 11: a saved view below the water or the floor is
  // shown where it is – no clamp while the camera is on a saved view, until the visitor drags
  var onView = false;
  function diveOn() { return !!UW && on.under !== false && on.dive !== false && on.sea !== false; }
  function polarNow() {
    var off = camera.position.clone().sub(controls.target), d = Math.max(off.length(), 1e-9);
    return Math.acos(T.MathUtils.clamp(off.y / d, -1, 1));
  }
  function limitPolar() {
    if (!hasSea) return;                  // the plain page never had a limit
    if (diveOn() || onView || filmOn) { controls.maxPolarAngle = Math.PI; return; }
    // back to the horizon, never with a jump: the limit follows the camera up from where it is
    controls.maxPolarAngle = Math.max(HORIZON, Math.min(controls.maxPolarAngle, polarNow() + 1e-6));
  }
  controls.autoRotateSpeed = 1.0;            // auto-turn: one turn a minute
  var FOV = 30;

  // a view: {pos, target, fov}. The home view looks from theta (deg, about the vertical, 0 = +z) and phi (deg from
  // straight above) at ``at`` (default the model's middle), at ``o[2]`` model radii or far enough to see it all
  function homeView(o, at, fov) {
    if (ST.hall.start && !at && !(o && isFinite(o[0]))) return hallView(ST.hall.start);   // [hall]
    o = o || [];
    var theta = (isFinite(o[0]) ? o[0] : 45) * Math.PI / 180, phi = (isFinite(o[1]) ? o[1] : 65) * Math.PI / 180;
    var target = at ? at.clone() : centre.clone();
    var f = fov || FOV;
    var vf = f * Math.PI / 360, hf = Math.atan(Math.tan(vf) * Math.max(camera.aspect, 0.2));
    var dist = isFinite(o[2]) ? o[2] * R : R / Math.sin(Math.min(vf, hf)) * 1.02;
    return { pos: new T.Vector3(target.x + dist * Math.sin(phi) * Math.sin(theta), target.y + dist * Math.cos(phi),
                                target.z + dist * Math.sin(phi) * Math.cos(theta)), target: target, fov: f };
  }
  function hallView(v) {                                                     // [hall]
    // task 0736: a machine in its hall opens where the app's 3D view stood    // [hall]
    return { pos: b2t(v.eye), target: b2t(v.target), fov: viewFov(v) };      // [hall]
  }                                                                          // [hall]
  function put(v) {
    v = SAIL.along(v);                                                                            // [sail]
    camera.position.copy(v.pos);
    controls.target.copy(v.target);
    camera.fov = v.fov;
    camera.updateProjectionMatrix();
    controls.update();
  }
  function numbers(name, n) {
    var a = (Q.get(name) || '').split(',').map(parseFloat);
    return a.length === n && a.every(isFinite) ? a : null;
  }
  function firstView() {
    var at = numbers('at', 3), f = parseFloat(Q.get('fov'));
    put(homeView((Q.get('orbit') || '').split(',').map(parseFloat), at ? new T.Vector3(at[0], at[1], at[2]) : null,
                 isFinite(f) ? T.MathUtils.clamp(f, 5, 100) : FOV));
  }

  // flying to a view (saved views, Reset view): 0.9 s, eased
  var fly = null;
  function flyTo(v, seconds) {
    v = SAIL.along(v);                                                                            // [sail]
    fly = { pos: camera.position.clone(), target: controls.target.clone(), fov: camera.fov, to: v,
            t0: performance.now(), ms: 1000 * (seconds == null ? 0.9 : seconds) };
    stopTurn();
    wake();
  }
  function stepFly(now) {
    var k = T.MathUtils.clamp((now - fly.t0) / Math.max(fly.ms, 1), 0, 1), e = k * k * (3 - 2 * k);
    camera.position.lerpVectors(fly.pos, fly.to.pos, e);
    controls.target.lerpVectors(fly.target, fly.to.target, e);
    camera.fov = fly.fov + (fly.to.fov - fly.fov) * e;
    camera.updateProjectionMatrix();
    if (k >= 1) { fly = null; changed('view'); }
  }
  controls.addEventListener('start', function () { fly = null; onView = false; moved = true; limitPolar(); input(); });
  controls.addEventListener('change', function () { wake(); });

  // the project's saved cameras (task 0134; Blender world, ``vfov``/``hfov`` of the render in degrees): the page
  // shows at least the render's frame, whatever the window's shape
  page.views = (ST.views || []).map(function (v, k) {
    return { name: String(v.name || 'View ' + (k + 1)), eye: b2t(v.eye), target: b2t(v.target),
             vfov: +v.vfov || FOV, hfov: +v.hfov || 0 };
  });
  // task 0252: the Film's data (below: how it plays)
  // task 0310: the lead motions' clips (their sliders play them, never the animation's mixer)
  var LEAD = ST.lead && ST.lead.motions && ST.lead.motions.length ? ST.lead : null, LEAD_CLIPS = {};
  if (LEAD) (LEAD.joints || []).forEach(function (j) { LEAD_CLIPS[j.clip] = true; });
  page.motions = [];
  var FILM = (function () {
    var f = Array.isArray(ST.films) ? ST.films[0] : null;
    if (!f || !Array.isArray(f.k) || !f.k.length || !(+f.fps > 0) || !(+f.n > 1)) return null;
    try {
      var m = f.k.length, keys = new Float64Array(m), pos = new Float64Array(3 * m), quat = new Float64Array(4 * m);
      var vf = new Float64Array(m), a = 0, p = [0, 0, 0], q = [0, 0, 0, 0], v = 0, ps = +f.ps, c, i;
      for (i = 0; i < m; i++) {
        a += f.k[i]; keys[i] = a;
        for (c = 0; c < 3; c++) { p[c] += f.p[3 * i + c]; pos[3 * i + c] = p[c] * ps; }
        var n2 = 0;
        for (c = 0; c < 4; c++) { q[c] += f.q[4 * i + c]; n2 += q[c] * q[c]; }
        var n = Math.sqrt(n2) || 1;
        for (c = 0; c < 4; c++) quat[4 * i + c] = q[c] / n;
        v += f.v[i]; vf[i] = v * 0.001;
      }
      var cuts = {};
      (f.cut || []).forEach(function (k) { cuts[k] = true; });
      return { name: String(f.name || 'Film'), keys: keys, pos: pos, quat: quat, vfov: vf, cuts: cuts, fps: +f.fps,
               n: +f.n, aspect: +f.aspect || 16 / 9, duration: (+f.n - 1) / +f.fps, src: f };
    } catch (e) { page.errors.push('film: ' + (e && e.message || e)); return null; }
  })();
  function viewFov(v) {
    var f = v.vfov;
    if (v.hfov) f = Math.max(f, 2 * Math.atan(Math.tan(v.hfov * Math.PI / 360) / Math.max(camera.aspect, 0.2)) * 180 / Math.PI);
    return T.MathUtils.clamp(f, 5, 100);
  }
  page.goView = function (k) {
    var v = page.views[k];
    if (!v) return;
    if (filmOn) page.setFilm(false);       // task 0252: a saved view leaves the Film
    onView = true;
    limitPolar();
    flyTo({ pos: v.eye.clone(), target: v.target.clone(), fov: viewFov(v) });
    changed('view');
  };
  page.resetView = function () { if (filmOn) page.setFilm(false); onView = false; moved = false; flyTo(homeView()); };
  // task 0179: the start view framed again when the free area changed (the player's controls laid out, the phone
  // turned) – only while the visitor has not moved the camera and no saved view is shown
  var moved = false;
  page.refit = function () {
    if (!page.ready || moved || onView || fly || filmOn) return false;
    firstView();
    wake();
    return true;
  };
  // task 0844b: the view stays where it is, or goes along with a vessel. Switched on while she is out of the picture it // [sail]
  // flies to her; otherwise nothing jumps                                                        // [sail]
  page.sailViews = ST.sail.ships.map(function (h, k) { return { k: k, name: h.name, sails: h.sails }; }) // [sail]
    .filter(function (v) { return v.sails; });                                                    // [sail]
  page.following = function () { return SAIL.following(); };                                      // [sail]
  page.setFollow = function (k) {                                                                 // [sail]
    var far = new T.Vector3();                                                                    // [sail]
    fly = null;                                                                                   // [sail]
    SAIL.follow(k);                                                                               // [sail]
    k = SAIL.following();                                                                         // [sail]
    if (k >= 0 && !filmOn) {                                                                      // [sail]
      far = SAIL.place(k, far).sub(controls.target);                                              // [sail]
      far.y = 0;                                                                                  // [sail]
      if (far.length() > ST.sail.ships[k].long) {                                                 // [sail]
        far.sub(SAIL.at);                                                                         // [sail]
        flyTo({ pos: camera.position.clone().add(far), target: controls.target.clone().add(far), fov: camera.fov }); // [sail]
      }                                                                                           // [sail]
    }                                                                                             // [sail]
    moved = true;                                                                                 // [sail]
    wake();                                                                                       // [sail]
    changed('follow');                                                                            // [sail]
  };                                                                                              // [sail]
  page.sailState = function () { return SAIL.state(); };     // tests, the PC check               // [sail]
  page.drawInfo = function () {           // tests: what one picture costs (draw calls, triangles, programs)
    var r = renderer.info;
    return { calls: r.render.calls, triangles: r.render.triangles, programs: (r.programs || []).length,
             renderMs: +page.renderMs.toFixed(2), merge: merged ? merged.state() : null };
  };
  page.setCamera = function (pos, target) {   // tests, the PC check: a camera place (three's coordinates), as a drag
    fly = null; onView = false; moved = true;
    if (filmOn) page.setFilm(false);
    camera.position.fromArray(pos); controls.target.fromArray(target);
    limitPolar(); controls.update(); wake();
  };
  page.cameraState = function () {          // tests: where the camera is (three's coordinates)
    return { pos: camera.position.toArray(), target: controls.target.toArray(), fov: camera.fov, flying: !!fly,
             onView: onView, under: underNow, dive: diveOn(), maxPolar: controls.maxPolarAngle };
  };

  // ---------------------------------------------------------------- task 0252: Film – the video's camera
  // ST.films[0] (core/web3d_film.py): kept frames ``k``, places ``p`` (steps of ``ps`` m), turns ``q`` (steps of
  // 1e-5), vertical fields of view ``v`` (steps of 0.001°), each written as the step from the kept frame before;
  // ``cut``: frames that jump from the frame before (held, never blended). The page's world (three's), the
  // render's frame ``aspect``. Played from the motion's own time, so the slider, ← →, speed and pause move it too.
  var filmOn = false, filmLeft = false, filmGlide = null, card = null;
  var filmNow = { pos: new T.Vector3(), quat: new T.Quaternion(), vfov: FOV, fov: FOV };
  var qTmp = [0, 0, 0, 0], fwdTmp = new T.Vector3();
  function filmCards() { return FILM && FILM.src.cards || null; }
  function filmAt(t, out) {                // core.web3d_film.sample
    var F = FILM, K = F.keys, m = K.length, i = 0, w = 0;
    var x = Math.min(Math.max(t, 0), F.duration) * F.fps;
    if (m > 1) {
      var lo = 0, hi = m - 1;              // the last kept frame at or before x
      while (lo < hi) { var mid = (lo + hi + 1) >> 1; if (K[mid] <= x) lo = mid; else hi = mid - 1; }
      i = Math.min(lo, m - 2);
      w = Math.min(Math.max((x - K[i]) / Math.max(K[i + 1] - K[i], 1e-9), 0), 1);
      if (F.cuts[K[i + 1]] && x < K[i + 1]) w = 0;                 // a cut: the shot before holds until it
    }
    var j = Math.min(i + 1, m - 1);
    out.pos.set(F.pos[3 * i] * (1 - w) + F.pos[3 * j] * w, F.pos[3 * i + 1] * (1 - w) + F.pos[3 * j + 1] * w,
                F.pos[3 * i + 2] * (1 - w) + F.pos[3 * j + 2] * w);
    T.Quaternion.slerpFlat(qTmp, 0, F.quat, 4 * i, F.quat, 4 * j, w);
    out.quat.fromArray(qTmp).normalize();
    out.vfov = F.vfov[i] * (1 - w) + F.vfov[j] * w;
    return out;
  }
  function filmFov(vfov) {                 // the render's frame fitted into the free area, like a saved view
    var h = 2 * Math.atan(Math.tan(vfov * Math.PI / 360) * FILM.aspect);
    var f = Math.max(vfov, 2 * Math.atan(Math.tan(h / 2) / Math.max(camera.aspect, 0.05)) * 180 / Math.PI);
    return T.MathUtils.clamp(f, 0.5, 170);
  }
  function filmTime(t) {
    var tt = ST.animated ? t : 0;
    if (page.duration > 0) tt = tt % page.duration;
    return tt;
  }
  function filmPose(t, now) {              // the camera on the film's place (or gliding into it)
    filmAt(filmTime(t), filmNow);
    filmNow.fov = filmFov(filmNow.vfov);
    var pos = filmNow.pos, quat = filmNow.quat, fov = filmNow.fov;
    if (filmGlide) {
      var k = T.MathUtils.clamp((now - filmGlide.t0) / filmGlide.ms, 0, 1), e = k * k * (3 - 2 * k);
      camera.position.lerpVectors(filmGlide.pos, pos, e);
      camera.quaternion.slerpQuaternions(filmGlide.quat, quat, e);
      camera.fov = filmGlide.fov + (fov - filmGlide.fov) * e;
      if (k >= 1) filmGlide = null;
    } else {
      camera.position.copy(pos);
      camera.quaternion.copy(quat);
      camera.fov = fov;
    }
    camera.updateProjectionMatrix();
    // the point the camera turns about when the visitor drags out of the film: as far ahead as the model's middle
    fwdTmp.set(0, 0, -1).applyQuaternion(camera.quaternion);
    var d = Math.max(fwdTmp.dot(centre.clone().sub(camera.position)), R * 0.3);
    d = Math.max(fwdTmp.dot(SAIL.place(Math.max(SAIL.following(), 0), new T.Vector3()).sub(camera.position)), R * 0.3); // [sail]
    controls.target.copy(camera.position).addScaledVector(fwdTmp, d);
  }
  function startCard(kind) {
    var C = filmCards();
    if (C && C[kind] && C[kind].s > 0) { card = { kind: kind, left: +C[kind].s, all: +C[kind].s }; changed('card'); }
  }
  // the motion's clock (tick): with the Film's title / end card it waits while a card shows, and at the film's end
  // shows the end card, then the title card, then plays from the start
  function advance(d) {
    var D = page.duration;
    if (card) {
      card.left -= d;
      if (card.left > 0) return;
      var was = card.kind;
      card = null;
      changed('card');
      if (was === 'end' && D > 0) { elapsed = Math.round(elapsed / D) * D; startCard('title'); }
      return;
    }
    var before = elapsed;
    elapsed += d;
    var C = filmOn && filmCards();
    if (C && D > 0 && Math.floor(elapsed / D) > Math.floor(before / D)) {
      var b = Math.floor(elapsed / D) * D;
      if (C.end) { elapsed = b - 1e-6; startCard('end'); } else { elapsed = b; startCard('title'); }
    }
  }
  page.film = FILM ? { name: FILM.name, duration: FILM.duration, src: FILM.src } : null;
  page.filmOn = function () { return filmOn; };
  page.filmCard = function () {
    return card ? { kind: card.kind, left: card.left, all: card.all, k: 1 - card.left / Math.max(card.all, 1e-9) } : null;
  };
  page.setFilm = function (on, glide) {
    if (!FILM || !page.animated) return false;
    on = !!on;
    if (on === filmOn) return filmOn;
    if (on) {
      leadOff();                           // task 0310: the Film shows the animation: the sliders go back
      fly = null; onView = false; moved = true;
      filmGlide = glide ? { pos: camera.position.clone(), quat: camera.quaternion.clone(), fov: camera.fov,
                            t0: performance.now(), ms: 600 } : null;
      filmOn = true;
      filmLeft = false;
      controls.maxDistance = Infinity;     // the orbit limit would pull a far shot in at every picture
      stopTurn();
      if (filmTime(elapsed) < 0.05 && !card) startCard('title');      // the Film from the start: its title card
    } else {
      filmOn = false;
      filmLeft = true;                     // the button shows it can take you back
      filmGlide = null;
      // a far shot: the visitor turns from where the camera is, never snapped in to the orbit limit
      controls.maxDistance = Math.max(MAX_DIST, camera.position.distanceTo(controls.target) * 1.001);
      if (card) {                          // left during the end card: the next press starts at the film's start
        if (card.kind === 'end' && page.duration > 0) elapsed = Math.round(elapsed / page.duration) * page.duration;
        card = null;
        changed('card');
      }
    }
    applyItems();                                                                          // [wake] // [sail]
    limitPolar();
    wake();
    changed('film');
    return filmOn;
  };
  page.filmFrame = function () {         // the render's frame on the screen (CSS px), as the Film shows it now
    var w = canvas.clientWidth || window.innerWidth, h = canvas.clientHeight || window.innerHeight, f = freeOf(w, h);
    var v = filmNow.vfov * Math.PI / 360, s = Math.tan(v) / Math.tan(camera.fov * Math.PI / 360);
    var fh = f.h * s, fw = fh * (FILM ? FILM.aspect : 1);
    return { left: f.l + (f.w - fw) / 2, top: f.t + (f.h - fh) / 2, width: fw, height: fh };
  };
  page.filmState = function () {         // tests, the PC check: the Film now (three's world)
    if (!FILM) return null;
    return { on: filmOn, left: filmLeft, gliding: !!filmGlide, card: page.filmCard(), time: filmTime(elapsed),
             pos: filmNow.pos.toArray(), quat: filmNow.quat.toArray(), vfov: filmNow.vfov, fov: filmNow.fov,
             camPos: camera.position.toArray(), camQuat: camera.quaternion.toArray(), camFov: camera.fov,
             keys: FILM.keys.length, frames: FILM.n };
  };
  page.filmAt = function (t) {           // tests: what the film shows at a time of the motion
    var o = filmAt(t, { pos: new T.Vector3(), quat: new T.Quaternion(), vfov: 0 });
    return { pos: o.pos.toArray(), quat: o.quat.toArray(), vfov: o.vfov };
  };
  controls.addEventListener('start', function () { if (filmOn) page.setFilm(false); });   // a drag or zoom leaves it

  // ---------------------------------------------------------------- task 0310: lead motions as sliders
  // ST.lead (blender/web3d_lead.py, core/web3d_lead.py): {t, joints: [{clip, lo, hi, apply, kind}], motions: [{name,
  // about, seconds, rows: [{j, v0, v1, start, end, easing}], at, ends}]}. One glTF clip per joint (time 0 … 1 s =
  // (value − lo) / (hi − lo)), kept out of the animation's mixer. The sliders give each joint its value with the app's
  // formulas (core/lead_motions.py: windows, easing; a joint in two lead motions takes the one moved last) and the
  // joints' clips are put together as moves of the world – a part's place is M_j(v) · M0⁻¹ · … · M0, the joints in
  // ``apply`` order (the carrier last). A slider moved: the sliders rule – the animation pauses and its parts stand as
  // in the file (the frame shown). Play, the time line or the Film give the parts back to the animation and the
  // sliders go back to where they started.
  // Task 0480g: an exploded view comes as one more "motion" (``xview`` = its name) whose one "joint" (kind XVIEW, value
  // 0 … 1 = the slider's share) has the view's clip – its pieces' moves, a realistic take-apart's rounds in its keys –
  // and the lowest ``apply`` (its offsets ride on the joints): nothing below plays it differently.
  var leadMotions = [], leadJoints = [], leadNodes = [], mainNodes = [], leadOn = false, leadPlay = null, leadUsed = 0;
  var jointVal = {};
  var lmA = new T.Matrix4(), lmB = new T.Matrix4(), lmP = new T.Vector3(), lmS = new T.Vector3(), lmQ = new T.Quaternion();
  function ease(kind, p) {                 // core/lead_motions.ease
    p = Math.min(Math.max(p, 0), 1);
    if (kind === 'LINEAR') return p;
    if (kind === 'EASE_IN') return 1 - Math.cos(p * Math.PI / 2);
    if (kind === 'EASE_OUT') return Math.sin(p * Math.PI / 2);
    if (kind === 'MACHINE') {              // core/real_speed.machine, ramps of 15 %
      if (p < 0.15) return p * p / 0.255;
      return p > 0.85 ? 1 - (1 - p) * (1 - p) / 0.255 : (p - 0.075) / 0.85;
    }
    return 0.5 - 0.5 * Math.cos(Math.PI * p);
  }
  function rowWindow(r) {
    var a = Math.min(Math.max(+r.start, 0), 100), b = Math.min(Math.max(+r.end, 0), 100);
    return a <= b ? [a, b] : [b, a];
  }
  function rowShare(r, pct) {              // core/lead_motions.share
    var w = rowWindow(r);
    pct = Math.min(Math.max(+pct, 0), 100);
    if (w[1] - w[0] < 1e-9) return pct >= w[1] ? 1 : 0;
    return ease(r.easing, (pct - w[0]) / (w[1] - w[0]));
  }
  function rowValue(r, pct) {              // core/lead_motions.value
    return r.v0 + (r.v1 - r.v0) * rowShare(r, pct);
  }
  // Task 0572e: a row with ``m`` runs another lead motion (index in ST.lead.motions) over part of its range, through
  // the row's window and easing (rule 1); of two entries for one joint the one whose window started last at or before
  // the position wins (rule 2); 4 levels at most, a loop is left out (core/web3d_lead.motion_values is the twin).
  function kidOf(r, path) {
    if (path.indexOf(r.m) >= 0 || path.length >= 4 || !leadMotions[r.m]) return null;
    var reach = reachOf(r.m);              // task 0695: it runs one on the way – the whole loop is left out
    for (var i = 0; i < path.length; i++) if (reach[path[i]]) return null;
    return leadMotions[r.m];
  }
  function reachOf(k) {                    // every lead motion k runs at any depth (core/web3d_lead._reach)
    var out = {}, todo = [k];
    while (todo.length) {
      var m = leadMotions[todo.pop()];
      if (!m) continue;
      m.rows.forEach(function (r) {
        if (r.m !== undefined && leadMotions[r.m] && !out[r.m]) { out[r.m] = true; todo.push(r.m); }
      });
    }
    return out;
  }
  function motionValues(m, pct, out, path) {
    path = path || [m.k];
    var cs = [];
    m.rows.forEach(function (r, i) {
      var a = rowWindow(r)[0];
      if (r.m === undefined) { cs.push([a, i, r.j, rowValue(r, pct)]); return; }
      var c = kidOf(r, path);
      if (!c) return;
      var sub = motionValues(c, +r.from + (+r.to - +r.from) * rowShare(r, pct), {}, path.concat([c.k]));
      Object.keys(sub).forEach(function (j) { cs.push([a, i, j, sub[j]]); });
    });
    cs.sort(function (x, y) { return x[0] - y[0] || x[1] - y[1]; });
    var seen = {};
    cs.forEach(function (c) {
      if (seen[c[2]] && c[0] > pct + 1e-9) return;
      seen[c[2]] = true;
      out[c[2]] = c[3];
    });
    return out;
  }
  function childPositions(m, pct, out, path) {   // pick 8: the children's own slider % (core/web3d_lead.child_positions)
    path = path || [m.k];
    var es = [];
    m.rows.forEach(function (r, i) {
      if (r.m === undefined) return;
      var c = kidOf(r, path);
      if (!c) return;
      var a = rowWindow(r)[0], cp = +r.from + (+r.to - +r.from) * rowShare(r, pct);
      es.push([a, i, c.k, cp]);
      var sub = childPositions(c, cp, {}, path.concat([c.k]));
      Object.keys(sub).forEach(function (k) { es.push([a, i, +k, sub[k]]); });
    });
    es.sort(function (x, y) { return x[0] - y[0] || x[1] - y[1]; });
    var seen = {};
    es.forEach(function (e) {
      if (seen[e[2]] && e[0] > pct + 1e-9) return;
      seen[e[2]] = true;
      out[e[2]] = e[3];
    });
    return out;
  }
  function leafJoints(m, path, out) {
    m.rows.forEach(function (r) {
      if (r.m === undefined) { if (out.indexOf(r.j) < 0) out.push(r.j); return; }
      var c = kidOf(r, path);
      if (c) leafJoints(c, path.concat([c.k]), out);
    });
    return out;
  }
  function nodeOf(track) {
    var pb = T.PropertyBinding.parseTrackName(track.name);
    return { o: T.PropertyBinding.findNode(top, pb.nodeName), what: pb.propertyName };
  }
  function restOf(o, list, seen) {
    if (seen.has(o)) return seen.get(o);
    var e = { o: o, pos: o.position.clone(), quat: o.quaternion.clone(), scale: o.scale.clone(), by: [] };
    e.rest = new T.Matrix4().compose(e.pos, e.quat, e.scale);
    e.inv = e.rest.clone().invert();
    seen.set(o, e);
    list.push(e);
    return e;
  }
  function prepareLead(gltf) {
    var seen = new Map(), mseen = new Map();
    LEAD.joints.forEach(function (jd, j) {
      var J = { j: j, lo: +jd.lo, hi: +jd.hi, apply: +jd.apply || 0, parts: 0 };
      var clip = gltf.animations[jd.clip];
      if (clip) clip.tracks.forEach(function (tr) {
        var n = nodeOf(tr);
        if (!n.o || (n.what !== 'position' && n.what !== 'quaternion' && n.what !== 'scale')) return;
        var e = restOf(n.o, leadNodes, seen), c = null;
        for (var i = 0; i < e.by.length; i++) if (e.by[i].J === J) c = e.by[i];
        if (!c) { c = { J: J, p: null, q: null }; e.by.push(c); J.parts++; }
        c[n.what === 'position' ? 'p' : n.what === 'scale' ? 's' : 'q'] = tr.createInterpolant();
      });
      leadJoints.push(J);
    });
    leadNodes.forEach(function (e) { e.by.sort(function (a, b) { return a.J.apply - b.J.apply; }); });
    LEAD.motions.forEach(function (m, k) {
      var mo = { k: k, name: m.name, about: m.about || '', seconds: Math.max(0.1, +m.seconds || 4),
                 rows: (m.rows || []).filter(function (r) {
                   return r.m === undefined ? leadJoints[r.j] : r.m >= 0 && r.m < LEAD.motions.length && r.m !== k;
                 }),
                 menu: m.menu !== false, stops: (m.stops || []).map(function (st) { return { name: String(st.name), at: +st.at }; }),
                 fby: '',
                 ends: m.ends || ['0 %', '100 %'], at0: m.at == null ? 0 : +m.at, used: 0,
                 xview: m.xview ? String(m.xview) : '' };   // task 0480g: an exploded view (its own clip, applied first)
      mo.pos = mo.at0;
      leadMotions.push(mo);
    });
    leadMotions.forEach(function (mo) { mo.j = leafJoints(mo, [mo.k], []); });   // its joints, its children's too
    gltf.animations.forEach(function (clip, ci) {      // the animation's parts: back to the file's place
      if (LEAD_CLIPS[ci]) return;
      clip.tracks.forEach(function (tr) { var n = nodeOf(tr); if (n.o) restOf(n.o, mainNodes, mseen); });
    });
    page.motions = leadMotions;
  }
  function jointValues() {                 // core/web3d_lead.joint_values: the one moved last wins a joint
    var out = {};
    leadMotions.filter(function (m) { return m.used; }).sort(function (a, b) { return a.used - b.used; })
      .forEach(function (m) { motionValues(m, m.pos, out); });
    LEAD.joints.forEach(function (jd, j) {   // [two] task 0857b: from several joints at once (core web3d_lead.sum_value)
      if (!jd.sum || !jd.sum.some(function (p) { return p.t.some(function (q) { return out[q[0]] !== undefined; }); })) return;  // [two]
      out[j] = jd.sum.reduce(function (all, p) {  // [two]
        var v = p.t.reduce(function (s, q) { return s + q[1] * (out[q[0]] === undefined ? q[2] : out[q[0]]); }, p.c);  // [two]
        if (!p.xs) return all + v;  // [two]
        var xs = p.xs, ys = p.ys, n = xs.length, i = 1;  // [two]
        if (v >= xs[n - 1]) i = n - 1; else while (xs[i] < v) i++;  // [two]
        return all + ys[i - 1] + (v - xs[i - 1]) * (ys[i] - ys[i - 1]) / Math.max(1e-12, xs[i] - xs[i - 1]);  // [two]
      }, 0);  // [two]
    });  // [two]
    LEAD.joints.forEach(function (jd, j) {   // task 0613a: followers from their top joint (core web3d_lead.with_followers)
      if (jd.of === undefined || out[jd.of] === undefined) return;
      var v = out[jd.of];
      if (!jd.xs) { out[j] = (jd.k === undefined ? 1 : +jd.k) * v + (+jd.c || 0); return; }
      var xs = jd.xs, ys = jd.ys, n = xs.length, i = 1;
      if (v <= xs[0]) i = 1; else if (v >= xs[n - 1]) i = n - 1; else while (xs[i] < v) i++;
      out[j] = ys[i - 1] + (v - xs[i - 1]) * (ys[i] - ys[i - 1]) / Math.max(1e-12, xs[i] - xs[i - 1]);
    });
    return out;
  }
  function toRest(list) {
    list.forEach(function (e) { e.o.position.copy(e.pos); e.o.quaternion.copy(e.quat); e.o.scale.copy(e.scale); });
  }
  function leadPose() {                    // core/web3d_lead.mixed
    jointVal = jointValues();
    for (var i = 0; i < leadNodes.length; i++) {
      var e = leadNodes[i];
      lmA.copy(e.rest);
      for (var r = 0; r < e.by.length; r++) {
        var c = e.by[r], v = jointVal[c.J.j];
        if (v === undefined) continue;
        var t = c.J.hi - c.J.lo < 1e-12 ? 0 : Math.min(Math.max((v - c.J.lo) / (c.J.hi - c.J.lo), 0), 1);
        if (c.p) lmP.fromArray(c.p.evaluate(t)); else lmP.copy(e.pos);
        if (c.q) lmQ.fromArray(c.q.evaluate(t)).normalize(); else lmQ.copy(e.quat);
        lmB.compose(lmP, lmQ, c.s ? lmS.fromArray(c.s.evaluate(t)) : e.scale).multiply(e.inv);      // the joint's move of the world
        lmA.premultiply(lmB);
      }
      lmA.decompose(e.o.position, e.o.quaternion, e.o.scale);
    }
  }
  function leadSetOn() {
    if (leadOn) return;
    leadOn = true;
    toRest(mainNodes);                     // the animation's parts as in the file (the frame shown)
  }
  function leadOff() {
    if (!leadOn) return;
    leadOn = false;
    leadPlay = null;
    jointVal = {};
    leadMotions.forEach(function (m) { m.pos = m.at0; m.used = 0; m.fby = ''; });
    toRest(leadNodes);                     // the mixer puts the animation's own parts where they belong
    wake();
    changed('motions');
  }
  page.setMotion = function (k, pct, playing) {
    var mo = leadMotions[k];
    if (!mo) return false;
    if (!playing) leadPlay = null;
    if (mo.xview) leadMotions.forEach(function (o) {      // task 0480g: one exploded view at a time (the app's rule;
      if (o === mo || !o.xview) return;                   // core/web3d_xview.one_view): the others back to 0 %
      o.pos = 0;
      if (!o.used || o.used !== leadUsed) o.used = ++leadUsed;
    });
    mo.pos = Math.min(Math.max(+pct || 0, 0), 100);
    mo.fby = '';
    var cp = childPositions(mo, mo.pos, {});                       // pick 8: the children's sliders follow
    Object.keys(cp).forEach(function (k) {
      var c = leadMotions[k];
      if (c && c !== mo) { c.pos = Math.min(Math.max(cp[k], 0), 100); c.fby = mo.name; }
    });
    if (!mo.used || mo.used !== leadUsed) mo.used = ++leadUsed;    // moved last
    leadSetOn();
    if (page.animated && !paused) page.paused = true;
    wake();
    changed('motions');
    return true;
  };
  function playFromTo(k, to) {             // plays the slider to ``to`` % over the lead motion's own pace
    var mo = leadMotions[k], ms = Math.abs(to - mo.pos) / 100 * mo.seconds * 1000;
    page.setMotion(k, mo.pos);
    if (ms <= 1) { page.setMotion(k, to); return false; }
    leadPlay = { k: k, from: mo.pos, to: to, t0: performance.now(), ms: ms };
    wake();
    changed('motions');
    return true;
  }
  page.playMotion = function (k) {         // ▶: to 100 % over the lead motion's seconds; at 100 % back to 0 %
    var mo = leadMotions[k];
    if (!mo) return false;
    if (leadPlay && leadPlay.k === k) { leadPlay = null; changed('motions'); return false; }   // ▶ again: stop
    return playFromTo(k, mo.pos >= 99.95 ? 0 : 100);
  };
  page.playToStop = function (k, name) {   // task 0572e: a stop's chip – to that place at the same pace, and stay there
    var mo = leadMotions[k], st = mo && mo.stops.filter(function (x) { return x.name === name; })[0];
    if (!st) return false;
    return playFromTo(k, Math.min(Math.max(st.at, 0), 100));
  };
  function stepLead(now) {
    var lp = leadPlay, f = Math.min(1, (now - lp.t0) / lp.ms);
    page.setMotion(lp.k, lp.from + (lp.to - lp.from) * f, true);
    if (f >= 1 && leadPlay === lp) { leadPlay = null; changed('motions'); }
  }
  page.motionsBack = function () {         // Back to start: every slider to 0 %, the first one's values win (the app)
    leadPlay = null;
    for (var k = leadMotions.length - 1; k >= 0; k--) page.setMotion(k, 0);
    leadMotions.forEach(function (m) { m.fby = ''; });
  };
  page.movedBy = function (k) {            // the lead motion that set one of k's joints after it ('' = none)
    var mo = leadMotions[k], who = null;
    if (!mo) return '';
    if (mo.used) leadMotions.forEach(function (o) {
      if (o !== mo && o.used > mo.used && (!who || o.used > who.used) &&
          o.j.some(function (x) { return mo.j.indexOf(x) >= 0; })) who = o;
    });
    return who ? who.name : mo.fby;        // a child that follows a composite says so (pick 8)
  };
  page.motionValues = function (k, pct) {  // tests: what lead motion k gives each joint at pct (core/web3d_lead.motion_values)
    return leadMotions[k] ? motionValues(leadMotions[k], +pct, {}) : null;
  };
  page.childPositions = function (k, pct) { // tests: the children's own % when k stands at pct
    return leadMotions[k] ? childPositions(leadMotions[k], +pct, {}) : null;
  };
  page.leadState = function () {           // tests, the PC check: the sliders and the joints' values now
    if (!LEAD) return null;
    var jv = leadOn ? jointValues() : {};
    return { on: leadOn, playing: leadPlay ? leadPlay.k : -1, nodes: leadNodes.length,
             joints: leadJoints.map(function (J) { return jv[J.j] === undefined ? null : jv[J.j]; }),
             motions: leadMotions.map(function (m, k) {
               return { name: m.name, pos: Math.round(m.pos * 1000) / 1000, used: m.used, movedBy: page.movedBy(k),
                        xview: m.xview, menu: m.menu, stops: m.stops };
             }) };
  };

  // the view as a link: camera, moment and menu choices in the address (task 0134)
  page.viewLink = function () {
    var off = camera.position.clone().sub(controls.target), d = Math.max(off.length(), 1e-9);
    var theta = Math.atan2(off.x, off.z) * 180 / Math.PI, phi = Math.acos(T.MathUtils.clamp(off.y / d, -1, 1)) * 180 / Math.PI;
    var p = ['orbit=' + theta.toFixed(1) + ',' + phi.toFixed(1) + ',' + (d / R).toFixed(4),
             'at=' + [controls.target.x, controls.target.y, controls.target.z].map(function (x) { return x.toFixed(3); }).join(',')];
    var own = controls.target.clone().sub(SAIL.at);                                               // [sail]
    p[1] = 'at=' + own.toArray().map(function (x) { return x.toFixed(3); }).join(',');            // [sail]
    if (SAIL.following() !== ST.sail.follow) p.push('follow=' + SAIL.following());                // [sail]
    if (Math.abs(camera.fov - FOV) > 0.05) p.push('fov=' + camera.fov.toFixed(1));
    if (moving() || page.paused || page.animated) p.push('time=' + elapsed.toFixed(2));
    if (page.paused) p.push('paused=1');
    if (page.speed !== 1) p.push('speed=' + page.speed);
    if (filmOn) p.push('film=1');
    if (leadOn) {                                      // task 0310: the sliders moved, in the order they were moved
      var lp = leadMotions.filter(function (m) { return m.used; }).sort(function (a, b) { return a.used - b.used; })
        .map(function (m) { return m.k + ':' + (Math.round(m.pos * 100) / 100); });
      if (lp.length) p.push('lead=' + lp.join(','));
    }
    if (!auto) p.push('quality=' + level, 'auto=0');
    var off_ = page.items.filter(function (n) { return on[n] === false && !pageOff[n]; });
    if (off_.length) p.push('off=' + off_.join(','));
    if (page.turn) p.push('turn=1');
    if (page.sunLive && Math.abs(page.sunHour - 13) > 0.01) p.push('sun=' + page.sunHour.toFixed(2));
    return location.href.split('#')[0].split('?')[0] + '?' + p.join('&');
  };

  // ---------------------------------------------------------------- what is on the page (the settings menu)
  var on = {};
  page.items = [];
  if (hasSea) page.items.push('sea');
  page.items.push('wake');                                                                         // [wake]
  page.items.push('sail');                                                                        // [sail]
  if (ST.vessel && !ST.vessel.keep) page.items.push('vessel');   // task 0189: kept on when a sea cable hangs from it
  if (!plain) page.items.push('sky');
  if (ST.haze) page.items.push('haze');
  if (ST.rain) page.items.push('rain');
  if (ST.shadows) page.items.push('shadows');
  if (UW) page.items.push('under', 'dive');      // task 0143: Under the sea, Camera under water
  var offList = Q.has('off') ? Q.get('off').split(',') : (PREF.off || []);
  // the visitor chose Under the sea (link, or switched it): Auto leaves it alone (task 0135: a saved "off: []" from
  // another choice no longer counts)
  var underKept = Q.has('off') || (PREF.chose || []).indexOf('under') >= 0 || (PREF.off || []).indexOf('under') >= 0;
  page.items.forEach(function (n) { on[n] = offList.indexOf(n) < 0; });
  // 0147 row 21d: what the page itself switched off (no graphics card: shadows; Auto: Under the sea) is not the
  // visitor's choice – the link to the view leaves it out (the receiver's own browser decides)
  var pageOff = {}, switched = {};
  (PREF.chose || []).forEach(function (n) { switched[n] = true; });
  if (page.warned && !Q.has('off') && on.shadows !== false && !switched.shadows) { on.shadows = false; pageOff.shadows = true; }
  page.visitorOff = function () { return page.items.filter(function (n) { return on[n] === false && !pageOff[n]; }); };
  page.chosenItems = function () { return Object.keys(switched); };
  page.resetChosen = function () { switched = {}; };
  page.on = on;
  var PLAIN_BG = new T.Color('#F1F3F5'), bgKeep = null;
  function lightGround(yes) {             // dark text on a light ground (the plain form, or the sky switched off)
    var css = document.documentElement.style;
    css.setProperty('--bg', yes ? '#F1F3F5' : '#8FA6B5');
    css.setProperty('--ink', yes ? '#252E36' : '#F4F6F8');
    css.setProperty('--muted', yes ? '#5B6670' : '#D5DBE0');
    document.documentElement.classList.toggle('fr-light', !!yes);
  }
  function recompile() {
    scene.traverse(function (o) {
      (Array.isArray(o.material) ? o.material : o.material ? [o.material] : []).forEach(function (m) { m.needsUpdate = true; });
    });
    warm(2500);
  }
  function applyItems(first) {
    if (sea) sea.visible = on.sea !== false;
    if (trail.show(on.wake !== false && on.sea !== false) && !first) warm(2500);                   // [wake]
    if (ST.wake.sails && on.sail === false && !filmOn) trail.show(false);                  // [wake] // [sail]
    if (rain) rain.visible = on.rain !== false;
    if (spray) spray.visible = on.rain !== false && on.sea !== false;
    wet.forEach(function (m) {
      var d = m.userData.frDry, s = on.rain === false ? 0 : ST.rain.strength;
      m.roughness = d.roughness * (1 - 0.45 * s);
      m.color.copy(d.color).multiplyScalar(1 - 0.25 * s);
    });
    if (!plain) {
      var skyOn = on.sky !== false;
      if (skyMesh) skyMesh.visible = skyOn;
      dome.visible = skyOn;
      if (!skyOn && scene.background !== PLAIN_BG) { bgKeep = scene.background; scene.background = PLAIN_BG; }
      if (skyOn && scene.background === PLAIN_BG) scene.background = bgKeep;
      lightGround(!skyOn);
    }
    var hz = ST.haze && on.haze !== false;
    var fogWas = scene.fog;
    scene.fog = hz ? fog : null;
    if (UW) {                              // task 0143: one fog for the haze and the water
      var uOn = on.under !== false && on.sea !== false;
      // off: the haze's own fog (or none), so no program carries the water's code (it costs the most without a
      // graphics card)
      scene.fog = uOn ? waterFog : hz ? fog : null;
      waterFog.near = hz ? ST.haze.density : 0;
      waterFog.far = uOn ? UW.light : 0;
      seaUniforms.uCutOn.value = uOn && uwCut ? 1 : 0;
      bedUniforms.uGroundOn.value = uOn && uwGround ? 1 : 0;
      seabed.visible = uOn;
      if (cutWalls) cutWalls.visible = uOn;
      if (soil) soil.visible = uOn;
      limitPolar();
    }
    domeUniforms.uHaze.value = hz ? Math.min(1, ST.haze.strength * 1.4) : 0;
    var sh = !!ST.shadows && on.shadows !== false, shWas = renderer.shadowMap.enabled;
    sun.castShadow = sh;
    renderer.shadowMap.enabled = sh;
    if (catcher) catcher.visible = sh;
    if (!sh) { sun.position.copy(sunDir); sun.target.position.set(0, 0, 0); }
    if (!first && (shWas !== sh || fogWas !== scene.fog)) recompile();
    wake();
    changed('items');
  }
  page.setItem = function (name, value, byPage) {
    if (page.items.indexOf(name) < 0) return;
    on[name] = !!value;
    if (byPage && !value) pageOff[name] = true; else { delete pageOff[name]; if (!byPage) switched[name] = true; }
    if (name === 'under') underKept = true;
    applyItems();
    if (!moving()) chain = false;
  };

  // ---------------------------------------------------------------- the sun over the day (live light only)
  var el0 = ST.sky.elevation, az0 = ST.sky.azimuth != null ? ST.sky.azimuth : 0, lastEnv = 0;
  page.sunLive = !ST.light && !photo && !skyPicture;
  page.sunWhy = ST.light ? 'Light is baked into this model' : photo ? "The light comes from the project's 360° picture"
    : skyPicture ? 'An overcast sky has no sun to move' : '';
  // hour 5 … 21: the export's sun at 13:00, rising and setting at 5 and 21, turning 100° each way
  page.setSunHour = function (h, final) {
    if (!page.sunLive) return;
    h = T.MathUtils.clamp(+h || 13, 5, 21);
    page.sunHour = h;
    elev = Math.max(0.5, el0 * Math.sin(Math.PI * (h - 5) / 16));
    var az = (az0 + (h - 13) / 8 * 100) * Math.PI / 180, e = elev * Math.PI / 180;
    sunLook();
    sunDir.copy(b2t([Math.sin(az) * Math.cos(e), Math.cos(az) * Math.cos(e), Math.sin(e)])).normalize();
    sun.color.copy(sunLight);
    sun.intensity = sunLightPower * strength;
    if (!photo) scene.environmentIntensity = strength * skyLight;
    if (!sun.castShadow) { sun.position.copy(sunDir); sun.target.position.set(0, 0, 0); }
    domeUniforms.uSunDir.value.copy(sunDir);
    domeUniforms.uSunCol.value.copy(sunColour).multiplyScalar(skyBright);
    domeUniforms.uHazeCol.value.copy(horizon);
    domeUniforms.uGround.value.copy(ground);
    domeUniforms.uFloorSky.value.copy(floorSky); domeUniforms.uFloorSun.value.copy(floorSun);
    domeUniforms.uFloorShade.value = floorShade;
    domeUniforms.uCloudCol.value.copy(clouds === 'OVERCAST' ? new T.Color(0.42, 0.44, 0.46) : new T.Color(0.95, 0.95, 0.97))
      .multiplyScalar(skyBright);
    if (skyMesh) {
      skyMesh.material.uniforms.sunPosition.value.copy(sunDir);
      skyMesh.material.uniforms.rayleigh.value = clouds === 'OVERCAST' ? 0.6 : 1.4 + low;
    }
    if (fog) fog.color.copy(horizon);
    if (waterFog) waterFog.color.copy(horizon);
    if (rainUniforms) rainUniforms.uColour.value.copy(horizon).lerp(new T.Color(0.9, 0.92, 0.95), 0.5);
    var now = performance.now();
    if (final || now - lastEnv > 300) {        // the sky's light on the parts: worked out again (a few ms)
      lastEnv = now;
      if (envTarget) envTarget.dispose();
      envTarget = pmrem.fromScene(envScene, 0, 0.1, 5000);
      scene.environment = envTarget.texture;
    }
    wake();
    changed('sun');
  };

  // ---------------------------------------------------------------- auto-turn: after ~8 s without input
  var lastInput = performance.now(), turnTimer = null;
  page.turn = Q.has('turn') ? Q.get('turn') === '1' : !!PREF.turn;
  // task 0256: a quick flick sets the model spinning. The turn speed about the vertical over the drag's last 0.1 s
  // (OrbitControls turns 2*pi per canvas height of drag) must reach FLICK_MIN when the pointer is let go; the spin
  // starts at that speed (at most FLICK_MAX), eases over FLICK_EASE s to the auto-turn speed (Auto-turn on: it keeps
  // turning, in the flick's direction) or to a stop (off). A pinch, a pan, a right button, Shift / Ctrl and a second
  // finger never count; a part tool's handle takes the press first (capture phase) and the page never sees it.
  var FLICK_MIN = 2 * Math.PI / 3;     // 120 degrees a second
  var FLICK_MAX = Math.PI;             // half a turn a second
  var FLICK_EASE = 2;                  // seconds back to the auto-turn speed
  var FLICK_AT = 2 * Math.PI / 60;     // controls.autoRotateSpeed 1 = one turn a minute (radians a second)
  var spin = null;
  page.flick = { min: FLICK_MIN, max: FLICK_MAX, ease: FLICK_EASE };
  page.spinning = function () { return spin ? { speed: controls.autoRotateSpeed * FLICK_AT, to: spin.to * FLICK_AT } : null; };
  function stopTurn() {
    spin = null;
    if (page.turning) { page.turning = false; controls.autoRotate = false; changed('turn'); }
  }
  function armTurn() {
    clearTimeout(turnTimer);
    if (!page.turn) return;
    turnTimer = setTimeout(function () {
      if (page.turn && !fly && page.ready && performance.now() - lastInput >= 7900) {
        page.turning = true; controls.autoRotate = true; wake(); changed('turn');
      } else armTurn();
    }, Math.max(50, 8000 - (performance.now() - lastInput)));
  }
  function input() { lastInput = performance.now(); stopTurn(); armTurn(); }
  page.input = input;
  page.setTurn = function (v) {
    page.turn = !!v;
    if (spin) spin.to = v ? (controls.autoRotateSpeed < 0 ? -1 : 1) : 0;     // a spin in progress ends the new way
    else if (!v) stopTurn();
    armTurn(); changed('turn');
  };
  // the flick: the last samples of a one-pointer drag
  var drag = null, downs = {};
  // samples = [{t (ms), dx (px since the sample before)}], gap = ms between the last move and the release
  function flickFrom(s, gap) {
    var n = s.length;
    if (n < 2 || gap > 80) return false;                                   // stopped before it was let go
    var k = n - 1;
    while (k > 0 && s[n - 1].t - s[k - 1].t <= 100) k--;                   // the samples of the last 0.1 s
    if (k >= n - 1) return false;
    var dx = 0;
    for (var i = k + 1; i < n; i++) dx += s[i].dx;
    var span = Math.max(0.04, (s[n - 1].t - s[k].t) / 1000);
    var v = 2 * Math.PI * dx / Math.max(canvas.clientHeight, 50) / span;   // rad/s, + = as dragging to the right
    if (Math.abs(v) < FLICK_MIN || filmOn) return false;
    v = Math.sign(v) * Math.min(Math.abs(v), FLICK_MAX);
    controls.autoRotateSpeed = v / FLICK_AT;
    controls.autoRotate = true;
    page.turning = true;
    spin = { to: page.turn ? Math.sign(v) : 0, from: v / FLICK_AT, t: 0 };
    lastInput = performance.now();
    wake(); changed('turn');
    return true;
  }
  page.flickFrom = flickFrom;
  function flickEnd(e) {
    var d = drag; drag = null;
    delete downs[e.pointerId];
    if (!d || d.id !== e.pointerId || d.bad || e.type === 'pointercancel' || Object.keys(downs).length) return;
    var n = d.samples.length;
    flickFrom(d.samples, n ? e.timeStamp - d.samples[n - 1].t : 1e9);
  }
  canvas.addEventListener('pointerdown', function (e) {
    downs[e.pointerId] = true;
    if (Object.keys(downs).length === 1 && e.isPrimary !== false && (e.pointerType !== 'mouse' || e.button === 0) &&
        !e.shiftKey && !e.ctrlKey && !e.metaKey) drag = { id: e.pointerId, x: e.clientX, samples: [], bad: false };
    else if (drag) drag.bad = true;
  });
  canvas.addEventListener('pointermove', function (e) {
    if (!drag || e.pointerId !== drag.id) return;
    drag.samples.push({ t: e.timeStamp, dx: e.clientX - drag.x });
    drag.x = e.clientX;
    if (drag.samples.length > 40) drag.samples.shift();
  });
  canvas.addEventListener('pointerup', flickEnd);
  canvas.addEventListener('pointercancel', flickEnd);
  canvas.addEventListener('pointerdown', input);
  canvas.addEventListener('wheel', input, { passive: true });

  // ---------------------------------------------------------------- quality
  var noteEl = document.getElementById('quality'), noteTimer = null;
  function note(text, seconds) {
    page.lastNote = text;
    // task 0179: the player shows it as a short message above its controls (it covered "Made with" on a phone)
    if (page.notify) { page.notify(text, seconds); if (noteEl) noteEl.textContent = text; return; }
    if (!noteEl) return;
    clearTimeout(noteTimer);
    noteEl.textContent = text;
    noteEl.style.display = text ? 'block' : 'none';
    if (text && seconds) noteTimer = setTimeout(function () { noteEl.style.display = 'none'; }, seconds * 1000);
  }
  function setLevel(name, why) {
    level = name;
    page.level = name;
    var l = L();
    resize();
    if (sea) {
      sea.geometry.dispose();
      sea.geometry = seaGeometry(l.seg);
      if (seaBelow) seaBelow.geometry = sea.geometry;
      if (rippleTex) rippleTex.dispose();
      rippleTex = rippleTexture(l.ripple);
      seaUniforms.uRipple.value = rippleTex;
      ocean.setLevel(name);                                                                    // [sea]
      loadSea();                                                                               // [sea]
      page.info.seaPoints = sea.geometry.attributes.position.count;
    }
    if (ST.shadows) {
      sun.shadow.mapSize.set(l.shadow, l.shadow);
      if (sun.shadow.map) { sun.shadow.map.dispose(); sun.shadow.map = null; }
    }
    if (rain) {
      var n = Math.round(l.rain * (0.3 + 0.7 * ST.rain.strength));
      rain.geometry.setDrawRange(0, 2 * n);
      page.info.rain = n;
    }
    if (spray) spray.geometry.setDrawRange(0, l.spray * SPRAY_BURSTS);
    if (why) note(why, 8);
    page.quality = auto ? 'AUTO' : level;
    warm(2000);
    wake();
    changed('quality');
  }
  // task 0407: the short waves' loop, once the page is in use and only where there is a screen for it      // [sea]
  function loadSea() {                                                                             // [sea]
    var w = window.innerWidth, h = window.innerHeight, q = Q.get('seadetail');                     // [sea]
    var want = q === '1' || (q !== '0' && ocean.wants(w, h, level, !!page.warned));                // [sea]
    if (ocean.detail !== 'none') { ocean.useDetail(want); return; }                                // [sea]
    if (!want || !page.ready || seaTimer) return;                                                  // [sea]
    seaTimer = setTimeout(function () {                                                            // [sea]
      var el = document.getElementById('fr-pic-sea');                                              // [sea]
      if (el) ocean.load(textBytes(el.textContent.trim()), el.getAttribute('data-type'))           // [sea]
        .then(function () { loadSea(); warm(1500); wake(); mark(); },                              // [sea]
              function (e) { page.errors.push('sea: ' + (e && e.message || e)); });                // [sea]
    }, q === '1' ? 0 : 1200);                                                                      // [sea]
  }                                                                                                // [sea]
  var seaTimer = null;                                                                             // [sea]
  page.seaState = function () {                                                                    // [sea]
    return { waves: ocean.waves, perPixel: ocean.perPixel, detail: ocean.detail, level: ST.sea.level,          // [sea]
             points: sea.geometry.attributes.position.count };                                     // [sea]
  };                                                                                               // [sea]
  page.setQuality = function (q) {
    if (q === 'AUTO') {
      auto = true;
      topLevel = ST.quality;
      ocean.all();                                                                             // [sea]
      setLevel(page.warned ? 'PHONE' : ST.quality);
    } else if (LEVELS.indexOf(q) >= 0) {
      auto = false;
      topLevel = q;
      ocean.all();                                                                             // [sea]
      setLevel(q);
    }
    page.auto = auto;
    page.quality = auto ? 'AUTO' : level;
    note('');
    changed('quality');
  };

  // task 0179: the part of the view the player's controls leave free (CSS px from each edge). The camera's frame (its
  // fov and aspect) is that rectangle, its middle the view's middle; the rest of the screen shows more round it
  // (three.js view offset). So the start view, Reset and every saved view sit in the free area, not behind buttons.
  var free = { top: 0, bottom: 0, left: 0, right: 0 };
  page.setFree = function (f) {
    var n = { top: +f.top || 0, bottom: +f.bottom || 0, left: +f.left || 0, right: +f.right || 0 };
    if (['top', 'bottom', 'left', 'right'].every(function (k) { return Math.abs(n[k] - free[k]) < 0.5; })) return false;
    free = n;
    resize();
    return true;
  };
  page.freeArea = function () {
    var w = canvas.clientWidth || window.innerWidth, h = canvas.clientHeight || window.innerHeight;
    var f = freeOf(w, h);
    return { left: f.l, top: f.t, width: f.w, height: f.h };
  };
  function freeOf(w, h) {
    // never less than 40 % of the screen each way (a huge stack of controls must not shrink the model to a dot)
    var t = Math.max(0, free.top), b = Math.max(0, free.bottom), l = Math.max(0, free.left), r = Math.max(0, free.right);
    var sv = Math.min(1, 0.6 * h / Math.max(t + b, 1e-6)), sh = Math.min(1, 0.6 * w / Math.max(l + r, 1e-6));
    t *= sv; b *= sv; l *= sh; r *= sh;
    return { t: t, l: l, w: Math.max(1, w - l - r), h: Math.max(1, h - t - b) };
  }

  function resize() {
    var w = canvas.clientWidth || window.innerWidth, h = canvas.clientHeight || window.innerHeight;
    var l = L();
    // pixels capped by count, not only by ratio (a 2560 x 1440 screen at scale 1.5 asked for 8 million at Best)
    var ratio = Math.min(window.devicePixelRatio || 1, l.pixel_ratio);
    if (l.pixels) ratio = Math.max(0.5, Math.min(ratio, Math.sqrt(l.pixels / Math.max(w * h, 1))));
    if (Math.abs(renderer.getPixelRatio() - ratio) > 1e-3) renderer.setPixelRatio(ratio);
    renderer.setSize(w, h, false);
    var f = freeOf(w, h);
    camera.aspect = f.w / Math.max(f.h, 1);
    if (f.t || f.l || f.w !== w || f.h !== h) camera.setViewOffset(f.w, f.h, -f.l, -f.t, w, h);
    else camera.clearViewOffset();
    camera.updateProjectionMatrix();
    // task 0430 (0179, 0414 point 5): OrbitControls pans by the canvas height, but the camera's frame is the free
    // area's height: a drag moved the model less than the finger (~1.3x slow on a phone held upright). Scale it back.
    if (controls) controls.panSpeed = h / Math.max(f.h, 1);
    page.info.pixels = gl.drawingBufferWidth * gl.drawingBufferHeight;
    page.info.pixelRatio = ratio;
    wake();
  }
  window.addEventListener('resize', resize);

  // ---------------------------------------------------------------- drawing
  var elapsed = 0, lastBurst = -10, burst = 0, tmp = new T.Matrix4(), ONE = new T.Matrix4();
  if (Q.has('time') && isFinite(parseFloat(Q.get('time')))) elapsed = Math.max(0, parseFloat(Q.get('time')));
  var paused = Q.get('paused') === '1';
  Object.defineProperty(page, 'paused', {           // the site's own button (task 0111) sets it directly
    get: function () { return paused; },
    set: function (v) {
      paused = !!v; chain = false;
      if (!paused) leadOff();                          // task 0310: playing gives the parts back to the animation
      wake(); changed('paused');
    }, enumerable: true });
  var sp = parseFloat(Q.get('speed'));
  if (sp === 0.5 || sp === 1 || sp === 2) page.speed = sp;
  else if (PREF.speed === 0.5 || PREF.speed === 2) page.speed = PREF.speed;
  page.setTime = function (s) {
    elapsed = Math.max(0, +s || 0); page.time = elapsed; chain = false;
    leadOff();                                         // task 0310: the time line shows the animation again
    if (card) { card = null; changed('card'); }          // task 0252: moving the time line skips the Film's cards
    wake(); changed('time');
  };
  page.setSpeed = function (v) { page.speed = v === 0.5 || v === 2 ? v : 1; changed('speed'); };
  // the two ends of the hull at the waterline: spray where one dips into a wave (which end is the bow depends on how
  // the model was drawn)
  var midY = (ST.model.min[1] + ST.model.max[1]) / 2;
  var hullEnds = ST.vessel && ST.vessel.ends ? ST.vessel.ends
    : hasSea ? [[ST.model.min[0], midY, ST.sea.level], [ST.model.max[0], midY, ST.sea.level]] : [];
  var prevGap = hullEnds.map(function () { return 0; });
  var lowest = hasSea ? ST.sea.level + 1.5 * (ST.sea.amp || 0.25) + 0.3 : floorY;   // the camera stays above this
  if (!hasSea && ST.around.floor) lowest = floorY + 0.05;                                           // [around]

  // task 0143: under the sea
  var underNow = false;
  function bottomAt(x, z) {              // the lowest the camera (or what it looks at) may go: just over the seabed,
    if (uwGround && inBox(x, z)) return uwBed - uwGround.depth + 0.4;     // in the cut-away's pit over its floor
    return uwBed + 0.4;
  }
  function cameraUnder(tSea) {           // the camera is in the water (not in the cut-away box): a little either way
    if (!UW || on.sea === false) return false;           // of the wave's height, so a wave never makes it flicker
    var cx = camera.position.x, cz = camera.position.z;
    if (on.under !== false && inBox(cx, cz)) return false;
    var h = ST.sea.level + M.seaHeight(ST.sea, cx - ST.sea.origin[0], -cz - ST.sea.origin[1], tSea);
    return camera.position.y < h + (underNow ? 0.04 : -0.04);
  }
  function bedOffset(t, out) {           // where the seabed's own coordinates start at t (core.web3d_env.bed_offset)
    var mo = UW.motion;
    if (!mo) { out.set(UW.bed_xy[0], UW.bed_xy[1]); return out; }
    var ts = mo.t, span = ts[ts.length - 1];
    if (span > 0) t = t % span;
    var k = 0;
    while (k < ts.length - 2 && ts[k + 1] < t) k++;
    var f = T.MathUtils.clamp((t - ts[k]) / Math.max(ts[k + 1] - ts[k], 1e-9), 0, 1);
    out.set(mo.xy[k][0] + (mo.xy[k + 1][0] - mo.xy[k][0]) * f, mo.xy[k][1] + (mo.xy[k + 1][1] - mo.xy[k][1]) * f);
    return out;
  }
  page.underState = function () {        // tests: what the page does under the sea now
    return { under: !!UW, cut: !!uwCut, ground: !!uwGround, camera: underNow, dive: diveOn(), onView: onView,
             fog: scene.fog ? [scene.fog.near, scene.fog.far] : null,
             bed: UW ? bedOffset(ST.animated ? page.time % Math.max(page.duration, 1e-9) : 0, new T.Vector2()).toArray() : null };
  };

  function toThree(mB) {                // a column-major Blender matrix -> three: B2T * m * T2B
    tmp.fromArray(mB);
    return new T.Matrix4().multiplyMatrices(B2T, tmp).multiply(T2B);
  }

  function fitShadow() {
    // sideways the box follows what the camera sees (sharp shadows close up); along the sun it always holds the
    // whole model, so parts towards the sun still cast
    var dist = camera.position.distanceTo(controls.target);
    var r = Math.min(R * 1.15, Math.max(dist * 1.5, R * 0.06));
    var c = r < R ? controls.target : centre;
    c = filmOn ? SAIL.place(Math.max(SAIL.following(), 0), new T.Vector3()) : controls.target;    // [sail]
    sun.target.position.copy(c);
    sun.position.copy(c).addScaledVector(sunDir, R * 2.5);
    var cam = sun.shadow.camera;
    cam.left = cam.bottom = -r; cam.right = cam.top = r;
    cam.near = R * 0.02; cam.far = R * 5.5;
    cam.updateProjectionMatrix();
    sun.shadow.normalBias = 2.5 * r / L().shadow;
  }

  // something keeps moving: then a picture is drawn every frame (up to page.cap a second), else only on a change
  function moving() {
    if (frozen != null || paused) return false;
    return page.animated || (hasSea && !!ST.sea.moving && on.sea !== false) || (!!ST.vessel && on.vessel !== false) ||
      (!!rain && on.rain !== false);
  }
  page.moving = moving;

  function draw() {
    var t = frozen != null ? frozen : elapsed;
    page.time = elapsed;
    if (filmOn) filmPose(t, performance.now());          // task 0252: the camera follows the video's camera
    var tScene = ST.time.start + t;
    tScene = SAIL.time(leadOn ? LEAD.t : filmTime(t), tScene);                                    // [sail]
    SAIL.carry(filmOn ? [] : [camera.position, controls.target].concat(fly ? [fly.pos, fly.target, fly.to.pos, fly.to.target] : [])); // [sail]
    var dist = camera.position.distanceTo(controls.target);
    camera.near = T.MathUtils.clamp(dist * 0.01, 0.002, 20);
    camera.updateProjectionMatrix();
    limitPolar();
    if (onView || filmOn) {
      // a saved view stays where it was saved (0147 row 11), also below the water or the floor; the Film too
    } else if (diveOn()) {                 // task 0143: under the water, never into the seabed
      var tb = bottomAt(controls.target.x, controls.target.z);
      if (controls.target.y < tb) { camera.position.y += tb - controls.target.y; controls.target.y = tb; }
      var cb = bottomAt(camera.position.x, camera.position.z);
      if (camera.position.y < cb) camera.position.y = cb;
    } else {
      if (controls.target.y < lowest - (hasSea ? 1.5 * (ST.sea.amp || 0.25) + 0.3 : 0)) {   // never under the water
        var dy = lowest - (hasSea ? 1.5 * (ST.sea.amp || 0.25) + 0.3 : 0) - controls.target.y;
        controls.target.y += dy; camera.position.y += dy;
      }
      if (camera.position.y < lowest) camera.position.y = lowest;
    }
    if (leadOn) leadPose();                // task 0310: the sliders rule (the animation's parts at the frame shown)
    else if (mixer) mixer.setTime(ST.animated ? t : 0);
    if (merged && merged.active) merged.sync();   // task 0734: a part a slider moved is drawn by itself
    if (wantPlaces) placeProbe();
    if (rides) rideNow(t, tScene);  // [ride] task 0866a: cables, hoses, chains between two things that move apart
    if (tubes.length) {            // the moment the mixer shows: the animation repeats (t = its length is its start)
      var tt = leadOn ? LEAD.t : ST.animated ? t : 0;
      if (page.duration > 0) tt = tt % page.duration;
      updateTubes(tt);
      if (wantTubes) tubeProbe();
    }
    if (doorsBent) window.FRDoors.update();   // [bent] task 0736: curtains and panels follow their joints
    if (stocks.length) {           // task 0575: the milled block at the moment the mixer shows
      var ts = leadOn ? LEAD.t : ST.animated ? t : 0;
      if (page.duration > 0) ts = ts % page.duration;
      updateStock(ts);
      if (wantStock) stockProbe();
    }
    var vOn = ST.vessel && on.vessel !== false;
    if (ST.vessel) {
      vesselGroup.matrix.copy(vOn ? toThree(M.vesselMatrix(ST.vessel, tScene)) : ONE);
      levelGroup.matrix.copy(vOn ? toThree(M.vesselMatrix(ST.vessel, tScene, 'LEVEL')) : ONE);
      vesselGroup.matrixWorldNeedsUpdate = levelGroup.matrixWorldNeedsUpdate = true;
    }
    SAIL.move();                                                                                  // [sail]
    var tSea = hasSea && ST.sea.moving ? tScene : 0;
    if (sea) seaUniforms.uTime.value = tSea;
    ocean.time(tSea);                                                                          // [sea]
    var tw = leadOn ? LEAD.t : ST.animated ? t : 0;       // the film's own moment, as the parts   // [wake]
    if (!ST.animated && !leadOn && ST.wake.plays) tw = t % ST.wake.plays;      // (no part moves in the film: the water does) // [wake]
    if (page.duration > 0) tw = tw % page.duration;                                                // [wake]
    trail.time(ST.time.start + tw, tSea, 2 * Math.tan(camera.fov * Math.PI / 360) / renderer.domElement.height); // [wake]
    if (UW) {                              // task 0143: the seabed's drift; the water round a camera under it
      var tb2 = ST.animated ? t : 0;
      if (page.duration > 0) tb2 = tb2 % page.duration;
      bedOffset(tb2, bedUniforms.uBedOff.value);
      var under = cameraUnder(tSea);
      if (under !== underNow) { underNow = under; changed('under'); }
      var skyOn = on.sky !== false && !plain, uOn2 = on.under !== false && on.sea !== false;
      waterDome.visible = uOn2;
      waterDome.material.uniforms.uFull.value = under ? 1 : 0;
      waterDome.position.copy(camera.position);
      bedAround.visible = uOn2 && under;
      // the sea seen from below only when the camera is low enough to see it (its waves cost every point again)
      if (seaBelow) seaBelow.visible = uOn2 && camera.position.y < ST.sea.level + 2 * (ST.sea.amp || 0.25) + 0.5;
      bedAround.position.x = camera.position.x;
      bedAround.position.z = camera.position.z;
      if (skyMesh) skyMesh.visible = skyOn && !under;
      if (dome) dome.visible = skyOn && !under;
    }
    domeUniforms.uTime.value = t;
    if (skyMesh) skyMesh.position.copy(camera.position);
    dome.position.copy(camera.position);

    if (rain) {
      rainUniforms.uTime.value = t;
      var bx = T.MathUtils.clamp(dist * 1.6, 6, 140);
      rainUniforms.uBox.value = bx;
      rainUniforms.uLen.value = Math.max(0.3, bx * 0.02);
      rainUniforms.uCentre.value.copy(camera.position).lerp(controls.target, 0.4);
    }
    if (spray && hullEnds.length && spray.visible) {
      var vmB = vOn ? M.vesselMatrix(ST.vessel, tScene) : null;
      vmB = SAIL.matrix('');                                                                      // [sail]
      var limit = 0.25 * seaUniforms.uAmpOwn.value;
      for (var e = 0; e < hullEnds.length; e++) {
        var end = hullEnds[e];
        var at = vmB ? M.apply(vmB, end[0], end[1], end[2]) : end;
        var hs = M.seaHeight(ST.sea, at[0] - ST.sea.origin[0], at[1] - ST.sea.origin[1], tSea);
        var gap = hs - (at[2] - ST.sea.level);          // water above this end's waterline
        if (gap > limit && prevGap[e] <= limit && t - lastBurst > 1.0) {
          sprayUniforms.uOrigin.value[burst].copy(b2t(at));
          sprayUniforms.uStart.value[burst] = t;
          burst = (burst + 1) % SPRAY_BURSTS;
          lastBurst = t;
          page.info.bursts = (page.info.bursts || 0) + 1;
        }
        prevGap[e] = gap;
      }
      sprayUniforms.uTime.value = t;
      sprayUniforms.uScale.value = T.MathUtils.clamp((ST.vessel ? ST.vessel.hull[1] : R) / 12, 0.15, 3);
      sprayUniforms.uPix.value = renderer.getPixelRatio() * canvas.clientHeight / 800;
    }
    if (sun.castShadow) fitShadow();
    for (var bd = 0; bd < page.beforeDraw.length; bd++) {      // task 0135: the part tools (cut plane, lines, card)
      try { page.beforeDraw[bd](t); } catch (e) { page.errors.push('tools: ' + (e && e.message || e)); }
    }
    var r0 = performance.now();
    renderer.render(scene, camera);
    page.renderMs = 0.9 * page.renderMs + 0.1 * (performance.now() - r0);   // task 0734: the processor's time a picture
    for (var ad = 0; ad < page.afterDraw.length; ad++) {        // task 0252: the Film's labels over the picture
      try { page.afterDraw[ad](t); } catch (e) { page.errors.push('film: ' + (e && e.message || e)); }
    }
    page.frames++;
    if (probes.length) probe();
    if (page.frames < 4 || page.frames % 60 === 0) mark();
  }

  // the picture as a PNG (Screenshot): drawn now, without the page's buttons; the plain form on its light ground
  page.screenshot = function () {
    draw();
    var out = canvas;
    if (plain) {
      out = document.createElement('canvas');
      out.width = canvas.width; out.height = canvas.height;
      var c2 = out.getContext('2d');
      c2.fillStyle = '#F1F3F5';
      c2.fillRect(0, 0, out.width, out.height);
      c2.drawImage(canvas, 0, 0);
    }
    return out.toDataURL('image/png');
  };

  // frames per second: only pictures drawn one right after the other count (a pause, a hidden tab, a frozen page
  // or the first pictures after a change, while the graphics card prepares its programs, are not slow pictures)
  var scheduled = false, dirty = true, chain = false, lastDraw = 0, fpsTime = 0, fpsCount = 0, warmUntil = 0;
  var idleTimer = null, goodWindows = 0, lastLower = -1e9, lastRaise = -1e9;
  function warm(ms) { warmUntil = performance.now() + (ms || 1500); fpsTime = fpsCount = 0; goodWindows = 0; chain = false; }
  function wake() { dirty = true; schedule(); }
  page.wake = wake;
  function schedule() {
    if (scheduled || !page.ready || document.hidden || (maxFrames && page.frames >= maxFrames)) return;
    scheduled = true;
    requestAnimationFrame(tick);
  }
  function idle() {
    clearTimeout(idleTimer);
    idleTimer = setTimeout(function () {
      if (!scheduled && page.fps !== 0) { page.fps = 0; changed('fps'); mark(); }
    }, 1500);
  }
  function judge(now) {
    if (fpsTime < 2000) return;
    page.fps = fpsCount * 1000 / fpsTime;
    fpsTime = fpsCount = 0;
    changed('fps');
    var k = LEVELS.indexOf(level);
    // no graphics card named (the browser hides it) and still slow at the lightest level: probably software
    if (!page.warned && !page.gpu && level === 'PHONE' && page.fps < 15 && Q.get('soft') !== '0') {
      page.warned = 'probably';
      page.cap = 30;
      if (on.shadows && !Q.has('off') && !switched.shadows) page.setItem('shadows', false, true);
      changed('warned');
      mark();
    }
    if (!auto) return;
    if (page.fps < 0.9 * AUTO_FPS && k === 0 && on.sea !== false && ocean.fewer()) { warm(500); return; }   // [sea] fewer waves
    // task 0143: at Phone and still slow, Auto switches Under the sea off (once; not when the visitor chose it)
    if (page.fps < 0.9 * AUTO_FPS && k === 0 && UW && on.under !== false && !underKept) {
      underKept = true;
      page.setItem('under', false, true);
      note('Under the sea switched off to keep it smooth (settings: switch it on again)', 8);
      return;
    }
    if (page.fps < 0.9 * AUTO_FPS && k > 0) {
      var lower = LEVELS[k - 1];
      page.lowered++;
      lastLower = now;
      goodWindows = 0;
      setLevel(lower, 'Quality ' + lower.charAt(0) + lower.slice(1).toLowerCase() + ': lowered to keep it smooth');
    } else if (!page.warned && page.fps >= Math.min(50, 0.8 * page.cap) && k < LEVELS.indexOf(topLevel)) {
      // room to spare twice in a row: one step up again; not soon after it had to come down from there
      goodWindows++;
      var wait = lastRaise > lastLower ? 8000 : now - lastRaise < 30000 ? 60000 : 8000;
      if (goodWindows >= 2 && now - lastLower > wait) {
        var higher = LEVELS[k + 1];
        page.raised++;
        lastRaise = now;
        setLevel(higher, 'Quality ' + higher.charAt(0) + higher.slice(1).toLowerCase() + ': raised again');
      }
    } else goodWindows = 0;
  }
  var AUTO_FPS = 30;

  function tick(now) {
    scheduled = false;
    if (document.hidden) { chain = false; return; }        // visibilitychange wakes it again
    var run = moving() || page.turning || !!fly || !!filmGlide || !!leadPlay ||
      (probes.length > 0 && page.frames < (maxFrames || 4));
    // at most page.cap pictures a second (a 165 Hz screen asked for 165)
    if (lastDraw && now - lastDraw < 1000 / page.cap - 2) {
      if (run || dirty || chain) { scheduled = true; requestAnimationFrame(tick); }
      return;
    }
    var dt = chain ? Math.min((now - lastDraw) / 1000, 0.1) : 0;
    if (moving()) advance(dt * page.speed);
    if (fly) stepFly(now);
    if (leadPlay) stepLead(now);                           // task 0310: ▶ of a lead motion
    if (spin && dt > 0) {                                  // task 0256: the flick eases to the auto-turn speed / a stop
      spin.t += dt;
      var kk = Math.min(1, spin.t / FLICK_EASE), rest = (1 - kk) * (1 - kk);
      controls.autoRotateSpeed = spin.to + (spin.from - spin.to) * rest;
      if (kk >= 1) {
        spin = null;
        if (!page.turn) { page.turning = false; controls.autoRotate = false; changed('turn'); }
      }
    }
    var moved = controls.update(dt > 0 ? dt : null);       // damping after a drag, auto-turn
    if (!(dirty || run || moved)) { chain = false; idle(); return; }
    dirty = false;
    draw();
    if (chain && now > warmUntil && now - lastDraw < 1000) { fpsTime += now - lastDraw; fpsCount++; }
    lastDraw = now;
    chain = true;
    judge(now);
    changed('time');
    if (run || moved || dirty || page.turning) schedule();
    else { chain = false; idle(); }
  }
  function frame() { dirty = true; tick(performance.now()); }   // draw now (the first picture of a probing test)
  document.addEventListener('visibilitychange', function () {
    chain = false;
    warm(1500);
    if (!document.hidden) wake();
  });
  window.addEventListener('pageshow', function () { chain = false; warm(1500); wake(); });

  function start() {
    // task 0135: what the part tools (fr_tools.js) work with
    page.three = { T: T, scene: scene, camera: camera, renderer: renderer, controls: controls, canvas: canvas,
                   top: top, vessel: vesselGroup, B2T: B2T, T2B: T2B, box: box, R: R };
    var ld = document.getElementById('loading');
    if (ld) ld.style.display = 'none';
    page.ready = true;
    setLevel(level);
    applyItems(true);
    SAIL.time(leadOn ? LEAD.t : filmTime(elapsed), ST.time.start + elapsed);                      // [sail]
    SAIL.follow(Q.has('follow') ? parseInt(Q.get('follow'), 10) : ST.sail.follow);                // [sail]
    firstView();
    if (page.newerText) note(page.newerText, 12);             // task 0353: a page of a newer format, said once
    if (Q.get('film') === '1') page.setFilm(true, false);    // task 0252: a link to the Film
    if (LEAD && Q.has('lead')) Q.get('lead').split(',').forEach(function (kp) {   // task 0310: a link to the sliders
      var a = kp.split(':'), k = parseInt(a[0], 10), p = parseFloat(a[1]);
      if (isFinite(k) && isFinite(p)) page.setMotion(k, p);
    });
    var sh = parseFloat(Q.get('sun'));
    if (page.sunLive && isFinite(sh)) page.setSunHour(sh, true);
    page.time = elapsed;
    warm(2500);
    mark();
    changed('ready');
    armTurn();
    // probing (tests): draw the first frame now – a headless browser may take its picture of the page before the
    // next animation frame comes
    if (probes.length) frame(); else wake();
  }

  // ---------------------------------------------------------------- load the model
  var loader = new T.GLTFLoader();
  loader.setMeshoptDecoder(T.MeshoptDecoder);
  // task 0175: in a packed page the model is unpacked by the browser's own gzip (DecompressionStream). (A data:
  // address read the 40 MB demo page's text in 0.8-1.3 s, atob and a loop in 0.15 s: the loop stays.)
  page.wakeState = function () { return { kind: trail.kind, on: trail.on, ready: trail.ready, points: trail.points }; }; // [wake]
  // the fields at places of the sea [[x, y], …], by the shader itself (fr_wake.js probe): tests, the PC check // [wake]
  page.wakeProbe = function (places) { return trail.probe(renderer, places); };                    // [wake]
  (function () {                                                                                   // [wake]
    var el = document.getElementById('fr-pic-wake');                                               // [wake]
    var said = function (e) { page.errors.push('wake: ' + (e && e.message || e)); mark(); };       // [wake]
    if (el) trail.load(textBytes(el.textContent.trim())).then(function () { warm(1500); wake(); mark(); }).catch(said); // [wake]
  })();                                                                                            // [wake]
  function textBytes(text) {
    var s = atob(text), a = new Uint8Array(s.length);
    for (var k = 0; k < s.length; k++) a[k] = s.charCodeAt(k);
    return a.buffer;
  }
  function modelBytes(el) {
    var t0 = performance.now(), buf = textBytes(el.textContent.trim());
    page.loadTimes = { read: performance.now() - t0 };
    if (el.getAttribute('data-gzip') !== '1') return Promise.resolve(buf);
    if (typeof DecompressionStream === 'undefined')
      return Promise.reject(new Error('this browser cannot unpack the model (DecompressionStream): use a current ' +
                                      'Edge, Chrome, Firefox or Safari'));
    var t1 = performance.now();
    return new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
      .then(function (out) { page.loadTimes.unpack = performance.now() - t1; return out; });
  }
  // A test's browser without a window holds its clock while the page loads: the first script of the page does it
  // (``_HOLD`` in core/web3d_env.py, task 0242; it was here, after this script had run, until then).
  try {
    var bad = function (e) { fail('The 3D model in this page could not be read.', 'model: ' + (e && e.message || e)); };
    var buf = null;
    var go = function () {
      try {
        loader.parse(buf, '', function (gltf) {
          try {
            judgeModel(gltf);
            prepare(gltf);
            setupTubes(gltf).then(setupRopes)                                 // tasks 0142, 0613c
              .then(function () { return setupRides(gltf); })                 // [ride] task 0866a
              .then(function () { return setupStock(gltf); })                 // task 0575
              .then(function () { page.info.doors = doorsBent = window.FRDoors.setup(T, top, page.nodes, meshes); })   // [bent]
              .then(function () { batchParts(gltf); resize(); oneLess(); }, bad);
          } catch (e) { bad(e); }
        }, bad);
      } catch (e) { bad(e); }
    };
    modelBytes(document.getElementById('fr-glb')).then(function (b) {
      buf = b;
      if (T.MeshoptDecoder.ready) T.MeshoptDecoder.ready.then(go, bad); else go();
    }, bad);
  } catch (e) { fail('The 3D model in this page could not be read.', 'model: ' + e); }
  page.setLevel = function (name) { setLevel(name); };
})();
