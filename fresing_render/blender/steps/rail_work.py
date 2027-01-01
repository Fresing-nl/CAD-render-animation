"""One editable bar for each operation in the yard (0905f)."""
from . import Kind, OnTimeLine, PLAY


def label(b):
    from .. import rail_work
    return rail_work.label(b)


def prepare(scene, anim, b, warnings):
    from .. import rail_work
    rail_work.prepare(scene, anim, b, warnings)


def bake(k, b, f0, f1):
    from .. import rail_work
    rail_work.bake(k, b, f0, f1)


def draw(context, box, col, scene, a, b):
    from .. import rail_work
    rail_work.draw(col, scene, b)


def after(scene, anim, blocks, warnings):
    from .. import rail_work_parts
    if blocks:
        from .. import rail_work
        rail_work.conflicts(scene, anim, warnings)
        rail_work_parts.transfers(scene, anim, sorted(blocks, key=lambda b: b.start), warnings)


def cleared(scene):
    from .. import rail_work
    rail_work.clear(scene)


def add(context, a, b):
    from .. import rail_drive as T, rail_work
    item = T.active(context.scene)
    if item and item.cars:
        b.rw_car = rail_work.key(item.cars[0].thing)


def check(scene, b):
    from .. import rail_work
    return "" if rail_work.find(scene, b.rw_car) else "Choose a vehicle on a track"


def read(scene, b, before):
    from .. import animation, rail_work
    rail_work.prepare(scene, animation.anim_of_block(scene, b), b, [])


TIME_LINE = OnTimeLine(PLAY, lambda scene, b: ("rail_work", b.rw_car) if b.rw_car else (), check=check, read=read)
KINDS = (Kind("RAIL_WORK", 24, "Train at work", "Couple, move or load wagons, use the doors or raise the pantograph. Pick a vehicle and its job",
              "TRACKING", motion=True, length="PROGRAM", label_of=label, prepare=prepare, bake=bake, after=after, cleared=cleared,
              draw=draw, add=add, time_line=TIME_LINE),)
