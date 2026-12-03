"""Study 0476: copy the chosen pictures and clips of drive.py's picture runs into tasks/0476_page/img/.

    python3 tasks/0476/make_page.py <pics folder>        (the folder with crane/, crane_green/, mill/, ship/)

Crops (1100 x 620 at 100 %) become JPEG (quality 90); full screens (2560 x 1440) JPEG as drive.py wrote them.
The page itself (index.html) is written by hand and names these files.
"""
import pathlib
import shutil
import subprocess
import sys

SRC = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(__file__).resolve().parents[1] / "0476_page" / "img"
OUT.mkdir(parents=True, exist_ok=True)

LOOKS = ("none", "tint", "outline", "through", "faded", "boxes", "select")
SETS = {   # page name -> (folder, drive.py tag, looks, full screens)
    "crane": ("crane", "welded_frames___structures__f9a800", LOOKS, ("none", "outline", "select")),
    "crane_blue": ("crane", "covers___panels__13447c", LOOKS, ()),
    "crane_boom": ("crane", "boom", ("none", "tint", "outline"), ()),
    "green": ("crane_green", "welded_frames___structures__f9a800", LOOKS, ("outline",)),
    "mill": ("mill", "linear_guides___ball_screws", LOOKS, ("none", "outline")),
    "mill_motors": ("mill", "motors___gearboxes__40454c", LOOKS, ()),
    "ship_mid": ("ship4", "signal_towers___lamps__e6731a", LOOKS, ("none", "outline")),
    "ship_pipes": ("ship4", "pipes__bfbfc4", LOOKS, ()),
    "ship_big": ("ship4", "fasteners_default", LOOKS, ("tint", "boxes")),
}
CLIPS = {"crane_outline_pulse.mp4": ("crane", "welded_frames___structures__f9a800__outline_pulse.mp4"),
         "crane_tint_pulse.mp4": ("crane", "welded_frames___structures__f9a800__tint_pulse.mp4"),
         "boom_outline_pulse.mp4": ("crane", "boom__outline_pulse.mp4"),
         "blue_outline_pulse.mp4": ("crane", "covers___panels__13447c__outline_pulse.mp4")}

missing = []
for name, (folder, tag, looks, full) in SETS.items():
    for look in looks:
        src = SRC / folder / f"{tag}__{look}_crop.png"
        if not src.exists():
            missing.append(str(src))
            continue
        subprocess.run(["convert", str(src), "-quality", "90", str(OUT / f"{name}_{look}.jpg")], check=True)
    for look in full:
        src = SRC / folder / f"{tag}__{look}.jpg"
        if src.exists():
            shutil.copy(src, OUT / f"{name}_{look}_full.jpg")
        else:
            missing.append(str(src))
for dst, (folder, f) in CLIPS.items():
    src = SRC / folder / f
    if src.exists():
        shutil.copy(src, OUT / dst)
    else:
        missing.append(str(src))
print("missing:", *missing, sep="\n  ") if missing else print("all there")
