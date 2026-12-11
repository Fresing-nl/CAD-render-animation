"""Study 0597, piece W – the wake round 2 as shader nodes (Blender). The prototype changes NO app file: ``install``
puts a patched copy of ``blender/surroundings._water_shader`` in place for one rebuild of the sea's water material.

Modes:

* ``round2`` – the passage map (``wake2.passage_map`` as one or two float images, read Linear / EXTEND) and the fields
  of ``wake2.py`` written as nodes: foam, bubbles (turquoise), slick (calm, glassy), the ship's waves and the V's foam
  arms along the curve, the propellers' churn, a planing boat's trough and rooster tail. Per frame it reads the time
  (the water material's own ``fr_time``) and ONE channel: ``fr_w2_snow`` (the stern's arc length now), plus the
  app's ``fr_vw_ahead`` (knots: the propellers' load). Nothing runs in Python while playing; scripts off is fine.
* ``today_moving`` – today's wake, Kelvin pattern and jets, but read in the vessel's frame of a vessel that MOVES
  (channels ``fr_w2_c / _s / _tx / _ty`` = the turn and shift from the water's frame into the frame the sea was built
  in): what today's wake would look like if only the hull were moved along a path.
* today, unchanged: do not install anything.

``field_nodes`` (one layer of the map -> the fields before the texture) is what ``test_wake2.py`` compares with
``wake2.py`` point by point.
"""

from __future__ import annotations

import json
import math
import os

import bpy
import numpy as np

import wake2 as W

CH = "fr_w2_"                                # scene custom properties (channels), read as View Layer attributes
TURQUOISE = (0.045, 0.30, 0.29)              # the bubbly water's colour at full strength (linear RGB), tuned by eye
SLICK_TINT = (0.016, 0.060, 0.064)   # the slick's own colour, added by its strength (by eye: more reads as a flat ribbon from above)
CALM = {"ripples": 0.92, "caps": 0.92, "rough": 0.55, "tiles": 0.9}
DAMP_FROM, DAMP_TO = 6.0, 70.0               # m: waves shorter than FROM are damped fully, longer than TO not at all
DAMP_CLASSES = 4
BUB_PATCH = (0.035, 0.55)                    # patch noise: scale (1/m), how much it takes away
STREAK = (1.0 / 90.0, 1.0 / 3.5, 0.45)       # streak noise along / across the track, how much it takes away
WOBBLE_SCALE = 0.4                           # the edge's wander: noise cells of hb / this metres
CHURN_CELL = 0.9                             # cells per propeller diameter
IMAGES = "FR wake2 map"


# ---------------------------------------------------------------------------
# the map as images
# ---------------------------------------------------------------------------

def write_map(m: W.PassageMap, folder: str, name: str = "map", depth: str = "32", codec: str = "ZIP") -> list[str]:
    """The map's layers as EXR files (RGBA = d, T, s, U; ``depth`` "16" / "32"). Returns their paths (last, first)."""
    os.makedirs(folder, exist_ok=True)
    sc = bpy.data.scenes.new("FR wake2 writer")
    st = sc.render.image_settings
    st.file_format, st.color_mode, st.color_depth, st.exr_codec = "OPEN_EXR", "RGBA", depth, codec
    paths = []
    try:
        for tag, arr in (("last", m.last), ("first", m.first)):
            if arr is None:
                continue
            h, w = arr.shape[:2]
            im = bpy.data.images.new("FR wake2 write", w, h, alpha=True, float_buffer=True)
            im.colorspace_settings.is_data = True
            im.alpha_mode = "CHANNEL_PACKED"
            im.pixels.foreach_set(np.ascontiguousarray(arr, np.float32).ravel())
            path = os.path.join(folder, f"{name}_{tag}_{depth}_{codec.lower()}.exr")
            im.save_render(path, scene=sc)
            bpy.data.images.remove(im)
            paths.append(path)
    finally:
        bpy.data.scenes.remove(sc)
    return paths


def load_images(paths) -> list:
    out = []
    for i, p in enumerate(paths):
        name = f"{IMAGES} {i} {os.path.basename(p)}"
        old = bpy.data.images.get(name)
        if old is not None:
            bpy.data.images.remove(old)
        im = bpy.data.images.load(p, check_existing=False)
        im.name = name
        im.colorspace_settings.is_data = True
        im.alpha_mode = "CHANNEL_PACKED"
        im.use_half_precision = False
        out.append(im)
    return out


def map_meta(m: W.PassageMap) -> dict:
    h, w = m.shape
    return {"x0": m.x0, "y0": m.y0, "texel": m.texel, "w": w, "h": h, "reach": m.reach}


# ---------------------------------------------------------------------------
# nodes
# ---------------------------------------------------------------------------

def channel(b, name, prefix=CH):
    return b.new("ShaderNodeAttribute", attribute_type="VIEW_LAYER", attribute_name=prefix + name).outputs["Fac"]


