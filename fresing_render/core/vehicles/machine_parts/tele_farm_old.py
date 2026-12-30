"""An old farm telehandler, about 1985 – 95 (task 0891d): the boom's pin high at the back between two tall plates, the boom coming down past the cab, a square cab of folded sheet with flat
panes under a white roof, a plain box with slits over the engine, a tall exhaust, steel mudguards in the machine's colour, pale wheels. Numbers: ``tasks/0891/REF-telehandlers.md``."""
from __future__ import annotations

from . import tele_small as S
from ._kit import Body, Place, np
from ._lift import BOTH, SIDE, TOP, badge, drawn, prism, cross, rbox, revolve, rod, slab, soft, solid, tagged, tube, turned, vents  # noqa: F401
from .tele_small import BODY, Cabin, Fit, smooth


def fit(v):
    return Fit(v, 2.54, .617, -3.45, 2.62)


def ys(v):
    """Where the tower's plates end beside the boom: left, right."""
    s = v.arm_wide / 2 + .040 + .030
    return v.arm[1] + s, v.arm[1] - s


TOWER = [(.40, .46), (.45, .72), (.38, .90), (-.70, .98), (-1.75, 1.16), (-2.12, 1.40), (-2.76, 2.10), (-2.90, 2.185), (-3.06, 2.185), (-3.18, 2.06), (-3.26, 1.30), (-3.26, .60), (-2.86, .54), (-.60, .46)]


