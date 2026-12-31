"""Test tour set "outdoor": the ground round the crane – its build and its stops.

Task 0627b (one file per set, task 0585d3): the Surroundings maker's Outdoor tab – a terrain made round the test crane,
hills kept flat round it, its concrete pad, gravel / grass / sand painted, one raise stroke
(``maker_terrain.set_up_test``, shared with the PC check's maker.terrain); task 0632: the gravel swatch takes a
made-up photo ground. Task 0629b: the roads on it – a street with kerbs and pavements, a side street joined to it at a
slant, a country road over the mound (``maker_roads.set_up_test``, shared with the PC check's scene.roads).
``order=`` puts the set and its stops at their place in the tour (after the floor plan's set)."""

from __future__ import annotations

from ..tour import Build, LOOK, _shot, stop, tour_set


@tour_set("outdoor", "The ground round the crane", "test_crane_a.step", added="0.2.474", changed="0.2.750", order=497)
def build_outdoor(b: Build):
    """Task 0627b: a 120 m terrain at 0.5 m round the test crane – hills, the crane level on its concrete pad, painted
    patches of gravel, grass and sand, one raised mound – seen from a camera high on one side. Task 0628b: the plants
    painted on it (``maker_scatter.set_up_test``, shared with the PC check's scene.plants), seen from a low camera."""
    import numpy as np
    from mathutils import Euler, Matrix, Vector

    from .. import cameras, maker_roads, maker_scatter, maker_terrain
    t = maker_terrain.set_up_test(b.scene)
    maker_roads.set_up_test(b.scene)
    maker_scatter.set_up_test(b.scene)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    pts = np.array([(cx - 30.0, cy - 30.0, 0.0), (cx + 30.0, cy + 30.0, 0.0), (cx - 30.0, cy + 30.0, 6.0),
                    (cx + 30.0, cy - 30.0, 6.0)])
    cameras.add_camera(b.scene, "HIGH", 35.0, "Tour terrain", points=pts)
    _shot(b, "@outdoor_terrain")
    # task 0800: where the sand meets the grass, from a person's eye
    cam = cameras.add_camera(b.scene, "HIGH", 28.0, "Tour ground edges", points=pts)
    eye, at = (Vector((x, y, float(t.height(np.array([x]), np.array([y]))[0])))
               for x, y in ((cx - 32.0, cy - 6.0), (cx - 29.5, cy - 11.0)))
    eye.z += 1.6
    cam.matrix_world = Matrix.LocRotScale(eye, (at - eye).to_track_quat("-Z", "Y"), None)
    _shot(b, "@outdoor_edges")
    # task 0629b: the T-junction south of the crane, from above its corner
    p = maker_roads._rel(t, ((-22.0, -38.0), (22.0, -38.0), (-22.0, -14.0), (22.0, -14.0)))
    z = float(np.mean(t.height_fine(np.array([q[0] for q in p]), np.array([q[1] for q in p]))))
    rpts = np.array([(x, y, z) for x, y in p] + [(p[0][0], p[0][1], z + 2.0)])
    cameras.add_camera(b.scene, "HIGH", 35.0, "Tour roads", points=rpts)
    _shot(b, "@roads")
    cam = cameras.add_camera(b.scene, "HIGH", 30.0, "Tour plants", points=pts)
    gz = float(t.height(np.array([cx - 5.0]), np.array([cy - 62.0]))[0])
    cam.matrix_world = Matrix.LocRotScale(Vector((cx - 5.0, cy - 62.0, gz + 9.0)),
                                          Euler((np.radians(80.0), 0.0, np.radians(-10.0))), None)
    _shot(b, "@outdoor_plants")
    # task 0632: the gravel swatch takes a made-up photo ground (a texture of Mine, written into the tour's files)
    from .. import ground_photo
    e = ground_photo.make_test_texture(b.file("ground texture"))
    maker_terrain.set_photo(b.scene, 1, e)
    gx, gy = cx + 24.0, cy + 14.0
    near = np.array([(gx - 6.0, gy - 6.0, 0.0), (gx + 6.0, gy + 6.0, 0.0), (gx - 6.0, gy + 6.0, 1.0),
                     (gx + 6.0, gy - 6.0, 1.0)])
    cameras.add_camera(b.scene, "HIGH", 35.0, "Tour photo ground", points=near)
    _shot(b, "@outdoor_photo")


def _check_outdoor(scene):
    from .. import maker_terrain
    return maker_terrain.check_text(scene)


