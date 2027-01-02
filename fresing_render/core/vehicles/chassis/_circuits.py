"""Frame-mounted services at Full. Keep the two moving tails on each
wheel end in axle_services. Everything here ends at a fixed socket.
"""
from .. import frame_room as room, lines
from ..kit import tube
from . import _steel as S
from ._steel import rbox


def feed_side(info):
    return -1 if info["compressor"][1] < 0 else 1


def station(info, x):
    # Stay off the webs of ties and their bolted end plates.
    for step in range(32):
        for u in (x+step*.01, x-step*.01):
            if all(not (lo[0]-.026 < u < hi[0]+.026)
                   for name,lo,hi in info["boxes"] if name in ("deep","open","tube","bearing")):
                return u
    raise ValueError("No free web for a service fitting.")


def network(v):
    info, net = v.installation, lines.Network()
    rear = -v.length+.16
    for s, side, run in zip((1,-1), ("left","right"), info["runs"]):
        def tap(x, y):
            return x, s*y, room.at(run, x)

        packs = [(name,key,kind,x,z) for name,key,kind,x,sign,z in info["outlets"] if sign==s]
        for name,x,sign,n in info["taps"]:
            if sign == s and name == "gas":
                packs.append(("gas","regulator","gas",x-.145,-.143))
        lanes = {}
        for name,key,kind,x,z in packs:
            if kind == "24 V":
                continue
            group = (kind, key.split()[-1] in ("off","hot","purge"))
            lanes.setdefault(group, .335-.021*len(lanes))
        for (kind,back), y in lanes.items():
            label = side+" "+kind+(" return" if back else " supply")
            net.connect(label,kind,.016,.030,"rear manifold","engine distribution",
                        [(x,s*y,z) for x,z in run], "POWER FEED",
                        {"high voltage":"orange_plate","gas":"steel"}.get(kind,"black"))
        for k,(name,key,kind,x,z) in enumerate(packs):
            u = station(info,x)
            y = lanes.get((kind,key.split()[-1] in ("off","hot","purge")), .378)
            # Union on the inner end of the sender fitting. A short
            # offset along the web clears a neighbouring crossmember.
            label = f"{side} pack {k} {key}"
            net.connect(label,kind,.011,.012,side+" "+kind,name+" union",
                        [tap(u,y),(u,s*.406,z)],"PACK BRANCH",
                        "orange_plate" if kind=="high voltage" else "black")
            if abs(u-x) > .001:
                net.connect(label+" offset",kind,.011,.012,name+" union",name+" sender fitting",
                            [(u,s*.437,z),(x,s*.437,z)],"PACK OFFSET")
        for circuit, kind, y, d, material in (
                ("supply", "brake air", .357, .014, "rubber"),
                ("loom", "24 V", .378, .016, "black"),
                ("charge", "brake air", .397, .012, "steel")):
            net.connect(side+" "+circuit, kind, d, .030, "rear manifold", "front valve block",
                        [(x, s*y, z) for x,z in run], "FRAME LOOM" if kind=="24 V" else "AIR MAIN", material)
        for i,(x, steer, spring, final) in enumerate(info["axles"], 1):
            for dx, name, kind, y, diameter, end in (
                    (-.125,"branch","brake air",.357,.012,"brake valve"),
                    (.135,"pickup","sensor",.378,.008,"ABS socket")):
                # The last 8 mm is the through-web union, part of the valve.
                u = x+dx
                net.connect(f"axle{i}.{side} {name}", kind, diameter, .012, side+" "+("supply" if dx<0 else "loom"),
                            end, [tap(u,y), (u,s*.406,-.126 if i==1 else -.20)], "RELAY FEED" if dx<0 else "PICKUP LEAD")
            if steer and i > 1 and spring != "independent":
                net.connect(f"axle{i}.{side} servo", "24 V", .010, .015, side+" loom", "steering control",
                            [tap(x,.378), (x,s*.406,-.156)], "SERVO LEAD")
        prefix = side+" "
        for j,(name,x,sign,n) in enumerate(info["taps"]):
            if sign and s != sign:
                continue
            lead = f"{prefix}{name} {j}"
            if name in ("lamps", "lamps_round"):
                net.connect(lead, "24 V", .014, .022, "rear manifold", "rear harness",
                            [(rear,s*.378,room.LOW), (x+.065,s*.38,-.20), (x+.065,s*.38,-.12),
                             (x+.065,s*.406,-.12)], "TAIL LOOM")
            if name == "tail_lift" and s == 1:
                u = x+.90
                net.connect(lead, "24 V", .018, .020, "left loom", "tail lift isolator",
                            [tap(u,.378),(u,.406,-.175)], "LIFT FEED")
                net.connect(lead+" motor", "24 V", .018, .022, "tail lift isolator", "lift pump",
                            [(u,.449,-.175),(u,.50,-.175),(u,.54,-.26)], "LIFT FEED")
            if name.startswith("drawbar"):
                z = -.12 if name == "drawbar_low" else -.135
                for k, y in enumerate((.24,.34)):
                    kind = "24 V" if s==1 else "brake air"
                    net.connect(lead+str(k), kind, .012, .018, "rear manifold","trailer outlet",
                                [(rear,s*(.36+.031*k),room.LOW),(x+.10,s*y,z),(x+.014,s*y,z)],
                                "TRAILER FEED")
            if name == "gas":
                net.connect(lead, "gas", .012, .020, "gas valve box","pressure regulator",
                            [(x+.010,s*.84,-.3425),(x+.027,s*.76,-.3425),(x+.027,s*.51,-.3425),
                             (x-.035,s*.45,-.18)], "GAS SUPPLY", "steel")
            if name == "air_tanks":
                u = station(info,x-min(.18,n*.45))
                medium = "brake air"
                net.connect(lead+" junction", medium, .014, .012, "channel manifold", name+" connection",
                            [tap(u,.357),(u,s*.406,-.145)], "PACK BRANCH")
        if v.panel_x is not None:
            # Follow the upright on the back of the coupling panel.
            y = .24 if s==1 else -.32
            x = v.panel_x
            for k, dest in enumerate((.01,.17) if s==1 else (-.30,-.15)):
                u = x+.067+.026*k
                kind = "24 V" if s==1 else "brake air"
                net.connect(prefix+"trailer "+str(k), kind, .013, .021, "channel manifold","trailer panel",
                            [tap(u,.378 if s==1 else .357), (u,y, -.024), (u,y,.61), (u,dest,.72), (x-.014,dest,.72)],
                            "TRAILER FEED")
        a, length, y = room.reservoirs(v)
        end = a-length
        net.connect(prefix+"air tank", "brake air", .015, .027, "reservoir","protection valve",
                    [(end,s*y,-.385),(end-.10,s*y,-.385),(end-.10,s*y,-.30),(end-.10,s*.263,-.30)],
                    "AIR PIPE")
        for key, lane, dx in (("protected",.357,-.12),("fill",.397,-.08)):
            net.connect(prefix+key,"brake air",.012,.013,"protection valve",prefix+key+" manifold",
                        [(end+dx,s*.285,-.274), (end+dx,s*.285,-.243), tap(end+dx,lane)],"VALVE FEED")
    # Both cooling legs feed from the tee ahead of the bottles.
    # Bridge the shaft above the slip joint in the gap between ties.
    bridge = station(info, end-.20)
    net.connect("charging bridge","brake air",.012,.020,"left charge","right charge",
                [(bridge,s*.397,room.at(run,bridge)) for s,run in zip((1,-1),info["runs"])],"CHARGE BRIDGE")
    s = feed_side(info)
    a = info["compressor"]
    x = a[0]+(.136 if s<0 else -.135)
    net.connect("compressor discharge", "brake air", .016, .020, "compressor","cooling run",
                [a,(x,s*.322,a[2]),(x,s*.397,room.HIGH)],
                "COMPRESSOR DELIVERY","stainless")
    if info["outlet"]:
        x,y,z = info["outlet"]
        net.connect("exhaust","exhaust",.104,.052,"flexible downpipe","compact silencer",
                    [(x,y,z),(x,y,z-.085), (min(x-.18,-.56),-.633,z-.085)],"EXHAUST PIPE","hot")
    return net


