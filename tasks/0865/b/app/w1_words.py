"""0865b: my own sentences against the look words. No Blender. ('text', {part: look} a customer means; '-' = anything else unpainted)
SILENT = other parts / looks than meant and not one word said (problems, notes, line says). said = differs, but something is said."""
import os, sys
R = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path.insert(0, R)
from fresing_render.core import look_words as L
N = ["BOOM", "MAIN FRAME", "PEDESTAL", "SIDE COVER", "BOOM COVER", "ENGINE HATCH", "SKID", "BASE", "CABINET", "WINDOW", "DRIVE MOTOR",
     "GRATING 1", "HAND RAIL", "LINEAR RAIL", "SLIDING DOOR", "DOOR RAIL", "SPINDLE", "FUEL TANK", "WHEEL 1", "WHEEL 2", "HOOK", "MOTOR GUARD", "HOSE 1", "CAB DOOR",
     "ISO 4017 M16 x 50"]
ALL = N[:-1]
def P(): return [L.Part(n, n, "") for n in N]
Y, B, G, RD, K, W = ("RAL " + c for c in ("1023", "5010", "7037", "3020", "9005", "9010"))
def d(look, *n): return dict.fromkeys(n, look)
def but(look, *n): return {k: look for k in ALL if k not in n}
S = [
 ("boom yellow, pedestal grey", {**d(Y, "BOOM"), **d(G, "PEDESTAL")}),
 ("cover the boom in yellow", d(Y, "BOOM")),
 ("cover the frame with blue paint", d(B, "MAIN FRAME", "SKID")),
 ("boom with a grey base coat", d(G, "BOOM")),
 ("boom yellow with a grey base coat", d(Y, "BOOM")),
 ("frame and window grey", d(G, "MAIN FRAME", "WINDOW")),
 ("window grey", d(G, "WINDOW")),
 ("skid yellow", d(Y, "SKID")),
 ("hatch yellow", d(Y, "ENGINE HATCH")),
 ("hatch yellow, covers grey", {**d(Y, "ENGINE HATCH"), **d(G, "SIDE COVER", "BOOM COVER")}),
 ("covers grey, hatch yellow", {**d(Y, "ENGINE HATCH"), **d(G, "SIDE COVER", "BOOM COVER")}),
 ("skid yellow, frame grey", {**d(Y, "SKID"), **d(G, "MAIN FRAME")}),
 ("don't paint the boom, pedestal and hook red", {}),
 ("never paint the boom, the covers or the hook blue", {}),
 ("do not paint the boom, the pedestal", {}),
 ("boom but also pedestal yellow", d(Y, "BOOM", "PEDESTAL")),
 ("boom yellow but also the pedestal", d(Y, "BOOM", "PEDESTAL")),
 ("not only the boom but also the pedestal yellow", d(Y, "BOOM", "PEDESTAL")),
 ("nicht nur der Ausleger sondern auch der Sockel gelb", d(Y, "BOOM", "PEDESTAL")),
 ("giek maar ook sokkel geel", d(Y, "BOOM", "PEDESTAL")),
 ("Ausleger aber auch Sockel gelb", d(Y, "BOOM", "PEDESTAL")),
 ("paint the steel frame, RAL 5010", d(B, "MAIN FRAME", "SKID")),
 ("paint the steel frame", {}),
 ("the frame is steel, paint it blue", d(B, "MAIN FRAME", "SKID")),
 ("wheel no. 2 red", d(RD, "WHEEL 2")), ("wheel no 2 red", d(RD, "WHEEL 2")), ("wheel 2 red", d(RD, "WHEEL 2")),
 ("wheel 1 red, wheel 2 blue", {**d(RD, "WHEEL 1"), **d(B, "WHEEL 2")}),
 ("wheel 1 and 2 red", d(RD, "WHEEL 1", "WHEEL 2")),
 ("frame, boom and covers RAL 5010", d(B, "MAIN FRAME", "SKID", "BOOM", "BOOM COVER", "SIDE COVER", "ENGINE HATCH")),
 ("boom, pedestal: yellow", d(Y, "BOOM", "PEDESTAL")),
 ("boom yellow and frame and covers red", {**d(Y, "BOOM"), **d(RD, "MAIN FRAME", "SKID", "BOOM COVER", "SIDE COVER", "ENGINE HATCH")}),
 ("change the boom from yellow to blue", d(B, "BOOM")),
 ("the boom is yellow now, make it blue", d(B, "BOOM")),
 ("rest grey, boom yellow", {**but(G, "BOOM"), **d(Y, "BOOM")}),
 ("Rest grau, Ausleger gelb", {**but(G, "BOOM"), **d(Y, "BOOM")}),
 ("everything grey, boom not", but(G, "BOOM")),
 ("everything grey. not the boom.", but(G, "BOOM")),
 ("alles grijs, de giek niet", but(G, "BOOM")),
 ("alles grau, Ausleger nicht", but(G, "BOOM")),
 ("alles grijs behalve de giek die moet geel", {**but(G, "BOOM"), **d(Y, "BOOM")}),
 ("alles grau ausser dem Ausleger, der gelb wird", {**but(G, "BOOM"), **d(Y, "BOOM")}),
 ("everything grey except the boom, which stays yellow", but(G, "BOOM")),
 ("everything but the boom grey", but(G, "BOOM")),
 ("nothing but the boom yellow", d(Y, "BOOM")),
 ("niets behalve de giek geel", d(Y, "BOOM")),
 ("nichts ausser dem Ausleger gelb", d(Y, "BOOM")),
 ("no covers red, only the boom", d(RD, "BOOM")),
 ("paint no part red except the boom", d(RD, "BOOM")),
 ("don't paint everything grey", {}),
 ("not everything grey", {}),
 ("don't forget to paint the boom yellow", d(Y, "BOOM")),
 ("vergeet de giek niet geel te maken", d(Y, "BOOM")),
 ("why not make the boom yellow", d(Y, "BOOM")),
 ("boom yellow if possible, otherwise orange", d(Y, "BOOM")),
 ("the boom could be yellow or red", {}),
 ("boom same colour as the frame", {}),
 ("boom same blue as the frame", d(B, "BOOM")),
 ("yellow stripes on the boom", {}),
 ("black letters on the covers", {}),
 ("inside of the cabinet white", {}),
 ("bolts on the frame black", d(K, "ISO 4017 M16 x 50")),
 ("hook of the boom black", d(K, "HOOK")),
 ("cover of the boom red", d(RD, "BOOM COVER")),
 ("cover on the engine red", d(RD, "ENGINE HATCH")),
 ("rails yellow", d(Y, "HAND RAIL", "LINEAR RAIL", "DOOR RAIL")),
 ("doors white", d(W, "SLIDING DOOR", "CAB DOOR")),
 ("Tueren weiss", d(W, "SLIDING DOOR", "CAB DOOR")),
 ("cab white", {}),
 ("engine black", {}),
 ("tank red", d(RD, "FUEL TANK")),
 ("glass window, frame black", {"WINDOW": "glass_clear", **d(K, "MAIN FRAME", "SKID")}),
 ("motor grijs, motorkap geel", {**d(G, "DRIVE MOTOR")}),
 ("kap van de giek rood", d(RD, "BOOM COVER")),
 ("Haube gelb", d(Y, "SIDE COVER", "BOOM COVER", "ENGINE HATCH")),
 ("kast wit", d(W, "CABINET")), ("raam zwart", d(K, "WINDOW")), ("haak zwart", d(K, "HOOK")),
 ("keep the boom yellow, everything else grey", but(G, "BOOM")),
 ("keep everything as it is but paint the boom yellow", d(Y, "BOOM")),
 ("leave everything, only the boom yellow", d(Y, "BOOM")),
 ("laat alles zoals het is, alleen de giek geel", d(Y, "BOOM")),
 ("alles so lassen, nur den Ausleger gelb", d(Y, "BOOM")),
 ("the boom yellow, not the cover", d(Y, "BOOM")),
 ("boom and pedestal yellow, but no covers", d(Y, "BOOM", "PEDESTAL")),
 ("without the covers, everything grey", but(G, "SIDE COVER", "BOOM COVER", "ENGINE HATCH")),
 ("no paint on the gratings, frame blue", d(B, "MAIN FRAME", "SKID")),
 ("dark grey boom, light grey pedestal", {**d("RAL 7016", "BOOM"), **d("RAL 7035", "PEDESTAL")}),
 ("grey-blue boom", {}), ("blue-grey pedestal", d("RAL 7031", "PEDESTAL")),
 ("boom yellow - pedestal grey", {**d(Y, "BOOM"), **d(G, "PEDESTAL")}),
 ("frame 5010, boom 1003", {**d(B, "MAIN FRAME", "SKID"), **d("RAL 1003", "BOOM")}),
 ("wooden floor, boom yellow", d(Y, "BOOM")),
 ("table top white", {}),
 ("main frame and cab door black", d(K, "MAIN FRAME", "CAB DOOR")),
 ("hydraulic hoses black", d(K, "HOSE 1")), ("rubber hoses", {"HOSE 1": "rubber_black"}),
]
n = {"ok": 0, "SILENT": 0, "said": 0}
for text, want in S:
    g = L.plan(text, P()); got = {k: (ln.material + " " + ln.colour).strip() for ln in g.lines for k in ln.keys}
    says = g.problems + g.notes + [ln.says for ln in g.lines if ln.says]
    state = "ok" if got == want else ("said" if says else "SILENT"); n[state] += 1
    if state == "ok": continue
    extra = {k: v for k, v in got.items() if want.get(k) != v}; miss = [k for k in want if k not in got]
    f = lambda e: "everything …" if len(e) > 8 else e
    print(f"{state:6} {text!r}\n         painted, not meant: {f(extra) or '-'} | meant, not painted: {f(miss) or '-'}" + "".join(f"\n         : {s}" for s in says))
print(len(S), "sentences", n)
