"""1042g · Shared station loft, pressings, glazing and wheel tooling."""
import math

import numpy as np

from . import cab_kit, kit, parts, wheels


def road_wheel(v):
    r, w, b = v.tyre_r, v.tyre_w, v.tyre_w / 2
    n = v.pick(64, 32, 16)
    rim = .2286
    if not v.near:
        return kit.Model([kit.revolve("TYRE", "rubber", [(rim, b), (r-.025, b), (r, b-.025), (r, .025-b), (r-.025, -b), (rim, -b)], n),
                          kit.revolve("ALLOY", "rim", [(0, b), (rim, b), (rim, -b), (0, -b)], n)])
    out = [wheels.tyre(r, w, rim, n, v.close),
           kit.revolve("ALLOY RIM", "rim", [(.201, -b+.02), (.205, b-.009), (.215, b+.001), (rim, b), (rim, -b+.02)], n),
           kit.revolve("BRAKE DISC", "disc", [(0, .029), (.167, .029), (.167, .003), (0, .003)], n),
           kit.revolve("HUB", "rim", [(0, b-.014), (.067, b-.014), (.081, .046), (0, .027)], n)]
    # Forked spokes, machined outer edges and recessed root.
    for sign in (-1, 1):
        outline = [(x, s*sign) for x, s in ((.05, -.018), (.12, -.004), (.215, .035), (.215, .064), (.11, .024), (.05, .02))]
        p = kit.plate("SPOKE", "rim", outline, kit.SIDE, b-.051, b-.011, .003 if v.close else 0)
        out.append(wheels.ring_of(p, 6 if r > .37 else 5, 0))
    if v.close:
        out.append(wheels.ring_of(wheels.nut(.019, .011).moved(t=(0,b-.015,0)), 6 if r > .37 else 5, .046))
        out.append(kit.revolve("CENTRE CAP", "gloss", [(0,b-.010), (.029,b-.010), (.03,b-.015)], 24))
    return kit.Model(out)


class Press(kit.Skin):
    """Keep the original outer normals through every cut and fold."""
    def finish(self, name, M, mat, r=.002, depth=.012, node="body", lift=0., lip=True):
        p = super().finish(name, M, mat, r, depth, node, lift, False)
        if lip and self.lips:
            front = p.V, p.T, p.N
            kit.add_lips(p, r, depth)
            if self.full:
                cab_kit.double(p, *front, r, depth, 2)
                p.panel = True
        return p


def loft(v, d, stations):
    """Each station gives x, crown, belt, half beam and roof half-width.
    At either end pull the corners in plan and tuck the valance under."""
    bottom = .365 if d.pickup else .177

    def point(i, j, k):
        x, h, z, w, top = stations[i]
        t = (0, .54, .87, .975, 1.)[abs(j-4)]
        u = h-z
        # The two nearly coincident rows at the shoulder make a continuous highlight.
        row = [(w-.085, bottom), (w-.046, bottom+.032), (w-.037, bottom+.105),
               (w+.003, bottom+.19), (w-.009, z-.20), (w-.006, z-.096),
               (w+.002, z-.081), (w, z-.062), (w-.020, z-.022),
               (w-.056, z), (w-.062, z+.12*u), (top+.025, min(z+.85*u,h-.042)),
               (top, h-.021), (top-.044, h)]
        y, height = row[k]
        tip = min(1., max(0., 1-(stations[-1][0]-x)/.53))
        tail = min(1., max(0., 1-(x-stations[0][0])/.40))
        if d.pickup and stations[-1][0]<0:
            x += (tail*.046-tip*.034)*t**3
        else:
            x += (tail*(.052 if d.pickup else .128)-tip*.182)*t**3
        if k < 4:
            x += (tail-tip)*(.085, .06, .012, 0)[k]
        if k == len(row)-1:
            height -= .027*t*t
        return x, (1 if j >= 4 else -1)*t*y, height

    V, F, _ = kit.box_cage(len(stations), 9, 14, point)
    s = Press(V, F, solid=v.pick(3, 2, 2), master=3, tol=v.pick(.00035, .0011, .0032), lips=v.close)
    s.full = v.full
    # The loft closes for subdivision. Remove its construction floor so the
    # stamped floor, rails and engine cradle can occupy the opening.
    s.taken.append(kit.cutter(kit.rect(stations[0][0]+.127,-.751,stations[-1][0]-.135,.751,.05),
                              kit.TOP,-.1,bottom+.026)())
    return s


