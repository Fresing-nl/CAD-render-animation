"""Replay the blind answers through the card's action handler. Counts presses, not human time."""
import json
from types import SimpleNamespace

from trial import HERE, map_cards, row


def replay():
    book, layer, cards = map_cards()
    from fresing_render.blender import ui_street_fronts as ui, street_fronts as app
    from fresing_render.core import street_fronts as fronts
    street = app.Street.__new__(app.Street)
    street.index = street.house = 0
    street.names = ["Harbour Lane"]
    street.streets = {street.names[0]: cards}
    op = SimpleNamespace(street=street, ask="", inbox=app.Inbox(street))
    operator = ui.FRESING_OT_check_street
    op.question_for = lambda a, b: operator.question_for(op, a, b)

    def press(action):
        operator.act(op, None, action)

    counts = []
    for i, (values, _) in enumerate(json.loads((HERE / "answers.json").read_text())):
        assert street.house == i
        total = 0
        for (field, options), value in zip(fronts.OPTIONS.items(), values, strict=True):
            current = street.current.values[field]
            if current == value:
                continue
            j = options.index(current) if current in options else -1
            ahead = (options.index(value) - j) % len(options)
            diff = ahead - len(options) if ahead > len(options)/2 else ahead
            if not diff:
                diff = -len(options)
            for _ in range(abs(diff)):
                press((field, 1 if diff > 0 else -1))
                total += 1
        assert list(row(street.current)) == values
        press("next")
        if op.ask:
            press("yes")
            total += 1
        counts.append(total + 1)
    print("Choices, Next and confirmations", counts, sum(counts))
    print("Hand rows", len(fronts.batch(book, layer, cards, "fronts-buttons")))


if __name__ == "__main__":
    replay()
