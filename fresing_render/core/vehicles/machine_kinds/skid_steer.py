"""The skid steer loader and the same on rubber tracks (task 0891f): it turns on the spot because its two sides run apart. Sizes: ``tasks/0891/REF-machines.md`` f;
all are drawn after one real machine, ``skid_arms``. ``lifts`` = the load that tips it, which is what its tools are made for; the label says what it weighs."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts._kit import back_of
from ..machine_parts.skid_arms import AHEAD, HIGH, PIN, REAR, SHELF


def s(wheelbase, width, top, r, tw, up, arm):
    """``up`` = how high the bucket's pin goes, which is what the rest is drawn to; ``arm`` = from the middle to an arm's."""
    return {"wheelbase": wheelbase, "width": width, "top": top, "r1": r, "w1": tw, "r2": r, "w2": tw, "up": up, "mid": arm}


WHEELS = (Klass("20", "2.0 t", 1.2, s(.92, 1.42, 1.92, .350, .230, 2.80, .432), 1), Klass("28", "2.8 t", 1.5, s(1.05, 1.68, 1.98, .385, .270, 3.00, .510), 2), Klass("38", "3.8 t", 1.85, s(1.13, 1.832, 2.065, .412, .305, 3.15, .548), 3))
TRACKS = (Klass("37", "3.7 t", 1.85, s(1.392, 1.702, 1.972, .390, .32, HIGH, .548), 2), Klass("47", "4.7 t", 2.4, s(1.52, 1.981, 2.065, .412, .40, 3.35, .605), 2))
TOOLS = ("bucket", "forks", "clamp_bale", "bale_spikes", "pipe_grab", "broom", "plough", "hook")


MID = {q.id: q.n["width"] for q in (*WHEELS, *TRACKS)}


LONGEST = 1.15 / (3.15 / HIGH)                                       # metres between the wheels for a body drawn at its own size


def plan(g) -> Plan:
    r, W, k, y = g.r1, g.width, g.up / HIGH, g.mid * g.width / MID[g.id]
    if g.run != "skid_tracks":                                        # wheels put far apart: a larger body, so that the rear ones stay in front of the cylinders' feet
        k = max(k, g.wheelbase / LONGEST)
    front = .218 * r / .39 if g.run == "skid_tracks" else r           # how far the wheel or track reaches forward
    pin = front + .100 * k
    x = pin - PIN * k                                                 # where the drawing's zero is on this machine
    hb = y - .080 * k                                                 # half the body
    under, floor, deck = .188 * k, .400 * k, SHELF * k
    x0, x1 = x - 1.190 * k, x
    seat, room = ((x0 + x1) / 2, 0.0), (x1 - x0, 2 * hb)
    rear = x - 2.200 * k
    mounts = {"back": Mount((x - 2.194 * k, 0.0, 1.245 * k), (-1, 0, 0), y * .5), "hood": Mount((x - 1.33 * k, 0.0, 1.452 * k), (0, 0, 1), hb * .5)}
    return Plan(round(rear, 4), round(x + .085 * k, 4), under, floor, deck, seat, room, (x + REAR[0] * k, 0.0, REAR[1] * k), 2 * y, pin + AHEAD * k + back_of(g), mounts=mounts,
                solids=((-g.wheelbase - r, front, W / 2, 0.0, 2 * r, False), (x0, x1, hb, floor, g.top, False), (rear, x0, y + .1 * k, 0.0, 1.32 * k, False)))


def kind(i, label, sizes, runs, first, colour, about, starts):
    return Machine(i, label, None, kind=(i, label), sizes=sizes, plan=plan, steers=("skid",), tyres=("air", "foam"), has={"body": ("skid", "skid_old"), "drive": ("diesel",), "run": runs, "place": ("skid_cage", "skid_cab", "skid_cage_old"),
                                                                                                               "arm": ("skid_vertical", "skid_radial"), "tool": TOOLS},
                   usual={"size": first, "things": ("beacon",)}, colour=colour, about=about, starts=starts)


MODULES = (
    kind("skid_steer", "Skid steer loader", WHEELS, ("skid_bar", "skid_block"), "38", "RAL 2008", "Small and quick: it turns on the spot, the driver climbs in over the bucket.",
         {"skid_3_8t": ("Skid steer loader, 3.8 t", {}), "skid_2t": ("Skid steer loader, 2 t", {"size": "20", "arm": "skid_radial"}), "skid_old": ("Skid steer loader of the nineties", {"size": "28", "body": "skid_old", "place": "skid_cage_old", "arm": "skid_radial", "run": "skid_block"})}),
    kind("track_loader", "Compact track loader", TRACKS, ("skid_tracks",), "47", "RAL 1003", "A skid steer on rubber tracks: it carries more and stays on top of soft ground.",
         {"track_loader_4_7t": ("Compact track loader, 4.7 t", {}), "track_loader_3_7t": ("Compact track loader, 3.7 t", {"size": "37", "arm": "skid_radial", "place": "skid_cab"})}))
