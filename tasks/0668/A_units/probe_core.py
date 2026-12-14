"""Area A probes on core/units.py, core/units_text.py and the lifting dialog's typed text (no Blender needed
except the dialog module, which imports bpy)."""
import sys
sys.path.insert(0, "/home/user/CAD-render-animation")
from fresing_render.core import units as U, units_text as T
IMP, MET = U.IMPERIAL_CHOICE, U.METRIC_CHOICE
FTIN = U.Choice(U.IMPERIAL.copy(units={**U.IMPERIAL_UNITS, "distance": "ft_in", "size": "ft_in"}), decimal=".")

def p(label, f):
    try:
        print(f"{label:60s} -> {f()!r}")
    except Exception as e:
        print(f"{label:60s} -> {type(e).__name__}: {e}")

print("== 0536a findings")
p('read("5 ton","mass") kg', lambda: U.read("5 ton", "mass", choice=MET))
p('read("5 t","mass") kg', lambda: U.read("5 t", "mass", choice=MET))
p('show(12.5,"force",stored="t") Metric', lambda: U.show(12.5, "force", stored="t", choice=MET))
p('show(3 kg,"mass") Metric', lambda: U.show(3.0, "mass", choice=MET))
print("== small values in imperial texts")
p('T.old(1 m/min cable, speed, m_min, 1) imperial', lambda: T.old(1/60, "speed", "m_min", 1, choice=IMP))
p('T.old(1 m/min, speed) metric', lambda: T.old(1/60, "speed", "m_min", 1, choice=MET))
p('T.speed(0.02 m/s hoist) imperial', lambda: T.speed(0.02, choice=IMP))
p('T.kn(0.02 kN) imperial', lambda: T.kn(0.02, choice=IMP))
p('T.t(0.0001 t = 0.1 kg) imperial', lambda: T.t(0.0001, choice=IMP))
p('T.mm(0.0004 m) imperial', lambda: T.mm(0.0004, choice=IMP))
p('T.mm(-0.0004 m) imperial', lambda: T.mm(-0.0004, choice=IMP))
p('T.m(0.01 m) imperial', lambda: T.m(0.01, choice=IMP))
p('T.m(-0.01 m) imperial', lambda: T.m(-0.01, choice=IMP))
p('show(-0.0001 size) ft_in', lambda: U.show(-0.0001, "size", choice=FTIN))
p('show(0.30479 size) ft_in (12″?)', lambda: U.show(0.30479, "size", choice=FTIN))
print("== round trips: type a value in imperial, read it back")
for txt, kind in (("12.5 in", "size"), ("300", "size"), ("300 mm", "size"), ("1'6\"", "size"), ("1' 6", "size"),
                  ("1′ 6″", "size"), ("1 ft 6 in", "size"), ("1.5'", "size"), ("6\"", "distance"),
                  ("12'6", "distance"), ("5 ton", "mass"), ("5 tonnes", "mass"), ("5 lbs", "mass"),
                  ("10 kn", "speed"), ("10 knots", "sea_speed"), ("3 mph", "sea_speed"), ("100 psi", "pressure"),
                  ("2 kips", "force"), ("2 t", "force"), ("2 ton", "force"), ("1,5 in", "size"), ("1/2", "size"),
                  ("-1/2", "size"), ("1 1/2 in", "size"), ("12 in 1/2", "size")):
    p(f"read({txt!r},{kind}) imperial", lambda: U.read(txt, kind, choice=IMP))
print("== retext (0536k)")
TF = U.Choice(U.METRIC.copy(units={**U.METRIC_UNITS, "force": "tf"}), decimal=".")
p('retext "Rope pull 12.5 t" src=Metric+tf force -> Imperial', lambda: T.retext("Rope pull 12.5 t", TF, IMP))
p('retext "Load 12.5 t" Metric -> Imperial', lambda: T.retext("Load 12.5 t", MET, IMP))
p('retext "Radius 12 m, 1 500 kg" Metric -> Imperial', lambda: T.retext("Radius 12 m, 1 500 kg", MET, IMP))
p('retext already-imperial text "Load 27 558 lb" src=Metric', lambda: T.retext("Load 27 558 lb", MET, IMP))
p('retext "Leg 3 m (EN 13414)" Metric->Imperial', lambda: T.retext("Leg 3 m at 60° (EN 13414-1)", MET, IMP))
p('retext "1.2 m/s wind" Metric->Imperial', lambda: T.retext("Wind 9.8 m/s, gust 1.2 m", MET, IMP))
COMMA = U.Choice(U.METRIC, decimal=",")
p('retext "Load 12,5 t; 3 m" comma Metric -> Imperial', lambda: T.retext("Load 12,5 t; 3 m", COMMA, IMP))
p('retext "Load 12.5 t" written with point, src=comma', lambda: T.retext("Load 12.5 t", COMMA, IMP))
