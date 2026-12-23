"""Test tour set "free_way": how far a joint goes until something touches (task 0852j) – its build and its two stops.

The test mill in its enclosure, no joint made: Find joints… lists the parts that touch nothing, proposes the two sliding
doors as a guess and says how far each joint goes; Find the limits in a joint's box does it for a joint that exists."""

from __future__ import annotations

from ...core import places
from ..tour import Build, MOTION, _check, _shot, _update, stop, tour_set
from .findjoints import clear


@tour_set("free_way", "How far a joint goes", "test_mill_cabinet.step", added="next", order=658)
def build_free_way(b: Build):
    """The mill as it is imported: nothing moves yet."""
    _shot(b, "@find_joints_left")
    _shot(b, "@joint_limits")


def _open(scene):
    from .. import panels
    clear(scene)
    try:
        panels.open_to("FRESING_PT_joints")
    except Exception:  # noqa: BLE001 - the stop still opens
        pass


def _names(f, p) -> set:
    return {f.parts[i].name for i in p.moving}


def check_found(scene) -> str:
    """What the window lists: also the PC check's line (``pccheck/lines/motion.py``)."""
    from ...core import find_joints as F
    from .. import auto_joints as A
    clear(scene)
    f = A.look(scene)
    doors = [r for r in A.rows() if r.name.startswith("SLIDING DOOR")]
    _check(len(doors) == 2 and all(r.source == "guess" and not r.ticked for r in doors), f"the sliding doors: {doors}")
    z = next(p for p in f.proposals if "SPINDLE HOUSING" in _names(f, p))
    _check("RELEASE BUTTON" in _names(f, z), "the release button stays behind when the spindle housing moves")
    said = F.loose_title(A.loose())
    _check(said == "5 parts touch nothing", f"it says: {said}")
    way = A.way(z.id)
    _check(way is not None and abs(way.minus.way - 0.092) < 2e-4 and way.minus.hit == "TABLE",
           f"the spindle goes {way.text() if way else '?'}")
    clear(scene)
    return f"{said}; two doors as a guess; the spindle: {way.text()}"


def _with_z(scene):
    """The mill with its joints made, no limits set; the Z joint picked."""
    from .. import auto_joints as A
    clear(scene)
    f = A.look(scene)
    z = next(p.id for p in f.proposals if "SPINDLE HOUSING" in _names(f, p))
    had = dict(A.OPTIONS)
    A.OPTIONS.update(limits=False, leave=False)
    try:
        res = A.make(scene, record=False)
    finally:
        A.OPTIONS.update(had)
    name = next(n for rid, _kind, n in res["made"] if rid == z)
    s = scene.fresing
    s.joints_index = next(k for k, j in enumerate(s.joints) if j.name == name)
    _update()
    return s.joints[s.joints_index]


def _setup_limits(scene):
    _open(scene)
    _with_z(scene)


def check_limits(scene) -> str:
    """Find the limits on the mill's Z: from the table to the top of its rail."""
    from .. import free_way, joints
    j = _with_z(scene)
    _check(not j.use_limits, "the joint has limits already")
    free_way.find(scene, j)
    said = free_way.apply(scene, j)
    lo, hi = joints.limits(j)
    _check(j.use_limits and abs(lo + 0.092) < 2e-4 and abs(hi - 0.42) < 2e-4,
           f"limits {lo * 1000:.1f} … {hi * 1000:.1f} mm instead of -92 … 420")
    free_way.apply(scene, j, 0.005)
    lo, _hi = joints.limits(j)
    _check(abs(lo + 0.087) < 2e-4, f"with 5 mm left the lowest is {lo * 1000:.1f} mm instead of -87")
    clear(scene)
    return said


stop("find_joints_left", MOTION, "free_way", "Find joints: what touches nothing, and the doors",
     "4 Motion > Joints: click Find joints…. Each row says how far the joint goes and which parts meet there (Z: down until "
     "the end mill meets the table). The two sliding doors are there as a guess, not ticked. Below the list: 5 parts touch "
     "nothing – click RELEASE BUTTON: it shows in the view, and it goes along with the spindle housing.",
     where=places.where("FRESING_PT_joints"), since="next", setup=_open, check=check_found, order=1048)
stop("joint_limits", MOTION, "free_way", "Find the limits of a joint",
     "4 Motion > Joints with the Z joint picked: click Find the limits. Min and Max become −92 and 420 mm; the line under the "
     "button says why: the end mill meets the table, and the rail ends. Tick Leave 5 mm and click again: −87 mm.",
     where=places.where("FRESING_PT_joints"), since="next", setup=_setup_limits, check=check_limits, order=1049)