def _check_roads(scene):
    from .. import maker_roads
    return maker_roads.check_text(scene)


stop("outdoor_terrain", LOOK, "outdoor", "The ground round the crane",
     "The test crane stands level on a grey concrete pad in a green landscape of soft hills, about 120 m across. "
     "Patches of gravel, grass and sand are painted on it with ragged edges, and one mound is raised beside the crane; "
     "trees, bushes and rocks stand on it (the stop \"Trees, bushes, rocks and grass\" shows them close), and the roads "
     "of the stop \"Roads on the ground\" run past it. "
     "Open Fresing > Surroundings maker…, Outdoor: Ground area says 128 × 128 m · 0.5 m; Raise, Lower, Smooth and "
     "Flatten shape it where you drag in the window's view; Paint with Gravel paints it; View: Map shows the ground "
     "kinds in colour with height lines.", where="Fresing > Surroundings maker… (Outdoor)",
     since="0.2.474", changed="0.2.570", check=_check_outdoor, order=296)


def _check_edges(scene):
    """Every point of the terrain has a ground that stands there, the border is wider than the paint, the paint is as painted."""
    import numpy as np

    from .. import ground_looks, maker_terrain
    least, wide = 1.0, 0
    for ob in maker_terrain.tiles(scene):
        me = ob.data
        lv = []
        for name in ground_looks.LEVELS:
            v = np.empty(len(me.vertices) * 4, np.float32)
            me.attributes[name].data.foreach_get("color", v)
            lv.append(v.reshape(-1, 4))
        lv = np.concatenate(lv, 1)
        least = min(least, float(lv.max(axis=1).min()))
        wide += int(((lv > -2.0).sum(axis=1) > 1).sum())
    if least < -1.0:
        raise RuntimeError("a point of the terrain has no ground at all: it would be black")
    if not wide:
        raise RuntimeError("no two grounds run into each other")
    return f"{wide:,} points where two grounds or more meet; none without a ground"


stop("outdoor_edges", LOOK, "outdoor", "Where two grounds meet",
     "From a person's height at the rim of the sand patch: the grass ends in tufts of different size with real blades "
     "near the camera, the sand runs in between and thins out; no straight line, no stair steps, no black spot (the tall "
     "single blades, also in the sand, belong to the painted grass plants). Render "
     "image shows it best: the tufts and stones near the camera are made when a render starts. To try it: Fresing > "
     "Surroundings maker…, Outdoor, 3 Ground: click Mud and drag across the border – the new edge is ragged too.",
     where="Fresing > Surroundings maker… (Outdoor > 3 Ground)", since="0.2.654", check=_check_edges, order=296.2)


def _check_photo(scene):
    from .. import ground_photo, maker_terrain
    from ..ground_looks import slot_groups
    t = maker_terrain.current(scene)
    s = t.slots[1]
    ng = ground_photo.group(scene, s.look)
    if ng is None:
        raise RuntimeError("the gravel swatch has no photo ground")
    mat = maker_terrain.tiles(scene)[0].data.materials[0]
    if slot_groups(mat)[1] != s.look:
        raise RuntimeError("the terrain's material does not draw the photo on the gravel swatch")
    pics = sum(n.bl_idname == "ShaderNodeTexImage" for n in ng.nodes)
    return f"swatch '{s.name}' ({s.kind}): {pics} picture look-ups, {ng['fr_ground_size']:g} m across"


stop("outdoor_photo", LOOK, "outdoor", "A photo ground on a swatch",
     "Close to the gravel patch beside the crane: the ground there is a photo texture (a made-up brown grain), drawn at "
     "its real size of 2 m, with no grid of repeats and no straight seam where the terrain's tiles meet (the plants' "
     "boulders and stones lie on it). In Fresing > "
     "Surroundings maker…, Outdoor, 3 Ground, the swatch is called \"Gravel path 2 m\"; with More, under \"… is Gravel\" "
     "the row Look: Gravel path 2 m · Pick… · App look. Pick… opens the Assets window on Materials with \"Use for … "
     "(ground)\"; App look gives the swatch its gravel look and name back.",
     where="Fresing > Surroundings maker… (Outdoor > 3 Ground, More)", since="0.2.567", changed="0.2.569", check=_check_photo,
     order=296.5)


def _check_plants(scene):
    from .. import maker_scatter
    return maker_scatter.check_text(scene)


