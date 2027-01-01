"""Pictures of boat, car, machine and truck trailers for the owner's OK (task 0884h), with ``make_pictures_f.py``'s stage and views:

    ~/venv/bin/python tasks/0884/make_pictures_h.py <folder> [--width 960] [--samples 16] [--only sheet,sheet] [--part 1/3] [--named word,word] [--shot …]
    ~/venv/bin/python tasks/0884/make_pictures_h.py <folder> --sheets        (the pictures in <folder> -> tasks/0884/img/0884h-<sheet>.jpg, ImageMagick)"""
import os
import subprocess
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_pictures_f as F  # noqa: E402

_BAR = "truck_site:body=flat+rear=lamps,underrun,drawbar"
_ON = {"semi_boat_motor": "truck_long_round", "semi_boat_sail": "truck_long_square", "semi_boat_long": "truck_long_round", "trailer_boat_slip": _BAR, "trailer_boat_rib": "truck_town:rear=lamps,underrun,drawbar",
       "semi_cars_open": "truck_long_square", "semi_cars_closed": "truck_long_round", "trailer_cars_open": "truck_town:body=car_transporter+body_hitch=drawbar+body_length=6.4", "trailer_machine_three": _BAR, "trailer_machine_five": _BAR, "semi_trucks_open": "truck_long_round"}
_ALL = ["semi_boat_motor", "semi_boat_sail", "semi_boat_long", "trailer_boat_yard", "trailer_boat_slip", "trailer_boat_rib", "semi_cars_open", "semi_cars_closed", "trailer_cars_open", "trailer_machine_three", "trailer_machine_five",
        "semi_trucks_open"]
_TITLE = dict(zip(_ALL, ["motor boat", "sailing boat", "large yacht", "yard trailer", "slipway", "inflatables", "cars, open", "cars, closed", "cars behind a truck", "machine, 3 axles", "machine, 5 axles", "trucks and buses"]))
SHEETS = {
    "on-a-truck": (3, {_TITLE[i]: f"{i}@front&{t}" for i, t in _ON.items()}),
    "alone": (4, {_TITLE[i]: f"{i}@front" for i in _ALL}),
    "open": (4, {
        "yard: up, under the boat": "trailer_boat_yard@leftrear", "yard: sunk, arms away": "trailer_boat_yard:set_down=low+arms=away@leftrear", "yard: beams out, way in free": "trailer_boat_yard:load=none+keel_beams=out+arms=away@leftrear",
        "arms swung away": "semi_boat_motor:arms=away@rear", "cars: decks down, ramps out": "semi_cars_open:body_loading=yes@rear", "closed: gate down": "semi_cars_closed:car_doors=rear@rear", "closed: side door open too": "semi_cars_closed:car_doors=open@leftrear",
        "closed, empty: two decks inside": "semi_cars_closed:car_doors=rear+body_carries=none@rear", "truck's trailer: loading": "trailer_cars_open:body_loading=yes@rear", "machine: ramps down": "trailer_machine_three:ramps=down@rear", "5 axles: ramps down, empty": "trailer_machine_five:load=none+ramps=down@rear",
        "trucks: ramps down": "semi_trucks_open:load=none+ramps=down@rear"}),
    "options": (4, {
        "motor boat, open": "semi_boat_motor:load_look=open@front", "motor boat, high bridge, dark": "semi_boat_motor:load_look=fly+load_colour=dark@front", "in its cover": "semi_boat_motor:load_cover=on@front", "arms with screws, galvanised": "semi_boat_motor:body_look=screw+frame_skin=galv@front",
        "guide posts": "semi_boat_motor:body_guides=yes@front", "sailing boat, mast off, white": "semi_boat_sail:load_mast=off+load_colour=white@front", "work boat, wheelhouse aft": "trailer_boat_slip:load_look=rear+load_colour=dark@front", "inflatable on rollers, black": "trailer_boat_rib:body_look=rollers+load_tube=black@rear",
        "inflatable, engine inside": "trailer_boat_rib:load_engines=inboard+load_tube=grey@rear", "boat trailer, empty": "semi_boat_sail:load=none@front", "slipway trailer, empty": "trailer_boat_slip:load=none@leftrear", "yard trailer, sailing boat": "trailer_boat_yard:load=boat_sail@front",
        "cars, half full": "semi_cars_open:body_carries=half@front", "cars, empty": "semi_cars_open:body_carries=none@front", "vans": "semi_cars_open:body_load=vans@front", "cars in covers": "semi_cars_open:body_look=covers@front",
        "scissor lifts, painted": "semi_cars_open:body_lift=scissor+body_steel=painted@front", "closed, one deck": "semi_cars_closed:body_decks=one+car_doors=open@leftrear", "small machine, 8 t": "trailer_machine_three:load_tonnes=8@front", "large machine, white": "trailer_machine_five:load_colour=white@front",
        "a bus": "semi_trucks_open:load=bus@front", "a truck for the site": "semi_trucks_open:load_what=truck_site@front", "for trucks, empty": "semi_trucks_open:load=none@front", "machine bed, empty": "trailer_machine_five:load=none@rear"}),
    "grey": (4, {_TITLE[i] + " ": f"#{i}@front" for i in _ALL}),
    "lengths-and-under": (3, {
        "boat of 8 m": "semi_boat_motor:load_length=8@side", "boat of 11 m": "semi_boat_motor:load_length=11@side", "boat of 16 m, pulled out": "semi_boat_long:load_length=16@side",
        "cars, 10.5 m": "semi_cars_open:length=10.5@side", "cars, 12 m": "semi_cars_open:length=12@side", "cars, 13.6 m": "semi_cars_open:length=13.6@side",
        "machine bed, 6.5 m": "trailer_machine_three:length=6.5+load_tonnes=8@side", "9 m": "trailer_machine_three:length=9@side", "12 m, five axles": "trailer_machine_five:length=12@side",
        "arms and pads close by": "semi_boat_sail@near:5.2,1.5,4.6,-1,1.3", "keel in its well": "semi_boat_sail@near:7,.7,4,-1,.45", "under the yard trailer": "trailer_boat_yard@near:10,.7,4.2,-1,.4",
        "under the car trailer": "semi_cars_open@near:9,.8,4,-1,.4", "under the machine bed": "trailer_machine_five@near:9,.6,4,-1,.35", "the troughs from below": "semi_trucks_open@near:8,.7,4,-1,.35"}),
}
SHOTS = {f"{sheet}--{k:02d}--{name}": shot for sheet, (_c, row) in SHEETS.items() for k, (name, shot) in enumerate(row.items())}


