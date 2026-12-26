"""Task 0570: extra app-made materials for the prototypes, written with the app's own node helpers
(``blender/surroundings.py`` ``_NT`` …) and patched in at run time (``install()``): ``surroundings._make`` learns
the new keys, every existing key stays as it is. Nothing here is a file change of the app.

New keys: gravel, asphalt, grass, sand, dock_concrete (stained, wet towards its foot), keel_wood (oak blocks),
curtain (orange welding curtain, half see-through), rust_steel (mill-scale plate), floor_worn (a used workshop
floor: tyre tracks, oil stains, worn paint – fix F2), hall_light (light lines that DO light the hall – fix F1).
"""

from __future__ import annotations

NEW = ("gravel", "asphalt", "grass", "sand", "dock_concrete", "keel_wood", "curtain", "rust_steel", "floor_worn",
       "floor_worn_green", "hall_light", "water_dock", "hull_grey", "antifoul", "fence_mesh", "bark", "leaves")


def install():
    from fresing_render.blender import surroundings as SB
    if getattr(SB, "_0570", False):
        return
    old = SB._make

    def _make(key, mat, nt=None):
        if key not in NEW:
            return old(key, mat, nt)
        t = SB._NT(mat, nt)
        shader, one_sided, cut, emission = build(SB, t, key)
        SB._output(t, shader, one_sided, cut)
        if emission is not None:
            for owner in (mat, getattr(mat, "cycles", None)):
                if owner is not None and hasattr(owner, "emission_sampling"):
                    owner.emission_sampling = emission
                    break
        if key == "curtain":
            mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else None

    SB._make = _make
    SB.NEVER_IN_THE_WAY = tuple(SB.NEVER_IN_THE_WAY) + ("gravel", "asphalt", "grass", "sand", "floor_worn",
                                                         "floor_worn_green", "water_dock")
    SB._0570 = True


def vmul(t, vec, k):
    n = t.node("ShaderNodeVectorMath", _operation="MULTIPLY")
    t.link(vec, n.inputs[0])
    n.inputs[1].default_value = k
    return n.outputs[0]


