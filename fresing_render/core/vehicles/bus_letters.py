"""What stands on a bus in words (task 0888b): the lamps of its sign, letter by letter, and its number in paint. The user types both
(``spec.Text``); every letter here is drawn by ourselves, five dots wide and seven high."""
from __future__ import annotations

import unicodedata

import numpy as np

from .bus_kit import cross, m3, sign, stroke
from .kit import Model, Part
from .paint import GLYPH
from .parts import lamp_over, tagged

_ROWS = """
A 01110 10001 10001 11111 10001 10001 10001|B 11110 10001 10001 11110 10001 10001 11110|C 01110 10001 10000 10000 10000 10001 01110|D 11110 10001 10001 10001 10001 10001 11110
E 11111 10000 10000 11110 10000 10000 11111|F 11111 10000 10000 11110 10000 10000 10000|G 01110 10001 10000 10111 10001 10001 01110|H 10001 10001 10001 11111 10001 10001 10001
I 01110 00100 00100 00100 00100 00100 01110|J 00111 00010 00010 00010 00010 10010 01100|K 10001 10010 10100 11000 10100 10010 10001|L 10000 10000 10000 10000 10000 10000 11111
M 10001 11011 10101 10101 10001 10001 10001|N 10001 11001 10101 10101 10011 10001 10001|O 01110 10001 10001 10001 10001 10001 01110|P 11110 10001 10001 11110 10000 10000 10000
Q 01110 10001 10001 10001 10101 10010 01101|R 11110 10001 10001 11110 10100 10010 10001|S 01110 10001 10000 01110 00001 10001 01110|T 11111 00100 00100 00100 00100 00100 00100
U 10001 10001 10001 10001 10001 10001 01110|V 10001 10001 10001 10001 10001 01010 00100|W 10001 10001 10001 10101 10101 11011 10001|X 10001 10001 01010 00100 01010 10001 10001
Y 10001 10001 01010 00100 00100 00100 00100|Z 11111 00001 00010 00100 01000 10000 11111
a 00000 00000 01110 00001 01111 10001 01111|b 10000 10000 10110 11001 10001 10001 11110|c 00000 00000 01110 10001 10000 10001 01110|d 00001 00001 01101 10011 10001 10001 01111
e 00000 00000 01110 10001 11111 10000 01110|f 00110 01001 01000 11100 01000 01000 01000|g 00000 00000 01111 10001 01111 00001 01110|h 10000 10000 10110 11001 10001 10001 10001
i 00100 00000 01100 00100 00100 00100 01110|j 00010 00000 00110 00010 00010 10010 01100|k 10000 10000 10010 10100 11000 10100 10010|l 01100 00100 00100 00100 00100 00100 01110
m 00000 00000 11010 10101 10101 10001 10001|n 00000 00000 10110 11001 10001 10001 10001|o 00000 00000 01110 10001 10001 10001 01110|p 00000 00000 11110 10001 11110 10000 10000
q 00000 00000 01101 10011 01111 00001 00001|r 00000 00000 10110 11001 10000 10000 10000|s 00000 00000 01110 10000 01110 00001 11110|t 01000 01000 11100 01000 01000 01001 00110
u 00000 00000 10001 10001 10001 10011 01101|v 00000 00000 10001 10001 10001 01010 00100|w 00000 00000 10001 10001 10101 10101 01010|x 00000 00000 10001 01010 00100 01010 10001
y 00000 00000 10001 10001 01111 00001 01110|z 00000 00000 11111 00010 00100 01000 11111
0 01110 10001 10011 10101 11001 10001 01110|1 00100 01100 00100 00100 00100 00100 01110|2 01110 10001 00001 00010 00100 01000 11111|3 11111 00010 00100 00010 00001 10001 01110
4 00010 00110 01010 10010 11111 00010 00010|5 11111 10000 11110 00001 00001 10001 01110|6 00110 01000 10000 11110 10001 10001 01110|7 11111 00001 00010 00100 01000 01000 01000
8 01110 10001 10001 01110 10001 10001 01110|9 01110 10001 10001 01111 00001 00010 01100
. 00000 00000 00000 00000 00000 01100 01100|, 00000 00000 00000 00000 01100 00100 01000|- 00000 00000 00000 11111 00000 00000 00000|' 01100 00100 01000 00000 00000 00000 00000
! 00100 00100 00100 00100 00100 00000 00100|? 01110 10001 00001 00010 00100 00000 00100|/ 00000 00001 00010 00100 01000 10000 00000|+ 00000 00100 00100 11111 00100 00100 00000
& 01100 10010 10100 01000 10101 10010 01101|( 00010 00100 01000 01000 01000 00100 00010|) 01000 00100 00010 00010 00010 00100 01000|: 00000 01100 01100 00000 01100 01100 00000
"""
FONT = {q[0]: q[2:].replace(" ", "") for row in _ROWS.strip().splitlines() for q in row.split("|")}
FONT["ß"] = "".join("01100 10010 10010 10110 10001 10001 10110".split())
OVER = {"\u0308": "01010", "\u0301": "00010", "\u0300": "01000", "\u0302": "00100", "\u030a": "00100", "\u0303": "01010", "\u030c": "01010"}      # over a small letter: two dots, a stroke
MARKED = "äëïöüáéíóúàèìòùâêîôûåãõñçčšžøÄËÏÖÜÁÉÓÀÈÂÊÔÅÇØ"


