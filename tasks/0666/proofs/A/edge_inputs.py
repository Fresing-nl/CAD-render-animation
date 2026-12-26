"""Edge inputs a user can reach from the page or the view: does anything raise a traceback (not a WorkshopError in
words), or leave the scene not equal to a fresh build?"""
import traceback

from _common import MW, W, bpy, example, say

CASES = [
    ("corner A onto corner B (zero-length wall)", lambda sc: MW.move_corner(sc, "A", 26.0, 0.0)),
    ("corner A onto corner F's wall line", lambda sc: MW.move_corner(sc, "A", 0.0, 22.0)),
    ("corner B across wall E-F (rooms cross)", lambda sc: MW.move_corner(sc, "B", 26.0, 30.0)),
    ("opening wider than its wall", lambda sc: MW.set_opening(sc, "o5", width=60.0)),
    ("opening at past the wall end", lambda sc: MW.set_opening(sc, "o5", at=1.0e5)),
    ("opening height above eaves", lambda sc: MW.set_opening(sc, "o1", height=60.0)),
    ("window sill + height above eaves", lambda sc: MW.set_opening(sc, "o5", sill=60.0)),
    ("wall bulge 2 (full half circle)", lambda sc: MW.set_wall(sc, "wCD", bulge=2.0)),
    ("wall bulge -2 on a shared wall", lambda sc: MW.set_wall(sc, "wBE", bulge=-2.0)),
    ("wall thickness 1.0 on shared wall", lambda sc: MW.set_wall(sc, "wBE", thickness=1.0)),
    ("room eaves 1.8 (doors 4.5 m high)", lambda sc: MW.set_room(sc, "hall", eaves=1.8)),
    ("room pitch 45, ridge short, overhang 5", lambda sc: MW.set_room(sc, "hall", pitch=45.0, ridge="short", overhang=5.0)),
    ("room ridge angle 720", lambda sc: MW.set_room(sc, "hall", ridge=720.0)),
    ("room lamp spacing 0.5 (many lamps)", lambda sc: MW.set_room(sc, "hall", lamp_spacing=0.5)),
    ("room column bay 0.5 grid", lambda sc: MW.set_room(sc, "hall", columns="grid", column_bay=0.5, column_across=0.5)),
    ("room roof lights 6 width 20", lambda sc: MW.set_room(sc, "hall", roof_lights=6, light_width=20.0)),
    ("column section garbage", lambda sc: MW.set_column(sc, MW.add_column(sc, 5.0, 5.0), section="XYZ 99")),
    ("column height 1000", lambda sc: MW.set_column(sc, MW.add_column(sc, 6.0, 6.0), height=1000.0)),
    ("column outside every room", lambda sc: MW.add_column(sc, 500.0, 500.0)),
    ("room name with quotes/newline", lambda sc: MW.set_room(sc, "hall", name='Hal "1"\nx')),
    ("remove the shared wall", lambda sc: MW.remove_wall(sc, "wBE")),
    ("remove corner A", lambda sc: MW.remove_corner(sc, "A")),
]

for title, fn in CASES:
    sc = example()
    try:
        fn(sc)
    except W.WorkshopError as e:
        say("fine", f"{title}: refused in words: {e}")
        continue
    except Exception as e:  # noqa: BLE001
        tb = traceback.format_exc().strip().splitlines()
        say("FOUND", f"{title}: {type(e).__name__}: {e} | {tb[-3].strip()}")
        continue
    try:
        n = len(MW.objects(sc))
        probs = MW.problems(sc)
        say("ok", f"{title}: {n} parts; problems: {probs[:2]}{' …' if len(probs) > 2 else ''}")
    except Exception as e:  # noqa: BLE001
        say("FOUND", f"{title}: problems() raised {type(e).__name__}: {e}")
