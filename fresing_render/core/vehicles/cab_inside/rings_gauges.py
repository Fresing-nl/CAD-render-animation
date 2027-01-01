from ._gauges import dial, gauges


def face(ps, lit, v):
    for s in (-1, 1):
        dial(ps, s*62, 0, 100, "SPEED" if s > 0 else "REVS", v.finish, v.power == "on")
        for z in (-32, 32):
            dial(ps, s*146, z, 52, "AUXILIARY", v.finish, v.power == "on")


MODULE = gauges("rings_gauges", "Individual rings", face)