def lamps_of(c: str) -> np.ndarray:
    """Which of the 7 x 5 lamps are on for this letter."""
    if c in FONT:
        return np.array([int(k) for k in FONT[c]]).reshape(7, 5)
    base, *over = unicodedata.normalize("NFD", c.replace("ø", "o\u0301").replace("Ø", "O"))
    q = np.array([int(k) for k in FONT.get(base, FONT["-"])]).reshape(7, 5)
    if over and over[0] in OVER and base.islower():
        q = q.copy()
        q[0] = [int(k) for k in OVER[over[0]]]
        q[1] = 0
    return q




def dots(text: str, pitch: float) -> np.ndarray:
    """A text in lamps -> the middles of its dots (u to the right, v up), centred; each letter 5 by 7 doubled."""
    P, u = [], 0
    for c in text:
        q = lamps_of(c) if c != " " else np.zeros((7, 5), int)
        w = [k for k in range(5) if q[:, k].any()]
        for r, k in np.argwhere(q):
            P += [(u + 2 * (k - w[0]) + a, 2 * (6 - r) + b) for a in (0, 1) for b in (0, 1)]
        u += 2 * (w[-1] - w[0] + 1 if w else 2) + 2
    if not P:
        return np.zeros((0, 2))
    P = np.array(P, float)
    x = (P[:, 0].max() + P[:, 0].min()) / 2
    return (P - [x, 6.5]) * pitch                                      # (upright they are centred as a whole line, not as their own letters)


def fitted(text: str, pitch: float, wide: float) -> float:
    """The lamps' pitch at which the text is no wider than ``wide``: a long one stands narrower and lower, as on a real sign."""
    P = dots(text, pitch)
    w = np.ptp(P[:, 0]) + pitch if len(P) else 0.0
    return pitch if w <= wide else pitch * wide / w


COLOURS = {"amber": ("lens_amber", "sign"), "white": ("lens_white", "sign_white"), "green": ("sign_green", "sign_green")}          # its lamps' look and kind


def lit(v):
    """The lamps of a sign on ``v.plane`` = (its middle, where it looks, up)."""
    mat, kind = COLOURS.get(v.sign_colour, COLOURS["amber"])
    pitch = fitted(v.words, v.pitch, v.wide)
    p = tagged(sign("SIGN LAMPS", dots(v.words, pitch), *v.plane, pitch, mat), v.lamp, "face")
    return Model([p], None, [lamp_over(v.lamp, kind, [p], v.plane[1])])


# --------------------------------------------------------------------------------------------- the bus's number, in paint
GLYPHS = {**GLYPH, "J": [".9,1 .9,.25 .65,0 .25,0 0,.2"], "Q": [*GLYPH["O"], ".6,.35 1,-.05"], "W": ["0,1 .22,0 .5,.7 .78,0 1,1"]}


def painted(v):
    """The number of the bus in white letters: ``v.high`` = metres of a capital."""
    text, high = v.words, v.high
    if not v.near:
        return Model([])
    shapes, u = [], 0.0
    for c in text:
        if c in GLYPHS:
            wide = .10 if c in "I" else .62 if c not in "MW" else .84
            for line in GLYPHS[c]:
                q = [tuple(float(k) for k in p.split(",")) for p in line.split()]
                shapes.append(stroke([(u + x * wide, y) for x, y in q], .17))
            u += wide + .34
        else:
            u += .45
    if not shapes:
        return Model([])
    M = m3.CrossSection.batch_boolean(shapes, m3.OpType.Add).simplify(.01)
    a = M.bounds()
    M = M.translate((-(a[0] + a[2]) / 2, -.5)).scale((high, high))
    P, N, up = (np.asarray(q, float) for q in v.plane)
    N = N / np.linalg.norm(N)
    x = np.cross(up, N)
    x = x / np.linalg.norm(x)
    polys = M.to_polygons()
    U, T = np.concatenate([np.asarray(q, float) for q in polys]), np.asarray(m3.triangulate(polys), int)
    return Model([Part("BUS NUMBER", "sign_white", P + N * .0012 + U[:, :1] * x + U[:, 1:] * np.cross(N, x), T, np.tile(N, (len(U), 1)))])


__all__ = ["cross", "dots", "fitted", "lamps_of", "lit", "painted"]