def set_channels(scene, **values) -> None:
    for k, v in values.items():
        key = CH + k
        scene[key] = float(v)
        try:
            scene.id_properties_ui(key).update(min=-1.0e7, max=1.0e7)
        except (TypeError, KeyError):
            pass


def key_channels(scene, frame: int, **values) -> None:
    set_channels(scene, **values)
    for k in values:
        scene.keyframe_insert(f'["{CH + k}"]', frame=frame)


def _sm(b, x, a, c):
    return b.ramp(x, a, c, 0.0, 1.0, smooth=True)


def _inv_sm(b, x, a, c):
    return b.ramp(x, a, c, 1.0, 0.0, smooth=True)


def read_map(b, img, x, y, meta: dict):
    """(d, T, s, U) sockets of one layer at water-frame (x, y)."""
    tex = b.new("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND")
    tex.image = img
    u = b.math("DIVIDE", b.math("SUBTRACT", x, meta["x0"]), meta["w"] * meta["texel"])
    v = b.math("DIVIDE", b.math("SUBTRACT", y, meta["y0"]), meta["h"] * meta["texel"])
    b.put(tex.inputs["Vector"], b.comb(u, v, 0.0))
    c = b.sep(tex.outputs["Color"])
    return c["X"], c["Y"], c["Z"], tex.outputs["Alpha"]


def field_nodes(b, d, T, s, U, time, s_now, hull: W.Hull, reach: float = W.REACH, wob=None) -> dict:
    """``wake2.foam / foam_late / bubbles / slick / arms`` of one layer as sockets, and what they share. ``wob``: a
    socket, metres the bands' edge wanders (``wake2.band_distance``)."""
    age = b.math("SUBTRACT", time, T)
    agep = b.math("MAXIMUM", age, 0.0)
    xs = b.math("SUBTRACT", s_now, s)
    ad = b.math("ABSOLUTE", d)
    adb = ad
    if wob is not None:
        adb = b.math("MAXIMUM", b.math("MULTIPLY_ADD", wob, b.ramp(agep, 0.0, W.WOBBLE[1], 0.0, 1.0), ad), 0.0)
    kn = b.math("DIVIDE", U, W.KNOT)
    edge = _inv_sm(b, ad, W.EDGE * reach, reach)
    gate = b.math("MULTIPLY", b.math("MULTIPLY", b.math("GREATER_THAN", age, 0.0), edge),
                  _sm(b, kn, W.SPEED_ON[0], W.SPEED_ON[1]))
    xe = b.math("MAXIMUM", b.math("MULTIPLY", U, agep), 1e-3)
    w = b.math("MULTIPLY", b.math("MAXIMUM", b.math("MULTIPLY", b.math("POWER", b.math("DIVIDE", xe, hull.hb),
                                                                         W.WIDTH_P), W.WIDTH_C), 1.0), hull.hb)
    tau = b.math("MULTIPLY", b.math("ADD", b.math("DIVIDE", W.FOAM_TAU[1], b.math("MAXIMUM", kn, W.FOAM_TAU[2])),
                                    W.FOAM_TAU[0]), hull.foam_fade / 4.0)

    def band(lo, hi):
        return _inv_sm(b, adb, b.math("MULTIPLY", w, lo), b.math("MULTIPLY", w, hi))

    def decay(tc):
        return b.math("EXPONENT", b.math("DIVIDE", b.math("MULTIPLY", agep, -1.0), tc))
    near = b.math("MULTIPLY_ADD", _sm(b, b.math("MULTIPLY", U, agep), 0.0, W.FOAM_NEAR[1] * hull.hb),
                  1.0 - W.FOAM_NEAR[0], W.FOAM_NEAR[0])
    foam = b.math("MULTIPLY", b.math("MULTIPLY", b.math("MULTIPLY", band(*W.FOAM_BAND), near), decay(tau)), gate)
    late = b.ramp(agep, 0.0, b.math("MULTIPLY", tau, W.FOAM_LATE[0]), 0.0, W.FOAM_LATE[1])
    life = b.math("MULTIPLY_ADD", decay(W.BUB_NEAR[1]), W.BUB_NEAR[0], b.math("MULTIPLY", decay(W.BUB_FAR[1]),
                                                                                W.BUB_FAR[0]))
    bub = b.math("MULTIPLY", b.math("MULTIPLY", band(*W.BUB_BAND), life), gate)
    slick = b.math("MULTIPLY", b.math("MULTIPLY", band(*W.SLICK_BAND), decay(W.SLICK_TAU)),
                   b.math("MULTIPLY", gate, W.SLICK_FULL))
    # the foam arms of the V
    fr = b.math("DIVIDE", U, math.sqrt(W.G * hull.length))
    ang = b.math("MINIMUM", b.math("DIVIDE", 1.0 / (2.0 * math.sqrt(2.0 * math.pi)), b.math("MAXIMUM", fr, 1e-6)),
                 W.KELVIN)
    ta = b.math("TANGENT", ang)
    xp = b.math("MAXIMUM", xs, 0.0)
    arm_d = b.math("ABSOLUTE", b.math("SUBTRACT", ad, b.math("MULTIPLY_ADD", xp, ta, hull.hb)))
    core = _inv_sm(b, arm_d, 0.0, b.math("MULTIPLY_ADD", xp, W.ARM_WIDTH[1], W.ARM_WIDTH[0]))
    arms = b.math("MULTIPLY", b.math("MULTIPLY", core, decay(b.math("MULTIPLY", tau, 0.7))),
                  b.math("MULTIPLY", b.math("MULTIPLY", gate, b.math("GREATER_THAN", xs, 0.0)), W.ARM_FOAM))
    return {"age": age, "xs": xs, "edge": edge, "gate": gate, "w": w, "tau": tau, "fr": fr, "ta": ta,
            "foam": foam, "late": late, "bubbles": bub, "slick": slick, "arms": arms}