def sheets(folder):
    """The pictures of each sheet beside each other, their names under them."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
    for sheet, (cols, row) in SHEETS.items():
        files = [(n, os.path.join(folder, f"{sheet}--{k:02d}--{n}.jpg")) for k, n in enumerate(row)]
        files = [(n, f) for n, f in files if os.path.isfile(f)]
        if files:
            args = [q for n, f in files for q in ("-label", n.strip(), f)]
            subprocess.run(["montage", "-pointsize", "22", *args, "-tile", f"{cols}x", "-geometry", f"{1920 // cols}x+6+6", "-quality", "84", os.path.join(here, f"0884h-{sheet}.jpg")], check=True)
            print(sheet, len(files), "of", len(row))


if __name__ == "__main__":
    if "--sheets" in sys.argv:
        sheets(sys.argv[1])
        sys.exit()
    import bpy  # noqa: F401
    sys.path[:0] = [F.ROOT, os.path.join(F.ROOT, "tools")]
    from fresing_render.core import vehicles as V
    find = V.field_of
    V.field_of = lambda sp, k: find(sp, k) or SimpleNamespace(sort="number")       # (a choice of a load that the start does not carry yet)
    new = V.new
    V.new = lambda kind, **c: new(kind, **{k: float(q) if isinstance(q, str) and q.replace(".", "").isdigit() else q for k, q in c.items()})
    F.SHOTS = SHOTS
    if "--named" in sys.argv:                                          # only pictures with one of these words (word,word) in their name
        at = sys.argv.index("--named")
        words = sys.argv[at + 1].split(",")
        del sys.argv[at:at + 2]
        F.SHOTS = SHOTS = {k: v for k, v in SHOTS.items() if any(w in k for w in words)}
    if "--part" in sys.argv:
        at = sys.argv.index("--part")
        k, n = map(int, sys.argv[at + 1].split("/"))
        del sys.argv[at:at + 2]
        want = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else list(SHEETS)
        F.SHOTS = dict([q for q in SHOTS.items() if q[0].split("--")[0] in want][k - 1::n])
    F.main()
