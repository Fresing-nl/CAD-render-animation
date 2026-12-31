"""0890e4 · backhoe_dredger, backhoe_plant, backhoe_arm, backhoe_legs, backhoe_deck and backhoe_scow."""
import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import boats as B
from fresing_render.core.boats import ship_frame as F


@pytest.mark.parametrize("length", (35.87, 48, 72))
def test_supported(length):
    sp = B.new("offshore", design="backhoe_dredger", length=length)
    lay = F.FRAME.layout(sp)
    assert not lay.clashes
    assert lay.hull_module.id == "walking_pontoon"
    assert [p.module.id for p in lay.puts] == ["backhoe"]


from fresing_render.core import build_check
from fresing_render.core.boats import backhoe, backhoe_scow
from fresing_render.core.vehicles import kit


def layout(length, mode="dig", time=0, fill=0):
    field = "hull_scoop" if mode == "dig" else "hull_step"
    sp = B.new("offshore", design="backhoe_dredger", length=length, hull_mode=mode, hull_fill=fill, **{field:time})
    return B.design(sp["design"]).frame.layout(sp)


@pytest.mark.parametrize("length", (35.87, 48, 72))
def test_no_thinning_or_vanishing_parts(length):
    lay = layout(length, time=19.6, fill=52)
    for level, limit in zip(F.LEVELS, F.WHOLE):
        model = F.joined(lay,level)
        assert 0 < kit.triangles(model.parts) <= limit
        names = {p.name for p in model.parts}
        assert "SPUD" in names
        if level == "far":
            assert {"ARM", "SCOW"} <= names
        else:
            assert {"BOOM","STICK","TOOTH","CURL ROD","CARRIER","COAMING","NEW HEAP","FALLING CLAY"} <= names
            for piece in lay.pieces():
                with kit.at_level(level):
                    raw = piece.module.make(piece.v.at(level,False))
                assert kit.triangles(raw.parts) <= F.may(piece,level)
                assert all(np.isfinite(q.V).all() and np.isfinite(q.N).all() for q in raw.parts)
        if level == "near":
            assert not build_check.check(F.joined(lay,level,units=True),level)


@pytest.mark.parametrize("length", (35.87,48,72))
@pytest.mark.parametrize("mode", ("ahead","astern"))
def test_walk(length,mode):
    from dataclasses import replace
    initial = layout(length,mode)
    plan = initial.form.plan
    foot = np.array(plan.legs[2])
    tooth = plan.point("tooth")
    last = [1.5,1.5]
    for t in np.arange(0,360.01,.25):
        p = replace(plan,step=t)
        shift = [p.advance,0,-p.ease_down]
        for rear in (0,1):
            lift,h,upper = p.jack(rear)
            assert abs(h-last[rear]) < .1
            last[rear] = h
            # At least one collar always has a pin in line with a bore.
            z = (3.5 if upper else h)-lift-p.ease_down
            assert 4*z == pytest.approx(round(4*z))
        if t<=250:
            np.testing.assert_allclose(np.array(p.legs[2])+shift,foot,atol=1.e-7)
            np.testing.assert_allclose(p.point("tooth")+shift,tooth,atol=1.e-7)
        if 120<=t<=210:
            assert all(q[2] >= p.bed+.74 for q in p.legs[:2])
        if 270<=t<=310:
            assert p.legs[2][2]>p.bed and p.legs[0][2]<p.bed
        for (x,y,z),(a,b,c,d) in zip(p.legs,p.wells):
            assert min(x-a,b-x,y-c,d-y) > .6*p.g
    assert p.advance == pytest.approx(plan.travel*(1 if mode=="ahead" else -1))
    assert p.legs == plan.legs
    for t in backhoe.STEP:
        lay = layout(length,mode,t)
        assert not lay.clashes
        m = lay.figures()
        assert m["draught"] == pytest.approx(lay.form.draught)
        assert m["weight"] == pytest.approx(initial.figures()["weight"],abs=.1)
        assert m["ballast"] == pytest.approx(initial.figures()["ballast"],abs=.1)
        assert m["water_support"]+m["leg_support"] == pytest.approx(m["weight"],abs=.11)
    assert layout(length,mode,165).form.support == pytest.approx(0)


@pytest.mark.parametrize("length", (35.87,48,72))
def test_scoop(length):
    from dataclasses import replace
    plan = layout(length).form.plan
    for t in np.linspace(0,34,681):
        p = replace(plan,scoop=t)
        assert p.point("tooth")[2] >= p.bed
        q = p.pins
        for a,b,lo,hi in (([2.7,0,1.75],q["lift"],3.75,6), (q["saddle"],q["tail"],3.6,5.9),
                          (q["curl"],q["knee"],6.2,8), (q["knee"],q["lug"],1.49999,1.50001)):
            assert lo < np.linalg.norm(a-b) < hi
        if p.angles[0]:
            assert p.point("wrist")[2]-2.41*p.k > backhoe_scow.Scow(p).deck+.8*p.g
        if 18.5<=t<=21.2:
            scow = backhoe_scow.Scow(p)
            x,y,z = p.point("tooth")
            assert abs(x)<16*p.g and abs(y-scow.y)<5*p.g and z>scow.deck+.8*p.g
    assert plan.angles == p.angles
    assert p.landed == p.bite and not p.retained


@pytest.mark.parametrize("length", (35.87,48,72))
def test_two_waterlines_and_load_centres(length):
    def scow(t,fill):
        lay = layout(length,time=t,fill=fill)
        p = lay.form.plan
        if p.retained:
            bucket = next(c for c in lay.goods if abs(c.tonnes-1.8*p.retained)<.001)
            centre = np.array(bucket.at)-[length/2-p.bow,0,-p.water]
            assert np.linalg.norm(centre-p.point("wrist")) < 2*p.k
        s = backhoe_scow.Scow(p)
        assert s.displacement(s.draught) == pytest.approx(s.weight)
        assert s.deck-s.p.water == pytest.approx(3.6*p.g-s.draught)
        assert sum(c.tonnes for c in s.cargo) == pytest.approx(1.8*(s.previous+p.landed))
        for c in s.cargo:
            assert s.floor <= c.at[2] < s.deck+.8*p.g
        return s
    empty,one,full = scow(18,0),scow(22,0),scow(22,100)
    assert empty.draught < one.draught < full.draught
    assert full.cargo[1].at[2] > one.cargo[1].at[2] + full.draught*-1
    assert one.weight-empty.weight == pytest.approx(1.8*one.p.bite)


def test_controlled_by_elapsed_seconds():
    sp = layout(48).sp
    assert not B.design(sp["design"]).offered
    fields = {f.id:f for f in B.fields(sp)}
    for key,stop in (("hull_scoop",34),("hull_step",360)):
        assert (fields[key].lo,fields[key].hi) == (0,stop)
        with pytest.raises(ValueError):
            B.change(sp,**{key:stop+1})
    assert B.change(sp,hull_mode="astern",hull_step=210)["hull_step"] == 210


@pytest.mark.parametrize("mode,t", (("dig",3),("dig",14),("dig",21),("astern",165),("ahead",290)))
def test_motion_checker(mode,t):
    lay = layout(48,mode,t)
    model = F.joined(lay,"near",units=True)
    assert not build_check.check(model,"near",ground=lay.form.plan.bed-lay.form.plan.water)