def kelvin2_nodes(b, xb, y, U, hull: W.Hull, dist=None, fast: bool = True):
    """``wake2.kelvin2`` in nodes. ``dist`` (the camera's distance): a wave smaller than about a pixel fades out, as
    the app's; None in the test."""
    xp = b.math("MAXIMUM", xb, 1e-3)
    ay = b.math("ABSOLUTE", y)
    ta = b.math("DIVIDE", ay, xp)
    disc = b.math("MULTIPLY_ADD", b.math("MULTIPLY", ta, ta), -8.0, 1.0)
    inside = _sm(b, disc, 0.0, 0.12)
    q = b.math("SQRT", b.math("MAXIMUM", disc, 0.0))
    tc = b.math("MAXIMUM", ta, 1e-3)
    tt = b.math("DIVIDE", b.math("MULTIPLY", tc, 2.0), b.math("ADD", q, 1.0))
    td = b.math("DIVIDE", b.math("ADD", q, 1.0), b.math("MULTIPLY", tc, 4.0))
    v2 = b.math("MAXIMUM", b.math("MULTIPLY", U, U), 1e-4)
    k0 = b.math("DIVIDE", W.G, v2)
    kn = b.math("DIVIDE", U, W.KNOT)

    def phase(t):
        s = b.math("SQRT", b.math("MULTIPLY_ADD", t, t, 1.0))
        return b.math("MULTIPLY", b.math("MULTIPLY", k0, s), b.math("MULTIPLY_ADD", ay, t, xp))
    ct, cd = b.math("COSINE", phase(tt)), b.math("COSINE", phase(td))
    if dist is not None:
        lam_t = b.math("DIVIDE", 2 * math.pi, k0)
        lam_d = b.math("DIVIDE", lam_t, b.math("MULTIPLY_ADD", td, td, 1.0))
        ct = b.math("MULTIPLY", ct, b.ramp(dist, b.math("MULTIPLY", lam_t, 150.0), b.math("MULTIPLY", lam_t, 400.0),
                                           1.0, 0.0))
        cd = b.math("MULTIPLY", cd, b.ramp(dist, b.math("MULTIPLY", lam_d, 150.0), b.math("MULTIPLY", lam_d, 400.0),
                                           1.0, 0.0))
    fade = b.math("MULTIPLY", b.math("SQRT", b.math("DIVIDE", 20.0, b.math("ADD", xp, 20.0))),
                  b.math("EXPONENT", b.math("DIVIDE", b.math("MULTIPLY", xp, -1.0),
                                            b.math("MULTIPLY_ADD", kn, 30.0, 80.0))))
    amp = b.math("MINIMUM", b.math("MINIMUM", b.math("MULTIPLY", v2, 0.012), 0.8), W.AMP_PER_LENGTH * hull.length)
    wd = b.math("MULTIPLY", _sm(b, b.math("MULTIPLY", ta, math.sqrt(8.0)), 0.1, 0.4), 0.4)
    wt = 0.6
    if fast:
        fr = b.math("DIVIDE", U, math.sqrt(W.G * hull.length))
        narrow = _sm(b, fr, W.FAST[0], W.FAST[1])
        tp = b.math("TANGENT", b.math("MINIMUM", b.math("DIVIDE", 1.0 / (2.0 * math.sqrt(2.0 * math.pi)),
                                                        b.math("MAXIMUM", fr, 1e-6)), W.KELVIN))
        z = b.math("DIVIDE", b.math("SUBTRACT", ta, tp), b.math("MULTIPLY", tp, W.FAST_SIGMA))
        wd_fast = b.math("MULTIPLY", b.math("EXPONENT", b.math("MULTIPLY", b.math("MULTIPLY", z, z), -1.0)),
                         W.FAST_GAIN)
        wd = b.math("MULTIPLY_ADD", b.math("SUBTRACT", wd_fast, wd), narrow, wd)
        wt = b.math("MULTIPLY_ADD", narrow, -0.6 * (1.0 - W.FAST_TRANSVERSE), 0.6)
    waves = b.math("MULTIPLY_ADD", ct, wt, b.math("MULTIPLY", cd, wd))
    h = b.math("MULTIPLY", b.math("MULTIPLY", amp, fade), b.math("MULTIPLY", inside, waves))
    on = b.math("MULTIPLY", b.math("GREATER_THAN", xb, 0.0), _sm(b, kn, 0.1, 0.6))
    return b.math("MULTIPLY", h, on)


