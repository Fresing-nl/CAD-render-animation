"""Task 0527 (user tests M1): the hand keys' rules without Blender – laying them on the steps' keys, the store,
carrying them along a step that got another time."""

from fresing_render.core import hand_keys as HK

STEPS = [(1, 0.0, "CONSTANT", "AUTO"), (26, 0.0, "SINE", "EASE_IN_OUT"), (51, 0.5, "CONSTANT", "AUTO")]


def test_a_hand_key_in_a_hold_makes_the_hold_run_smoothly_into_it():
    out = HK.lay(STEPS, [(10, 0.2)])
    assert [k[0] for k in out] == [1, 10, 26, 51]
    assert out[0][2] == "BEZIER"                 # the hold before it runs into the key
    assert out[1] == (10, 0.2, "BEZIER", "AUTO")
    assert out[2] == STEPS[1] and out[3] == STEPS[2]
    assert STEPS[0][2] == "CONSTANT"             # the steps' list itself is not changed


def test_a_hand_key_on_a_steps_key_replaces_it_and_keeps_the_easing_before():
    out = HK.lay(STEPS, [(51, 0.7)])
    assert [k[0] for k in out] == [1, 26, 51]
    assert out[1] == STEPS[1]                    # the move into it keeps its easing
    assert out[2] == (51, 0.7, "BEZIER", "AUTO")


def test_a_hand_key_inside_a_move_and_after_the_last_key():
    out = HK.lay(STEPS, [(40, 0.1), (80, 0.3)])
    assert [k[0] for k in out] == [1, 26, 40, 51, 80]
    assert out[1] == STEPS[1]                    # SINE stays SINE
    assert out[3][2] == "BEZIER"                 # the hold after the move now runs on to the last key
    assert out[4] == (80, 0.3, "BEZIER", "AUTO")


def test_laying_one_at_a_time_gives_the_same_as_all_at_once():
    hand = [(40, 0.1), (10, 0.2), (51, 0.6), (70, 0.0)]
    at_once = HK.lay(STEPS, hand)
    one = STEPS
    for h in [hand[2], hand[0], hand[3], hand[1]]:
        one = HK.lay(one, [h])
    assert one == at_once


def test_the_store_reads_what_it_writes_and_shrugs_off_broken_text():
    store = {"Boom up": {"abc": {"name": "Boom", "keys": HK.put([], 40, 0.3)}}}
    store["Boom up"]["abc"]["keys"] = HK.put(store["Boom up"]["abc"]["keys"], 10, 0.1)
    store["Boom up"]["abc"]["keys"] = HK.put(store["Boom up"]["abc"]["keys"], 40, 0.4)   # same frame: replaced
    text = HK.dump(store)
    back = HK.read(text)
    assert back == {"Boom up": {"abc": {"name": "Boom", "keys": [[10.0, 0.1], [40.0, 0.4]]}}}
    assert HK.count(back, "Boom up") == 2 and HK.count(back, "Other") == 0
    keys, had = HK.drop(back["Boom up"]["abc"]["keys"], 10)
    assert had and keys == [[40.0, 0.4]]
    assert HK.drop(keys, 99)[1] is False
    for bad in ("", "{", "[]", '{"a": 3}', '{"a": {"j": {"keys": [["x", 1]]}}}', None):
        assert HK.read(bad) == {}
    assert HK.dump({"a": {"j": {"name": "J", "keys": []}}}) == ""


def test_keys_move_with_a_step_that_got_another_time():
    old = [["s1", 26, 51], ["s2", 76, 101]]
    # the second step starts 25 frames later: a key inside it goes along, one between the steps is spread
    to = HK.carry([10, 40, 60, 90, 120], old, {"s1": (26, 51), "s2": (101, 126)})
    assert to == [10.0, 40.0, 69.0, 115.0, 145.0]   # 60: 9 of 25 frames of the gap, now 50 long
    assert HK.carry([10, 40], old, {"s1": (26, 51), "s2": (76, 101)}) == [10.0, 40.0]   # nothing changed


def test_keys_stay_when_the_steps_cannot_be_matched():
    old = [["s1", 26, 51], ["s2", 76, 101]]
    assert HK.carry([40], old, {"s1": (26, 51)}) is None                    # a step gone or switched off
    assert HK.carry([40], old, {"s1": (80, 105), "s2": (20, 45)}) is None   # the two changed places
    assert HK.carry([40], [], {"s1": (26, 51)}) is None
    assert HK.carry([40], [["", 26, 51]], {"": (26, 51)}) is None          # a step without an id (a tool change)


def test_the_question_line_names_the_joint_and_the_frames():
    t = HK.moves_text("Boom", [(40.0, 52.0)])
    assert t == "joint 'Boom': your key at frame 40 → 52 (its step got another time)"
    assert "keys at frame 40 → 52, 45 → 57" in HK.moves_text("Boom", [(40.0, 52.0), (45.0, 57.0)])


def test_keys_keep_their_order_however_the_step_moves():
    """Task 0551d (review 0551, 0527 #1): a step moved to start at 0 s flipped the keys – [5, 9, 12, 15] became
    [5, 9, 3, 6]. Every move of the step – to 0 s, to the end, shorter, longer – keeps the keys in order."""
    old = [["s1", 10, 20]]
    keys = [5, 9, 12, 15, 25]
    assert HK.carry([5, 9, 12, 15], old, {"s1": (1, 11)}) is None     # no room before it: the keys stay as they are
    assert HK.carry([12, 15], old, {"s1": (1, 11)}) == [3.0, 6.0]     # only keys inside: carried
    for new in [(1, 11), (2, 12), (40, 50), (200, 210), (10, 14), (10, 60), (3, 30), (1, 2), (60, 61)]:
        to = HK.carry(keys, old, {"s1": new})
        if to is None:
            continue
        assert all(b > a for a, b in zip(to, to[1:])), (new, to)
    import random
    rnd = random.Random(7)
    for _ in range(2000):                          # two steps, any new times that keep their order
        a = sorted(rnd.sample(range(1, 200), 4))
        b = sorted(rnd.sample(range(1, 200), 4))
        old2 = [["s1", a[0], a[1]], ["s2", a[2], a[3]]]
        fr = sorted(rnd.sample(range(1, 260), 6))
        to = HK.carry(fr, old2, {"s1": (b[0], b[1]), "s2": (b[2], b[3])})
        if to is not None:
            assert all(y > x for x, y in zip(to, to[1:])), (old2, b, fr, to)


def test_a_key_before_a_step_moved_to_the_very_start_is_not_put_inside_it():
    """Task 0694 (review 0667 lead #9): the step 10–20 moved to 1–11 leaves no room for a key at 5 (before its motion);
    ``carry`` gave [5.0] – the key now INSIDE the moved step – and [5, 6] with a second key inside it."""
    assert HK.carry([5], [["s", 10, 20]], {"s": (1, 11)}) is None
    assert HK.carry([5, 15], [["s", 10, 20]], {"s": (1, 11)}) is None
    assert HK.carry([1], [["s", 10, 20]], {"s": (1, 11)}) is None       # frame 1 and the step's start meet: no room
    assert HK.carry([15], [["s", 10, 20]], {"s": (1, 11)}) == [6.0]     # inside it: carried as before
    assert HK.carry([25], [["s", 10, 20]], {"s": (1, 11)}) == [16.0]    # after it: shifts with it
    got = HK.carry([5], [["s", 10, 20]], {"s": (12, 22)})            # room before it: spread from frame 1
    assert got is not None and abs(got[0] - (1 + 4 * 11 / 9)) < 1e-9, got
