"""Task 0986 – across the vehicle page, the scene and playback."""
from pathlib import Path

import bpy
import numpy as np
import pytest
from test_bus_open import bus, LAY, model, modular
from test_truck_pieces import met
from test_vehicle_combos_break import one_mesh
from test_vehicle_ready import truck
from test_vehicle_sets import scene, shapes  # noqa: F401
from test_vehicle_trains import whole
from test_vehicle_travels import mixer, parts_of, pc, picture, shown, with_logo  # noqa: F401

from fresing_render.blender import lamps, ops_truck_page as P, vehicle_combos as VC, vehicle_rig as VR, vehicle_sets as S, vehicle_trains as VT, vehicle_tyres as tyres, vehicles as B
from fresing_render.core.vehicles import combination as C, own as OW, spec as SP


def pair(scene):
    return one_mesh(scene, "truck", body="tractor"), one_mesh(scene, "semi_flat", (-25, 0))


def test_strip(scene):
    a, b = pair(scene)
    for f, v in [(1, 1.), (11, 5.)]:
        b["mine"] = v
        b.keyframe_insert('["mine"]', frame=f)
    ad = b.animation_data
    act, ad.action = ad.action, None
    s = ad.nla_tracks.new().strips.new("Rise", 1, act)
    s.use_animated_influence = True
    for f, v in [(1, 0.), (11, .5)]:
        s.influence = v
        s.keyframe_insert("influence", frame=f)
    scene.frame_set(11)
    was = b["mine"]
    c = VC.couple(scene, a, b)
    scene.frame_set(11)
    assert c.trailer["mine"] == pytest.approx(was) and was == 2.5
    assert B._moves(c.trailer, '["mine"]') and not B._moves(c.trailer, "hide_render")


def test_visibility(scene):
    a, b = pair(scene)
    for f, hidden in [(1, True), (11, False)]:
        b.hide_render = hidden
        b.keyframe_insert("hide_render", frame=f)
    scene.frame_set(1)
    c = VC.couple(scene, a, b)
    meshes = [o for o in c.trailer.children_recursive if B.PART in o]
    for f, hidden in [(1, True), (11, False), (1, True)]:
        scene.frame_set(f)
        assert meshes and all(o.hide_render == hidden for o in meshes)


def test_incoming(scene):
    b = B.add(scene, SP.new("semi_flat"), parts=True)
    legs = parts_of(b)["legs"]
    cam = bpy.data.cameras.new("Focus")
    cam.dof.focus_object = legs
    o = bpy.data.objects.new("Watcher", cam)
    scene.collection.objects.link(o)
    v = o.driver_add("location", 2).driver.variables.new()
    v.type, v.targets[0].id = "TRANSFORMS", legs
    words = " ".join(B.lost([(b, truck("tractor", "4x2"))]))
    assert "legs" in words and "driver" in words and "focus" in words


def test_refused(scene, monkeypatch):
    root = B.add(scene, mixer())
    light = next(o for o in root.children_recursive if lamps.LIGHT in o)
    light.keyframe_insert("location", frame=1)
    cargo = bpy.data.objects.new("Cargo", None)
    scene.collection.objects.link(cargo)
    cargo.parent = light

    def refuse(*args, **kw):
        raise ValueError("No picture")

    with monkeypatch.context() as patch:
        patch.setattr(B, "_logo_shapes", refuse)
        n, words = S.change_all(scene, [(root, with_logo(mixer()))])
    assert not n and words
    assert cargo.parent == light and light.animation_data.action
    # A successful edit that doesn't replace the shape also keeps the actual light.
    assert S.change_all(scene, [(root, {**B.spec(root), "word": "ABC"})]) == (1, [])
    assert cargo.parent == light and light.animation_data.action


def test_truck_stays(scene):
    top = VT.put(scene, whole(), 0, 0)
    tyres.put(VR.of_top(scene, top), "SOFT")
    assert VT.change(scene, VT.read(scene, top)[2], whole("semi_box_long")) == (2, [])
    assert tyres.get(VR.of_top(scene, top)) == "SOFT"