def churn_nodes(b, d, xs, load, hull: W.Hull):
    """``wake2.churn`` in nodes (without the edge and the age gate)."""
    beam = 2.0 * hull.hb
    out = None
    for (ahead, port, dia) in hull.props:
        xp = b.math("ADD", xs, ahead)
        xq = b.math("MAXIMUM", xp, 0.0)
        merge = _inv_sm(b, xq, W.CHURN_MERGE[0] * beam, W.CHURN_MERGE[1] * beam)
        q = b.math("ABSOLUTE", b.math("SUBTRACT", d, b.math("MULTIPLY", merge, port)))
        w = b.math("MULTIPLY_ADD", xq, W.CHURN_WIDTH[1], W.CHURN_WIDTH[0] * dia)
        rise = _sm(b, xp, 0.0, W.CHURN_RISE * dia)
        along = b.math("EXPONENT", b.math("DIVIDE", b.math("MULTIPLY", xq, -1.0),
                                          b.math("MULTIPLY_ADD", load, W.CHURN_LEN[1] * beam, W.CHURN_LEN[0] * beam)))
        across = _inv_sm(b, q, b.math("MULTIPLY", w, 0.45), w)
        one = b.math("MULTIPLY", b.math("MULTIPLY", rise, along), across)
        out = one if out is None else b.math("MAXIMUM", out, one)
    if out is None:
        return None
    return b.math("MULTIPLY", b.math("MULTIPLY", b.math("MINIMUM", b.math("MAXIMUM", load, 0.0), 1.0), out),
                  b.math("GREATER_THAN", xs, 0.0))


def trough_nodes(b, d, xs, U, hull: W.Hull):
    """``wake2.trough`` in nodes: (height, white of the rooster tail)."""
    ad = b.math("ABSOLUTE", d)
    fr = b.math("DIVIDE", U, math.sqrt(W.G * hull.length))
    p = _sm(b, fr, W.PLANE[0], W.PLANE[1])
    Lt = b.math("MULTIPLY_ADD", fr, W.TROUGH_LEN[1] * hull.hb, W.TROUGH_LEN[0] * hull.hb)
    xp = b.math("MAXIMUM", xs, 0.0)
    f = b.math("MINIMUM", b.math("DIVIDE", xp, Lt), 1.0)
    wt = b.math("MULTIPLY_ADD", f, -W.TROUGH_TAPER * hull.hb, hull.hb)
    hollow = b.math("MULTIPLY", b.math("MULTIPLY", b.math("SUBTRACT", 1.0, f), -W.TROUGH_DEPTH * hull.hb),
                    _inv_sm(b, ad, b.math("MULTIPLY", wt, 0.55), b.math("MULTIPLY", wt, 1.05)))
    zr = b.math("DIVIDE", b.math("SUBTRACT", xp, b.math("MULTIPLY", Lt, W.ROOSTER[1])),
                b.math("MULTIPLY", Lt, W.ROOSTER[2]))
    zd = b.math("DIVIDE", ad, W.ROOSTER[3] * hull.hb)
    tail = b.math("EXPONENT", b.math("MULTIPLY", b.math("MULTIPLY_ADD", zr, zr, b.math("MULTIPLY", zd, zd)), -1.0))
    on = b.math("MULTIPLY", b.math("GREATER_THAN", xs, 0.0), p)
    return (b.math("MULTIPLY", b.math("MULTIPLY_ADD", tail, W.ROOSTER[0] * hull.hb, hollow), on),
            b.math("MULTIPLY", tail, on))


def _noise(b, vec, scale, detail, rough, w=None):
    n = b.new("ShaderNodeTexNoise", noise_dimensions="4D" if w is not None else "3D")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    b.put(n.inputs["Vector"], vec)
    if w is not None:
        b.put(n.inputs["W"], w)
    return n.outputs["Fac"]


