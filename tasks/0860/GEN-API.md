# The workshop generator – hand-over note (task 0860a)

For 0860b (Generate… in the tab), c (fittings outside), d (things inside), e (cranes, mezzanines, doors), f (saved
workshops) and h (yards). Code: `core/workshop_gen.py` (what to call), `core/workshop_kinds.py` (the tables). Plain Python,
no Blender. Tests: `tests/test_workshop_gen.py`; the builder's checks: `tests/workshop_gen_checks.py`.

## Calls

```python
from ..core import workshop_gen as G, workshop_kinds as K

made = G.make("machine", "M", 217, detail="full", fixed={"eaves": 6.0, "doors": 2, "front": "gable"})
made.ws          # core.workshop.Workshop – the maker's own settings, every one can be changed afterwards
made.left_out    # [Left]: what was wanted and does not fit. .sentence(show) = the words, show(value, "distance") = the user's units;
                 # .asked = the user had fixed it (say it), else only a dice roll that gave way (may stay quiet)
made.spot        # the free floor for the user's machine: x, y, length, width, height (G.spot(ws) at any time, with turn)

G.again(ws)                       # everything: the next number, where the old hall stands (middle, turn, level, plan, yards, name kept)
G.again(ws, "looks")              # other looks on the workshop as it is now, hand-made changes included
G.again(ws, "things")             # other loose things in the workshop as it is now
G.again(ws, number=3, fixed={…})  # a typed number, other wishes
G.changed(ws)                     # {"shape", "looks", "things"} changed by hand; empty = nothing. Ask before Again:
                                  #   everything -> ask when it is not empty; looks -> when "looks" is in it; things -> "things"
G.record(ws)                      # how it was generated, or None (drawn by hand, or a damaged record)
G.number_text(rec); G.read_number("217-219-217")     # shown / typed; read_number's dict goes into make(**it)
G.WISHES                          # what can be fixed: key, words, what ("distance", "angle", "count", "tick", "choice", "crane"), choices, tip
K.ORDER, K.table()[kind]["words" | "tip" | "size" | "limits"], K.SIZES, K.SIZE_WORDS
```

`make` raises `core.workshop.WorkshopError` with a sentence for a wrong kind, size, number or wish; a wish outside the
kind's range is not refused: the nearest value is used and `left_out` says so. None of the calls changes the workshop it gets.

## What is kept in the workshop

- `ws.more["generated"]` = `{"rules", "kind", "size", "detail", "seed", "looks", "things", "fixed"}`. `seed` is the number
  (the name `workshop_presets.summary` already reads); `looks` / `things` have numbers of their own after an Again of only
  those. Choices only: what was changed by hand is worked out by making the number again (a few ms), never stored.
- `ws.more["things"]` = the loose things: `{"id": "t1", "kind", "x", "y", "turn", "length", "depth", "height"}` – (x, y) the
  middle on the floor, `turn` in degrees, `length` along the thing's own x; its front (where a person stands) is at −y. Racking
  also has `levels` (1.9 m apart) and `load` (0 … 1 full). Kinds and sizes: `K.THINGS`, words: `K.THING_WORDS`.
  **`workshop_presets.placed` / `merge` and `maker_site.move` do not move these rows** (they know `more` only as something to
  keep): 0860d makes them objects that ride with the building, or moves the rows as `G._moved` does.
- `Room.more["looks"]` is 0820b's own record of the set of looks.
- Both travel through `workshop.to_data` / `from_data`; nothing new in `props.py`, no `fr_` key.

`detail` changes nothing in the settings: it is how they are drawn – `workshop.parts(ws, rec["detail"])`, the scene's `maker.detail`.

## The frame

x along the hall (the ridge), y across, the front left corner A at (0, 0). Walls `wAB` = the front long side, `wDA` = the end with
the big doors (when `front` is "gable"), `wCD` = the back; the offices ("Offices", room r2) at the far end; mezzanine "m1" in the
back far corner, "m2" = the offices' upper floor; crane "k1". 0860b puts the new hall round the machine:
move it so that `spot` lies under the machine (`workshop_presets.placed(ws, to, turn, about)` before the things are used, or `G._moved`).

## The rules' version – read this before changing anything

**The same number gives the same workshop for ever.** So everything between "version 1 of the rules" and "end of version 1" in
`workshop_gen.py`, the constants there, `Rng`, and the table `_V1` in `workshop_kinds.py` are **frozen once this is on `main`**;
the golden test (`tests/data/workshop_gen_golden.json`) goes red otherwise. **Never record it anew – a red golden test is a fault
in the change.** (0820b's `workshop_sets` tables and `_step` are frozen by its own rule: a set's number 12 is a set's number 12.)

A better rule or a new roof (0820a), other cranes and doors (0860e), other things (0860d) = **version 2**:
1. `workshop_kinds.py`: `_V2 = …` (copy what stays), `TABLES[2]`.
2. `workshop_gen.py`: `_shape_2`, `_dress_2` or `_things_2` beside the old one; `_VERSIONS[2] = (…)` – the ones that did not change
   are named again. `make` then uses 2 for new workshops, `again(ws)` goes on with the newest rules, and "looks" / "things" of
   an old workshop with its own.
3. Its number is shown as "B217"; typing "217" still gives version 1's.
4. Golden rows for version 2 beside version 1's.

Several small rule changes in one version are fine **as long as that version is not on `main`** – so 0860d and 0860e should each
bring one version, not five.

**Nothing in the rules asks the core whether something fits.** They have their own arithmetic (column sizes, door gear, crane heights,
steel depth), a little on the safe side, and the tests hold the result against the core's checks. If a check gets stricter one day, an
old number may show a problem line: that is right – it must not turn into another workshop.

## Limits (by design)

- A crane spans at most 35 m and lifts at most 50 t (`workshop_crane`): a large shipyard hall is wider and gets none.
- A shed's and an ordinary small workshop's roof gets no solar panels (there is no room between the roof lights).
- Loading docks are doors at yard level; a dock leveller or a raised floor is not in 0618's workshop.
- One hall with at most one annex; the roofs are 0618's four. Sizes are typical ones for pictures, not a design calculation.

## Pictures and numbers

`tasks/0860/sheet.py` (six examples of a kind, outside and inside) and `tasks/0860/measure.py` (thousands of numbers through every check;
`--fixed` with random wishes).
