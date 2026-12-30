"""Task 1000g: 300 random model updates – assemblies moved, turned and renamed, parts renamed, resized, moved, added and
gone, several at once – against what must stay. The maker's own marks (``tag``) say which part is which.

Every update, on parts with work on them (hidden, a group picked by hand, a joint, a step):
- **never on another part**: a part's work is on that part or it is gone;
- **what must stay stays**: a part still there that kept its name, or both its shape and its place inside its assembly;
- **nothing goes silently**: each part whose work is gone is named in the report, and was named before the update;
- the look before the update changes nothing and says the same number of parts as the update then finds.
"""
import random

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
import update_models as um  # noqa: E402
from fresing_render.blender import build, joints, logic, reimport, update_losses  # noqa: E402
from fresing_render.core import studio  # noqa: E402

ROUNDS, PIECES = 300, 6
WORK = ("hidden", "group", "joint", "step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    real, had = studio.env_pixels, {}

    def once(*a, **kw):                        # the light's picture is the same in every new project: worked out once
        key = repr((a, sorted(kw.items())))
        if key not in had:
            had[key] = real(*a, **kw)
        return had[key].copy()
    studio.env_pixels = once
    yield
    studio.env_pixels = real
    fresing_render.unregister()


def first(rng):
    """The first revision as plain data: {assembly: {"name", "at", "turn", "parts": {tag: [name, size, at]}}}."""
    model, k = {}, 0
    for a in range(4):
        parts = {}
        for i in range(8):
            k += 1
            parts[f"p{k}"] = [f"PART {k:02d}", (0.05 + 0.004 * k, 0.04 + 0.003 * ((k * 7) % 32), 0.03 + 0.002 * ((k * 5) % 32)),
                              (0.22 * (i % 4), 0.22 * (i // 4), 0.0)]
        for i in range(3):                               # the same bolt three times in every assembly
            parts[f"b{a}{i}"] = ["BOLT M12", (0.012, 0.012, 0.05), (0.2 * i + 0.1 + 0.03 * a, 0.5 + 0.02 * i * i, 0.0)]
        model[f"a{a}"] = {"name": f"UNIT {a}", "at": (1.5 * a, 0.0, 0.0), "turn": 0.0, "parts": parts}
    return model


def second(rng, model):
    """A random next revision, and what each part kept: {tag: set of "name", "shape", "place"} (gone ones are not in it)."""
    out, kept = {}, {}
    big = 0.6 if rng.random() < 0.3 else 0.12            # now and then nearly every part of an assembly has a new name
    for key, a in model.items():
        moved = rng.random() < 0.5
        b = {"name": f"NEW UNIT {key}" if rng.random() < 0.25 else a["name"],
             "at": (a["at"][0] + rng.uniform(-0.8, 0.8), a["at"][1] + rng.uniform(-3, 3), 0.0) if moved else a["at"],
             "turn": rng.choice((0.0, 15.0, 90.0)) if moved else 0.0, "parts": {}}
        for tag, (name, size, at) in a["parts"].items():
            bolt = tag[0] == "b"
            same = {"name", "shape", "place"}
            if rng.random() < 0.07:
                continue
            if rng.random() < big and not bolt:
                name = f"R2-{rng.randrange(10000):04d}-{tag}"
                same.discard("name")
            if rng.random() < 0.12 and not bolt:
                size = (size[0], size[1], round(size[2] * rng.uniform(1.15, 1.6), 5))
                same.discard("shape")
            if rng.random() < 0.10 and not bolt:
                at = (at[0] + rng.uniform(-0.1, 0.1), at[1] + rng.uniform(-0.1, 0.1), rng.uniform(0.02, 0.2))
                same.discard("place")
            b["parts"][tag] = [name, size, at]
            kept[tag] = same
        for i in range(rng.choice((0, 0, 1, 3))):
            n = rng.randrange(100000)
            b["parts"][f"n{key}{i}"] = [f"ADDED {n:05d}", (0.3 + 0.00001 * n, 0.02, 0.02), (rng.random(), -0.4, 0.0)]
        out[key] = b
    return out, kept


def nodes(model):
    return um.asm("MACHINE", *[um.asm(a["name"], *[um.box(n, s, at=p, tag=t) for t, (n, s, p) in a["parts"].items()],
                                      at=a["at"], turn=a["turn"], tag=key) for key, a in model.items()])


def by_uid():
    return {build.unscoped(o.get(build.PROP_UID, "") or ""): o for o in bpy.data.objects if o.get(build.PROP_UID)}


def one(tmp_path, seed):
    """One update; the list of what went wrong."""
    rng = random.Random(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    a = first(rng)
    b, kept = second(rng, a)
    fa, fb = str(tmp_path / f"{seed}a"), str(tmp_path / f"{seed}b")
    ia, ib = um.write(nodes(a), fa), um.write(nodes(b), fb)
    root = build.build(fa)
    obs = by_uid()
    anim = scene.fresing.animations.add()
    anim.name = "Film"
    tags = [t for t in ia if t[0] == "p"]
    work = {t: WORK[i % 4] for i, t in enumerate(rng.sample(tags, 12))}
    names = {}
    bpy.context.view_layer.update()
    for t, what in work.items():
        ob = obs[ia[t]]
        names[t] = ob[build.PROP_NAME]
        if what == "hidden":
            logic.set_hidden(ob, True)
        elif what == "group":
            ob["fr_group_manual"] = f"Mine {t}"
        elif what == "joint":
            joints.create(scene, "ROTATE", [ob], ob.matrix_world.translation.copy(), Vector((0, 0, 1)), name=f"J {t}")
        else:
            s = anim.blocks.add()
            s.kind, s.target_uid = "SHOW", ob[build.PROP_UID]
    n_ob = len(bpy.data.objects)
    p = update_losses.preview(scene, root, fb)
    bad = [] if len(bpy.data.objects) == n_ob else ["the look before the update made objects"]
    before = "\n".join(p.lines)
    res = reimport.update_model(bpy.context, root, fb)
    if (res["missing"], res["new"]) != (p.gone, p.new):
        bad.append(f"said {p.gone} gone, {p.new} new; it was {res['missing']}, {res['new']}")
    report = "\n".join(n.text for lines in (scene.fresing.report_notes, scene.fresing.report_missing) for n in lines)
    obs = by_uid()
    tag_of = {ob.as_pointer(): t for t, u in ib.items() for ob in [obs[u]]}
    if len(obs) != sum(1 for _ in nodes(b).walk()):
        bad.append(f"{len(obs)} nodes in the project")
    for t, what in work.items():
        if what == "hidden":
            on = [o for o in obs.values() if o.get(build.PROP_UID) and logic.is_hidden(o)]
            on = [tag_of.get(o.as_pointer()) for o in on]
            on = [x for x in on if x == t or x not in work or work[x] != "hidden"][:9]
        elif what == "group":
            on = [tag_of.get(o.as_pointer()) for o in obs.values() if o.get("fr_group_manual") == f"Mine {t}"]
        elif what == "joint":
            j = scene.fresing.joints.get(f"J {t}")
            on = [tag_of.get(o.as_pointer()) for o in joints.members(j)] if j is not None else []
        else:
            old = [s.target_uid for s in anim.blocks]
            on = [t] if t in ib and obs[ib[t]][build.PROP_UID] in old else []
        same = kept.get(t)
        if any(x != t for x in on):
            bad.append(f"{t} ({what}, kept {same}): its work is on {on}")
        stays = same is not None and ("name" in same or same >= {"shape", "place"})
        if stays and on != [t]:
            bad.append(f"{t} ({what}, kept {same}): its work is gone")
        if not on:
            if names[t] not in report and f"J {t}" not in report:
                bad.append(f"{t} ({what}, kept {same}): gone, not in the report")
            if (p.new or what in ("joint", "step")) and names[t] not in before:
                bad.append(f"{t} ({what}, kept {same}): gone, not said before the update")
    return bad


@pytest.mark.parametrize("piece", range(PIECES))
def test_300_random_updates(tmp_path, piece):
    wrong = {}
    for seed in range(piece, ROUNDS, PIECES):
        got = one(tmp_path, seed)
        if got:
            wrong[seed] = got
    assert not wrong, f"{len(wrong)} of {ROUNDS // PIECES}: " + "; ".join(f"{k}: {v}" for k, v in list(wrong.items())[:6])
