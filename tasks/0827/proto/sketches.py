"""Rough sketches of the parts on the list that were NOT prototyped (for the pick page's pictures only: shapes by eye, no
standard sizes). ~/venv/bin/python tasks/0827/proto/sketches.py <out dir> <n of> <parts>  (a share of the list per process)"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, numpy as np
from mathutils import Vector
from shapes import EYE, Bend, Copies, Plate, Turn, arc, line
from shapes import bar, circle, poly, ring, mesh_of, along, R, T
from kinds import hexagon, nut, Pipe, tooth_outline
STEEL, ZINC, YEL, BLU, GREY, BLK, RED, GRN, ORA, WHT = (.42,.43,.45,.3,1), (.62,.64,.66,.35,1), (.8,.5,.03,.4,0), (.05,.16,.38,.4,0), (.5,.52,.54,.45,0), (.03,.03,.035,.5,0), (.55,.02,.02,.35,0), (.02,.35,.08,.35,0), (.8,.22,.02,.35,0), (.75,.76,.76,.4,0)
box = lambda x, y, z, c=(0, 0, 0), r=.002: Plate(poly(*[(c[0]+a*x/2, c[1]+b*y/2, r) for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))]), c[2], c[2]+z)
cyl = lambda r, z0, z1, m=EYE, ri=0., c=.002: Turn(poly((ri, z0), (r-c, z0), (r, z0+c), (r, z1-c), (r-c, z1), (ri, z1)), sides=64, m=m)
def at(ps, m): return [Copies(ps, [m])]
L = {}
def sk(f): L[f.__name__] = f; return f
@sk
def bolt():
    thr = [Turn(poly((0, .02), *[p for k in range(22) for p in ((.0098, .02+k*.0025), (.0086, .02+k*.0025+.00125))], (.008, .076), (0, .076)), sides=40)]
    return [(ZINC, [Plate(hexagon(.03), 0, .0125), cyl(.018, .0125, .0155), cyl(.01, .0155, .021), *thr, cyl(.018, .046, .049), Plate(hexagon(.03), .049, .067)])]
@sk
def beams():
    ih = lambda h, b, tw, tf, r: poly((-b/2,-h/2),(b/2,-h/2),(b/2,-h/2+tf),(tw/2,-h/2+tf,r),(tw/2,h/2-tf,r),(b/2,h/2-tf),(b/2,h/2),(-b/2,h/2),(-b/2,h/2-tf),(-tw/2,h/2-tf,r),(-tw/2,-h/2+tf,r),(-b/2,-h/2+tf))
    lay = lambda x, z=0: T(x, 0, z) @ R("x", 90)
    sq = lambda a, r: poly((-a,-a,r),(a,-a,r),(a,a,r),(-a,a,r))
    return [(STEEL, at([Plate(ih(.2,.2,.009,.015,.018), 0, .9)], lay(0, .1)) + at([Plate(poly((0,0),(.075,0),(.075,.0115),(.0085,.0115,.011),(.0085,.1885,.011),(.075,.1885),(.075,.2),(0,.2)), 0, .9)], lay(.17)) + at([Plate(poly((0,0),(.1,0),(.1,.01,.006),(.01,.01,.012),(.01,.1,.006),(0,.1)), 0, .9)], lay(.31)) + at([Plate(sq(.06,.012), 0, .9, inner=[sq(.054,.006)])], lay(.51, .06)) + at([Turn(poly((.05,0),(.057,0),(.057,.9),(.05,.9)))], lay(.68, .057)))]
@sk
def fittings():
    out = []
    p = Pipe.parts({"dn": 100, "a": .3, "b": .3, "deg": 90.0})[""]
    fl = [x for x in p["Pipe"][1][5:8]]; tube = lambda a, b: Turn(poly((.0535, a), (.05715, a), (.05715, b), (.0535, b)))
    tee = [*fl, tube(.05, .4), Copies(fl, [T(0, 0, .4) @ R("x", 180)]), Copies([Turn(poly((.0535, .054), (.05715, .054), (.05715, .2), (.0535, .2)))], [T(0, 0, .2) @ R("y", 90)]), Copies(fl, [T(.2, 0, .2) @ R("y", -90)])]
    red = [*fl, Turn(poly((.0535, .05), (.05715, .05), (.034, .16), (.031, .16))), Turn(poly((.031, .158), (.034, .158), (.034, .22), (.031, .22)))]
    return [(WHT, tee + at(red, T(.42)) + at(fl, T(.68)))]
@sk
def ladder():
    rail = [Copies([box(.02, .06, 3.2)], [T(-.23), T(.23)]), Copies([Turn(poly((0, -.23), (.0125, -.23), (.0125, .23), (0, .23)), sides=20, m=R("y", 90))], [T(0, 0, .15 + .28*k) for k in range(11)])]
    cage = [Copies([Turn(poly((.35, 0), (.358, 0), (.358, .05), (.35, .05)), a0=-20, a1=200)], [T(0, .33, z) for z in (1.45, 1.95, 2.45, 2.95)]), Copies([box(.04, .006, 1.6)], [T(.347*math.cos(math.radians(q)), .33+.347*math.sin(math.radians(q)), 1.42) @ R("z", q+90) for q in (10, 50, 90, 130, 170)])]
    return [(YEL, rail + cage)]
@sk
def stairs():
    n, g, h = 8, .24, .19; run, up = n*g, n*h; d = (run, 0, up); a = math.degrees(math.atan2(up, run)); ln = math.hypot(run, up)
    st = [Copies([Plate(poly((0,-.11),(ln+.1,-.11),(ln+.1,.11),(0,.11)), -.005, .005)], [T(0, y, .05) @ R("y", -a) @ R("x", 90) for y in (-.4, .4)])]
    tr = [Copies([box(.25, .79, .03)], [T(.12 + g*k, 0, h*(k+.9)-.05) for k in range(n)])]
    hr = []
    for y in (-.4, .4):
        p = lambda t, z: (run*t+.05, y, up*t+.1+z)
        hr += bar([p(0, 0), p(0, 1.0), p(1, 1.0), p(1, 0)], .021, .1) + bar([p(.5, 0), p(.5, 1.0)], .021) + bar([p(0, .5), p(1, .5)], .015)
    return [(GREY, st + tr), (YEL, hr)]
@sk
def grating():
    return [(ZINC, [Copies([box(.003, .6, .03, r=.0005)], [T(-.4 + .0333*k) for k in range(25)]), Copies([box(.8, .004, .006, (0, 0, .023), r=.0005)], [T(0, -.285 + .0383*k) for k in range(16)]), Copies([box(.806, .004, .03, r=.0005)], [T(0, -.3), T(0, .3)])])]
@sk
def castor():
    w = [Turn(poly((.045, -.016), (.058, -.018, .006), (.0625, -.01, .006), (.0625, .01, .006), (.058, .018, .006), (.045, .016)), sides=64, m=T(.04, 0, .0625) @ R("x", 90))]
    c = [cyl(.047, -.013, .013, T(.04, 0, .0625) @ R("x", 90), .008)]
    fork = [Copies([Plate(poly((-.02, 0, .018), (.022, 0, .018), (.05, .09, .012), (-.045, .09, .012)), -.0015, .0015)], [T(.04, y, .045) @ R("x", 90) for y in (-.026, .026)]), box(.09, .055, .003, (.036, 0, .134)), cyl(.034, .137, .149, T(.0)), Plate(poly((-.05,-.042,.006),(.05,-.042,.006),(.05,.042,.006),(-.05,.042,.006)), .149, .153, holes=[(x, y, .0045) for x in (-.04, .04) for y in (-.03, .03)]), *at([nut(12)], T(.04, -.0275, .0625) @ R("x", 90))]
    return [(BLK, w), (GREY, c), (ZINC, fork)]
@sk
def motor():
    fr = R("y", 90)
    fins = Copies([box(.24, .003, .018, (0, 0, .083), .0005)], [R("x", q) for q in range(20, 341, 11) if abs(q-90) > 14 and q not in ()])
    b = [cyl(.085, -.12, .12, fr), fins, cyl(.1, .12, .15, fr, c=.01), cyl(.1, -.15, -.12, fr, c=.01), cyl(.045, .15, .165, fr), cyl(.101, -.225, -.15, fr, c=.018), box(.11, .1, .05, (.02, 0, .095), .008), Copies([box(.05, .03, .02, r=.004), Plate(poly((-.02,.02),(.02,.02),(.02,.09),(-.02,.05)), -.008, .008, m=T(0,0,0) @ R("y", 90))], [T(x, y, -.112) for x in (-.07, .08) for y in (-.075, .075)])]
    return [(BLU, b), (STEEL, [cyl(.019, .16, .24, fr), box(.05, .008, .006, (.21, 0, .017), .001)])]
@sk
def bearing():
    balls = [Turn([line((0, -.0085), (.0, -.0085001)), arc((0, 0), .0085, -90, 90), line((0, .0085), (0, -.0085))], sides=24, m=m) for m in ring(9, .0325)]
    f = T(0, 0, .0325) @ R("x", 90)
    brg = [Turn(poly((.02, -.0115), (.0275, -.0115), (.0275, -.004), (.0255, 0), (.0275, .004), (.0275, .0115), (.02, .0115)), sides=72), Turn(poly((.0375, -.0115), (.045, -.0115), (.045, .0115), (.0375, .0115), (.0375, .004), (.0395, 0), (.0375, -.004)), sides=72), *balls]
    hs = [Plate([line((-.09, 0), (.09, 0)), line((.09, 0), (.09, .018)), line((.09, .018), (.055, .02)), line((.055, .02), (.05, .05)), arc((0, .05), .05, 0, 180), line((-.05, .05), (-.055, .02)), line((-.055, .02), (-.09, .018)), line((-.09, .018), (-.09, 0))], -.018, .018, holes=[(0, .05, .032)], m=R("x", 90))]
    ins = [Turn(poly((.0175, -.022), (.023, -.022), (.023, .022), (.0175, .022)), sides=64, m=T(0, 0, .05) @ R("x", 90)), Turn(poly((.024, -.008), (.032, -.008), (.032, .008), (.024, .008)), sides=64, m=T(0, 0, .05) @ R("x", 90))]
    return [(STEEL, at(brg, T(-.16, 0, .045) @ R("z", 18) @ R("x", 90)) + ins), (GRN, hs)]
def _loop(C, r1, r2, n, pitch):
    b = math.asin((r2-r1)/C); lt = math.sqrt(C*C-(r2-r1)**2); a1, a2 = math.pi - 2*b, math.pi + 2*b; tot = 2*lt + r1*a1 + r2*a2; out = []
    for k in range(n):
        s = tot*k/n
        if s < r2*a2: q = -math.pi/2 - b + s/r2; out.append(((C + r2*math.cos(q), r2*math.sin(q)), q + math.pi/2)); continue
        s -= r2*a2; q = math.pi/2 + b; t = np.array((-math.cos(b), -math.sin(b))) if r2 > r1 else np.array((-1., 0))
        if s < lt: p = np.array((C + r2*math.cos(q), r2*math.sin(q))) + t*s; out.append((tuple(p), math.atan2(t[1], t[0]))); continue
        s -= lt
        if s < r1*a1: w = q + s/r1; out.append(((r1*math.cos(w), r1*math.sin(w)), w + math.pi/2)); continue
        s -= r1*a1; w = -math.pi/2 - b; t = np.array((math.cos(b), -math.sin(b))); p = np.array((r1*math.cos(w), r1*math.sin(w))) + t*s; out.append((tuple(p), math.atan2(t[1], t[0])))
    return out, tot
def _sprocket(z, p, w):
    r = p/2/math.sin(math.pi/z); s = []
    for k in range(z):
        a = 2*math.pi*k/z; g = math.pi/z; P = lambda q, t: (q*math.cos(t), q*math.sin(t))
        s += [P(r-.32*p, a-.32*g), P(r-.32*p, a+.32*g), P(r+.28*p, a+.8*g), P(r+.28*p, a+1.2*g)]
    return Plate(poly(*s), -w/2, w/2, holes=[(0, 0, .3*r)]), r
@sk
def chain():
    p = .0254; s1, r1 = _sprocket(17, p, .014); s2, r2 = _sprocket(38, p, .014); C = .36
    _l, tot = _loop(C, r1, r2, 10, p); n = 2*round(tot/p/2); pts, _t = _loop(C, r1, r2, n, p); up = R("x", 90) ; lk = []
    pl = lambda q: Plate([arc((0, 0), .0115, 90, 270), line((0, -.0115), (p, -.0115)), arc((p, 0), .0115, -90, 90), line((p, .0115), (0, .0115))], q, q+.0025)
    for k, (c, _a) in enumerate(pts):
        d = pts[(k+1) % n][0]; a = math.degrees(math.atan2(d[1]-c[1], d[0]-c[0])); o = .0115 if k % 2 else .0085
        lk.append(Copies([pl(o), pl(-o-.0025), cyl(.0075, -.0085, .0085, c=.0005), cyl(.004, -.016, .016, c=.0005)], [T(c[0], c[1]) @ R("z", a)]))
    return [(STEEL, at([s1, *at([s2], T(C))], up)), (ZINC, at(lk, up))]
@sk
def belt():
    C, r1, r2 = .42, .06, .14; pts, _t = _loop(C, r1+.012, r2+.012, 240, 0); up = R("x", 90)
    P = np.array([p for p, _a in pts]); nrm = np.array([(math.sin(a), -math.cos(a)) for _p, a in pts])
    outer = [line(a, b) for a, b in zip(P + nrm*.004, np.roll(P + nrm*.004, -1, 0))]; inner = [line(a, b) for a, b in zip(P - nrm*.007, np.roll(P - nrm*.007, -1, 0))]
    pul = lambda r: [Turn(poly((.02, -.034), (r+.014, -.034), *[q for k in (-1, 0, 1) for q in ((r+.014, k*.02-.007), (r, k*.02-.004), (r, k*.02+.004), (r+.014, k*.02+.007))], (r+.014, .034), (.02, .034)), sides=96)]
    return [(GREY, at(pul(r1) + at(pul(r2), T(C)), up)), (BLK, at([Copies([Plate(outer, -.006, .006, inner=[inner])], [T(0, 0, z) for z in (-.02, 0, .02)])], up))]
@sk
def cylinder():
    f = R("y", 90); eye = lambda x: [Plate(circle(.045), -.022, .022, holes=[(0, 0, .02)], m=T(x) @ R("x", 90))]
    return [(BLU, [cyl(.05, 0, .55, f, c=.004), cyl(.058, .5, .57, f, c=.006), *eye(-.04), Copies([cyl(.014, .045, .075), cyl(.009, .07, .085)], [T(.05), T(.5)])]), (ZINC, [cyl(.028, .57, .86, f)]), (BLU, eye(.9))]
@sk
def valve():
    fl = Pipe.parts({"dn": 80, "a": .3, "b": .3, "deg": 90.0})[""]["Pipe"][1][5:8]
    body = [Copies(fl, [T(-.14) @ R("y", 90), T(.14) @ R("y", -90)]), cyl(.052, -.1, .1, R("y", 90), .04), cyl(.068, -.07, .13), cyl(.085, .13, .15, c=.004), cyl(.085, .152, .172, c=.004), cyl(.04, .172, .25), Copies([nut(12)], [m @ T(0, 0, .172) for m in ring(8, .072)])]
    wheel = [Turn([arc((.1, .33), .009, 0, 360)], sides=64), cyl(.02, .315, .345), Copies([cyl(.007, .015, .095, R("y", 90))], [T(0, 0, .33) @ R("z", 60*k) for k in range(5)] )]
    return [(BLU, body), (STEEL, [cyl(.01, .2, .4)]), (RED, wheel)]
@sk
def tray():
    lay = [box(1.6, .3, .0015, r=.0002), Copies([box(1.6, .0015, .06, r=.0002)], [T(0, -.15), T(0, .15)])]
    cb = [Copies([Turn(poly((0, -.8), (r, -.8), (r, .8), (0, .8)), sides=24, m=T(0, y, r+.002) @ R("y", 90))], [EYE]) for r, y in ((.016, -.1), (.011, -.065), (.02, -.02), (.009, .02))]
    br = [Copies([box(.04, .36, .006, (0, 0, -.007)), box(.04, .006, .22, (0, .19, -.16))], [T(-.5), T(.5)])]
    return [(ZINC, lay + br), (BLK, cb[:3]), (ORA, cb[3:])]
@sk
def fence():
    post = Copies([box(.05, .05, 2.0), box(.12, .1, .008)], [T(x) for x in (0, 1.2, 2.2, 3.4)])
    mesh = lambda x0, w: [Copies([box(.004, .004, 1.7, r=.0005)], [T(x0+.05+.05*k, 0, .2) for k in range(int((w-.06)/.05))]), Copies([box(w-.06, .004, .004, r=.0005)], [T(x0+w/2, 0, .2+.1*k) for k in range(18)])]
    door = [Copies([box(.03, .03, 1.75)], [T(1.26, 0, .18), T(2.14, 0, .18)]), Copies([box(.88, .03, .03)], [T(1.7, 0, .18), T(1.7, 0, 1.9)])]
    return [(YEL, [post, *door]), (BLK, mesh(0, 1.2) + mesh(1.27, .87) + mesh(2.2, 1.2)), (RED, [box(.07, .05, .16, (2.1, -.03, 1.05))])]
@sk
def cabinet():
    return [(WHT, [box(.8, .5, 1.9, (0, 0, .1), .006), Copies([box(.385, .02, 1.84, (0, -.262, .13), .004)], [T(-.196), T(.196)])]), (BLK, [box(.78, .48, .1), box(.022, .02, .16, (.03, -.28, 1.0), .004), Copies([box(.16, .006, .16, (0, -.272, .35))], [T(-.2), T(.2)])]), (RED, [cyl(.02, 0, .03, T(-.2, -.272, 1.5) @ R("x", 90))]), (GRN, [cyl(.016, 0, .012, T(-.12, -.272, 1.5) @ R("x", 90))])]
@sk
def lamp():
    return [(BLK, [cyl(.04, 0, .012, c=.003), cyl(.035, .15, .175, c=.003), cyl(.036, .343, .355, c=.005)]), (ZINC, [cyl(.0125, .012, .155)]), (BLU, [cyl(.035, .176, .216)]), (GRN, [cyl(.035, .218, .258)]), (ORA, [cyl(.035, .26, .3)]), (RED, [cyl(.035, .302, .342)])]
@sk
def buttons():
    f = lambda x: T(x, 0, .05); es = [Turn(poly((0, .012), (.014, .012), (.014, .018), (.02, .022, .004), (.02, .034, .006), (0, .036)), sides=48, m=f(.0))]
    return [(YEL, [box(.075, .075, .05, r=.006)]), (RED, es), (GREY, [box(.2, .075, .05, (.17, 0, 0), .006)]), (ZINC, [Copies([cyl(.0145, 0, .004, c=.001)], [f(.105), f(.15), f(.195), f(.24)])]), (GRN, [cyl(.011, .004, .008, f(.105))]), (RED, [cyl(.011, .004, .008, f(.15))]), (WHT, [cyl(.011, .004, .012, f(.195), c=.004)]), (BLK, [cyl(.011, .004, .01, f(.24)), box(.022, .006, .012, (.24, 0, .058))])]
@sk
def handles():
    hw = [Turn([arc((.08, .03), .009, 0, 360)], sides=72), cyl(.02, 0, .04, c=.004), Copies([cyl(.006, .015, .076, T(0, 0, .025) @ R("y", 86))], [R("z", 120*k) for k in range(3)]), cyl(.006, .03, .045, T(.08)), Turn(poly((0, .045), (.008, .045, .002), (.011, .075, .006), (.007, .1, .004), (0, .1)), sides=32, m=T(.08))]
    star = [Plate(poly(*[(q*math.cos(a), q*math.sin(a), .006) for k in range(5) for q, a in ((.03, k*2*math.pi/5), (.02, (k+.5)*2*math.pi/5))]), .012, .03), cyl(.011, 0, .013)]
    return [(BLK, hw + bar([(.17, -.06, 0), (.17, -.06, .045), (.17, .06, .045), (.17, .06, 0)], .008, .02) + at(star, T(.26)))]
@sk
def foot():
    return [(BLK, [Turn(poly((0, 0), (.04, 0), (.04, .006), (.018, .02, .006), (.012, .026), (0, .026)), sides=64)]), (ZINC, [Turn(poly((0, .02), *[p for k in range(30) for p in ((.008, .03+k*.003), (.0068, .0315+k*.003))], (.006, .122), (0, .122)), sides=32), nut(16, .075)])]
@sk
def bollard():
    b = [box(.9, .42, .03, r=.02), Copies([Turn(poly((0, .03), (.12, .03), (.12, .42, .0), (.15, .45, .01), (.15, .49, .015), (0, .5)), sides=72)], [T(-.27), T(.27)])]
    cl = at([box(.14, .09, .02, r=.01), Copies([cyl(.02, .02, .08)], [T(-.035), T(.035)]), *bar([(-.17, 0, .11), (-.06, 0, .085), (.06, 0, .085), (.17, 0, .11)], .019, .05)], T(.75, -.1))
    return [(BLK, b), (ZINC, cl)]
if __name__ == "__main__":
    out, i0, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); only = sys.argv[4].split(",") if len(sys.argv) > 4 else None; os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True); import addon_utils; addon_utils.enable("cycles", default_set=True); sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 14, True, 5; sc.render.threads_mode = "FIXED"; sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = 480, 360; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.6, .62, .65, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .6
    def mat(c):
        m = bpy.data.materials.new("m"); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value = (*c[:3], 1); p.inputs["Roughness"].default_value = c[3]; p.inputs["Metallic"].default_value = c[4]; return m
    bpy.ops.mesh.primitive_plane_add(size=200); fl = bpy.context.object; fl.data.materials.append(mat((.42, .43, .44, .55, 0)))
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60; cam.data.clip_start = .001
    LI = [bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA")) for _ in range(3)]
    for l in LI: sc.collection.objects.link(l)
    aim = lambda o, t: setattr(o, "rotation_euler", (t - o.location).to_track_quat("-Z", "Y").to_euler())
    for k in ([x for x in L if x in only] if only else list(L))[i0::n]:
        obs, P = [], []
        try: res = L[k]()
        except Exception as e:
            import traceback; print("FAILED", k, repr(e)); traceback.print_exc(limit=-2); continue
        for c, ps in res:
            v, nn, t = mesh_of(ps)[:3]; me = bpy.data.meshes.new(k); me.from_pydata(v.tolist(), [], t.tolist()); me.normals_split_custom_set_from_vertices(nn.tolist()); me.materials.append(mat(c))
            o = bpy.data.objects.new(k, me); sc.collection.objects.link(o); obs.append(o); P.append(v)
        P = np.vstack(P); lo, hi = Vector(P.min(0)), Vector(P.max(0)); mid, size = (lo + hi)/2, (hi - lo).length; fl.location.z = lo.z
        cam.location = mid + Vector({"stairs": (-.9, -.75, .6), "ladder": (.8, -1, .25), "tray": (.6, -1, .75)}.get(k, (.55, -1, .5))).normalized()*size*{"ladder": 2.6, "fence": 2.2, "cabinet": 2.6, "lamp": 2.6, "stairs": 2.4}.get(k, 2.0); aim(cam, mid); cam.data.clip_end = 500
        for l, (vv, e, sz) in zip(LI, (((-.9, -.8, 1.3), 34, .9), ((1.3, -.3, .7), 12, 1.2), ((.3, 1.2, 1.0), 26, .7))): l.location = mid + Vector(vv)*size*1.5; aim(l, mid); l.data.energy = e*size*size; l.data.size = sz*size
        sc.render.filepath = os.path.join(out, k + ".png"); bpy.ops.render.render(write_still=True)
        for o in obs: bpy.data.objects.remove(o)