def ports(net, side):
    """The hole, collar and installed pipe all come from the same datum."""
    for line in net.lines.values():
        x,y,z = net.ports[line.end].at
        if abs(y-side*.406)<1e-6:
            yield x,z,line.diameter*.5+.005


def fit(b, net):
    info = b.v.installation
    b.add(*(line.draw(8) for line in net.lines.values()))
    for s,run in zip((1,-1),info["runs"]):
        for x,z in room.clips(run):
            b.add(rbox("SERVICE COMB","rubber",(.022,.11,.022),(x,s*.295,z),.004,1),
                  rbox("COMB BACK","zinc",(.014,.126,.003),(x,s*.29,z-.012),0,0))
            b.add(rbox("LOOM SADDLE","rubber",(.022,.058,.022),(x,s*.377,z),.004,1),
                  rbox("LOOM CLIP","zinc",(.014,.069,.003),(x,s*.383,z-.012),0,0),
                  rbox("CLIP FOOT","zinc",(.014,.004,.042),(x,s*.415,z+.008),0,0),
                  S.bolts("CLIP STUD","steel",[(x,s*.413,z+.020)],(0,-s,0),.010,.006))
        for x,z,r in ports(net,s):
            if abs(abs(x)-.13)<.01 and -.14<z<-.10:
                b.add(rbox("VALVE RISER","alu",(.036,.024,.062),(x,s*.437,-.148),.004,1))
            b.add(S.turned("BULKHEAD UNION","zinc",[(0,0),(r,0),(r,.014),(.8*r,.014),(.8*r,.022),
                         (r,.022),(r,.041),(0,.041)],(x,s*.403,z),(x,s,z),8))
        for x in (run[0][0],run[-1][0]):
            b.add(rbox("FUSE CARRIER","black",(.044,.12,.032),(x,s*.278,room.at(run,x)),.004,1))
            b.add(rbox("SERVICE MANIFOLD","castiron",(.043,.081,.032),(x,s*.375,room.at(run,x)),.005,1))
        for name,x,sign,n in info["taps"]:
            if sign == s and name in ("gas","air_tanks"):
                u = station(info,x-min(.18,n*.45))
                b.add(rbox("SERVICE JUNCTION","black",(.095,.03,.105),(u,s*.44,-.145),.006,1),
                      S.bolts("JUNCTION SCREW","zinc",[(u+q,s*.455,-.108) for q in (-.033,.033)],(0,s,0),.009,.005))
                if name == "gas":
                    b.add(rbox("PRESSURE REGULATOR","alu",(.164,.036,.088),(x-.107,s*.443,-.162),.01,2))
            if name == "tail_lift" and s == 1:
                b.add(rbox("LIFT ISOLATOR","black",(.11,.024,.094),(x+.90,.437,-.175),.006,1))
    if info["outlet"]:
        silencer(b, info["outlet"])