def build(SB, t, key):
    co = SB._coords(t)
    srgb = SB._srgb
    mix = SB._mix_color
    ramp = SB._ramp
    noise = SB._noise
    P = SB._principled
    if key == "gravel":
        # cheap gravel (0311 C asked for one): one Voronoi for the stones + a noise for patches – not four lookups
        v = t.node("ShaderNodeTexVoronoi", Scale=14.0, Randomness=1.0, Vector=co)
        edge = t.node("ShaderNodeTexVoronoi", Scale=14.0, Randomness=1.0, Vector=co, _feature="DISTANCE_TO_EDGE")
        tone = t.node("ShaderNodeSeparateColor", Color=v.outputs["Color"])
        c = mix(t, tone.outputs[0], srgb(0.30, 0.29, 0.27), srgb(0.56, 0.53, 0.49))
        c = mix(t, ramp(t, tone.outputs[1], 0, 1, 0.75, 0.9), c, srgb(0.50, 0.41, 0.31))
        dome = ramp(t, edge.outputs["Distance"], 0.0, 1.0, 0.0, 0.2)
        c = mix(t, dome, srgb(0.13, 0.12, 0.11), c)
        c = mix(t, ramp(t, noise(t, 0.25, 3.0, 0.55, co), 0, 0.45, 0.4, 0.7), c, srgb(0.33, 0.27, 0.2))
        return P(t, c, 0.85, normal=SB._bump(t, dome, 0.6, 0.02)), False, False, None
    if key == "asphalt":
        n = noise(t, 60.0, 2.0, 0.6, co)
        c = mix(t, ramp(t, n, 0, 1, 0.3, 0.8), srgb(0.09, 0.09, 0.09), srgb(0.19, 0.19, 0.18))
        patch = ramp(t, noise(t, 0.12, 4.0, 0.6, co), 0, 1, 0.45, 0.62)
        c = mix(t, patch, c, srgb(0.13, 0.13, 0.13))
        return P(t, c, ramp(t, patch, 0.85, 0.55), normal=SB._bump(t, noise(t, 140.0, 1.0, 0.5, co), 0.25, 0.005)), False, False, None
    if key == "grass":
        n1 = noise(t, 0.35, 5.0, 0.55, co)
        n2 = noise(t, 6.0, 3.0, 0.55, co)
        c = mix(t, ramp(t, n1, 0, 1, 0.35, 0.65), srgb(0.15, 0.22, 0.06), srgb(0.27, 0.32, 0.10))
        c = mix(t, ramp(t, n2, 0, 0.45, 0.55, 0.75), c, srgb(0.36, 0.30, 0.20))
        return P(t, c, 0.92, normal=SB._bump(t, noise(t, 25.0, 2.0, 0.55, co), 0.5, 0.02)), False, False, None
    if key == "sand":
        w = t.node("ShaderNodeTexWave", Scale=1.8, Distortion=6.0, Vector=co).outputs["Fac"]
        c = mix(t, ramp(t, noise(t, 2.0, 4.0, 0.55, co), 0, 1, 0.4, 0.6), srgb(0.70, 0.60, 0.43), srgb(0.80, 0.71, 0.53))
        return P(t, c, 0.9, normal=SB._bump(t, w, 0.3, 0.02)), False, False, None
    if key == "dock_concrete":
        base = srgb(0.58, 0.57, 0.54)
        n = noise(t, 0.3, 6.0, 0.65, co)
        c = mix(t, ramp(t, n, 0, 1, 0.35, 0.65), tuple(x * 0.72 for x in base), base)
        sep = t.node("ShaderNodeSeparateXYZ", Vector=t.node("ShaderNodeTexCoord").outputs["Generated"])
        # streaks running down + dark and green towards the foot (the dock was under water)
        streak = noise(t, 1.0, 3.0, 0.5, vmul(t, co, (6.0, 6.0, 0.25)))
        c = mix(t, ramp(t, streak, 0, 0.5, 0.55, 0.8), c, srgb(0.33, 0.30, 0.26))
        foot = ramp(t, sep.outputs["Z"], 0.65, 0.0, 0.0, 0.35)
        c = mix(t, foot, c, srgb(0.20, 0.23, 0.17))
        joints = SB._lines(t, 5.0, 5.0, 0.02)
        c = mix(t, joints, c, srgb(0.15, 0.15, 0.14))
        return P(t, c, ramp(t, n, 0.6, 0.9), normal=SB._bump(t, joints, 0.4, 0.01)), False, False, None
    if key == "keel_wood":
        wave = t.node("ShaderNodeTexWave", _wave_type="BANDS", _bands_direction="X", Scale=5.0, Distortion=5.0,
                      Detail=3.0, Vector=co)
        c = mix(t, ramp(t, wave.outputs["Fac"], 0, 1, 0.2, 0.9), srgb(0.30, 0.22, 0.14), srgb(0.45, 0.34, 0.22))
        return P(t, c, 0.85), False, False, None
    if key == "curtain":
        # orange welding curtain: coloured, half see-through, lit from behind it glows a little
        bsdf = P(t, srgb(0.95, 0.42, 0.05), 0.35, Transmission_Weight=0.6, Alpha=0.8)
        return bsdf, False, True, None
    if key == "rust_steel":
        n = noise(t, 1.5, 6.0, 0.6, co)
        c = mix(t, ramp(t, n, 0, 1, 0.45, 0.7), srgb(0.22, 0.22, 0.23), srgb(0.42, 0.24, 0.12))
        return P(t, c, ramp(t, n, 0.45, 0.8), metal=0.6), False, True, None
    if key in ("floor_worn", "floor_worn_green"):
        base = srgb(0.70, 0.71, 0.70) if key == "floor_worn" else srgb(0.42, 0.52, 0.47)
        n = noise(t, 0.6, 4.0, 0.6, co)
        c = mix(t, ramp(t, n, 0, 1), tuple(x * 0.9 for x in base), base)
        # worn paint (concrete shows) where traffic goes: big, soft patches
        wear = ramp(t, noise(t, 0.18, 5.0, 0.7, co), 0, 1, 0.52, 0.66)
        c = mix(t, wear, c, srgb(0.55, 0.54, 0.51))
        # tyre tracks along x (pallet trucks run along the hall)
        sep = t.node("ShaderNodeSeparateXYZ", Vector=co)
        wob = t.node("ShaderNodeMath", _operation="MULTIPLY_ADD", Value=noise(t, 0.08, 2.0, 0.5, co))
        wob.inputs[1].default_value = 1.2
        t.link(sep.outputs["Y"], wob.inputs[2])
        tr = t.node("ShaderNodeMath", _operation="PINGPONG", Value=wob.outputs[0])
        tr.inputs[1].default_value = 1.6
        lane = ramp(t, tr.outputs[0], 1, 0, 0.05, 0.3)
        streaks = ramp(t, noise(t, 3.0, 2.0, 0.5, vmul(t, co, (0.05, 3.0, 1.0))), 0, 1, 0.5, 0.7)
        tm = t.node("ShaderNodeMath", _operation="MULTIPLY", Value=lane)
        t.link(streaks, tm.inputs[1])
        c = mix(t, ramp(t, tm.outputs[0], 0, 0.75, 0.0, 0.6), c, srgb(0.22, 0.22, 0.21))
        # a few oil stains
        v = t.node("ShaderNodeTexVoronoi", Scale=0.35, Randomness=1.0, Vector=co)
        stain = ramp(t, v.outputs["Distance"], 1, 0, 0.05, 0.3)
        c = mix(t, ramp(t, stain, 0, 0.8, 0.0, 1.0), c, srgb(0.14, 0.13, 0.11))
        rough = ramp(t, noise(t, 2.0, 3.0, 0.5, co), 0.18, 0.4)
        rough2 = t.node("ShaderNodeMath", _operation="MULTIPLY_ADD", Value=wear)
        rough2.inputs[1].default_value = 0.35
        t.link(rough, rough2.inputs[2])
        return P(t, c, rough2.outputs[0], Coat_Weight=0.2, Coat_Roughness=0.15), False, False, None
    if key == "hall_light":
        # fix F1: the light lines light the hall (the app's "light" is drawn bright but lights nothing)
        e = SB._emission(t, (1.0, 0.97, 0.92), 6.0)
        return e, False, True, "AUTO"
    if key == "water_dock":
        return P(t, srgb(0.06, 0.10, 0.10), 0.05, Specular_IOR_Level=0.6), False, False, None
    if key == "hull_grey":
        return SB._paint(t, SB._ral("RAL 7001"), 0.45), False, False, None
    if key == "antifoul":
        return SB._paint(t, SB._ral("RAL 3011"), 0.6), False, False, None
    if key == "fence_mesh":
        # a site fence panel: a wire grid drawn as see-through (alpha by the grid)
        g = SB._lines(t, 0.2, 0.0, 0.012, 0.2)
        bsdf = SB._principled(t, (0.62, 0.64, 0.65), 0.35, metal=1.0)
        tr = t.node("ShaderNodeBsdfTransparent")
        m = t.node("ShaderNodeMixShader", Fac=g)
        t.link(tr.outputs[0], m.inputs[1])
        t.link(bsdf, m.inputs[2])
        return m.outputs[0], False, False, None
    if key == "bark":
        return P(t, srgb(0.22, 0.17, 0.12), 0.9), False, True, None
    if key == "leaves":
        n = noise(t, 1.2, 4.0, 0.6, co)
        c = mix(t, ramp(t, n, 0, 1, 0.35, 0.65), srgb(0.10, 0.17, 0.05), srgb(0.22, 0.30, 0.09))
        return P(t, c, 0.8, normal=SB._bump(t, noise(t, 8.0, 3.0, 0.6, co), 0.6, 0.1)), False, True, None
    raise KeyError(key)
