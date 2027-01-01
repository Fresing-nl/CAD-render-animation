"""Render joined cab examples with Cycles. From the root with PYTHONPATH=."""
from pathlib import Path
import sys
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1]/"1041_page"/"d"
sys.path.insert(0, str(HERE.parents[1]/"1017_page"/"n1"))
from render import photo
from examples import truck
from fresing_render.core.vehicles import modular, parts, spec, truck_frame as F

# The first three reproduce n1's mixtures with the new shell and n2 roof.
CASES = ((2,"front"),(3,"front"),(5,"front"),(5,"rear"),(5,"bunk"),
         (1,"service"),(8,"driver"),(3,"service"))


def draw(index):
    mix,view = CASES[index-1]
    sp = truck(mix-1)
    if view == "front" or sp["cab"] not in ("high","extra_high"):
        sp = spec.change(sp, in_roof="roof_felt")
    elif mix == 5:
        sp = spec.change(sp, in_bunk_low="bed_fixed", in_bunk_high="upper_fold",
                         in_bunk_low_sheet="rail_linen", in_bunk_low_blanket="cab_twill", in_bunk_low_pillow="rail_linen",
                         in_bunk_high_sheet="cab_plain", in_bunk_high_blanket="rail_linen", in_bunk_high_pillow="cab_twill")
    else:
        sp = spec.change(sp, in_bunk_high="upper_fold", in_bunk_high_pillow="rail_linen", in_bunk_high_blanket="cab_twill")
    lay = F.FRAME.layout(sp)
    assert not lay.inner[1], lay.inner[1]
    print(index,sp["design"],sp["cab"],sp["in_driver_seat"],sp["in_roof"],sp.get("in_bunk_high"),flush=True)
    pieces = [p for p in lay.full_pieces() if p.kind in ("cab","inside","behind","cab_part","cooling","rails")]
    model = modular.joined(pieces, [], "full", True, F.BUDGET)
    r = lay.room
    ps = parts.opened(model.parts,model.doors,{"hatch":1.}) if view=="service" else model.parts
    ps = [q.moved(t=(0,0,-lay.drop)) for q in ps]
    lens = 14
    lights = None
    if view=="front":
        eye = (r.hip[0]-(.055 if index==3 else .20), -.16*r.hand, r.floor+1.19)
        target = (r.hip[0]+.24, .45*r.hand, r.floor+.59)
        lights = [((.36,-.38*r.hand,.56), 26), ((.42,.51*r.hand,.57), 20)]
    elif view=="driver":
        eye = r.eye
        target = (r.dash, .41*r.hand, r.dash_top+.10)
    elif view=="service":
        target = np.array((1.28, 0, 1.53))
        eye, lens = target+(2.98, .78, -.30), 34
        if index==8:
            target = np.array((1.17,0,1.3))
            eye, lens = target+(3.25,-1.62,-.52), 30
            lights = [((1.04,-.60,.55), 84), ((.98,.63,.24), 66)]
    elif view=="rear":
        eye = (r.hip[0]+.08, 0, r.floor+1.17)
        target = (r.back+.16,0,r.floor+.91)
    else:
        deck = min((q for q in ps if q.name=="BLANKET"), key=lambda q:q.V.mean(0)[2])
        pillow = min((q for q in ps if q.name=="PILLOW"), key=lambda q:q.V.mean(0)[2])
        target = .6*pillow.V.mean(0)+.4*deck.V.mean(0)
        eye, lens = target+(.28,-.45,.48), 14
        lights = [((.17,-.41,.45), 10), ((.21,.38,.45), 10)]
    if view=="rear":
        lights = [((.27,-.41,-.16), 13), ((.27,.41,-.16), 13), ((.28,.12,.55), 18)]
    photo(ps, target, eye=eye, lens=lens, size=(960,600), lights=lights).save(OUT/f"cab{index}.jpg",quality=90)


if __name__ == "__main__":
    for i in (map(int,sys.argv[1:]) if sys.argv[1:] else range(1,9)):
        draw(i)
