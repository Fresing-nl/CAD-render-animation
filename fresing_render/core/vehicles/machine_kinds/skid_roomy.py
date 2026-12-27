"""The skid steer and track loader with a large closed cab (task 0891f, round 2): kinds as ``skid_steer``, another build. All are drawn after one real
machine, ``roomy_arms``."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan
from ..machine_parts._kit import back_of
from ..machine_parts.roomy_arms import HIGH, PIN, R, Y
from ..machine_parts.skid_arms import AHEAD
from .skid_steer import TOOLS


def s(wheelbase, width, top, r, tw, up, arm):
    return {"wheelbase": wheelbase, "width": width, "top": top, "r1": r, "w1": tw, "r2": r, "w2": tw, "up": up, "mid": arm}


WHEELS = (Klass("33", "3.3 t", 1.6, s(1.07, 1.70, 1.89, .375, .270, 2.85, .515), 1), Klass("41", "4.1 t", 2.05, s(1.18, 1.86, 2.02, .412, .305, 3.05, .548), 1))
TRACKS = (Klass("43", "4.3 t", 1.9, s(1.525, 1.65, 2.00, .417, .32, HIGH, .548), 1), Klass("53", "5.3 t", 2.5, s(1.72, 1.98, 2.106, .432, .45, 3.18, .600), 1))
WIDE = {q.id: q.n["width"] for q in (*WHEELS, *TRACKS)}


def plan(g) -> Plan:
    r, W, k = g.r1, g.width, g.up / HIGH
    y = g.mid * W / WIDE[g.id]
    q = y / Y
    front = .218 * r / .39 if g.run == "skid_tracks" else r
    x = front                                                         # the drawing's zero is the front of the track or wheel
    pin = x + PIN * k
    x0, x1 = x - 1.543 * k, x - .250 * k
    rear = x - 2.573 * k
    deck = .953 * k
    hood = Mount((x - 1.70 * k, 0.0, 1.542 * k), (0, 0, 1), .2 * q)
    return Plan(round(rear, 4), round(x - .268 * k, 4), .235 * k, .420 * k, deck, ((x0 + x1) / 2, 0.0), (x1 - x0, .930 * q), (x + R[0] * k, 0.0, R[1] * k), 2 * y, pin + AHEAD * k + back_of(g),
                mounts={"back": Mount((x - 2.46 * k, 0.0, 1.10 * k), (-1, 0, 0), .10 * q), "hood": hood},
                solids=((-g.wheelbase - r, front - .02, W / 2, 0.0, 2 * r, False), (x0, x1 - .1 * k, .47 * q, .42 * k, g.top, False), (rear, x0, .65 * q, 0.0, 1.35 * k, False)))


def kind(i, k, label, sizes, runs, first, colour, about, starts):
    return Machine(i, label, None, kind=k, sizes=sizes, plan=plan, steers=("skid",), tyres=("air", "foam"), has={"body": ("roomy",), "drive": ("diesel",), "run": runs, "place": ("roomy_cab",), "arm": ("roomy_lift",), "tool": TOOLS},
                   usual={"size": first, "things": ("beacon",)}, colour=colour, about=about, starts=starts, often=.5)


MODULES = (
    kind("skid_roomy", ("skid_steer", "Skid steer loader"), "Skid steer loader, large cab", WHEELS, ("skid_bar", "skid_block"), "41", "RAL 5015", "A wide cab with glass all round between two dark arms, its door in front.",
         {"skid_roomy_4_1t": ("Skid steer loader with a large cab, 4.1 t", {}), "skid_roomy_3_3t": ("Skid steer loader with a large cab, 3.3 t", {"size": "33", "run": "skid_block"})}),
    kind("track_roomy", ("track_loader", "Compact track loader"), "Compact track loader, large cab", TRACKS, ("skid_tracks",), "43", "RAL 3020", "On rubber tracks, a wide cab with glass all round between two dark arms.",
         {"track_roomy_4_3t": ("Compact track loader with a large cab, 4.3 t", {}), "track_roomy_5_3t": ("Compact track loader with a large cab, 5.3 t", {"size": "53"})}))