def wake_nodes(b, x, y, time, dist, cfg: dict) -> dict:
    """Everything of round 2 at the water-frame point (x, y): sockets ``white`` (foam with its lace), ``bubbles``,
    ``calm``, ``height`` (for a bump), ``slick`` (before the streaks)."""
    hull: W.Hull = cfg["hull"]
    meta = cfg["meta"]
    cur = cfg.get("current", (0.0, 0.0))
    if cur[0] or cur[1]:                                      # the trail drifts with the water
        x = b.math("MULTIPLY_ADD", time, -cur[0], x)
        y = b.math("MULTIPLY_ADD", time, -cur[1], y)
    s_now = channel(b, "snow")
    speed = channel(b, "ahead", "fr_vw_")                     # knots now: the propellers' load
    load = b.math("MULTIPLY", b.math("GREATER_THAN", speed, 0.0),
                  b.math("MINIMUM", b.math("MULTIPLY_ADD", speed, 0.8 / 12.0, 0.2), 1.0))
    lace_n = _noise(b, b.comb(x, y, 0.0), 0.22, 6.0, 0.65, b.math("MULTIPLY", time, 0.12))
    wob = _noise(b, b.comb(x, y, 0.0), WOBBLE_SCALE / hull.hb, 3.0, 0.6)
    wob = b.math("MULTIPLY", b.math("SUBTRACT", wob, 0.5), 2.0 * W.WOBBLE[0] * hull.hb)
    layers = []
    for img in cfg["images"]:
        d, T, s, U = read_map(b, img, x, y, meta)
        f = field_nodes(b, d, T, s, U, time, s_now, hull, meta["reach"], wob)
        f.update(d=d, T=T, s=s, U=U)
        lace = b.ramp(lace_n, b.math("ADD", f["late"], 0.36), b.math("ADD", f["late"], 0.64), 0.0, 1.0)
        arm = f["arms"]
        if cfg.get("fast"):                                   # wake2.fast_arms
            arm = b.math("MULTIPLY", arm, b.math("MULTIPLY_ADD", _sm(b, f["fr"], W.FAST_MUTE[0], W.FAST_MUTE[1]),
                                                 W.FAST_ARMS, 1.0))
        f["white"] = b.math("MULTIPLY", b.ramp(b.math("MAXIMUM", f["foam"], arm), 0.0, 0.8, 0.0, 1.0), lace)
        layers.append(f)
    last = layers[0]
    out = {k: last[k] for k in ("white", "bubbles", "slick")}
    d, s, U, xs, edge, age = (last[k] for k in ("d", "s", "U", "xs", "edge", "age"))
    if len(layers) > 1:
        first = layers[1]
        for k in out:
            out[k] = b.math("MAXIMUM", out[k], first[k])
        # the waves, the churn and the trough come from the passage the bow has reached
        use = b.math("GREATER_THAN", b.math("ADD", last["xs"], hull.length), 0.0)

        def pick(k):
            return b.math("MULTIPLY_ADD", use, b.math("SUBTRACT", last[k], first[k]), first[k])
        d, s, U, xs, edge, age = (pick(k) for k in ("d", "s", "U", "xs", "edge", "age"))
    behind = b.math("MULTIPLY", edge, b.math("GREATER_THAN", age, 0.0))
    height = b.math("MULTIPLY", kelvin2_nodes(b, b.math("ADD", xs, hull.length), d, U, hull, dist,
                                              fast=cfg.get("fast", False)),
                    b.math("MULTIPLY", edge, _sm(b, speed, W.KELVIN_NOW[0], W.KELVIN_NOW[1])))
    if cfg.get("fast"):                                       # wake2.fast_mute
        frn = b.math("DIVIDE", U, math.sqrt(W.G * hull.length))
        height = b.math("MULTIPLY", height, b.math("MULTIPLY_ADD", _sm(b, frn, W.FAST_MUTE[0], W.FAST_MUTE[1]),
                                                   -W.FAST_MUTE[2], 1.0))
    # streaks along the track, patches in the bubbles
    streak = _noise(b, b.comb(b.math("MULTIPLY", s, STREAK[0]), b.math("MULTIPLY", d, STREAK[1]), 0.0), 1.0, 3.0, 0.55)
    streak = b.ramp(streak, 0.3, 0.7, 1.0 - STREAK[2], 1.0)
    patch = _noise(b, b.comb(x, y, 0.0), BUB_PATCH[0], 3.0, 0.6, b.math("MULTIPLY", time, 0.02))
    patch = b.ramp(patch, 0.3, 0.7, 1.0 - BUB_PATCH[1], 1.0)
    out["calm"] = b.math("MINIMUM", b.math("MULTIPLY", out["slick"], streak), 1.0)
    out["bubbles"] = b.math("MULTIPLY", out["bubbles"], b.math("MULTIPLY", patch, b.math("MULTIPLY_ADD", streak, 0.5,
                                                                                      0.5)))
    ch = churn_nodes(b, d, xs, load, hull) if hull.props else None
    if ch is not None:
        ch = b.math("MULTIPLY", ch, behind)
        dia = max(p[2] for p in hull.props)
        cells = _noise(b, b.comb(x, y, 0.0), CHURN_CELL / dia, 3.0, 0.6, b.math("MULTIPLY", time, 0.8))
        heave = b.math("MULTIPLY", b.math("SUBTRACT", cells, 0.5), 2.0 * W.CHURN_BOIL)
        height = b.math("MULTIPLY_ADD", heave, ch, height)
        boil = b.math("MULTIPLY", b.ramp(ch, 0.0, 0.6, 0.0, 1.0), b.ramp(cells, 0.38, 0.62, 0.05, 1.0))
        out["white"] = b.math("MAXIMUM", out["white"], boil)
        out["bubbles"] = b.math("MAXIMUM", out["bubbles"], b.ramp(ch, 0.0, 0.5, 0.0, 1.0))
        out["churn"] = ch
    if cfg.get("fast"):
        th, tw = trough_nodes(b, d, xs, U, hull)
        height = b.math("MULTIPLY_ADD", th, behind, height)
        spray = _noise(b, b.comb(x, y, 0.0), 1.2 / max(hull.hb, 0.3), 4.0, 0.65, b.math("MULTIPLY", time, 2.0))
        tw = b.math("MULTIPLY", b.math("MULTIPLY", tw, behind), b.ramp(spray, 0.25, 0.6, 0.35, 1.0))
        out["white"] = b.math("MAXIMUM", out["white"], b.ramp(tw, 0.15, 0.6, 0.0, 1.0))
        out["bubbles"] = b.math("MAXIMUM", out["bubbles"], b.ramp(tw, 0.0, 0.5, 0.0, 0.9))
    out["height"] = height
    return out