def glass(s, name, outline, frame, span, node="body"):
    cut = kit.cutter(outline, frame, *span)
    s.cut(name, cut, "pane", gap=0, lip=False, lift=-.001, node=node)
    s.cut(name+" SEAL", lambda off: cut(off+.018), "frit", gap=0, lip=False, node=node)


def arches(m, v, d, centres=None):
    s = m.skin
    for x in centres or (0., -d.wheelbase):
        a = np.linspace(0, math.pi, v.pick(41, 28, 17))
        arc = [(x+d.arch*math.cos(t), d.radius+d.arch*math.sin(t)) for t in a]
        outline = [(x+d.arch+.021, 0), *arc, (x-d.arch-.021, 0)]
        cut = kit.both(outline, kit.SIDE, .42, 1.4)
        s.cut("ARCH", cut, "", keep=False, gap=0, lip=False)
        s.cut("ARCH RETURN", lambda off: cut(off+(.032 if d.pickup else .021)),
              "black" if d.pickup else "body", gap=0, r=.0016, lift=.006 if d.pickup else .002)
        if v.near:
            for p in (wheels.fender_liner(x, d.radius, d.arch+.004, .429, .864, 0, 180),
                      kit.plate("WHEELHOUSE WALL", "dark", [(x+d.arch,.32 if d.pickup else .188), *arc, (x-d.arch,.32 if d.pickup else .188)], kit.SIDE, .420, .430)):
                m.parts.extend([p, p.mirrored()])


def doors(m, v, d, openings):
    for sign, side in ((1,"l"), (-1,"r")):
        span = (.60, 1.35) if sign > 0 else (-1.35, -.60)
        for key, (perimeter, window, hinge, grip) in zip("fr", openings):
            node = "door_"+key+side
            m.doors[node] = kit.Door((hinge-(.068 if key=="f" else .082), sign*(d.size.width/2-.024), d.radius+.15), "z", -sign*65.)
            glass(m.skin, "SIDE GLASS", kit.rounded(window, .044, 5), kit.SIDE, span, node)
            if v.near:
                # The outer sash bridges the rubber and the door edge.
                h0 = min(p[1] for p in window)-.026
                h1 = max(p[1] for p in window)+.034
                edge = kit.cutter(kit.rect(-3.0,h0,0.,h1,.008),kit.SIDE,*span)
                outer = kit.cutter(kit.rounded(perimeter,.036,5),kit.SIDE,*span)
                m.skin.cut("SASH",lambda off: edge(off)^outer(off),"gloss",gap=.003,node=node,r=.001,depth=.005)
            m.skin.cut("DOOR", kit.cutter(kit.rounded(perimeter, .036, 5), kit.SIDE, *span), "body", node=node, depth=.007)
            if v.near:
                p, n = m.skin.on((grip[0], sign*2, grip[1]), (0, -sign, 0))
                m.parts.append(kit.rbox("DOOR HANDLE", "body", (.175,.039,.037), p+n*.018, .016, 3, node))
                m.parts.append(kit.rbox("HANDLE POCKET", "black", (.145,.014,.049), p, .006, 2, node))
                if key == "f":
                    z = 1.297 if d.pickup else .994
                    x = hinge-.225
                    p, _ = m.skin.on((x, sign*2, z), (0,-sign,0))
                    m.parts.append(kit.tube("MIRROR FOOT", "black", [p, (x, sign*.958,z+.062)], .026, 10, node))
                    for q in parts.mirror(.162 if d.pickup else .118, .185, .129, "body", v.close):
                        m.parts.append(q.moved(np.diag([1,sign,1]), (x,sign*.918,z+.096), node=node))


