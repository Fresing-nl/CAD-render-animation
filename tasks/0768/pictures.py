"""Task 0768's pictures (tasks/0768/*.png): the app's own numbers on the invented test models, drawn with matplotlib.

    ~/venv/bin/python tasks/0768/pictures.py          (from the repository's top folder; Blender as a Python module)

carried_rollers.png   the deck rollers under the carried cable (test_carried.step): their turn along the animation
speed_from_ship.png   the layback of the sailing ship's cable (test_moving.step) with Speed from = the slide joint
winch_add_drum.png    Add drum on the winch whose drum is no sub-assembly: what turns, and the wire kept (items 4, 6, 9)
reaches_later.png     "Only when the cable reaches it" on test_later.step, the row drawn under the pulley (item 5)
"""
import math
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests"), os.path.join(ROOT, "tools")]
os.chdir(ROOT)
import numpy as np  # noqa: E402
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import animation, build, joints, paths, paths_sea, spool  # noqa: E402
import test_cable_carried_0768 as TC  # noqa: E402
import test_add_drum_0768 as TD  # noqa: E402
import test_cable_items_0768 as TI  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp()


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=110)
    plt.close(fig)
    print("wrote", name)


def carried_rollers():
    sc = TC.load(TMP)
    TC.carried(sc)
    animation.bake(sc, sc.fresing.animations[0])
    frames = list(range(sc.frame_start, sc.frame_end + 1))
    vals = np.array([TC.values_at(sc, f) for f in frames])
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    for k, x in enumerate(TC.M.ROLLERS_X):
        ax.plot(frames, np.degrees(vals[:, k]), lw=2, label=f"DECK ROLLER at x {x / 1000:.0f} m – 0768")
    ax.plot(frames, np.zeros(len(frames)), "k--", lw=1.5, label="both rollers before 0768 (stood still)")
    want = math.degrees(TC.TRAVEL / (TC.M.ROLLER_R * TC.MM))
    ax.axhline(want, color="grey", lw=0.8)
    ax.text(frames[0], want, f" 3 m / r 0.15 m = {want:.0f}°", va="bottom", fontsize=8)
    ax.set_xlabel("frame (the carriage moves 3 m in 2 s)")
    ax.set_ylabel("roller turn (°)")
    ax.set_title("A cable carried by a moving carriage: the deck rollers it is dragged over")
    ax.legend(fontsize=8, loc="center right")
    save(fig, "carried_rollers.png")


def speed_from_ship():
    # measured on the web machine (bpy module), test_moving.step at 3 kn, Speed from = the slide joint "Travel"
    # (10.5 m aft): before 0768 the travel was counted twice; after it matches the cable's own standing speed joint
    frames = [1, 51, 101, 151, 226, 289]
    before = [20.00, 2.47, 0.00, 0.00, 0.00, 1.42]
    after = [20.00, 12.93, 10.67, 11.35, 1.15, 36.05]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ax.plot(frames, before, "o--", color="tab:red", label="Speed from = Travel, before 0768")
    ax.plot(frames, after, "o-", color="tab:green", lw=2,
            label="Speed from = Travel, 0768 (= the cable with a speed joint of its own)")
    ax.set_xlabel("frame")
    ax.set_ylabel("layback (m)")
    ax.set_title("A cable on a sailing ship, its speed from the slide joint that carries it")
    ax.legend(fontsize=8)
    save(fig, "speed_from_ship.png")


def _xz(ob):
    m = np.array(ob.matrix_world)
    v = np.array([p.co for p in ob.data.vertices])
    w = v @ m[:3, :3].T + m[:3, 3]
    return w[:, 0], w[:, 2]


def _draw(ax, ob, colour):
    """The part seen from the side (-Y): its triangles, filled lightly."""
    from matplotlib.collections import PolyCollection
    x, z = _xz(ob)
    xz = np.stack([x, z], axis=1)
    ob.data.calc_loop_triangles()
    tris = np.array([t.vertices[:] for t in ob.data.loop_triangles])
    ax.add_collection(PolyCollection(xz[tris], facecolors=colour, edgecolors="none", alpha=0.18))