@drawn("body", limits=S.MOST["body"])
def farm_old(m, v):
    """The tower, the weight, the engine's box, tank and steps, four mudguards."""
    q, w, (hx, hy, hz) = fit(v), v.width / 2, v.arm
    (yl, yr), R = ys(v), v.tyre_r
    S.frame(m, v, q(TOWER), [.08, .10, .10, .5, .4, .4, .12, .06, .06, .10, .2, .04, .1, .2], belly=(q.x(.36), q.x(-3.10), q.z(.48), q.z(.70)), t=.030, gap=.040, tubes=((q.x(.38), q.z(.68), .045), (q.x(-3.06), q.z(1.25), .050)))
    if m.near:                                                           # ---- the plate that closes it behind, under the boom's end; a stiffener on each side
        m.add(slab("TOWER BACK", "body", np.array([(q.x(-3.225), q.z(.70)), (q.x(-3.200), q.z(.70)), (q.x(-3.160), q.z(1.52)), (q.x(-3.185), q.z(1.52))]), SIDE, yr + .028, yl - .028, .003))
        rib = q([(-2.90, 1.02), (-2.96, 1.02), (-3.010, 1.86), (-2.950, 1.86)])
        m.add(slab("TOWER RIB", "body", soft(rib, .01), SIDE, yl - .004, yl + .035, .004), slab("TOWER RIB", "body", soft(rib, .01), SIDE, yr - .035, yr + .004, .004))
    # ---- the weight: a plain casting with sloped corners
    back = q([(-3.150, .56), (-3.150, 1.10), (-3.360, 1.10), (-3.450, 1.00), (-3.450, .68), (-3.360, .56)])
    plan = [(q.x(-3.1), w - .22), (q.x(-3.30), w - .22), (q.x(-3.46), w - .40), (q.x(-3.46), -w + .40), (q.x(-3.30), -w + .22), (q.x(-3.1), -w + .22)]
    S._box(m, "COUNTERWEIGHT", "body", [(smooth(back, [.01, .03, .08, .08, .08, .05], .035), SIDE, -3, 3, 0), (smooth(plan, [.01, .10, .10, .10, .10, .01], .04), TOP, 0, 4, 0)], .022)
    S.tail_lamps(m, (q.x(-3.452), w - .56, q.z(.90)), w=.24, h=.10)
    # ---- the engine: a folded box, higher at the back, a tub in grey under it
    hood = q([(-.74, .76), (-.70, 1.20), (-.77, 1.26), (-1.78, 1.455), (-1.90, 1.40), (-1.90, .76)])
    sec = [(yr - .002, q.z(.7)), (yr - .002, q.z(1.52)), (-w + .30, q.z(1.52)), (-w + .115, q.z(1.35)), (-w + .100, q.z(.7))]
    S._box(m, "ENGINE HOOD", "body", [(smooth(hood, [.02, .04, .05, .05, .04, .02], .03), SIDE, -3, 3, 0), (smooth(sec, [.002, .002, .06, .06, .01], .03), S.FRONT, -9, 3, 0)], .018)
    tub = q([(-.80, .47), (-.775, .752), (-1.86, .752), (-1.83, .47)])
    S._box(m, "OIL TANK", "greypaint", [(smooth(tub, [.03, .01, .01, .03], .02), SIDE, -w + .13, yr + .003, .014)], .014)
    if m.near:
        for x in (-1.02, -1.38):
            m.add(vents((q.x(x), -w + .099, q.z(1.03)), (0, -1, .02), (1, 0, 0), .28, .26, 8))
        m.add(vents((q.x(-.716), (yr - w + .16) / 2, q.z(1.00)), (1, 0, .06), (0, 1, 0), .44, .30, 9))
        for x in (-.90, -1.70):                                          # rubber latches
            m.add(rbox("HOOD LATCH", "rubber", (.030, .016, .110), (q.x(x), -w + .096, q.z(.80)), .005, 2 if m.close else 1), rbox("HOOD LATCH", "zinc", (.042, .012, .018), (q.x(x), -w + .094, q.z(.86)), .003, 1))
        # ---- the intake with its bowl
        x, y, z = q.x(-1.08), yr - .20, q.z(1.31)
        m.add(tube("INTAKE", "blackpaint", [(x, y, z - .06), (x, y, z + .17)], .034, 20 if m.close else 10), revolve("PRE CLEANER", "black", [(0, .30), (.040, .295), (.070, .275), (.078, .235), (.078, .185), (.066, .165), (.036, .160), (0, .160)], 32 if m.close else 14, "z").moved(t=(x, y, z)))
        m.add(turned("TANK CAP", "zinc", [(0, .030), (.034, .030), (.040, .024), (.040, -.02), (0, -.02)], 24).moved(np.array([[1.0, 0, 0], [0, -1.0, 0], [0, 0, -1.0]]), (q.x(-1.62), -w + .131, q.z(.66))))
    # ---- left: the fuel tank and the steps
    tank = q([(-.86, .50), (-.86, .985), (-1.16, .985), (-1.16, .50)])
    tank2 = q([(-1.62, .50), (-1.62, .985), (-1.96, .985), (-1.90, .50)])
    for o in (tank, tank2):
        S._box(m, "TANK", "greypaint", [(smooth(o, [.04, .01, .01, .04], .035), SIDE, yl + .003, w - .12, .014)], .014)
    if m.near:
        for z, d in ((.44, .02), (.74, .05)):
            m.add(rbox("STEP", "steel", (abs(q.x(-1.62) - q.x(-1.16)) + (.0 if z < .5 else .02), .15, .026), ((q.x(-1.16) + q.x(-1.62)) / 2, w - .125 - d, q.z(z)), .005, 1))
        for x in (-1.185, -1.595):
            m.add(rbox("STEP RAIL", "blackpaint", (.014, .10, abs(q.z(.95) - q.z(.42))), (q.x(x), w - .155, (q.z(.95) + q.z(.42)) / 2), .003, 1))
        m.add(turned("TANK CAP", "zinc", [(0, .030), (.036, .030), (.042, .024), (.042, -.02), (0, -.02)], 24).moved(t=(q.x(-1.77), w - .122, q.z(.80))))
    # ---- the mudguards: bent sheet in the machine's colour
    for x, a, b in ((0, 42, 150), (-v.wheelbase, 40, 150)):
        ww = v.tyre_w
        inner = ((100, [(x - .08, yl - .014, q.z(.90) if x > -.1 else 2 * R + .02), (x - .08, yl + .03, 2 * R + .045)]),)
        S.fender(m, x, R, a, b, w - ww - .03, w - .004, .080, "body", stays=inner)
        S.fender(m, x, R, a, b, -w + ww + .03, -w + .004, .080, "body", stays=((100, [(x - .08, yr + .014, inner[0][1][0][2]), (x - .08, yr - .03, 2 * R + .045)]),))
    S.axles(m, v)
    lamps(m, v, q.x(.20), w - .20, 2 * R + .24, (q.x(.20), yl - .012, q.z(.86)), (q.x(.20), yr + .012, q.z(.86)))
    if m.near:
        badge(m, (q.x(-3.448), 0, q.z(.86)), (-1, 0, 0), .07)
        m.add(tube("TOW PIN", "zinc", [(q.x(-3.51), 0, q.z(.58)), (q.x(-3.51), 0, q.z(.82))], .020, 14), *(slab("TOW EYE", "blackpaint", S.rounded([(q.x(-3.38), -.08), (q.x(-3.58), -.08), (q.x(-3.58), .08), (q.x(-3.38), .08)], .04, 4), TOP, z, z + .020, .003) for z in (q.z(.61), q.z(.74))))