def lamps(m, v, look, outline, centre):
    s = m.skin
    span = (.19, 1.4) if look > 0 else (-5., -3.48)
    name = "HEADLAMP" if look > 0 else "TAIL LAMP"
    for sign, side in ((1,"L"),(-1,"R")):
        shape = kit.rounded([(sign*y,z) for y,z in outline], .021, 5)
        s.cut(name+" LENS", kit.cutter(shape, kit.FRONT, *span), "clear" if v.near else "white_lamp" if look > 0 else "lens_red",
              r=.001, depth=.005, gap=.002)
        if v.near:
            m.parts.append(parts.lamp_well(s, name+" HOUSING", shape, look, .091, inset=.003))
        def emit(kind, ps):
            tag = kind+name[:1]+"."+side
            m.parts.extend(parts.tagged(ps, tag, "face"))
            m.lamps.append(parts.lamp_over(tag, kind, ps, (look,0,0), function=("left" if sign > 0 else "right") if kind == "indicator" else ""))
        def strip(kind, coords, mat, radius):
            path = [(sign*y, z) for y,z in coords]
            emit(kind, [parts.light_bar(s, name+" "+kind.upper(), path, radius, .015 if v.near else -.004, mat, look)])
        y,z = centre
        if look > 0:
            c, _ = s.on((2.,sign*y,z), (-1,0,0))
            tag = "low."+side
            m.parts.extend(parts.bowl("PROJECTOR", tag, c-[.045 if v.near else -.006,0,0], .039, .035))
            m.lamps.append(parts.round_lamp(tag, "dipped", c, .039))
            strip("front_position", [(y-.123,z+.043),(y+.075,z+.052),(y+.135,z+.066)], "white_lamp", .009)
        elif y>.75:
            strip("tail", [(y-.042,z-.153),(y-.042,z+.13),(y+.029,z+.13)], "lens_red", .012)
            strip("stop", [(y+.013,z-.149),(y+.013,z+.083)], "lens_red", .014)
        else:
            strip("tail", [(y-.115,z+.025),(y+.086,z+.016),(y+.113,z-.023)], "lens_red", .012)
            strip("stop", [(y-.115,z-.009),(y+.056,z-.016)], "lens_red", .010)
        strip("indicator", [(y+.077,z-.015),(y+.077,z+.024)], "lens_amber", .009)


def nose(m, v, d, grille, inlet, bonnet, pivot):
    s = m.skin
    m.doors["bonnet"] = kit.Door(pivot, "y", 62.)
    s.cut("BONNET", kit.cutter(kit.rounded(bonnet,.048), kit.TOP, pivot[2]-.26, 2.), "body", node="bonnet", depth=.018)
    for name, outline in (("GRILLE",grille), ("INTAKE",inlet)):
        cut = kit.cutter(kit.rounded(outline,.037), kit.FRONT, .3,1.3)
        s.cut(name, cut, "dark", lift=-.036 if v.near else 0., lip=False, gap=0.)
        s.cut(name+" SURROUND", lambda off: cut(off+.014), "gloss", depth=.04, gap=0.)
        if v.near:
            z0, z1 = min(z for y,z in outline), max(z for y,z in outline)
            for z in np.arange(z0+.026, z1-.01, .043):
                half = min(abs(y) for y,_ in outline)-.008
                yz = [(y,z) for y in np.linspace(-half,half,13)]
                m.parts.append(parts.light_bar(s, name+" VANES", yz, .008, .016, "grey"))
    for look, z in ((1,.569 if d.pickup else .449),(-1,.554 if d.pickup else .454)):
        p,n = s.on((2 if look>0 else -5,0,z), (-look,0,0))
        if v.near and (look > 0 or not d.pickup):
            m.parts.extend(parts.number_plate(p, n))
    p,n = s.on((2,0,.945 if d.pickup else .615), (-1,0,0))
    if v.near:
        m.parts.extend(parts.fr_badge(p,n,.068,v.close))


