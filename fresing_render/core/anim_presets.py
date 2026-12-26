"""Ready-made steps for the + of 6 Animation (task 0480e, study 0480 pick B): four groups of ordinary steps a beginner
adds in one click. No Blender here: ``plan`` says which steps a group adds, in which order, with which times; the
operator in ``blender/ops_anim_presets.py`` writes them as normal steps (the user can change every one afterwards).

The groups
    APART    Take apart · hold · back: an Assembly sequence "Take apart", a hold, the same sequence "Put together"
    EXPLODE  Explode · hold · back: "Explode to <view>" 0 → 100 %, the same view 100 → 100 % (the hold), 100 → 0 %
    TURN     Turn around: a Camera step that orbits 360° round the model at an even speed
    FLY      Fly through the cameras: a Camera step that flies a path through the saved cameras, in their order

Times (seconds) are sensible defaults, not the film's length: a group is added after the last step and the film grows
by its length. A take-apart's time per part is chosen so each way lasts about ``APART_RUN`` s whatever the number of
parts (as the one-click product video does), at most 1 s a part.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import sequence as seq_core

APART, EXPLODE, TURN, FLY = "APART", "EXPLODE", "TURN", "FLY"
PRESETS = (APART, EXPLODE, TURN, FLY)

APART_RUN = 4.0          # one way of a take-apart, s
APART_OVERLAP = 50.0     # %
HOLD = 2.0               # the hold in the middle of a take-apart or an explode, s
EXPLODE_RUN = 3.0        # one way of an explode, s
TURN_S = 8.0             # once round
FLY_LEG = 3.0            # from one saved camera to the next
FLY_MIN = 6.0
MAX_PART_TIME = 1.0
MIN_PART_TIME = 0.05     # (the setting's own minimum)


@dataclass
class Step:
    kind: str                         # a step kind of props.BLOCK_KINDS
    duration: float
    start_rule: str = "AFTER"         # "AFTER": after the one above; "AT": ``gap`` s after the step above ends
    gap: float = 0.0
    easing: str = "SMOOTH"
    settings: dict = field(default_factory=dict)


TITLES = {
    APART: "Take apart · hold · back",
    EXPLODE: "Explode · hold · back",
    TURN: "Turn around",
    FLY: "Fly through the cameras",
}

TIPS = {
    APART: (f"Adds 2 steps: the selected sub-assembly (else the whole model) taken apart part by part "
            f"(about {APART_RUN:.0f} s), {HOLD:.0f} s held apart, then put together again (about {APART_RUN:.0f} s). "
            "Fasteners go first. Change any of the steps afterwards"),
    EXPLODE: (f"Adds 3 steps from an exploded view: explode 0 → 100 % ({EXPLODE_RUN:.0f} s), hold at 100 % "
              f"({HOLD:.0f} s), back 100 → 0 % ({EXPLODE_RUN:.0f} s). Pick the view, or make one of the whole model now "
              "(by assembly level)"),
    TURN: f"Adds 1 step: the camera goes once round the model at an even speed ({TURN_S:.0f} s)",
    FLY: (f"Adds 1 step: the camera flies a smooth path through your saved cameras (5 Scene & Render > Cameras) in "
          f"their order, looking at the model ({FLY_LEG:.0f} s from one camera to the next). Needs two saved cameras"),
}


def part_time(n: int, run: float = APART_RUN, overlap: float = APART_OVERLAP) -> float:
    """The time per part that makes a take-apart of ``n`` parts last about ``run`` seconds."""
    one = seq_core.duration(n, 1.0, overlap / 100.0)
    if one <= 0.0:
        return MAX_PART_TIME
    return min(MAX_PART_TIME, max(MIN_PART_TIME, run / one))


def plan(preset: str, *, n_parts: int = 0, n_cameras: int = 0, view: str = "") -> list[Step]:
    """The steps of one ready-made group, top to bottom. ``n_parts``: the parts a take-apart moves; ``n_cameras``: the
    saved cameras a fly-through goes through; ``view``: the exploded view's name. The steps get no names of their
    own: the list's labels are made from them (and follow a renamed view)."""
    if preset == APART:
        pt = part_time(n_parts)
        run = seq_core.duration(n_parts, pt, APART_OVERLAP / 100.0)
        common = {"seq_part_time": pt, "seq_overlap": APART_OVERLAP}
        return [Step("SEQUENCE", run, settings={"seq_mode": "APART", **common}),
                Step("SEQUENCE", run, start_rule="AT", gap=HOLD,
                     settings={"seq_mode": "TOGETHER", **common})]
    if preset == EXPLODE:
        return [Step("XVIEW", EXPLODE_RUN, settings={"xview": view, "xview_from": 0.0, "xview_to": 100.0}),
                Step("XVIEW", HOLD, easing="LINEAR",
                     settings={"xview": view, "xview_from": 100.0, "xview_to": 100.0}),
                Step("XVIEW", EXPLODE_RUN, settings={"xview": view, "xview_from": 100.0, "xview_to": 0.0})]
    if preset == TURN:
        return [Step("CAMERA", TURN_S, easing="LINEAR",
                     settings={"camera_mode": "ORBIT", "orbit_angle_deg": 360.0})]
    if preset == FLY:
        legs = max(1, n_cameras - 1)
        return [Step("CAMERA", max(FLY_MIN, FLY_LEG * legs),
                     settings={"camera_mode": "PATH", "path_look": "MODEL", "path_from_here": False})]
    raise ValueError(f"unknown ready-made group {preset!r}")


def length(steps: list[Step]) -> float:
    """The seconds a group adds to the end of the film."""
    return sum(st.duration + (st.gap if st.start_rule == "AT" else 0.0) for st in steps)


def refusal(preset: str, *, n_parts: int = 0, n_cameras: int = 0, has_model: bool = True) -> str:
    """Why a group cannot be added (plain words), or ''."""
    if preset in (APART, EXPLODE) and not has_model:
        return "Import a model first"
    if preset == APART and n_parts < 2:
        return "Nothing to take apart here: pick a sub-assembly with at least two parts (2 Structure)"
    if preset == FLY and n_cameras < 2:
        return "Save at least two cameras first (5 Scene & Render > Cameras)"
    return ""
