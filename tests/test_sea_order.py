"""Task 1026d: every builder can arrive first, including the last cut in the view."""

SECS = 2      # until a run has recorded it (task 1022)

from itertools import permutations

from fresing_render.core import sea_order


class Stack(list):
    def keys(self):
        return list(self)

    def move(self, old, new):
        assert old != new
        self.insert(new, self.pop(old))


def test_any_order_even_if_some_effects_are_missing():
    order = ["Wake waves", "Fast boat", "Moves", "Flood 2", "Water's edge", "FR view cut"]
    for names in permutations(order):
        stack = Stack(["Horizon", "Waves", "Shore"])
        for name in names:
            stack.append(name)
            sea_order.ensure(stack)
            assert stack[3:] == [m for m in order if m in stack]
        assert not sea_order.ensure(stack)


def test_numeric_flood_order_and_other_modifiers_keep_their_places():
    stack = Stack(["Flood 10", "Flood test", "Moves", "Shore", "Other", "Horizon", "Flood 2", "Waves"])
    assert sea_order.ensure(stack)
    assert stack == ["Horizon", "Flood test", "Waves", "Shore", "Other", "Moves", "Flood 2", "Flood 10"]
