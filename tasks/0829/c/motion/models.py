from common import *
from fresing_render.demo_model import geom as G
GREY=(0.4,0.4,0.4); STEEL=(0.6,0.6,0.65); BLUE=(0.1,0.3,0.6)
def write(root, name):
    p = os.path.join(TMP, name); G.write_step(root, p); return p
def chuck():
    """A 4-jaw self-centring chuck: SCROLL turns, every JAW.ASM slides towards the middle with it."""
    r = G.Asm("CHUCK TEST")
    r.add(G.Part("CHUCK BODY", G.cyl(300, 100, (0,0,0)), GREY))
    r.add(G.Part("SCROLL", G.cyl(150, 40, (0,0,-60)), BLUE))
    j = G.Asm("JAW.ASM")
    j.add(G.Part("JAW BASE", G.box(120,-30,100,140,60,30), STEEL))
    j.add(G.Part("JAW TOP", G.box(120,-25,130,60,50,50), STEEL))
    for k in range(4):
        r.add(j, G.Rot((0,0,1), 90.0*k), instance=f"JAW {k+1}")
    return write(r, "chuck.step")
def doors():
    """A cabinet with a left-hand and a right-hand door: the right one is the left one mirrored (its hinge eyes sit on
    the other edge), as a CAD program's Mirror gives it – other part names, the same number of faces and the same size."""
    r = G.Asm("CABINET TEST")
    r.add(G.Part("CABINET", G.box(-900,0,0,1800,500,1000), GREY))
    def door(hand):
        s = 1 if hand == "LH" else -1
        a = G.Asm(f"DOOR {hand}.ASM")
        leaf = G.fuse(G.box(-400 if s > 0 else -400,-20,0,800,20,1000), G.cyl(15,60,(-400*s,-20,100)), G.cyl(15,60,(-400*s,-20,840)))
        a.add(G.Part(f"LEAF {hand}", leaf, BLUE))
        a.add(G.Part("HANDLE", G.box(-10,-60,480,20,40,40), STEEL))
        return a
    r.add(door("LH"), G.T(-450,0,0)); r.add(door("RH"), G.T(450,0,0))
    return write(r, "doors.step")
def cage():
    """A cable along X (z = 0) between two identical guide rollers: one under it, one over it (the same unit upside down),
    and a third under it further on, turned round."""
    r = G.Asm("CAGE TEST")
    r.add(G.Part("CABLE", G.cyl(20, 3000, (-1500,0,0), (1,0,0)), GREY))
    a = G.Asm("GUIDE.ASM")
    a.add(G.Part("GUIDE STAND", G.fuse(G.box(-200,-250,-400,400,500,30), G.box(-30,-250,-370,60,25,280), G.box(-30,225,-370,60,25,280)), BLUE))
    a.add(G.Part("GUIDE ROLLER", G.cyl(100, 400, (0,-200,-120), (0,1,0)), STEEL))
    r.add(a, G.T(0,0,0), instance="UNDER 1"); r.add(a, G.Rot((1,0,0),180), instance="OVER"); r.add(a, G.T(1000,0,0)@G.Rot((0,0,1),180), instance="UNDER 2")
    return write(r, "cage.step")
def hoses():
    r = G.Asm("HOSE UNITS")
    r.add(G.Part("PLATE", G.box(-500,-500,-20,4000,1000,20), GREY))
    a = G.Asm("UNIT.ASM")
    a.add(G.Part("BLOCK A", G.box(-200,-50,0,100,100,100), BLUE)); a.add(G.Part("BLOCK B", G.box(100+400,-50,0,100,100,100), BLUE))
    a.add(G.Part("HYDRAULIC HOSE", G.torus_piece((200,0,50),(0,1,0),(-1,0,0),180,300) if False else G.fuse(G.cyl(12,600,(-100,0,50),(1,0,0))), (0.05,0.05,0.05)))
    r.add(a, instance="UNIT 1"); r.add(a, G.T(1500,0,0), instance="UNIT 2")
    return write(r, "hoses.step")
