"""Fleet-angle entry: the test drum without its level wind; the fairlead set sideways for 0..±3° (and more)."""
from h import *
from fresing_render.blender import spool, paths, joints
from fresing_render.core import spool as S
sc = fresh("test_spool.step"); spool.set_up_test_model(sc)
sp = spool.find(sc, "Drum")
spool.remove_follower(sc, sp, 0); upd(); paths.refresh(sc, force=True)
sp = spool.find(sc, "Drum"); it = paths.find(sc, sp.cable)
lw = joints.find(sc, "Level wind"); cj = joints.find(sc, it.joint)
print("followers", len(sp.followers), "level wind", joints.get_value(lw), "cable", joints.get_value(cj))

def world_rope(Ls):
    """the drawn rope's points (spool frame with phase) -> world, matched against shape_now[0] (try the frames)."""
    p = np.asarray(spool.rope_point(sc, sp, np.asarray(Ls)), float)
    return p

def measure(tag):
    sp_ = spool.find(sc, "Drum"); it_ = paths.find(sc, sp_.cable)
    shape = np.asarray(paths.shape_now(sc, it_), float)
    pay = spool.payout(sc, sp_); Lv = float(sp_.wound) - pay
    rope = world_rope(np.linspace(Lv - 0.06, Lv, 13))
    # put the rope into world: try the owner object's matrix and the part's
    cands = {}
    F = np.asarray(spool.frame_cad(sc, sp_, {}), float)
    cands["frame_cad"] = (F[:3, :3] @ rope.T).T + F[:3, 3]
    F = np.asarray(spool.frame_cad(sc, sp_, {}), float)
    best = min(cands, key=lambda n: np.linalg.norm(cands[n][-1] - shape[0]))
    rw = cands[best]
    join = float(np.linalg.norm(rw[-1] - shape[0]))
    P = np.vstack([rw[:-1], shape])
    v = np.diff(P, axis=0); ln = np.linalg.norm(v, axis=1); keep = ln > 1e-7
    u = v[keep] / ln[keep, None]
    ang = np.degrees(np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1)))
    nr = len(rw) - 1
    at_leave = ang[nr - 2: nr + 2].max()
    first_free = ang[nr: nr + 30].max()
    # fleet angle of the free span: the drum axis (world)
    ax = F[:3, 2]
    straight = shape[min(25, len(shape)-1)] - shape[12]
    fleet = math.degrees(math.asin(abs(np.dot(straight / np.linalg.norm(straight), ax / np.linalg.norm(ax)))))
    # sheave entry: biggest turn between neighbours over the whole free cable vs its own spacing
    allmax = ang[nr:].max(); where = int(np.argmax(ang[nr:]))
    print(f"{tag:28s} frame {best} join {join*1000:.2f} mm | fleet here {fleet:.2f}° | turn at the leave point {at_leave:.2f}° "
          f"| max turn first 30 pts {first_free:.2f}° | max turn whole cable {allmax:.2f}° at pt {where}/{len(shape)} "
          f"(seg {ln[keep][nr+where]*1000:.1f} mm) | flange fleet {[round(math.degrees(x),2) for x in spool.fleet(sc, sp_)]} | {spool.status(sc, sp_)[0][:60]}", flush=True)
    return shape

for y in (0.0, 0.010, 0.020, 0.042, -0.042, 0.080, -0.12):
    joints.set_value(lw, y); upd(); paths.refresh(sc, force=True)
    measure(f"level wind y {y*1000:+.0f} mm")