# ---------------------------------------------------------------------------
# the water's shader: the app's ``surroundings._water_shader`` with the hooks of round 2
# ---------------------------------------------------------------------------

def damp_class(lam: float) -> int:
    """0 = a long wave (passes the slick untouched) … DAMP_CLASSES - 1 = fully damped."""
    f = 1.0 - float(W.smoothstep(math.log(DAMP_FROM), math.log(DAMP_TO), math.log(max(lam, 1e-3))))
    return int(round(f * (DAMP_CLASSES - 1)))


def water_shader(t, mat, cfg: dict):
    """A copy of the app's ``_water_shader`` (10 Dec 2026, main at task 0597's start); lines marked ``# r2`` are new."""
    from fresing_render.blender import surroundings as S
    from fresing_render.core import sea as sea_core
    mode = cfg["mode"]
    b = S._NB(t.nt)
    rows = [tuple(r) for r in json.loads(mat.get("fr_waves", "[]"))]
    n_own = int(mat.get("fr_n_own", len(rows)))
    own, swell = rows[:n_own], rows[n_own:]
    bft = float(mat.get("fr_bft", 3.0))
    toward = float(mat.get("fr_toward", sea_core.DEFAULT_TOWARD))
    chop = float(mat.get("fr_chop", 0.0))
    foam_on, weather, wake = bool(mat.get("fr_foam")), bool(mat.get("fr_sea_weather")), bool(mat.get("fr_wake"))
    co = b.new("ShaderNodeTexCoord").outputs["Object"]
    xyz = b.sep(co)
    x, y = xyz["X"], xyz["Y"]
    tv = b.new("ShaderNodeValue")
    tv.name = "fr_time"
    tv.outputs[0].default_value = 0.0
    time = tv.outputs[0]
    fine = json.loads(mat.get("fr_fine", "") or "{}")
    xr, yr = x, y
    if chop or fine:
        rest = b.sep(b.new("ShaderNodeAttribute", attribute_type="GEOMETRY",
                           attribute_name="fr_rest").outputs["Vector"])
        pushed = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_pushed").outputs["Fac"]
        xr = b.math("MULTIPLY_ADD", pushed, b.math("SUBTRACT", rest["X"], x), x)
        yr = b.math("MULTIPLY_ADD", pushed, b.math("SUBTRACT", rest["Y"], y), y)
    P = b.comb(xr, yr, time)
    dist = b.new("ShaderNodeCameraData").outputs["View Distance"]

    r2 = None                                                                                       # r2
    if mode == "round2":                                                                            # r2
        ox, oy = cfg.get("sea_origin", (0.0, 0.0))        # the sea object's place in the water's frame   # r2
        r2 = wake_nodes(b, b.math("ADD", x, ox), b.math("ADD", y, oy), time, dist, cfg)             # r2
    calm = r2["calm"] if r2 else None                                                               # r2

    def fade(lam):
        lb = 2.0 ** (round(math.log2(max(lam, 0.05)) * 2) / 2)
        return b.ramp(dist, 150.0 * lb, 400.0 * lb, 1.0, 0.0)

    field = sea_core.foam_field(own, bft, toward) if (foam_on and own) else None
    ncls = DAMP_CLASSES if calm is not None else 1                                                  # r2
    grads, strains = [None] * ncls, [None] * ncls                                                   # r2
    height, F = None, None
    for i, row in enumerate(own + swell):
        a, dx, dy, k, ph = row[:5]
        p = S._row_phase(b, P, row)
        c = b.math("COSINE", p)
        f = fade(2 * math.pi / k)
        cl = damp_class(2 * math.pi / k) if calm is not None else 0                                 # r2
        g = b.vec("MULTIPLY", (a * k * dx, a * k * dy, 0.0), b.math("MULTIPLY", c, f))
        grads[cl] = g if grads[cl] is None else b.vec("ADD", grads[cl], g)
        s = b.math("SINE", p) if (i < n_own or chop) else None
        if i < n_own:
            height = b.acc(height, s, a)
            if field is not None:
                F = b.acc(F, s, field.terms[i].c_sin)
        if chop:
            j = b.vec("MULTIPLY", (-chop * a * k * dx * dx, -chop * a * k * dx * dy, -chop * a * k * dy * dy),
                      b.math("MULTIPLY", s, f))
            strains[cl] = j if strains[cl] is None else b.vec("ADD", strains[cl], j)

    def gather(parts):                                    # r2: the short waves' share fades inside the slick
        total = None
        for cl, v in enumerate(parts):
            if v is None:
                continue
            if cl and calm is not None:
                v = b.vec("SCALE", v, scale=b.math("MULTIPLY_ADD", calm, -cl / (DAMP_CLASSES - 1.0), 1.0))
            total = v if total is None else b.vec("ADD", total, v)
        return total
    grad, strain = gather(grads), gather(strains)                                                   # r2
    if field is not None:
        for tm in field.terms[n_own:]:
            F = b.acc(F, b.term(P, tm), tm.c_cos)
    if grad is not None and strain is not None:
        gs, js = b.sep(grad), b.sep(strain)
        tx = b.comb(b.math("ADD", js["X"], 1.0), js["Y"], gs["X"])
        ty = b.comb(js["Y"], b.math("ADD", js["Z"], 1.0), gs["Y"])
        normal = b.vec("NORMALIZE", b.vec("CROSS_PRODUCT", tx, ty))
    else:
        normal = b.vec("NORMALIZE", b.vec("SUBTRACT", (0.0, 0.0, 1.0), grad)) if grad is not None else None
    tile_foam = None
    if fine:
        hd = None
        for img, L in zip(S._fine_images(fine), fine["sizes"]):
            tex = b.new("ShaderNodeTexImage", interpolation="Cubic", extension="REPEAT")
            tex.image = img
            S.fine_user(tex.image_user, fine["frames"], bool(mat.get("fr_moving")))
            b.put(tex.inputs["Vector"], b.comb(b.math("DIVIDE", xr, L), b.math("DIVIDE", yr, L), 0.0))
            fi = b.ramp(dist, S.FINE_SHADED[0] * L, S.FINE_SHADED[1] * L, 1.0, 0.0)
            hd = b.acc(hd, b.sep(tex.outputs["Color"])["Z"], fi)
            a = b.math("MULTIPLY", tex.outputs["Alpha"], fi)
            tile_foam = a if tile_foam is None else b.math("MAXIMUM", tile_foam, a)
        bump = b.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 1.0
        st = min(float(mat.get("fr_ripples", 1.0)), 1.0)
        if calm is not None:                                                                        # r2
            b.put(bump.inputs["Strength"], b.math("MULTIPLY_ADD", calm, -CALM["tiles"] * st, st))   # r2
            tile_foam = b.math("MULTIPLY", tile_foam, b.math("MULTIPLY_ADD", calm, -CALM["caps"], 1.0))   # r2
        else:
            bump.inputs["Strength"].default_value = st
        b.put(bump.inputs["Height"], hd)
    else:
        rip = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
        rip.inputs["Scale"].default_value = 1.3
        rip.inputs["Detail"].default_value = 4.0
        rip.inputs["Roughness"].default_value = 0.6
        b.put(rip.inputs["Vector"], co)
        b.put(rip.inputs["W"], b.math("MULTIPLY", time, 0.45))
        bump = b.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.06
        strength = b.ramp(dist, 25.0, 250.0, S.RIPPLE * float(mat.get("fr_ripples", 1.0)), 0.0)
        if calm is not None:                                                                        # r2
            strength = b.math("MULTIPLY", strength, b.math("MULTIPLY_ADD", calm, -CALM["ripples"], 1.0))   # r2
        b.put(bump.inputs["Strength"], strength)
        b.put(bump.inputs["Height"], rip.outputs["Fac"])
    if normal is not None:
        b.put(bump.inputs["Normal"], normal)
    normal = bump.outputs["Normal"]
    sig = math.sqrt(sum(r[0] ** 2 for r in own) / 2.0) if own else 1.0
    crest = b.ramp(height, 1.0 * sig, 3.0 * sig, 0.0, 0.55, smooth=True) if height is not None else 0.0
    deep = tuple(mat.get("fr_deep", sea_core.DEEP))
    lit = tuple(d + s for d, s in zip(deep, tuple(mat.get("fr_scatter", sea_core.SCATTER))))
    col = S._mix_color(t, crest, deep, lit)
    if r2:                                                                                          # r2
        tint = tuple(d + s for d, s in zip(deep, cfg.get("slick_tint", SLICK_TINT)))                # r2
        col = S._mix_color(t, r2["calm"], col, tint)                                                # r2
        col = S._mix_color(t, b.math("MINIMUM", r2["bubbles"], 1.0), col, cfg.get("turquoise", TURQUOISE))   # r2
    foam = None
    if F is not None:
        th = S._foam_threshold_socket(b, bft, weather, mat.get("fr_foam_th"))
        caps = b.ramp(F, th, b.math("ADD", th, sea_core.EDGE), 0.0, 1.0, smooth=True)
        if calm is not None:                              # r2: no white caps break inside the slick
            caps = b.math("MULTIPLY", caps, b.math("MULTIPLY_ADD", calm, -CALM["caps"], 1.0))       # r2
        if tile_foam is not None:
            near = b.ramp(F, b.math("SUBTRACT", th, S.FINE_NEAR), b.math("ADD", th, sea_core.EDGE), 0.0, 1.0)
            foam = b.math("MAXIMUM", b.math("MULTIPLY", caps, b.ramp(tile_foam, 0.0, 0.6, 0.55, 1.0)),
                          b.math("MULTIPLY", b.ramp(tile_foam, 0.2, 0.7, 0.0, 1.0), near))
        else:
            n = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
            n.inputs["Scale"].default_value = 0.45
            n.inputs["Detail"].default_value = 6.0
            n.inputs["Roughness"].default_value = 0.65
            b.put(n.inputs["Vector"], co)
            b.put(n.inputs["W"], b.math("MULTIPLY", time, 0.25))
            foam = b.math("MULTIPLY", caps, b.ramp(n.outputs["Fac"], 0.32, 0.68, 0.45, 1.0))
    xv, yv = x, y
    if mode == "today_moving" or cfg.get("moving"):       # r2: today's nodes in the moving vessel's frame
        c, s_, tx_, ty_ = (channel(b, k) for k in ("c", "s", "tx", "ty"))
        xv = b.math("ADD", b.math("MULTIPLY_ADD", x, c, b.math("MULTIPLY", y, s_)), tx_)
        yv = b.math("ADD", b.math("SUBTRACT", b.math("MULTIPLY", y, c), b.math("MULTIPLY", x, s_)), ty_)
    if wake and foam_on and mode != "round2":
        w = S._wake_shader(b, xv, yv, time, float(mat.get("fr_foam_fade", S.WAKE_FADE)))
        foam = w if foam is None else b.math("MAXIMUM", foam, w)
    work = json.loads(mat.get("fr_vw", "") or "{}")
    if r2:                                                                                          # r2
        foam = r2["white"] if foam is None else b.math("MAXIMUM", foam, r2["white"])                # r2
        work = dict(work, ahead=False) if work else work   # (the waves come from the map; the jets stay)   # r2
        if cfg.get("no_jets", True):                      # (sailing ahead: the churn replaces the jets)   # r2
            work = {}                                                                               # r2
    wh2 = r2["height"] if r2 else None                                                              # r2
    if work and foam_on:
        wf, wh = S._work().water_nodes(b, xv, yv, time, dist, work)
        if wf is not None:
            foam = wf if foam is None else b.math("MAXIMUM", foam, wf)
        if wh is not None:
            wh2 = wh if wh2 is None else b.math("ADD", wh2, wh)
    if wh2 is not None:
        bump2 = b.new("ShaderNodeBump")
        bump2.inputs["Distance"].default_value = 1.0
        bump2.inputs["Strength"].default_value = 1.0
        b.put(bump2.inputs["Height"], wh2)
        b.put(bump2.inputs["Normal"], normal)
        normal = bump2.outputs["Normal"]
    rough = b.ramp(dist, 20.0, 3000.0, *sea_core.ROUGHNESS)
    if calm is not None:                                                                            # r2
        rough = b.math("MULTIPLY", rough, b.math("MULTIPLY_ADD", calm, -CALM["rough"], 1.0))        # r2
    if foam is not None:
        col = S._mix_color(t, foam, col, sea_core.FOAM)
        rough = b.ramp(foam, 0.0, 1.0, rough, 0.6)
    return S._principled(t, col, rough, normal=normal, IOR=1.333)