def lamps(m, v, x, y, z, left, right):
    """Round head lamps in black bowls on straight brackets, a square indicator beside each; a mirror on the right one."""
    for s, t, foot in ((1, "L", left), (-1, "R", right)):
        r = .075
        n = 40 if m.close else 18 if m.near else 7
        m.add(revolve("HEAD LAMP", "black", [(0, -.105), (r * .45, -.098), (r * .82, -.070), (r * 1.02, -.030), (r * 1.06, 0), (r * .98, .004), (r * .92, -.004), (0, -.004)], n, "x").moved(t=(x, s * y, z)),
              tagged(revolve("HEAD LAMP GLASS", "lens_glass", [(0, .012), (r * .5, .010), (r * .90, .001), (r * .90, -.003), (0, -.003)], n, "x").moved(t=(x, s * y, z)), f"dipped.{t}", "face"))
        m.lamps.append(S.Lamp(f"dipped.{t}", "dipped", (x + .012, s * y, z), (1.0, 0, -.04), 2 * r, 2 * r))
        yy = s * (y + .135)
        m.add(rbox("FRONT INDICATOR", "black", (.045, .080, .080), (x - .035, yy, z), .008 if m.near else 0, 2 if m.close else 1 if m.near else 0), tagged(rbox("FRONT INDICATOR", "lens_amber", (.020, .070, .070), (x - .012, yy, z), .006 if m.near else 0, 2 if m.close else 1 if m.near else 0), f"turn.{t}", "face"))
        m.lamps.append(S.Lamp(f"turn.{t}", "indicator", (x - .001, yy, z), (1.0, 0, 0), .07, .07, function="left" if s > 0 else "right"))
        up = [foot, (foot[0], foot[1] + s * .03, z - .16), (x - .05, s * (y - .02), z - .14), (x - .05, s * (y + .135), z - .14)]
        m.add(tube("LAMP ARM", "blackpaint", S.bent(up, .05, 6) if m.near else [up[0], up[1], up[2]], .017, 14 if m.close else 8 if m.near else 4))
        if m.near:
            m.add(tube("LAMP FOOT", "blackpaint", [(x - .05, s * y, z - .15), (x - .05, s * y, z - .05)], .012, 10), tube("LAMP FOOT", "blackpaint", [(x - .05, yy - s * .006, z - .145), (x - .045, yy - s * .006, z - .03)], .009, 8))
    S.mirror(m, (x - .115, -y - .02, z + .42), (-1, .14, 0), .16, .26, [(x - .06, -y - .02, z - .14), (x - .06, -y - .02, z + .42), (x - .095, -y - .02, z + .42)])


