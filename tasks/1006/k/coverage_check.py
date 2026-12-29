"""Additional small pairs for the registered step families missing from the large runs."""
import sys
from pathlib import Path
import bpy
import fresing_render
from fresing_render.blender import steps, tour
from trial import STOPS, start, run

MORE = ("film_things", "fade", "camera_moves", "play_view", "vessel_work", "cylinder", "mechanism",
        "screen_step", "ground_cut", "transporter_corner", "cable_lift")


def return_cover(anim):
    out = next(b for b in anim.blocks if b.kind == "FADE_OUT")
    b = anim.blocks.add()
    b.kind, b.start, b.duration = "FADE_IN", 2.0, .9
    b.target_uid, b.target_name, b.fade_xray = out.target_uid, out.target_name, True


if __name__ == "__main__":
    start()
    folder = Path(sys.argv[1]).resolve()
    missing = {tour.find(s).set for s in MORE} - set(tour.made_sets(str(folder), "1006k"))
    if missing:
        result = tour.build_all(str(folder), "1006k", only=tuple(missing))
        assert not result["errors"], result["errors"]
    found = set()
    for stop in STOPS + MORE:
        st = tour.find(stop)
        bpy.ops.wm.open_mainfile(filepath=tour.set_path(str(folder), "1006k", st.set), load_ui=False)
        anim = bpy.context.scene.fresing.animations[st.animation]
        if stop == "fade":
            return_cover(anim)
        kinds = {b.kind for b in anim.blocks if b.enabled}
        found.update(kinds)
        print("kinds", stop, sorted(kinds), flush=True)
    print("missing", set(steps.ids()) - found, flush=True)
    assert found == set(steps.ids())
    for stop in MORE:
        for mode in ("plain", "blocks"):
            if not (folder / f"{stop}-100-{mode}.json").exists():
                run(folder, stop, 100, mode, return_cover if stop == "fade" else None)
    fresing_render.unregister()
