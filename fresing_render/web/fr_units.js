// Fresing Render web 3D page: numbers in the project's "Units for outputs" (task 0536i).
//
// The JavaScript twin of ``core/units.py`` ``show`` – the same units, the same rounding (Python's: half to even on
// the exact binary value), the same grouping (a no-break space, a number of four digits stays whole), the same minus
// sign and the same feet + inches. ``tests/test_web3d_units.py`` runs this file under node against ``units.show`` for
// hundreds of values in Metric, Imperial and with a decimal comma: the strings must be equal.
//
// The page's settings (``fr-env``) hold ``units``: the stored form of the project's output units
// (``units.Choice.as_units``: every kind's unit and decimals, the decimal sign as it came out, the knot symbol, the
// feet + inches fraction). The page's own data (glTF, the face data, the Film, ``fr-env`` numbers) stays SI with a
// point – only the words the viewer reads go through ``show``.
//
//   FRUnits.show(0.0135, 'size', choice)          -> "13.5 mm" / "0.531 in"
//   FRUnits.choice(ST.units)                       -> the choice the page was exported with
//   FRUnits.builtin('imperial', ST.units)          -> Imperial with the export's decimal sign and knot symbol
(function (root) {
  'use strict';
  var G = 9.80665, IN = 0.0254, FT = 0.3048, LB = 0.45359237, LBF = LB * G;
  var NBSP = ' ', MINUS = '−';

  function U(key, word, factor, decimals) {
    var s = 1.0 / factor, r = Math.round(s);
    return { key: key, word: word, factor: factor, decimals: decimals,
             scale: Math.abs(s - r) <= 1e-9 * s ? r : s, glued: word === '°' || word === '′' || word === '″' };
  }
  function kind(list) { var o = {}; list.forEach(function (u) { o[u.key] = u; }); return o; }

  // the same table as core/units.KINDS (keys, words, factors, standard decimals)
  var KINDS = {
    size: kind([U('mm', 'mm', 0.001, 1), U('cm', 'cm', 0.01, 2), U('m', 'm', 1.0, 3), U('um', 'µm', 1e-6, 0),
                U('in', 'in', IN, 3), U('ft', 'ft', FT, 3), U('ft_in', 'ft+in', FT, 0)]),
    distance: kind([U('mm', 'mm', 0.001, 0), U('m', 'm', 1.0, 2), U('km', 'km', 1000.0, 3), U('ft', 'ft', FT, 1),
                    U('ft_in', 'ft+in', FT, 0), U('in', 'in', IN, 1)]),
    mass: kind([U('kg', 'kg', 1.0, 0), U('t', 't', 1000.0, 2), U('lb', 'lb', LB, 0), U('sh_tn', 'sh tn', 2000 * LB, 2)]),
    force: kind([U('kN', 'kN', 1000.0, 1), U('tf', 't', 1000.0 * G, 2), U('lbf', 'lbf', LBF, 0),
                 U('kip', 'kip', 1000 * LBF, 2)]),
    moment: kind([U('kN_m', 'kN·m', 1000.0, 1), U('t_m', 't·m', 1000.0 * G, 1), U('lbf_ft', 'lbf·ft', LBF * FT, 0),
                  U('kip_ft', 'kip·ft', 1000 * LBF * FT, 1)]),
    pressure: kind([U('kPa', 'kPa', 1000.0, 0), U('t_m2', 't/m²', 1000.0 * G, 1), U('bar', 'bar', 1e5, 2),
                    U('psi', 'psi', LBF / (IN * IN), 1), U('ksf', 'ksf', 1000 * LBF / (FT * FT), 2)]),
    speed: kind([U('m_s', 'm/s', 1.0, 2), U('m_min', 'm/min', 1 / 60, 1), U('mm_s', 'mm/s', 0.001, 0),
                 U('km_h', 'km/h', 1 / 3.6, 1), U('kn', 'kn', 1852 / 3600, 1), U('ft_s', 'ft/s', FT, 2),
                 U('ft_min', 'ft/min', FT / 60, 0), U('mph', 'mph', 1609.344 / 3600, 1)]),
    sea_speed: kind([U('kn', 'kn', 1852 / 3600, 1), U('m_s', 'm/s', 1.0, 2), U('km_h', 'km/h', 1 / 3.6, 1),
                     U('mph', 'mph', 1609.344 / 3600, 1)]),
    feed: kind([U('mm_min', 'mm/min', 0.001 / 60, 0), U('m_min', 'm/min', 1 / 60, 2), U('in_min', 'in/min', IN / 60, 1)]),
    turning: kind([U('rpm', 'rpm', 2 * Math.PI / 60, 0), U('deg_s', '°/s', Math.PI / 180, 1)]),
    angle: kind([U('deg', '°', Math.PI / 180, 1), U('rad', 'rad', 1.0, 3)]),
    volume: kind([U('l', 'l', 0.001, 2), U('cm3', 'cm³', 1e-6, 1), U('mm3', 'mm³', 1e-9, 0), U('m3', 'm³', 1.0, 3),
                  U('us_gal', 'US gal', 3.785411784e-3, 2), U('in3', 'in³', IN * IN * IN, 1), U('ft3', 'ft³', FT * FT * FT, 2)]),
    acceleration: kind([U('mm_s2', 'mm/s²', 0.001, 0), U('m_s2', 'm/s²', 1.0, 2), U('in_s2', 'in/s²', IN, 1),
                        U('ft_s2', 'ft/s²', FT, 2)])
  };
  var METRIC_UNITS = { size: 'mm', distance: 'm', mass: 't', force: 'kN', moment: 't_m', pressure: 'kPa', speed: 'm_s',
                       sea_speed: 'kn', feed: 'mm_min', turning: 'rpm', angle: 'deg', volume: 'l', acceleration: 'mm_s2' };
  var IMPERIAL_UNITS = { size: 'in', distance: 'ft_in', mass: 'lb', force: 'kip', moment: 'kip_ft', pressure: 'psi',
                         speed: 'mph', sea_speed: 'kn', feed: 'in_min', turning: 'rpm', angle: 'deg', volume: 'us_gal',
                         acceleration: 'in_s2' };

  var SMALL_KINDS = { mass: 1, force: 1, moment: 1, pressure: 1, speed: 1, sea_speed: 1, feed: 1, turning: 1, volume: 1,
                      acceleration: 1 };

  function copy(o) { var r = {}; for (var k in o) r[k] = o[k]; return r; }

  // a choice from the stored form (``Choice.as_units``); anything it does not know is Metric's, as ``from_dict``
  function choice(data) {
    data = data && typeof data === 'object' ? data : {};
    var units = copy(METRIC_UNITS), got = data.units && typeof data.units === 'object' ? data.units : {};
    for (var k in got) if (KINDS[k] && typeof got[k] === 'string' && KINDS[k][got[k]]) units[k] = got[k];
    var decimals = {}, gd = data.decimals && typeof data.decimals === 'object' ? data.decimals : {};
    for (var d in gd) if (KINDS[d] && gd[d] === Math.floor(gd[d]) && gd[d] >= 0 && gd[d] <= 6) decimals[d] = gd[d];
    return { name: typeof data.name === 'string' && data.name ? data.name : 'Metric', units: units, decimals: decimals,
             sign: data.decimal === ',' ? ',' : '.', knot: data.knot === 'kt' ? 'kt' : 'kn',
             fraction: [16, 32, 64].indexOf(data.fraction) >= 0 ? data.fraction : 16 };
  }
  // Metric or Imperial as built in, with the decimal sign and knot symbol of ``like`` (the export's)
  // task 0705 (0663 row 11): 'feet' = Imperial with distances in decimal feet (5.3 ft) – the page's "ft" button
  function builtin(which, like) {
    var c = choice(like), u = copy(which === 'metric' ? METRIC_UNITS : IMPERIAL_UNITS);
    if (which === 'feet') u.distance = 'ft';
    return { name: which === 'metric' ? 'Metric' : which === 'feet' ? 'Imperial (ft)' : 'Imperial', units: u,
             decimals: {}, sign: c.sign, knot: c.knot, fraction: 16 };
  }
  // which of the page's unit buttons a choice is: 'metric' (m) / 'feet' (ft) / 'imperial' (ft+in) / 'custom'
  function mode(c) {
    var s = system(c);
    if (s !== 'custom') return s;
    for (var k in c.decimals) return 'custom';
    for (k in KINDS) if (c.units[k] !== (k === 'distance' ? 'ft' : IMPERIAL_UNITS[k])) return 'custom';
    return 'feet';
  }
  var MODES = [['metric', 'm'], ['feet', 'ft'], ['imperial', 'ft+in']];
  // "metric" / "imperial" / "custom" as ``units.system_of``
  function system(c) {
    var empty = true, k;
    for (k in c.decimals) empty = false;
    if (!empty) return 'custom';
    var m = true, i = true;
    for (k in KINDS) { if (c.units[k] !== METRIC_UNITS[k]) m = false; if (c.units[k] !== IMPERIAL_UNITS[k]) i = false; }
    return m ? 'metric' : i ? 'imperial' : 'custom';
  }

  // Python's f"{v:.{d}f}": the exact binary value rounded half to even (toFixed rounds a tie up)
  function fixed(v, d) {
    if (!isFinite(v)) return null;
    var neg = v < 0 || (v === 0 && 1 / v < 0), a = Math.abs(v);
    if (a >= 1e21) return (neg ? '-' : '') + a.toFixed(d);          // never on the page
    var t = a.toFixed(Math.min(100, d + 30)), dot = t.indexOf('.');
    var head = t.slice(0, dot), frac = t.slice(dot + 1), keep = frac.slice(0, d), rest = frac.slice(d);
    var up = rest.charAt(0) > '5' || (rest.charAt(0) === '5' && /[1-9]/.test(rest.slice(1)));
    if (rest.charAt(0) === '5' && !/[1-9]/.test(rest.slice(1))) {        // a tie: to the even last digit
      var last = d ? keep.charAt(d - 1) : head.charAt(head.length - 1);
      up = (+last) % 2 === 1;
    }
    var digits = head + keep;
    if (up) {
      var arr = digits.split(''), i = arr.length - 1;
      while (i >= 0) { if (arr[i] === '9') { arr[i] = '0'; i--; } else { arr[i] = String(+arr[i] + 1); break; } }
      if (i < 0) arr.unshift('1');
      digits = arr.join('');
    }
    var h = digits.slice(0, digits.length - d), f = digits.slice(digits.length - d);
    return (neg ? '-' : '') + (h || '0') + (d ? '.' + f : '');
  }
  function group(head, sep) {
    var n = head.length;
    if (n <= 4) return head;
    var first = n % 3 || 3, out = head.slice(0, first);
    for (var i = first; i < n; i += 3) out += sep + head.slice(i, i + 3);
    return out;
  }
  function number(v, d, c, trim) {
    var txt = fixed(v, d);
    if (txt === null) return '–';
    if (trim && txt.indexOf('.') >= 0) txt = txt.replace(/0+$/, '').replace(/\.$/, '');
    var neg = txt.charAt(0) === '-';
    if (neg) txt = txt.slice(1);
    var dot = txt.indexOf('.'), head = dot < 0 ? txt : txt.slice(0, dot), tail = dot < 0 ? '' : txt.slice(dot + 1);
    head = group(head, NBSP);
    if (neg && (head.replace(/[0 ]/g, '') || tail.replace(/0/g, ''))) head = MINUS + head;   // never "−0.0"
    return head + (dot >= 0 ? c.sign + tail : '');
  }
  function halfEven(x) {
    var f = Math.floor(x), r = x - f;
    return r > 0.5 ? f + 1 : r < 0.5 ? f : (f % 2 === 0 ? f : f + 1);
  }
  function gcd(a, b) { while (b) { var t = a % b; a = b; b = t; } return a; }
  function ftIn(metres, step) {
    if (!isFinite(metres)) return '–';
    var n = halfEven(Math.abs(metres) / IN * step), ft = Math.floor(n / (12 * step)), rest = n - ft * 12 * step;
    var whole = Math.floor(rest / step), frac = rest - whole * step, f = '';
    if (frac) { var g = gcd(frac, step); f = (frac / g) + '/' + (step / g); }
    var inch = whole && f ? whole + ' ' + f : f || String(whole);
    var s = (ft ? group(String(ft), NBSP) + '′ ' : '') + inch + '″';
    return metres < 0 && n ? MINUS + s : s;
  }
  function sigDecimals(v, sig) {
    if (v === 0 || !isFinite(v)) return 0;
    return Math.max(0, sig - 1 - Math.floor(Math.log10(Math.abs(v))));
  }

  // ``value`` (SI) as text in the choice's unit for ``kind`` – as ``units.show(value, kind, choice=…)``.
  // ``o``: {unit, decimals, sig, trim, word} as there (``word`` false: the number only).
  function show(value, kindName, c, o) {
    o = o || {};
    if (value === null || value === undefined) return '–';
    var u = KINDS[kindName][o.unit || c.units[kindName]];
    if (u.key === 'ft_in') return ftIn(value, c.fraction);
    var v = value * u.scale, d, trim = !!o.trim;
    if (o.sig != null) { d = sigDecimals(v, o.sig); trim = true; }
    else if (o.decimals != null) d = o.decimals;
    else {
      d = c.decimals[kindName] != null ? c.decimals[kindName] : u.decimals;
      if (SMALL_KINDS[kindName] && isFinite(v) && Math.abs(v) >= Math.pow(10, -(d + 3)) &&
          Math.abs(v) < 0.5 * Math.pow(10, -d)) d = sigDecimals(v, 2);   // task 0705: never "0.0 mph" (units.SMALL_KINDS)
    }
    var txt = number(v, d, c, trim);
    if (o.word === false || txt === '–') return txt;
    var w = u.key === 'kn' ? c.knot : u.word;
    return u.glued ? txt + w : txt + ' ' + w;
  }
  // the unit a kind is written in (the slice's Move field)
  function unitOf(kindName, c) { return KINDS[kindName][c.units[kindName]]; }

  var api = { KINDS: KINDS, METRIC_UNITS: METRIC_UNITS, IMPERIAL_UNITS: IMPERIAL_UNITS, NBSP: NBSP, MINUS: MINUS,
              choice: choice, builtin: builtin, system: system, mode: mode, MODES: MODES, show: show, unitOf: unitOf, fixed: fixed };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.FRUnits = api;
})(this);
