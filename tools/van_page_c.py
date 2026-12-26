"""The page on which the owner looks at the medium and the electric van (task 0887c), with the choices of their noses.

    ~/venv/bin/python tools/van_page_c.py --pictures <kind> <half>   # its pictures, half 0 or 1 of them (two at once share the work); --keep = the folder of made vans
    ~/venv/bin/python tools/van_page_c.py                             # the page

No picture of a real vehicle is on it, only links."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.van_page import drawing, glass, page, pictures, steps  # noqa: E402

FOLDER = os.path.join(ROOT, "tasks", "0887_page", "c")
NAME = {"medium": "Medium van", "electric": "Electric van"}
OWN = {"medium": (("bumper", "medium_bumper_painted"), ("bumper", "medium_bumper_skid"), ("headlamps", "medium_lamps_halogen"), ("headlamps", "medium_lamps_line"), ("grille", "medium_grille_plain"),
                  ("grille", "medium_grille_bright")),
       "electric": (("bumper", "electric_bumper_grey"), ("bumper", "electric_bumper_skid"), ("headlamps", "electric_lamps_round"), ("headlamps", "electric_lamps_line"), ("grille", "electric_strip_field"),
                    ("grille", "electric_strip_bright"))}
TWO = "RAL 9016/RAL 6027"
SIZES = {"medium": "l1 low:near,l1 medium:near,l2 low:near,l2 medium:near,l2 high:near", "electric": "l1:near,l2:near,l2 glazed:near"}


def jobs(kind):
    """(the picture's name, van_sheet's arguments)."""
    out = [("day", ["--shots", "corner,rear,front,back,side,screen,door,lamp,behind,wheel"]), ("grey", ["--grey", "--shots", "corner,rear,lamp"]), ("dusk", ["--dusk", "--shots", "corner,rear"])]
    out += [("sizes", ["--row", SIZES[kind], "--apart", "2.9", "--cam", {"medium": "13.5,-14.5,3.4 -1.0,-6.1,.95 38 .46", "electric": "10.5,-9.0,2.8 -1.0,-2.6,.90 46 .50"}[kind], "--tag", "sizes"])]
    out += [("own", ["--shots", "nose", "--tag", "own"])] + [(o, ["--size", f"{i}={o}", "--shots", "nose", "--tag", "part"]) for i, o in OWN[kind]]
    out += [("normal", ["--row", ":near," + " ".join(f"{i}={o}" for i, o in OWN[kind][::2]) + ":near," + " ".join(f"{i}={o}" for i, o in OWN[kind][1::2]) + ":near", "--apart", "2.6",
                        "--cam", "12.5,-2.6,1.5 0,-2.6,.85 56 .34", "--tag", "normal"])]
    if kind == "electric":
        out += [("two", ["--colour", TWO, "--tag", "two", "--size", "l2", "--shots", "corner,rear"])]
    return out


def make(kind, half, keep=""):
    """The pictures of every other job that are not there yet, named as the page wants them."""
    img = os.path.join(FOLDER, "img")
    os.makedirs(img, exist_ok=True)
    for name, args in jobs(kind)[half::2]:
        if any(f.startswith((f"{kind}_{name}_", f"{kind}_{name}.")) for f in os.listdir(img)):                # there already: delete it to have it made again
            continue
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, os.path.join(ROOT, "tools", "van_sheet.py"), kind, "--out", d, "--width", "1000", "--samples", "16", *(["--keep", keep] if keep else []), *args], check=True,
                           stdout=subprocess.DEVNULL)
            for f in sorted(os.listdir(d)):
                shot = f[:-4].rpartition("_")[2]
                shutil.move(os.path.join(d, f), os.path.join(img, f"{kind}_{name}{'' if shot in ('nose', 'cam0') else '_' + shot}.jpg"))
                print(kind, name, shot, flush=True)


def labels(kind):
    """{id of a part: its name in the app}."""
    import bpy  # noqa: F401
    from fresing_render.core import vehicles as V
    return {o.id: o.label for f in V.fields(V.new("van", design="van_" + kind)) if f.id in ("bumper", "headlamps", "grille") for o in f.options}


def sections(kind):
    with open(os.path.join(FOLDER, f"{kind}_measures.json"), encoding="utf-8") as f:
        m = json.load(f)
    n, say = NAME[kind], labels(kind)
    pic = lambda names, cols="two": pictures(FOLDER, [(f"{kind}_{a}", b) for a, b in names], cols)              # noqa: E731
    key = '<div class="key"><span class="real"><i></i>the real one</span><span class="ours"><i></i>ours</span></div>'
    word = {"bumper": "Bumper", "headlamps": "Headlamps", "grille": "Grille" if kind == "medium" else "Between the lamps"}
    out = [(f"{kind}_sides", f"{n}: from all sides", {"medium": "4.90 m long, low roof.", "electric": "4.71 m long."}[kind] + " Click a picture to see it large.",
            pic([("day_corner", "Front corner"), ("day_rear", "Rear corner"), ("day_front", "Front"), ("day_back", "Rear")]) + pic([("day_side", "Side")], "one")),
           (f"{kind}_close", f"{n}: glass, lamps and wheel, close", "", pic([("day_screen", "Windscreen"), ("day_door", "Door window"), ("day_lamp", "Lamp and nose"), ("day_behind", "Rear lamp and bumper"), ("day_wheel", "Wheel and arch")])),
           (f"{kind}_nose", f"{n}: what you can change on its nose", "The names are those in the app. Every one goes with every other.",
            pic([("own", "As it comes")] + [(o, f"{word[i]}: {say[o]}") for i, o in OWN[kind]])
            + pic([("normal", "Three noses at Normal, from 12 m: on the right as it comes, beside it the two sets of three")], "one"))]
    if kind == "electric":
        out.append(("electric_two", f"{n}: in two colours", "White above the line under the windows, the colour below it. The long one, 4.96 m.", pic([("two_corner", "Front corner"), ("two_rear", "Rear corner")])))
    out += [(f"{kind}_sizes", f"{n}: its sizes", {"medium": "From the left: 5.30 m with the high, the raised and the low roof, 4.90 m with the raised and the low one.", "electric": "From the left: 4.96 m with windows, 4.96 m, 4.71 m. One roof height."}[kind],
             pic([("sizes", "Side by side")], "one")),
            (f"{kind}_grey", f"{n}: the grey picture", "One grey, a low sun: only the shape speaks.", pic([("grey_corner", "Front corner"), ("grey_rear", "Rear corner"), ("grey_lamp", "Lamp")])),
            (f"{kind}_dusk", f"{n}: at dusk, lamps on", "", pic([("dusk_corner", "Front"), ("dusk_rear", "Rear")])),
            (f"{kind}_table", f"{n}: the glass, measured", "The real numbers were read from the maker's drawings, ours from the finished van. Asked: within 30 mm, and within 2° for a slope.",
             key + f'<div class="two">{"".join(drawing(k, v) for k, v in m["lines"].items())}</div>' + glass(m) + "<h3>Steps in depth</h3>" + steps(m))]
    return out


REAL = [("Volkswagen Transporter 6.1, sheets of dimensions",
         "https://www.volkswagen-nutzfahrzeuge.de/idhub/content/dam/onehub_nfz/importers/de/download/technische-zeichnungen/transporter/Transporter-6-1-Kastenwagen-KaEcoProfi.pdf", " – the medium van's numbers come from here"), ("Volkswagen Transporter 6.1, brochure",
         "https://www.volkswagen-nutzfahrzeuge.de/idhub/content/dam/onehub_nfz/importers/de/download/flyer/VWN_TR_VVK_Flyer_01_WEB.pdf", " – photos"),
        ("Volkswagen ID. Buzz Cargo, brochure", "https://www.volkswagen-vans.co.uk/idhub/content/dam/onehub_nfz/importers/gb/downloads/brochures/id-buzz-cargo/id-buzz-cargo-brochure.pdf",
         " – the electric van's drawings and photos"),
        ("Volkswagen ID. Buzz Cargo, Swedish brochure",
         "https://www.volkswagen-nutzfahrzeuge.de/idhub/content/dam/onehub_nfz/importers/se/broschyrer/modellbroschyrer/id-buzz-cargo.pdf", " – photos of the rear")]


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if a[:1] == ["--pictures"]:
        make(a[1], int(a[2]), a[a.index("--keep") + 1] if "--keep" in a else "")
        return 0
    intro = ("<p>Drawn after the Volkswagen Transporter 6.1 and the ID. Buzz Cargo: their proportions, glass, pillars, doors and build. Badge, name, grille and the lamps' light are ours.</p>"
             "<p>Tick what is right, write a remark where something is off, press <b>Copy my picks</b> and paste the line in the chat.</p>")
    text = page("The medium and the electric van", intro, sections("medium") + sections("electric"), REAL)
    with open(os.path.join(FOLDER, "index.html"), "w", encoding="utf-8") as f:
        f.write(text.replace(json.dumps("0887b"), json.dumps("0887c")).replace("</title>", '</title><meta name="claude:search" content="Pictures of two redrawn vans for a rendering app, a medium and an electric '
                'one: every side, close-ups, choices of bumper, lamps and grille, sizes, dusk, the glass measured in tables. Tick what is right, write remarks, copy the picks.">', 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
