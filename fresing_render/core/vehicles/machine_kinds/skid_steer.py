"""The skid steer loader and the same on rubber tracks (task 0891f): it turns on the spot because its two sides run apart. Sizes: ``tasks/0891/REF-machines.md`` f;
the smaller ones are drawn after the 3.8 t. ``lifts`` = the load that tips it, which is what its tools are made for; the label says what it weighs."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts._kit import back_of
from ..machine_parts.skid_arms import C, SPAN


def s(wheelbase, width, top, r, tw, up):
    return {"wheelbase": wheelbase, "width": width, "top": top, "r1": r, "w1": tw, "r2": r, "w2": tw, "up": up}


WHEELS = (Klass("20", "2.0 t", 1.2, s(.90, 1.50, 1.96, .350, .250, 2.80), 1), Klass("28", "2.8 t", 1.5, s(1.02, 1.68, 2.00, .380, .275, 3.00), 2), Klass("38", "3.8 t", 1.85, s(1.13, 1.832, 2.065, .412, .305, 3.15), 3))
TRACKS = (Klass("37", "3.7 t", 1.85, s(1.28, 1.72, 2.00, .345, .32, 3.10), 2), Klass("47", "4.7 t", 2.4, s(1.42, 1.981, 2.065, .370, .40, 3.35), 2))
TOOLS = ("bucket", "forks", "clamp_bale", "bale_spikes", "pipe_grab", "broom", "plough", "hook")


def plan(g) -> Plan:
    r, W, k = g.r1, g.width, g.up / 3.15
    half = W / 2 - g.w1 - .052                                        # the body between the wheels
    y = half + .122 * k                                               # the arms' middles
    x = r + .21 - SPAN * k                                            # the arms' pin
    rear = x - .24 * k
    under, floor, deck = .20, .45 + .1 * (r - .41), 2 * r * .985 + .10
    long = 1.02 + .08 * k
    x1 = r - .25
    seat, room = (x1 - long / 2, 0.0), (long, 2 * min(half - .035, .48))
    mounts = {"back": Mount((rear - .004, 0.0, .62 * k), (-1, 0, 0), half * .6), "hood": Mount((x1 - long - .22 * k, 0.0, 1.255 * k), (0, 0, 1), half * .5)}
    return Plan(round(rear, 4), round(r - .02, 4), under, floor, deck, seat, room, (x, 0.0, C[1] * k), 2 * y, r + .21 + .14 * k + .070 + back_of(g), mounts=mounts,
                solids=((-g.wheelbase - r, r, W / 2, 0.0, 2 * r, False), (x1 - long, x1, room[1] / 2, floor, g.top, False), (rear, x1 - long, half, 0.0, 1.25 * k, False)))


def kind(i, label, sizes, runs, first, colour, about, starts):
    return Machine(i, label, None, kind=(i, label), sizes=sizes, plan=plan, steers=("skid",), tyres=("air", "foam"), has={"body": ("skid", "skid_old"), "drive": ("diesel",), "run": runs, "place": ("skid_cage", "skid_cab", "skid_cage_old"),
                                                                                                               "arm": ("skid_vertical", "skid_radial"), "tool": TOOLS},
                   usual={"size": first, "things": ("beacon",)}, colour=colour, about=about, starts=starts)


MODULES = (
    kind("skid_steer", "Skid steer loader", WHEELS, ("skid_bar", "skid_block"), "38", "RAL 2008", "Small and quick: it turns on the spot, the driver climbs in over the bucket.",
         {"skid_3_8t": ("Skid steer loader, 3.8 t", {}), "skid_2t": ("Skid steer loader, 2 t", {"size": "20", "arm": "skid_radial"}), "skid_old": ("Skid steer loader of the nineties", {"size": "28", "body": "skid_old", "place": "skid_cage_old", "arm": "skid_radial", "run": "skid_block"})}),
    kind("track_loader", "Compact track loader", TRACKS, ("skid_tracks",), "47", "RAL 1003", "A skid steer on rubber tracks: it carries more and stays on top of soft ground.",
         {"track_loader_4_7t": ("Compact track loader, 4.7 t", {}), "track_loader_3_7t": ("Compact track loader, 3.7 t", {"size": "37", "arm": "skid_radial", "place": "skid_cab"})}))
