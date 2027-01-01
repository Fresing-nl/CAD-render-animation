"""Stepped piers, weatherings and a ramping arch above the aisle. +x points to the nave."""

from .church_windows import STONE


def pier(m, h, wall, level, reach=0):
    width = min(0.55, h * 0.048)
    if level == 1:
        m.box(-width * 1.6, 0, -width, width, 0, h, wall, skip="dr")
        if reach:
            m.slab(
                [(0, h * 0.78), (reach, h * 1.33), (reach, h * 1.33 + width), (0, h * 0.78 + width)],
                -width * 0.53,
                width * 0.53,
                STONE,
                back=True,
            )
        return
    for i, (a, b) in enumerate(((0, 0.44), (0.44, 0.77), (0.77, 1))):
        x = -(1.85 - 0.37 * i) * width
        r = width * (1 - 0.09 * i)
        m.box(x, 0, -r, r, a * h, b * h - 0.14, wall)
        # Sloped cap sheds rain outwards.
        profile = [(x - 0.04, b * h - 0.15), (0.02, b * h - 0.15), (0.02, b * h + 0.15), (x - 0.04, b * h - 0.04)]
        m.slab(profile, -r - 0.055, r + 0.055, STONE, back=True)
    if not reach:
        return
    for i in range(6):
        n = 6

        def arch(t):
            return reach * t, h * (0.78 + 0.55 * (1 - (1 - t) ** 2) ** 0.5)

        a, b = arch(i / n)
        c, d = arch((i + 1) / n)
        m.slab([(a, b), (c, d), (c, d + width), (a, b + width)], -width * 0.53, width * 0.53, STONE, back=True)
    m.lathe([(width, h), (width * 0.85, h + 0.55), (0, h + width * 5)], STONE, (-width * 0.45, 0), 4, False)