def cabin(v) -> Cabin:
    q = fit(v)
    return Cabin(
        line=q([(-.655, .995), (-.640, 1.36), (-.860, 2.500), (-.900, 2.560), (-2.030, 2.560), (-2.075, 2.510), (-2.095, 1.60), (-2.020, .995)]),
        r=(.03, .06, .05, .04, .04, .05, .1, .03), y0=ys(v)[0] + .016, y1=v.width / 2 - .115, z0=q.z(1.3), lean=.020, rim=.048, mat="body", door_mat="body", even=.03,
        door=(q([(-.725, 1.045), (-.715, 1.36), (-.925, 2.470), (-1.555, 2.470), (-1.555, 1.045)]), [.03, .06, .03, .03, .03]),
        glass=((q([(-.785, 1.520), (-.965, 2.415), (-1.500, 2.415), (-1.500, 1.520)]), [.03, .03, .03, .03]),),
        quarter=((q([(-1.625, 2.470), (-2.010, 2.470), (-2.030, 1.520), (-1.625, 1.520)]), [.03, .03, .03, .03]),),
        wind=(q(((-.662, 1.45),))[0], q(((-.852, 2.46),))[0]), rear=(q(((-2.096, 1.56),))[0], q(((-2.078, 2.47),))[0]),
        right=(q([(-.750, 1.520), (-.925, 2.440), (-1.985, 2.440), (-2.005, 1.520)]), [.03, .03, .03, .03]),
        hinge=q.x(-1.590), handle=(q.x(-.850), q.z(1.42)))


@drawn("cab", limits=S.MOST["cab"])
def cab(m, v):
    """A square cab of folded sheet, its panes flat with narrow rounds, a white roof that stands over all round."""
    q, c = fit(v), cabin(v)
    S.cab(m, v, c)
    z = q.z(2.56)
    roof = smooth([(q.x(-.79), z - .022), (q.x(-.80), z + .018), (q.x(-.95), z + .052), (q.x(-2.00), z + .052), (q.x(-2.155), z + .018), (q.x(-2.165), z - .022)], [.006, .02, .10, .10, .02, .006], .03)
    S._box(m, "ROOF", "white", [(roof, SIDE, c.y0 - .035, c.wall(z) + .035, .020)], .016)
    S.driver(m, c, (q.x(-.72), q.x(-1.98), q.z(1.02)), (q.x(-1.62), q.z(1.32)), (q.x(-1.10), q.z(1.80)),
             (q([(-.71, 1.10), (-.73, 1.46), (-.90, 1.50), (-.96, 1.44), (-.92, 1.10)]), [.03, .04, .03, .04, .03]), .98)
    if m.near:
        x, zz, y = q.x(-.70), q.z(2.02), c.wall(q.z(2.02))
        S.mirror(m, (x, y + .19, zz), (-1, -.25, 0), .17, .28, [(q.x(-.90), y - .012, zz + .02), (x + .02, y + .10, zz + .02), (x + .006, y + .19, zz)])
        yy = c.wall(q.z(1.8))
        m.add(tube("GRIP", "blackpaint", S.bent([(q.x(-1.592), yy - .006, q.z(1.86)), (q.x(-1.592), yy + .055, q.z(1.84)), (q.x(-1.592), yy + .055, q.z(1.46)), (q.x(-1.592), yy - .002, q.z(1.44))], .035), .011, 12 if m.close else 7))
        m.add([rbox("RAIN RAIL", "body", (abs(q.x(-1.62) - q.x(-.90)), .016, .014), ((q.x(-1.62) + q.x(-.90)) / 2, c.wall(q.z(2.505)) + .006, q.z(2.505)), .003, 1)])


def mounts(v):
    c = cabin(v)
    return S.mounts_of(c.line, c.y0, c.y1, c.lean, c.z0, v.top)


MODULES = (Body("tele_farm_old", "High pin on a tower of plates", farm_old, asks=(*BODY, "lifts"), budget=S.MOST["body"]), Place("tele_old_cab", "Old square cab", cab, asks=(*BODY, "doors"), budget=S.MOST["cab"], mounts=mounts, gives=("roof", "door")))
