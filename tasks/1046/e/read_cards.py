"""Blind trial. Send one line of choices for each card. Time runs while the reader looks and enters values."""
import json
import sys
import time

from trial import map_cards, row

book, layer, cards = map_cards()
from fresing_render.core.street_fronts import OPTIONS, batch
print(OPTIONS)
answers = []
start = time.perf_counter()
for i, card in enumerate(cards, 1):
    print(i, "Map", *row(card), flush=True)
    while True:
        try:
            values = input().split()
            for field, value in zip(OPTIONS, values, strict=True):
                choices = {str(q).lower(): q for q in OPTIONS[field]}
                card.set(field, choices[value])
            if card.pending() and input("Replace map " + str(card.pending()) + "? yes/no\n") != "yes":
                card.reset()
                continue
            card.confirm()
            break
        except (KeyError, ValueError) as exc:
            print("Try again", exc, flush=True)
    end = time.perf_counter()
    answers.append([row(card), round(end-start, 2)])
    start = end
batch(book, layer, cards, "fronts-trial")
with open(sys.argv[1], "x") as f:
    json.dump(answers, f, indent=2)
print("Recorded", len(answers), "houses")
