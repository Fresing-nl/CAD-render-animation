"""Two open, flanged wells."""
from .. import kit
from .driver_controls import box


def build(ps, doors, mat):
    holes = [kit.circle(0, y, .047, 36) for y in (-.063, .063)]
    ps.append(kit.plate("CUP SHELF", mat, kit.rect(-.08, -.13, .08, .13, .025), kit.TOP, .06, .075, .002, holes=holes))
    ps.append(box("CUP BASE", "black", (0, 0, 5), (136, 238, 10), 4, 3))
    for y in (-.063, .063):
        section = [(.044, .009), (.049, .009), (.051, .06), (.047, .06), (.047, .075), (.052, .075), (.052, .078), (.043, .078)]
        ps.append(kit.revolve("CUP WELL", "rubber", section, 40, "z", closed=True).moved(t=(0, y, 0)))