def sea_object(scene):
    for ob in scene.objects:
        if ob.get("fr_env") == "sea":
            return ob
    raise RuntimeError("no sea in the scene")


def install(scene, cfg: dict | None):
    """Rebuild the sea's water material with round 2 (``cfg``) or as the app makes it (None). Returns the material."""
    from fresing_render.blender import surroundings as S
    sea = sea_object(scene)
    mat = sea.data.materials[0]
    if cfg is not None and "sea_origin" not in cfg:
        loc = sea.matrix_world.translation
        cfg = dict(cfg, sea_origin=(float(loc.x), float(loc.y)))
    orig = S._water_shader
    if cfg is not None:
        S._water_shader = lambda t, m: water_shader(t, m, cfg)
    try:
        if S.ORDER_KEY in mat:
            del mat[S.ORDER_KEY]
        nt = mat.node_tree
        nt.nodes.clear()
        S._make("water", mat, nt)
        if mat.get("fr_seacut"):
            S._add_box_cut(mat, from_below=True, nt=nt)
    finally:
        S._water_shader = orig
    S._drive_time(mat, scene, bool(mat.get("fr_moving")))
    mat["fr_w2"] = cfg["mode"] if cfg else ""
    return mat


def node_counts(mat) -> dict:
    out = {}
    for n in mat.node_tree.nodes:
        out[n.bl_idname] = out.get(n.bl_idname, 0) + 1
    return {"nodes": len(mat.node_tree.nodes), "image_textures": out.get("ShaderNodeTexImage", 0),
            "noise_textures": out.get("ShaderNodeTexNoise", 0), "math": out.get("ShaderNodeMath", 0)}