stop("outdoor_plants", LOOK, "outdoor", "Trees, bushes, rocks and grass",
     "From low beside the pad: broadleaf trees on the hill to the left (oak, birch, alder), darker conifers to the "
     "right, a row of bushes along the front of the pad – real ones: branches from the ground, every leaf on a twig, "
     "an uneven outline, no two alike –, grey boulders and stones on the gravel patch and grass of different heights "
     "with dry blades round the crane, thinning out further from the camera. Each plant stands on the ground (none floats or sinks), and no two trees "
     "grow into each other. The tour painted these six plant layers itself; the stop \"The Plants and rocks step\" "
     "shows them in the Outdoor tab.", where="Fresing > Surroundings maker… (Outdoor)",
     since="0.2.569", changed="0.2.629", check=_check_plants, order=296.7)


def _check_plants_tab(scene):
    from .. import ops_maker_scatter as P
    rows = P.tab_rows(scene)
    if len(rows) != 6:
        raise RuntimeError(f"the step lists {len(rows)} layers, not the six the tour painted")
    dots = {lid: len(xy) for lid, _c, xy in P.dots(scene)}
    want = {r[0] for r in rows if r[3]}                  # every layer with plants has its dots (grass has none)
    if set(dots) != want or not dots or max(dots.values()) > P.DOTS:
        raise RuntimeError(f"the Map's dots are wrong: {dots}")
    return "; ".join(P.row_text(r) for r in rows) + f"; Map dots {sum(dots.values()):,}"


stop("outdoor_plants_tab", LOOK, "outdoor", "The Plants and rocks step",
     "The same view as \"Trees, bushes, rocks and grass\". Open Fresing > Surroundings maker…, Outdoor: step 5 Plants "
     "and rocks lists the six layers – Broadleaf trees, Conifers, Bushes, Boulders, Stones, each with its colour and "
     "its number of plants, and Grass \"near the camera\". Click Bushes, then Paint, and drag over the ground in the "
     "window's view: new bushes stand where you dragged and the count grows; Ctrl+Z takes the stroke back. Shuffle "
     "moves the picked layer's plants to new places in the same painted area. View: Map shows the plants as dots in "
     "their layer's colour.", where="Fresing > Surroundings maker… (Outdoor > 5 Plants and rocks)",
     shot="Trees, bushes, rocks and grass", since="0.2.592", check=_check_plants_tab, order=296.75)


def _check_region(scene):
    from .. import maker_scatter, ops_maker_scatter as P
    from ...core import plant_regions as R
    missing = [r for r in R.REGIONS if not (P.PICTURES / f"{r}.jpg").is_file()]
    if missing:
        raise RuntimeError(f"the Region list has no picture for {', '.join(missing)}")
    place = R.region_at(24.25, 120.52)
    if place.region != "tropic_coast":
        raise RuntimeError(f"a port in Taiwan gave '{place.region}'")
    return f"{len(R.REGIONS)} regions with a picture; now: {P.region_words(maker_scatter.region(scene))}"


stop("outdoor_region", LOOK, "outdoor", "Plants of another region",
     "The same view as \"Trees, bushes, rocks and grass\". Open Fresing > Surroundings maker…, Outdoor, 5 Plants and "
     "rocks: the row says \"Region: Dutch plants\". Click it: a list of 15 regions, each with a small "
     "picture. Pick Mediterranean: stone pines, cypresses and olives stand where the trees stood; Ctrl+Z brings the "
     "Dutch ones back. From a place…: type 24.25 N 120.52 E (a port in Taiwan) and click Use its plants: the palms and "
     "mangroves of the tropical coast. With More, the picked layer's plants and their shares show under the list.",
     where="Fresing > Surroundings maker… (Outdoor > 5 Plants and rocks)", shot="Trees, bushes, rocks and grass",
     since="0.2.750", check=_check_region, order=296.76)


stop("roads", LOOK, "outdoor", "Roads on the ground",
     "Seen from above a corner: a grey street with kerbs and light pavements on both sides runs past the crane, a white "
     "dashed line down its middle. A side street joins it from the south at a slant – its kerbs and pavements turn "
     "onto the street's edge, the street's own carriageway runs on unbroken, its kerb and centre line open only "
     "where the side street comes in. No green ground shows through either road or between them. Further off a "
     "country road with white edge lines crosses the raised mound. Open the Surroundings maker, 6 Roads: click a road "
     "in the view, drag one of its blue points – its banks follow –, press on its line to add a point.",
     where="Fresing > Surroundings maker… (Outdoor) > 6 Roads", since="0.2.570", changed="0.2.631", check=_check_roads, order=296.8)