def fittings(m, v, d):
    """Fixed pillars, door linings, stationary pins and spring-assisted hinges."""
    if not v.near:
        return
    s, out, truck = m.skin, m.parts, d.pickup
    z = 1.262 if truck else .968
    low = .507 if truck else .318
    centre = -1.566 if truck else -1.62
    for hand, side in ((1,"l"),(-1,"r")):
        path = [(centre,hand*.790,low-.04),(centre,hand*.811,z-.11),
                (centre-.064,hand*(.767 if truck else .663),z+(.556 if truck else .428))]
        out.append(kit.bar("CENTRE POST","interior",path,kit.rect(-.041,-.028,.041,.028,.012),up=(1,0,0)))
        if not truck:
            xz = [(-3.391,1.455),(-3.22,1.475),(-2.885,1.485),(-2.121,1.492),(-1.688,1.486),(-1.437,1.453)]
            rail = [(x,hand*.556,h-.012) for x,h in xz]
            out.append(kit.bar("ROOF RAIL","rim",rail,kit.rect(-.02,-.016,.02,.016,.011),up=(0,0,1)))
            out.append(kit.tube("ROOF RAIL BASE","black",[(x,y,h-.018) for x,y,h in rail],.017,8))
            out.append(kit.rbox("SILL FINISHER","black",(1.994,.055,.064),(-1.416,hand*.87,.235),.022,2))
        if v.close:
            y = hand*.31
            out.extend(parts.wiper(s,(y-.18,z+.014),(y,z+.111),((y-.276,z+.085),(y+.269,z+.129))))
        for key in ("f","r"):
            name = "door_"+key+side
            pivot = m.doors[name].pivot
            lead = pivot[0]-.029
            end = (centre+.085 if key=="f" else -2.467 if truck else -2.321)
            mid = (lead+end)/2
            y = hand*(.892 if truck else .854)
            h = z-low-.083
            out.append(kit.rbox("DOOR CARD","interior",(lead-end,.061,h),(mid,y,low+h*.5),.03,3,name))
            out.append(kit.rbox("ARM REST","black",((lead-end)*.65,.083,.061),(mid,y-hand*.044,low+h*.51),.019,2,name))
            if not v.full:
                continue
            out.append(kit.rbox("DOOR RELEASE","rim",(.117,.018,.024),(mid+.163,y-hand*.035,low+h*.807),.008,2,name))
            out.append(kit.rbox("POCKET","black",(.421,.065,.114),(mid,y-hand*.043,low+.088),.018,2,name))
            out.append(kit.rbox("LATCH","chassis",(.039,.039,.079),(end+.012,y,low+.296),.006,1,name))
            for u in (-.029,0,.029):
                out.append(kit.rbox("WINDOW KEY","grey",(.021,.028,.009),(mid+.127+u,y-hand*.049,low+h*.51+.034),.003,1,name))
            # The hinge knuckles straddle the moving leaf. Both are concentric
            # with the stationary pin. A detent spring checks door travel.
            for height in (low+.145,low+h-.136):
                x, b, _ = pivot
                a = np.array([x,b,height])
                out.append(kit.tube("HINGE PIN","steel",[a-[0,0,.039],a+[0,0,.039]],.004))
                out.append(kit.revolve("HINGE BUSH","chassis",[(.0045,-.02),(.008,-.02),(.008,.02),(.0045,.02)],
                                       16,"z",node=name,closed=True).moved(t=a))
                for dz in (-.030,.030):
                    out.append(kit.tube("HINGE EAR","chassis",[a+[0,0,dz],[x+.013,y,height+dz]],.005))
                out.append(kit.tube("HINGE LEAF","chassis",[a+[-.008,0,0],[lead-.015,y,height]],.004,8,name))
    if not truck:
        out.append(kit.rbox("HATCH RELEASE","black",(.027,.255,.045),(-3.956,0,.824),.012,2,"gate"))
        out.append(kit.rbox("ROOF SPOILER","body",(.183,1.271,.039),(-3.626,0,1.421),.017,3,"gate"))
        out.append(kit.rbox("HIGH STOP","lens_red",(.018,.402,.017),(-3.718,0,1.415),.006,2,"gate"))
        if v.close:
            p,n = parts.back_line(s,[(y,1.131+.055*y) for y in np.linspace(-.19,.443,11)])
            out.append(kit.tube("HATCH WIPER","black",p+n*.013,.009,8,"gate"))
    if not v.full:
        return
    for name in ("gate","bonnet"):
        x, _, z0 = m.doors[name].pivot
        for sign in (-1,1):
            y = sign*(.623 if name=="gate" else .461)
            out.append(kit.tube("HINGE PIN","steel",[(x,y-.068,z0),(x,y+.068,z0)],.008))
            spring = [(x+.013*math.cos(t),y+.001*t-.034,z0+.013*math.sin(t)) for t in np.linspace(0,22*math.pi,145)]
            out.append(kit.tube("TORSION SPRING","steel",spring,.0022,6))
            for dy in (-.054,.054):
                out.append(kit.revolve("HINGE SLEEVE","chassis",[(.0085,-.011),(.016,-.011),(.016,.011),(.0085,.011)],
                                       12,"y",node=name,closed=True).moved(t=(x,y+dy,z0)))
        lock = ((.724,0,1.034) if truck else (.762,0,.710)) if name=="bonnet" else (
                (-4.362,0,1.237) if truck else (-3.908,0,.642))
        out.append(kit.rbox("LOCK","chassis",(.063,.091,.051),lock,.009,2,name))
