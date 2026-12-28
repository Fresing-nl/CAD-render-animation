def fill(shot, truck, C):
    """The page's pictures: behind the cab, in the middle, at the rear; folded, over the bed, at work; sizes, tools, seat; the grey ones."""
    R, B, W, G, Y, X = (C[k] for k in ("RED", "BLUE", "WHITE", "GREEN", "YELLOW", "GREY"))
    flat = lambda cab="site", axles="6x2", **own: truck(cab, axles, body="flat", **own)
    tractor = lambda **own: truck("site", "6x4", body="tractor", **own)
    # the whole trucks
    shot("flat_behind", flat(crane_size="m"), R, "close", (132, 1.8, 12.5, -2.0, 0, 1.6))
    shot("flat_middle", flat("site", "8x4", crane_size="m", crane_at="middle"), B, "close", (140, 1.9, 13.5, .5, 0, 1.7))
    shot("flat_rear", flat("town", "4x2", crane_size="s", crane_at="rear"), W, "close", (146, 1.8, 11.5, 1.8, 0, 1.5))
    shot("tractor", truck("site", "6x4", body="tractor", crane_size="l"), G, "close", (124, 1.8, 12.5, -.8, 0, 1.65))
    shot("tipper", truck("site", "6x4", body="tipper", crane_size="m", crane_tool="clamshell", crane_pose="bed"), Y, "close", (128, 1.9, 13, -2.4, 0, 1.95))
    shot("work", flat("site", "8x4", crane_size="l", crane_pose="work"), Y, "close", (118, 2.0, 20, -2.8, 2.2, 3.0))
    shot("work_jib", flat("site", "8x4", crane_size="xl", crane_pose="work", crane_jib="jib"), R, "close", (112, 2.0, 25, -4.6, 3, 4.9))
    shot("work_fork", flat("town", "4x2", crane_size="s", crane_at="rear", crane_pose="work", crane_tool="fork", crane_control="levers", crane_turn=-20), W, "close", (100, 1.8, 18, -1.6, 1, 2.5))
    # the crane from near
    shot("near_folded", tractor(crane_size="l"), R, "close", (142, 2.3, 5.8, -.6, 0, 1.95))
    shot("near_seat", flat("site", "6x2", crane_size="m", crane_control="seat"), B, "close", (125, 2.6, 6.2, -.6, .1, 2.1))
    shot("near_jib", flat("site", "8x4", crane_size="xl", crane_jib="jib"), G, "close", (215, 2.4, 6.6, -.8, 0, 2.05))
    shot("near_levers", flat("town", "4x2", crane_size="xs", crane_at="rear", crane_control="levers"), W, "close", (150, 1.9, 5.0, -.4, 0, 1.55))
    # grey, the sun low from the side: the shape alone
    for level in ("close", "near"):
        shot("grey_left_" + level, tractor(crane_size="l"), X, level, (142, 2.3, 5.8, -.6, 0, 1.95), low=True)
        shot("grey_right_" + level, tractor(crane_size="l"), X, level, (222, 2.3, 5.8, -.6, 0, 1.95), low=True)
        shot("grey_bed_" + level, flat("site", "6x2", crane_size="m", crane_pose="bed", crane_tool="winch"), X, level, (115, 2.6, 8.5, -2.4, 0, 2.5), low=True)
    # the stowed hook, one picture per size, and its other cases (his remark of 25 Dec)
    shot("hook_xs", flat("town", "4x2", crane_size="xs", crane_at="rear"), W, "close", (168, 3.6, 4.3, -.6, .1, 2.15))
    shot("hook_s", flat("town", "4x2", crane_size="s", crane_at="rear"), B, "close", (168, 3.9, 4.7, -.6, .1, 2.3))
    shot("hook_m", truck("site", "4x2", body="tractor", crane_size="m"), Y, "close", (168, 4.2, 5.0, -.7, .1, 2.45))
    shot("hook_l", tractor(crane_size="l"), R, "close", (168, 4.4, 5.2, -.8, .1, 2.5))
    shot("hook_xl", flat("site", "8x4", crane_size="xl"), G, "close", (168, 4.9, 5.8, -1.1, .1, 2.75))
    shot("hook_winch", tractor(crane_size="l", crane_tool="winch"), R, "close", (168, 4.4, 5.2, -.8, -.1, 2.3))
    shot("hook_rotator", tractor(crane_size="l", crane_tool="grab"), R, "close", (168, 4.4, 5.2, -.8, .1, 2.5))
    shot("hook_jib", flat("site", "8x4", crane_size="l", crane_jib="jib", crane_pose="bed"), Y, "close", (128, 3.8, 7.5, -3.2, 0, 2.9))
