"""Door handles of vans (task 0903c): painted, with chrome, with a security lock beside them. They stand over the bowl that the door has."""
from __future__ import annotations

import math

import numpy as np

from ..chassis._kit import Bench
from ..kit import part, rbox, revolve, smoothstep
from ..slots import Part


def grip(v, b, mat, cap):
    """A bar with round ends, bent out for the hand; at its rear end the fixed cap with the lock."""
    w = min(.250, .74 * v.slot_wide) if v.slot_wide > .25 else .90 * v.slot_wide
    q = w / .250
    m = 16 if v.close else 8 if v.near else 6
    g = np.linspace(0, 2 * math.pi, m, endpoint=False)
    sec = np.stack([np.sign(np.cos(g)) * np.abs(np.cos(g)) ** .72, np.sign(np.sin(g)) * np.abs(np.sin(g)) ** .8], 1)

    def lying(u0, u1, n, away, thick, tall, stuff):
        u = u0 + (u1 - u0) * (1 - np.cos(np.linspace(0, math.pi, n))) / 2
        end = np.sqrt(np.clip(1 - (np.maximum(np.abs(u - (u0 + u1) / 2) - (abs(u1 - u0) / 2 - .013), 0) / .013) ** 2, .02, 1))
        V = [np.stack([np.full(m, a), away(a) + thick(a) / 2 + sec[:, 0] * thick(a) / 2 * (.35 + .65 * e), sec[:, 1] * tall(a) / 2 * e], 1) for a, e in zip(u, end)]
        i, j, T = np.arange(m), (np.arange(m) + 1) % m, []
        for r in range(n - 1):
            T += [np.stack([r * m + i, r * m + j, (r + 1) * m + j], 1), np.stack([r * m + i, (r + 1) * m + j, (r + 1) * m + i], 1)]
        for r, f in ((0, 1), (n - 1, -1)):
            e = np.stack([np.zeros(m - 2, int), np.arange(1, m - 1), np.arange(2, m)], 1) + r * m
            T.append(e[:, ::-1] if f > 0 else e)
        V, T = np.concatenate(V), np.concatenate(T)
        if np.einsum("ij,ij->i", V[T[:, 0]] - V.mean(0), np.cross(V[T[:, 1]] - V.mean(0), V[T[:, 2]] - V.mean(0))).sum() < 0:
            T = T[:, ::-1]
        b.add(part("DOOR HANDLE", stuff, V, T, 50))
    h0, h1 = -w / 2 + .052 * q, w / 2 - .002
    bend = lambda a: .002 + .013 * smoothstep((h1 - a) / .075) + .003 * math.sin(math.pi * np.clip((a - h0) / (h1 - h0), 0, 1))                      # noqa: E731
    lying(h0, h1, 22 if v.close else 10 if v.near else 5, bend, lambda a: .0165 - .004 * smoothstep((a - h1 + .05) / .05), lambda a: (.034 - .005 * smoothstep((a - h1 + .07) / .07)) * q, mat)
    lying(-w / 2 + .002, h0 - .0015, 12 if v.close else 6 if v.near else 3, lambda a: .0, lambda a: .031, lambda a: .034 * q, cap)
    if v.near:
        x = -w / 2 + .026 * q
        lock(b, x, 0, .0322, .0075 * q)
        b.add(rbox("DOOR HANDLE", mat, (.030 * q, .026, .024 * q), (h1 - .022, -.006, 0), .005, 1))


def lock(b, x, z, out, r):
    """A key's cylinder looking out."""
    b.add(revolve("DOOR LOCK", "alu", [(0, .0012), (r * .85, .0012), (r, .0004), (r, -.006)], 20, "y").moved(t=(x, out, z)),
          rbox("DOOR LOCK", "dark", (.0022, .0012, .0085), (x, out + .0013, z), 0, 0))


def painted(v):
    b = Bench(v)
    grip(v, b, "body", "body")
    return b.done()


def chrome(v):
    b = Bench(v)
    grip(v, b, "chrome", "body")
    return b.done()


def secure(v):
    """A second lock in the door below the handle: a hardened dome round its cylinder, bolted through a plate."""
    b = Bench(v)
    grip(v, b, "black", "black")
    x, z = -.080, -.072
    n = 40 if v.close else 20 if v.near else 8
    if v.near:
        b.add(rbox("DOOR LOCK PLATE", "stainless", (.105, .005, .040), (x + .018, .001, z), .0024, 2))
    b.add(revolve("DOOR LOCK GUARD", "stainless", [(.0095, .010), (.0115, .0125), (.0145, .0115), (.0185, .003), (.0188, -.004)] if v.near else [(0, .012), (.0145, .0115), (.0185, 0)], n, "y", 40).moved(t=(x, 0, z)))
    if v.near:
        lock(b, x, z, .0092, .0095)
        b.add(revolve("DOOR LOCK BOLT", "steel", [(0, .0038), (.0045, .003), (.0058, 0)], 12, "y").moved(t=(x + .050, .0032, z)))
    return b.done()


KIT = dict(slot="handles", fits=("van",), asks=("slot_wide",))
MODULES = (
    Part("handles_painted", "Painted", painted, **KIT, weight=4),
    Part("handles_chrome", "Chrome grip, painted cap", chrome, **KIT, weight=1),
    Part("handles_lock", "With a security lock", secure, **KIT, weight=2, high=(.15, .5)),
)
