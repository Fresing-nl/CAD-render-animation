"""1042d · Sweep the Full rigid assemblies over every pair of controls.

Each pair of rigid groups only needs testing once per distinct relative
position. Use one group's local frame to prune by boxes, then the regular
detailed checker on the actual meshes. Rams and reeved lines change shape
and are checked separately in test_machine_reach_full and reach_checks.
"""
from collections import defaultdict
from itertools import combinations, product
from pathlib import Path
import math
import sys

import bpy  # noqa: F401
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fresing_render.core import build_check as check, clash
from fresing_render.core.vehicles import machine_frame as frame, modular


def groups(lay):
    parts, hinges = defaultdict(list), {}
    pieces = lay.full_pieces(True)
    for pc in pieces[:len(lay.rig.puts)]:
        model = modular.spun(modular.model_of(pc, "full", True, frame.BUDGET), pc)
        for key, move in check.joints(model).items():
            hinges[key] = (pc.node, move)
        for p in model.parts:
            if len(p.T):
                group = p.node if p.node in hinges else pc.node
                parts[group].append(check._Part(len(parts[group]), p))
    return parts, hinges


def positions(lay, hinges, names):
    limits = {q.id: (q.lo, q.hi) for q in lay.rig.moves}
    for key, (_, m) in hinges.items():
        limits[key] = (m.lo, m.hi)
    poses = []
    for a, b in combinations(limits, 2):
        poses.extend({a: x, b: y} for x, y in product(np.linspace(*limits[a], 25), np.linspace(*limits[b], 25)))
    mats = {n: np.empty((len(poses), 4, 4)) for n in names}
    for i, pose in enumerate(poses):
        ms = lay.rig.solve({**lay.pose, **pose}).M
        for key, (parent, move) in hinges.items():
            assert move.how == "turn"
            ms[key] = ms[parent] @ clash.rotation_about(np.array(move.at), np.array(move.axis), math.radians(pose.get(key, 0)))
        for n in mats:
            mats[n][i] = ms[n]
    return poses, mats


def bounds(parts):
    lo = np.array([p.lo for p in parts])
    hi = np.array([p.hi for p in parts])
    return lo, hi, (lo+hi)/2, (hi-lo)/2


def relative_tests(fixed, other, transforms, poses):
    lo, hi, _, _ = bounds(fixed)
    _, _, mids, radii = bounds(other)
    # Identical when both controls move a shared ancestor. Round far below
    # the mesh tolerance and test the original, unrounded matrix.
    keys = transforms[:, :3].reshape(-1, 12).round(8)
    keys[keys == 0] = 0
    _, unique = np.unique(keys.view('V96').ravel(), return_index=True)
    low, high = lo.min(0), hi.max(0)
    for i in unique:
        R, t = transforms[i, :3, :3], transforms[i, :3, 3]
        mid, extent = mids @ R.T + t, radii @ abs(R.T)
        a, b = mid-extent, mid+extent
        for j in np.flatnonzero(((a <= high) & (b >= low)).all(1)):
            moved = None
            for k in np.flatnonzero(((lo <= b[j]) & (hi >= a[j])).all(1)):
                if not check._candidate(fixed[k], other[j]):
                    continue
                if moved is None:
                    moved = check._Part(len(fixed) + j, other[j].p.moved(R, t))
                fault = check._overlap(fixed[k], moved, detailed=True)
                if fault:
                    yield fault.names, poses[i], fault.depth


def sweep(kind):
    sp = next(iter(frame.starts(kind).values()))[1]
    lay = frame.FRAME.layout(sp)
    parts, hinges = groups(lay)
    print(kind, {k: len(v) for k, v in parts.items()}, 'hinges', list(hinges))
    poses, mats = positions(lay, hinges, parts)
    print(kind, len(poses), 'paired positions')
    faults = {}
    inverse = {}
    for a, b in combinations(sorted(parts, key=lambda k: -len(parts[k])), 2):
        if a not in inverse:
            inverse[a] = np.linalg.inv(mats[a])
        for pair, pose, depth in relative_tests(parts[a], parts[b], inverse[a] @ mats[b], poses):
            if (a, b, pair) not in faults:
                print(a, b, pair, pose, depth)
            faults[a, b, pair] = pose
    print(kind, len(faults), 'contact pairs')
    return len(faults)


if __name__ == '__main__':
    total = 0
    for name in sys.argv[1:] or ['reach_stacker', 'reach_truck']:
        total += sweep(name)
    raise SystemExit(int(total > 0))