def dryer(b, x, s):
    """Twin circuits. The replaceable cartridge comes down clear of the rail."""
    y = s*.322
    b.add(rbox("PROTECTION VALVE","alu",(.118,.118,.052),(x,y,-.300),.009,2),
          rbox("VALVE CARRIER","chassis",(.104,.154,.008),(x,s*.34,-.274),.002,1),
          rbox("PURGE SOLENOID","black",(.044,.045,.071),(x-.038,y+s*.067,-.325),.007,1),
          S.turned("AIR DRYER","plate_white",[(0,0),(.049,0),(.054,.005),(.054,.012),(.051,.016),
                   (.051,.126),(.048,.137),(.041,.142),(0,.142)],(x,y,-.326),(x,y,-1),20),
          S.turned("PURGE PORT","black",[(0,0),(.018,0),(.018,.021),(.014,.03),(0,.03)],
                   (x-.057,y,-.30),(x-1,y,-.30),10))
    for h in (.332,.344,.436):
        b.add(tube("DRYER BAND","steel" if h==.332 else "black",[(x,y,-h),(x,y,-h-.004)],.0545,18))


def silencer(b, outlet):
    x,y,z = outlet
    x,y = min(x-.18,-.56),-.633
    top = z-.085
    b.add(rbox("SILENCER CARRIER","chassis",(.104,.012,.212),(x,-.431,-.16),.006,1),
          S.bolts("SILENCER BOLT","steel",[(x+dx,-.437,h) for dx in (-.033,.033) for h in (-.10,-.225)],(0,-1,0),.018,.012),
          rbox("SILENCER HANGER","chassis",(.09,.11,.027),(x,-.49,-.18),.006,1),
          rbox("SILENCER SUPPORT","chassis",(.085,.018,.39),(x,-.536,-.36),.006,1))
    b.add(S.turned("COMPACT SILENCER","stainless",[(0,0),(.066,0),(.093,.016),(.104,.034),
              (.104,.170),(.093,.188),(.060,.199),(0,.199)],(x,y,top),(x,y,-2),24),
          rbox("HOT SIDE SHIELD","alu",(.238,.005,.258),(x,y+.112,top-.13),.002,1))
    for h in (.04,.143):
        b.add(tube("EXHAUST STRAP","steel",[(x,y,top-h),(x,y,top-h-.018)],.108,24),
              rbox("EXHAUST WEB STAY","chassis",(.03,.065,.022),(x,y+.089,top-h-.009),.003,1))
    tip = top-.199
    b.add(tube("TAILPIPE","stainless",[(x,y,tip),(x,y,tip-.04),(x-.024,y,tip-.070),(x-.112,y,tip-.089)],.044,16),
          tube("TAILPIPE BORE","dark",[(x-.111,y,tip-.089),(x-.114,y,tip-.090)],.040,16))
