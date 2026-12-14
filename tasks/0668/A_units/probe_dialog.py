"""Area A: the Make-a-crane dialog's typed text (0536e) and the path rows' retext (0536k), bpy module."""
import sys
sys.path.insert(0, "/home/user/CAD-render-animation")
from fresing_render.core import units as U, units_text as ut
from fresing_render.lifting_model import params as P
from fresing_render.blender import ui_lifting_make as M
IMP, MET = U.IMPERIAL_CHOICE, U.METRIC_CHOICE
FTIN = U.Choice(U.IMPERIAL.copy(units={**U.IMPERIAL_UNITS, "distance": "ft_in", "size": "ft_in"}), decimal=".")
f = next(x for k in P.KINDS for x in P.FIELDS[k] if x.key == "boom_lengths")
mass = next(x for k in P.KINDS for x in P.FIELDS[k] if x.unit == "t")
for name, ch in (("Imperial", IMP), ("ft+in", FTIN)):
    txt = M.field_text(f, "24, 30.5, 36", choice=ch)
    print(f"{name}: list field shows {txt!r}")
    try:
        print(f"   typed back -> {M.field_read(f, txt, choice=ch)!r}  (want '24, 30.5, 36')")
    except Exception as e:
        print(f"   typed back -> {type(e).__name__}: {e}")
    print(f"   Field.shown -> {f.shown((24.0, 30.5, 36.0))!r}" if ch is IMP else "", end="")
    print()
    print(f"   range_text -> {f.range_text(choice=ch)!r}")
print("mass field", mass.key, "typed '5 ton' ->", M.field_read(mass, "5 ton", choice=MET), "t (5 t wanted)")
print("mass field", mass.key, "typed '5 tons' (imperial) ->", M.field_read(mass, "5 tons", choice=IMP), "t")
# the path rows: a mat written on a Metric screen, the sheet in Imperial (stored_rows / sheet_rows)
with U.using(MET):
    words = f"its {ut.number(1.2, 'distance')} × {ut.dist(2.4)} mat"          # core/lifting_path.py:440
    pair = f"({ut.number(12.3, 'distance', 2)}, {ut.number(4.5, 'distance', 2)}) {MET.unit('distance').word}"
print("path row words (Metric screen):", repr(words), "-> Imperial sheet:", repr(ut.retext(words, MET, IMP)),
      " true: 3.9 × 7.9 ft")
print("point pair (Metric screen):", repr(pair), "-> Imperial sheet:", repr(ut.retext(pair, MET, IMP)))
# a single field: the text shown, given back unchanged (Enter in the field) – what is stored?
radius = next(x for k in P.KINDS for x in P.FIELDS[k] if x.unit == "m" and not x.is_list)
for v in (34.0, 12.5):
    shown = M.field_text(radius, v, choice=IMP)
    print(f"single field {radius.key} = {v} m shows {shown!r}; the same text given back -> {M.field_read(radius, shown, choice=IMP):.4f} m")