def test_ring():
    sp = whole("semi_long_flat")
    assert not C.bend(sp).ring
    text = C.bend_words(sp)[1]
    assert "7.66 m exceeds 7.20 m" in text and "king pin rule met" in text
    assert C.bend(whole("semi_flat_step")).road == pytest.approx(7.525, abs=.002)


def test_overload(scene):
    a = one_mesh(scene, "truck", design="truck_long_round", body="tractor", axles="4x2", permit="yes")
    b = one_mesh(scene, "semi_low", (-25, 0), design="semi_low_deep", load="block", load_length=7, load_width=3, load_height=3, weight=60, axles=3)
    with pytest.raises(RuntimeError, match="rests with .*which can carry"):
        VC.couple(scene, a, b)
    assert not VC.living(scene) and a.type == b.type == "MESH"


def test_logos(scene, pc, tmp_path):
    folder = pc.use("receiver")[OW.KIND]
    paths = []
    for name, width in [("A", 101), ("B", 60)]:
        data = Path(picture(tmp_path / (name + ".png"), width)).read_bytes()
        path = OW.save(with_logo(mixer()), folder, name, "0.2.700", logos={"Sample": data})
        P.look(path)
        paths.append(path)
    sp = P.load(paths[1])
    P.load(paths[0])
    assert P.look(P.keep(sp, "Copy B")).logos["Sample"] == data
    root = S.put(scene, sp, 0, 0)
    assert shown(root) == {(60, 33)}
    # Change opens from the project's text, with no reference to the department file.
    P.LIST["files"].clear()
    name, project = root.name, str(tmp_path / "placed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=project)
    bpy.ops.wm.open_mainfile(filepath=project)
    scene = bpy.context.scene
    root = scene.objects[name]
    old = B.spec(root)
    repaint = {**old, "paint": {**old["paint"], "scheme": "one", "c1": "RAL 3020"}}
    assert S.change_all(scene, [(root, repaint)]) == (1, [])
    assert shown(root) == {(60, 33)}
    assert S.change_all(scene, [(root, SP.change(B.spec(root), axles="6x4"))]) == (1, [])
    assert shown(root) == {(60, 33)}
    # Another file may explicitly supply a new picture under the same name.
    assert S.change_all(scene, [(root, P.load(paths[0]))]) == (1, [])
    assert shown(root) == {(101, 33)}
    assert S.change_all(scene, [(root, P.load(paths[1]))]) == (1, [])
    assert shown(root) == {(60, 33)}


@pytest.mark.parametrize("kind", ["city", "coach"])
def test_letters(scene, kind):
    sp = bus(kind, sign="F", number="F", **({"traffic": "left"} if kind == "coach" else {}))
    root = B.add(scene, sp)
    B.set_level(root, "NEAR")
    instances = met(scene, root)
    checked = 0
    for p in LAY(sp).pieces():
        if p.kind != "sign" or np.prod(p.turn) >= 0:
            continue
        want = np.concatenate([q.V for q in modular.placed(model(p), p).parts])
        got = [M[:3, :3] @ np.mean([v.co[:] for v in o.data.vertices], 0) + M[:3, 3] for o, M in instances
               if np.allclose(M[:3, 3], p.at, atol=1e-4) and len(o.data.vertices) == len(want)]
        assert any(np.allclose(x, want.mean(0), atol=1e-4) for x in got), (p.key, got, want.mean(0))
        checked += 1
    assert checked


def test_page_letters():
    from types import SimpleNamespace
    from fresing_render.core.vehicles import picture
    sp = bus(sign="F")
    d = SP.design_of(sp)
    sign = next(p for p in LAY(sp).pieces() if p.kind == "sign" and np.prod(p.turn) < 0 and p.module.id == "sign")
    frame = SimpleNamespace(limits=d.frame.limits, drawn=lambda *_: SimpleNamespace(pieces=lambda: [sign]))
    got = picture._put_together(SimpleNamespace(frame=frame), sp, "", "near")
    want = np.concatenate([q.V for q in modular.placed(model(sign), sign).parts])
    assert np.allclose(got["V"].mean(0), want.mean(0), atol=1e-4)
