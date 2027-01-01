"""1035b · invented mountain passes, in metres."""

SECS = 10      # until a run has recorded it (task 1022)

import numpy as np
import pytest

from fresing_render.core import road_mountain as M, road_edges as E


def climb(**kw):
    return M.fit(dict(id="pass", a=(0, 0), b=(0, 600), span=240, kind="main", **kw),
                 lambda x, y: .32*y, country="IT")


def test_climb():
    p = climb()
    assert len(p.turns) == 12
    assert np.allclose(p.xy[[0, -1]], [(0, 0), (0, 600)])
    assert np.allclose(p.z[[0, -1]], [0, 192])
    assert np.max(abs(np.diff(p.z)/np.diff(p.s))) <= .060001
    assert min(p.width) >= 7
    for a, b in p.turns:
        assert max(abs(np.diff(p.z[a:b])/np.diff(p.s[a:b]))) <= .040001
        assert min(p.width[a:b]) > 7
        assert p.bank[(a+b)//2]*p.curve[(a+b)//2] < 0


def test_sweep_every_main_return():
    from fresing_render.core import drive_swept

    class Truck:
        # 12 m rigid vehicle, reference at rear axle line.
        width, ends, outline = 2.55, (9., 3.), True

    class Track:
        def __len__(self):
            return len(self.x)

    p = climb()
    margins = []
    for a, b in p.turns:
        idx = slice(a-20, b+20)
        t = Track()
        t.x, t.y = p.xy[idx].T
        t.heading = np.unwrap(np.arctan2(*p.tangent[idx].T[::-1]))
        t.t = p.s[idx]-p.s[idx][0]
        leg, = drive_swept.swept(Truck(), t).legs
        half = np.interp(leg.s, t.t, p.width[idx]*.5)
        margins.append(min((half-np.maximum(leg.left, -leg.right))[leg.on]))
    print("minimum swept clearance", min(margins))
    assert min(margins) > .25


def test_mesh_joins_and_names():
    p = climb(galleries=[(265,340)], gullies=[90,274,560])
    counts = []
    for detail in ("near", "normal", "far"):
        parts = list(E.pieces(p,detail))
        assert len({q.name for q in parts}) == len(parts)
        for q in parts:
            assert np.isfinite(q.vertices).all(), q.name
            assert np.min(q.faces) >= 0 and np.max(q.faces) < len(q.vertices)
        counts.append(sum(len(q.faces) for q in parts))
        beds = [q for q in parts if q.kind == "bed"]
        assert len(beds) == 25
        for a,b in zip(beds, beds[1:]):
            assert np.max(abs(a.vertices[-3:]-b.vertices[:3])) <= .01
        assert sum(q.kind=="pipe" for q in parts) == 3
        assert {"back","slab","roof","columns"} <= {q.kind for q in parts}
    assert counts[2] < counts[1] < counts[0]


@pytest.mark.parametrize("kind", M.CLASSES)
def test_mapped_and_grades(kind):
    pts = np.array([(0,0), (35,3), (70,8), (140,12)])
    p = M.fit(dict(id="mapped", kind=kind, line=pts),lambda x,y: .23*x+.31*y)
    assert min(p.width) >= M.roads.KINDS[M.CLASSES[kind][0]].width
    assert max(abs(np.diff(p.z)/np.diff(p.s))) <= M.CLASSES[kind][1]+1e-8
    for v in pts:
        assert np.min(np.linalg.norm(p.xy-v,axis=1)) < .01
    distances = []
    for a,b in zip(pts, pts[1:]):
        u = np.clip((p.xy-a)@(b-a)/sum((b-a)**2),0,1)
        distances.append(np.linalg.norm(p.xy-a-u[:,None]*(b-a),axis=1))
    assert np.min(distances,axis=0).max() < 3
    if kind in ("forest","farm","gravel"):
        names = {q.kind for q in E.pieces(p)}
        assert {"middle1","rut1","rut-1"} <= names
        assert any(n.startswith("water-bar") for n in names)


def straight(**kwargs):
    return M.fit(dict(id="ridge", line=[(0,0),(120,0)], **kwargs), lambda x,y: .5*y)


@pytest.mark.parametrize("wall,edge", list(zip(["rock","dry","mortared","gabion","anchored","concrete","grass"],
                                          ["steel","blocks","parapet","wood","posts","none","steel"])))
def test_build_list(wall,edge):
    p = straight(wall=wall, edge=edge, snow=True, gullies=[45,62],
                 bays=[(20,"layby"),(64,"view"),(104,"passing")])
    parts = list(E.pieces(p,"near"))
    names = {q.kind for q in parts}
    assert {"drain","pipe","lookout"} <= names
    assert any("/"+wall+"/" in q.name for q in parts)
    if edge != "none":
        assert any("/"+edge+"/" in q.name for q in parts)
    if wall=="rock":
        assert {"net","anchor0","drilling","catch","cable3"} <= names
    if edge in ("steel","wood","posts"):
        assert {"reflectors","wand0","wand1"} <= names


def test_map_and_replayed_edits():
    tags = dict(highway="primary", incline="3%", surface="paving_stones", barrier="guard_rail",
                covered="yes", width="9", start_date="1910")
    way = dict(id="test", line=[(0,0),(50,0)],tags=tags)
    p = M.fit(way,lambda x,y: .04*x+.4*y,country="JP")
    assert p.region["driving_side"]=="left" and p.kind=="main" and p.galleries
    assert np.allclose(p.width,9) and p.surface=="paving_stones"
    assert np.max(np.diff(p.z)/np.diff(p.s)) < .030001
    assert all(v=="steel" for v in p.sides[-1].barriers)
    edits = {"test":dict(width=10,edge="posts",galleries=[])}
    p = M.fit(way, lambda x,y: .5*y, edits=edits)
    assert min(p.width)==10 and not p.galleries and min(p.sides[-1].barriers)=="posts"
    a, b = list(E.pieces(p))[:2]
    edits.update({a.name:dict(move=[1,2,3],material="sand"), b.name:dict(delete=True)})
    again = {q.name:q for q in E.pieces(p,edits=edits)}
    assert b.name not in again and again[a.name].material=="sand"
    assert np.allclose(again[a.name].vertices,a.vertices+[1,2,3])
    assert not list(E.pieces(p,edits={a.group:dict(delete=True)}))
    assert not list(E.pieces(p,edits={"test":dict(delete=True)}))


def test_drainage_grade_and_invalid_routes():
    p = M.fit(dict(id="gully",line=[(0,0),(100,0)]),lambda x,y: .44*y-2*np.exp(-((x-40)/3)**2))
    assert p.gullies == [40.]
    assert p.ends[0]["direction"] == [1,0] and p.ends[1]["level"] == p.z[-1]
    assert p.ends[0]["cross_fall"] == [-.025,-.025]
    assert np.isclose(straight().z[0],.025*3.5+.045)
    for way in (dict(a=(0,0),b=(0,15)),dict(line=[(0,0)]),dict(line=[(0,0),(1e6,0)]),
                dict(line=[(0,0),(1,0),(0,0)]),dict(line=[(1,2),(np.nan,2)])):
        with pytest.raises(ValueError):
            M.fit(dict(id="bad",kind="main",**way),lambda x,y: y)


def test_map_return():
    a = np.linspace(-np.pi/2,np.pi/2,36)
    line = [(-60,0),(-10,0),*zip(26*np.cos(a),26+26*np.sin(a)),(-10,52),(-60,52)]
    p = M.fit(dict(id="switch",line=line,kind="main"),lambda x,y: .11*y)
    assert len(p.turns)==1
    assert max(p.width)==10 and min(p.bank)==pytest.approx(-.055)


def test_nasty_maps():
    import test_nasty_maps as nasty
    from fresing_render.core import mapdata, geo
    accepted = skipped = 0
    for draw, ground in nasty.MAPS.values():
        data = mapdata.read(nasty.answer(draw))
        for way in data.of("road"):
            if way.points is None:
                continue
            xy = np.column_stack(geo.Local(nasty.LAT,nasty.LON).xy(*np.array(way.points).T))
            try:
                p = M.fit(dict(id=way.id, line=xy, tags=way.tags),ground or (lambda x,y: .3*y))
            except ValueError as exc:
                assert str(exc)
                skipped += 1
                continue
            assert np.isfinite(p.z).all()
            assert all(np.isfinite(q.vertices).all() for q in E.pieces(p,"far"))
            accepted += 1
    print("nasty read", accepted, "refused", skipped)
    assert accepted > 40 and skipped >= 1


@pytest.mark.parametrize("seed", range(20))
def test_world(seed):
    from fresing_render.core import world_check as C
    rng = np.random.default_rng(seed)
    # Check actual post feet against the finished shoulder in its local datum.
    d = rng.uniform(80,230)
    slope = rng.uniform(.14,.55)
    line = [(0.,0.),(.45*d,rng.uniform(-3,3)),(d,0.)]
    p = M.fit(dict(id="world",line=line,edge="steel",bays=[],kind="lane"),
              lambda x,y: y*slope+.01*x)
    road = C.Piece("road","road",width=max(p.width), line=tuple(map(tuple,np.column_stack((p.xy,p.z)))))
    check = [road, C.Piece("pond","water",at=(20,15,1),outline=((0,10),(40,10),(40,20),(0,20)))]
    for mesh in E.pieces(p):
        if mesh.kind != "posts":
            continue
        for i, foot in enumerate(mesh.vertices.reshape(-1,8,3)[:,:4].mean(1)):
            j = np.argmin(np.linalg.norm(p.xy-foot[:2],axis=1))
            sign = 1 if np.dot(p.normal[j],foot[:2]-p.xy[j])>0 else -1
            base = foot[2]+.06-p.sides[sign].level[j]
            assert abs(base) < .02
            check.append(C.Piece(mesh.name+str(i),"pole",at=(*foot[:2],base),radius=.08))
    assert len(check)>20
    # Flatten the road too, so the street test operates in the same datum.
    from dataclasses import replace
    check[0] = replace(road,line=tuple((x,y,0.) for x,y in p.xy))
    assert not [f for f in C.check(pieces=check) if f.code in ("street","overlap","water","floating","buried","step")]


def test_clipped_beam_edits_keep_their_keys_and_zero_percent_is_level():
    p = M.fit(dict(id="road", line=[(0,0),(100,0)], edge="steel", tags={"incline":"0%"}),
              lambda x,y: .1*x+.2*y)
    assert np.ptp(p.z) < 1e-8
    whole = {q.name for q in E.pieces(p) if q.kind == "beam"}
    assert len(whole) == 2
    near = {q.name for q in E.pieces(p,"near",window=(23,50)) if q.kind == "beam"}
    assert whole == near
    edits = {name:dict(delete=True) for name in whole}
    assert not any(q.kind=="beam" for q in E.pieces(p,"near",window=(43,55),edits=edits))


def test_track_bar_and_rut_share_the_profile():
    p = M.fit(dict(id="farm",kind="farm",line=[(0,0),(100,0)],bays=[]), lambda x,y: x*.04)
    bar = next(q for q in E.pieces(p) if q.kind=="water-bar-38")
    top = bar.vertices.reshape(-1,4,3)[:,1:3]
    assert len(top)==13
    for j in (3,9):
        x,y,z = top[j].T
        assert np.allclose(abs(y),.8)
        bed = np.interp(x,p.s,p.z)-.02*abs(y)-.045
        assert np.allclose(z-bed,.006)


def test_rotated_descents_and_short_road():
    for kind in M.CLASSES:
        p = M.fit(dict(id="down",kind=kind,a=(330,440),b=(30,40),span=260),
                  lambda x,y: .16*x+.18*y)
        assert np.allclose(p.xy[[0,-1]],[(330,440),(30,40)])
        assert np.allclose(p.z[[0,-1]],[132,12])
        assert len(p.turns)
        assert max(abs(np.diff(p.z)/np.diff(p.s))) <= M.CLASSES[kind][1]+1e-7
    p = M.fit(dict(id="short",a=(0,0),b=(3,4)),lambda x,y: .01*x)
    assert not p.turns and p.s[-1] == pytest.approx(5.)
    with pytest.raises(ValueError):
        M.fit(dict(id="cross",line=[(0,0),(80,80),(0,80),(80,0)]),lambda x,y:0.)


def test_mapped_bend_climb_and_age():
    a = np.linspace(-np.pi/2,np.pi/2,36)
    line = [(-60,0),(-10,0),*zip(30*np.cos(a),30+30*np.sin(a)),(-10,60),(-60,60)]
    p = M.fit(dict(id="marked",line=line,kind="main",bend_grade=.022),lambda x,y: .17*y)
    i,j = p.turns[0]
    assert max(abs(np.diff(p.z[i:j])/np.diff(p.s[i:j]))) <= .022001
    assert min(p.bank[i:j]) < -.05
    assert np.max(abs(p.crown[i:j])) < .001
    old = M.fit(dict(id="old",kind="main",a=(0,0),b=(0,600),span=240),
                lambda x,y: .32*y,year=1910)
    assert max(abs(old.curve)) > max(abs(climb().curve))


def test_pass_families_and_water_heads():
    profiles = set()
    for country, year in (("IT",1938), ("AT",1955), ("FR",2001), ("JP",2004), ("NO",2018), ("CH",2012)):
        p = M.fit(dict(id="rib", line=[(0,0),(110,0)], gullies=[22], kind="main"),
                  lambda x,y: .46*y, country=country, year=year)
        profiles.add((p.sides[1].systems[20], p.sides[-1].barriers[20]))
        parts = list(E.pieces(p,"near"))
        assert {"head", "grate", "patch"} <= {q.kind for q in parts}
        assert all(np.isfinite(q.vertices).all() for q in parts)
        if country == "NO":
            assert {"catch","net","slats"} <= {q.kind for q in parts}
    assert len(profiles) == 6


def test_cut_and_fill_share_their_bottom_and_top():
    p = M.fit(dict(id="scar", line=[(0,0),(32,0)], wall="concrete"),lambda x,y: .4*y)
    for part in E.pieces(p, "near"):
        if part.kind == "face":
            heights = part.vertices[:3,2]
            assert min(heights) <= heights[1] <= max(heights)
            assert abs(heights[0]-heights[1]) > 1


def test_basket_fill_and_road_markers():
    p = straight(wall="gabion",edge="blocks")
    parts = {q.kind:q for q in E.pieces(p,"near")}
    assert {"infill","net","blocks"} <= parts.keys()
    assert len(parts["blocks"].vertices) % 24 == 0
    assert len(parts["infill"].vertices) > 1000