def winch_add_drum():
    sc = TD.load(TMP)
    TD._own_sheave_joint(sc)
    TD.wire(sc)
    sp = spool.add(sc, "DRUM", TD.named(sc, "DRUM FLANGE"), "Winch wire", axis=TD.AXIS)   # clicked on a flange
    j = joints.find(sc, sp.joint)
    turning = {o.name for o in joints.members(j)}
    for o in list(turning):
        turning |= {c.name for c in bpy.data.objects[o].children_recursive}
    it = paths.find(sc, "Winch wire")
    fig, ax = plt.subplots(figsize=(8.0, 4.2))
    for ob in sc.objects:
        if ob.type != "MESH" or ob.get(build.PROP_KIND) != "part" or not len(ob.data.vertices) or ob.hide_get():
            continue
        name = ob.get(build.PROP_NAME) or ob.name
        if name in ("DECK", "SLIDE WAY", "CARRIAGE", "CLAMP", "END POST", "ROLLER STAND", "DECK ROLLER", "WINCH WIRE"):
            continue
        _draw(ax, ob, "tab:red" if ob.name in turning else "0.4")
    pts = np.asarray(paths.shape_now(sc, it), dtype=float)
    ax.plot(pts[:, 0], pts[:, 2], color="tab:blue", lw=2, label="the wire (drawn by the app)")
    ax.scatter([], [], color="tab:red", s=30, alpha=0.5, label="turns with the drum: barrel, flanges, shaft")
    ax.scatter([], [], color="0.4", s=30, alpha=0.5, label="stays: winch frame, motor, lead sheave, posts")
    lo, hi = spool.fleet(sc, sp)
    c = next(c for c in it.contacts if c.name == "LEAD SHEAVE")
    ax.set_title(f"Add drum, clicked on a flange: '{sp.part.get(build.PROP_NAME)}' found; wire from the drum, end on "
                 f"'{it.b_part.get(build.PROP_NAME)}'\nfleet angle {math.degrees(max(lo, hi)):.1f}°; the lead sheave "
                 f"follows at {c.ratio:+.4f}°/mm{', ' + c.note if c.note else ', no note'}", fontsize=9)
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.set_xlabel("x (m)")
    ax.set_ylabel("z (m)")
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3)
    save(fig, "winch_add_drum.png")


def reaches_later():
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 2.6), sharey=True)
    for ax, deg in zip(axes, (0.0, 8.0)):
        sc = TI.later.__wrapped__(TMP)              # drawn round the pulley's underside (the only side in the CAD pose)
        k = TI.pulley_index(sc)
        real = paths._lifted_in_cad                 # the case of 0758: clear of the pulley on either side
        paths._lifted_in_cad = lambda scene, item, index: (True, True, 0.0)
        try:
            paths.set_reaches_later(sc, TI.wire(sc), k, True)
        finally:
            paths._lifted_in_cad = real
        arm = TI.named(sc, "TILT ARM.ASM")
        with joints._batch(sc, objs=[arm]):
            joints.create(sc, "ROTATE", [arm], TI.Vector(TI.L.PIVOT) * TI.MM, TI.Vector((0.0, -1.0, 0.0)), name="Tilt")
        joints.set_value(joints.find(sc, "Tilt"), math.radians(deg))
        TI.update()
        paths.refresh(sc, force=True)
        TI.update()
        _draw(ax, TI.named(sc, "PULLEY"), "0.4")
        pts = np.asarray(paths.shape_now(sc, TI.wire(sc)), dtype=float)
        ax.plot(pts[:, 0], pts[:, 2], color="tab:blue", lw=2)
        ax.set_title(f"arm tilted up {deg:.0f}°: " + ("straight past, the pulley not reached yet" if deg == 0.0
                                                     else "over the pulley's top"), fontsize=9)
        ax.autoscale_view()
        ax.set_aspect("equal")
        ax.set_xlabel("x (m)")
    axes[0].set_ylabel("z (m)")
    fig.suptitle("\"Only when the cable reaches it\" ticked on a row drawn under the pulley: the cable takes the side "
                 "that faces its run (before 0768: stayed under, through the arm)", fontsize=9)
    save(fig, "reaches_later.png")


if __name__ == "__main__":
    which = sys.argv[1:] or ["carried", "ship", "winch", "later"]
    if "carried" in which:
        carried_rollers()
    if "ship" in which:
        speed_from_ship()
    if "winch" in which:
        winch_add_drum()
    if "later" in which:
        reaches_later()
