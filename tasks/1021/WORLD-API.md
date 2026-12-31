# 1021a – An AI improves the world: the core's hand-over note

For 1021b (in the app), c (the list), d (many houses), and the lead's 0781. Pure Python, no Blender, on 1021a's branch until the
merge train has landed it; the names here stay. Metres, degrees, x east, y north, (0, 0) = the picked point of the place.

| File | What |
| --- | --- |
| `core/world_edits.py` | the door to everything but the tools: the layer of changes (`Layer`, `Row`), laying (`lay`), `.frworld`; hands on the names below |
| `core/world_names.py` | names that last: `catalogue`, `Book`, `Piece` |
| `core/world_looks.py` | styles, kinds, looks, roofs in 1018's words, and what today's workshop has nearest to them |
| `core/world_rules.py` | what may stand where, what a building can wear: `Rules`; `THINGS` + `add_thing(id, words, w, d, h)` for the things other tasks bring |
| `core/world_draw.py` | `write`: the changes onto 0863c's `Place` |
| `core/world_tools.py` | the tools an AI gets, in 0774's form (`TOOLS`, `WorldSession`) |

```python
from fresing_render.core import place_fit, world_check, world_edits as WE, world_tools as WT

# On the standing place, before replacing anything. Both books describe finished places.
notes = WE.hand_notes(before, now, question=extra_warnings)
layer.add(WE.hand_changes(before, now), "hand")
# Stop and ask if there are notes. Keep the standing place until the user answers.
place = kept.make()
book = WE.catalogue(place, the_map, known=before)
laid = WE.lay(book, layer, unresolved=notes)
written = WE.write(laid, place, plants=False)
ready = place_fit.work_out(lambda: place)
written.finish(ready)
standing = WE.catalogue(ready.place, the_map, known=book)
session = WT.WorldSession(standing, layer, sink, run, check=lambda: world_check.check(ready),
                          written=written, unresolved=notes)
```

**1021e** · On the first make there is no previous book. Use `before=None` and `notes=[]` and skip the hand comparison.
On later makes, compare the last finished `standing` with the current live book. Reuse that finished baseline after a reload.
Do the comparison once per change. The map stays untouched. `write` runs once on a fresh place, before fitting. Pass that
same place into `work_out`. A cancelled make has no result. Only after `finish(ready)` do `done` and `waits` count confirmed
and unconfirmed **laid rows**, once each. `reasons` gives the piece and field by waiting row number. Rows covered, taken back
or set aside still have their separate layer states. A successful write alone says nothing about the finished place.

## 1. Names that last

`<kind>/<number>` – `building/w336`, `street/w12`, `trees/r7`, `tree/n88`, `fence/w9`, `yard/w61`, `ground/w70`, `water/w3`: the kind and
the map's own number (`w` way, `r` relation, `n` point). Kinds: `building street trees tree fence yard ground water thing`.
- One number, several pieces (a relation of three houses): the biggest has the bare name, the others `building/r7@35,-120` (their place).
- A street is a chain of ways: its name is the lowest number in it (a way that is cut keeps its number in the map; the new half
  gets a higher one).
- What the user or an AI put there: `thing/<run>.<n>`, `fence/<run>.<n>`. The tools give the name when the card is made and the thing keeps it
  when the card is accepted, so cards may be accepted in any order; a name already taken gets the next free number.
- One plant of a painted layer: `tree/woods:12,-7` (layer and cell of the plant grid; not listed in the book, `book.piece` finds it).
- `known`: **where a piece lies counts more than its number**: two neighbours that got each other's numbers keep their names, so does a house drawn
  again with a new number, a way cut in two, a courtyard added. A house split in two: the bigger half keeps the name. `book.renamed` = {the name it would have: the name it keeps}.
- Two alike and near that `known` cannot tell apart: `piece.alike` names the other one, and `book.notes` says it.
- **The project keeps the book:** `book.to_text()` → a compact text, `WE.Book.from_text`. Without it the names still stand as long as
  the map's numbers do.

`Piece`: `name kind words thing at size area street values sources refs walls alike` – `values` = what the place shows now per field,
`sources` = where each came from (`map` `floors` `lanes` `guess`), `refs` = where it is in the place (`rooms`, `stamp`, `rings`).
`book.piece(name)`, `book.near(x, y, r, kinds)`, `book.along(street, reach)`, `book.find(words)`.

## 2. The layer

`Row(no, run, piece, field, to, was, why, source, sure, by, wall, at, base)` – one change of one field of one piece.
- `at` = where the piece lay (x, y, size; for a wall also where its middle lay and its length: two walls that look the same way are told apart by
  it). A piece that lies elsewhere now, or is another kind of thing now, keeps its row aside.
- `source`: `photo` · `above` · `usual` · `asked` · `hand`; `sure`: `sure` · `likely` · `guess`; `by`: `ai` · `hand`. An AI's word is a guess and is
  shown as one (`WE.source_words(row)` → "seen on a photo, likely").
- `WE.make_row(book, laid, piece, field, to, why, source, sure, by, wall, run)` checks one change and notes what stood there (`EditError` = a plain
  sentence). `layer.add(rows, run, about)` → the rows as they stand in the layer (numbered, what is put gets its name),
  `layer.hand(book, piece, field, to, wall)` (the user's own change), `WE.hand_changes(before, now)` (rows for what the user changed in the tabs),
  `layer.take_back(run= / kind= / piece= / nos= / field= / by=)` → the rows taken back (all that is named must hold; nothing named = nothing),
  `layer.put_back(nos)`. For a card's button "take the run back" pass `by="ai"`.
- `layer.hand` with another value covers the first; `Layer.from_data` leaves a row it cannot read out and says so in `layer.notes`.
- **The user's row always wins**, whatever came later. No AI's row moves, changes or takes away what the user put; the user's things along a street
  are set before an AI's things are put. Between AI rows the later wins; take it back and the one under it shows again.
- To the project and back: `layer.to_data()` / `Layer.from_data` (plain lists).

`lay(book, layer) → Laid`: `laid.values(name)` (what the piece is with the changes: what 1018's generator is given), `laid.states[no]` =
`State(state, words)`, state one of `laid` · `covered` (a later or a hand row stands over it) · `aside` · `off` (taken back); `laid.aside` =
those kept but not laid, each with its sentence: the piece is gone · the map now says it itself · it stands elsewhere now · against
a rule here. An aside row is laid again by itself when its reason goes. `laid.things`, `laid.fences` = what is put; `laid.gone`.

**Fixed order** (`FIELD_ORDER`): an area's number → taken away → kind, style → storeys, roof, pitch → looks → windows, shop front →
year, care → ground → street → plants → fences → things put, moved, turned.

## 3. What can be changed

| Kind | Fields |
| --- | --- |
| building | `eaves` (the height up to the roof: only the user's; an AI's `storeys` give way to it) `kind` `style` (1018's ids) `storeys` `roof` `pitch` `walls` `roof_look` `windows` (one wall: `wall` = compass degrees, rows of 1018's letters, ground floor first) `shop` (a wall) `year` `care` `number` `gone` |
| street | `surface` `markings` `along` ({thing, every, side}) |
| ground, yard | `ground` `wear` `number` |
| trees, ground, yard | `plants` (broadleaf · conifer · bush) `density` `height` `gone` |
| tree | `gone` |
| fence | `fence` (its style) `height` `gone`, put: a line with gates |
| thing | put, `at` `turn` `gone` |

`WE.FIELDS[field]` = its words, its kinds, its check. `WE.choices(field, piece, rules)` = what fits. Looks are 1018's words: `"brick red"`. Until 1018's files
are in, the lists are kept in `world_looks` (`styles()`, `kinds()` ask 1018's modules first). A roof brings a pitch and a covering that go with it,
storeys the height, unless a change says otherwise.
### What the finished place keeps (1021e)

The tests in `tests/test_world_finish.py` and `tests/test_world_edits.py` lay rows, write, fit and read the actual results.
The map still describes the original land. Read the paint and channels for a changed area, and the layer for a request
the current maker cannot show. A waiting row stays available for later use.

| Piece and change | What was read back | Outcome |
| --- | --- | --- |
| Building storeys, hand eaves, roof and pitch | Three storeys under a gable at 32°, another house at 9.2 m | Confirmed against rooms. A clamped value or substitute roof waits. |
| Wall and roof look | Red brick and red pan tiles, plus a separate request for dark slate | Exact materials confirmed. The tile substitute for slate waits. |
| Windows and shop front | Eight openings on one wall and a shop front on another | Checked by opening id and dimensions. A missing opening or an overridden row waits. |
| Building kind, style, year and care | Shop, Dutch thirties, 1950 and old | These four stay in the layer. |
| Building number and removal | New material choice, another house absent | Check the chosen finishes or absence of rooms and stamps. No finish to change means a wait. |
| Ground and yard | Gravel paint at both sites, wear requested | Paint confirmed. Wear waits. |
| Area number | Field number 1, three parts mud and one grass | Check the actual mix. Other areas can change houses inside, but an unconfirmed area row waits. |
| Plants | Conifer channel at 0.75 density, broadleaf cleared, height 6 m requested | Kind and density confirmed. Height waits. |
| Tree and wood removal | Single tree and wood gone from the fitted scatter | Check the cleared cells. An individual row of trees without a confirmed result waits. |
| Street surface and markings | Concrete ground slot and centre line after the Dutch pass | Explicit lines win. A road without separate lines refuses a marking card. Untouched streets keep the country's defaults. |
| Things along a street, put, move and turn | Row of trees and a pallet moved to (9, 20) and turned 45° | `written.things` carries placements for 1021b. These rows wait. Removing a layer prop cancels the placement. |
| Map hedge, fence or wall removal | Both clipped spans skipped by map id, neighbour still present, both spans restored on take-back | Confirmed only if extras skipped the source and produced no span for it. |
| Map fence style and height | A requested hedge and height 2.4 m on an existing fence | Both wait. |
| Added fence or hedge | Mesh in the finished pieces, hedge represented by bushes | Exact mesh or palisade can be confirmed. Bushes, iron drawn as palisade and unavailable styles wait. |

A thing along a street is `<street>/<THING>.<metres><l|r>`. Move or remove the whole row together.

## 4. The rules

`WE.Rules(book, gone, values)` (`laid.rules` has them ready): a thing stands inside the square, not in a street, a building, water, a fence or another
thing, and not on the way to a front door (1.2 m wide, from every front door that is known, shop doors too, to the street, and 1.5 m before a door on another side; a thing no wider than 1 m may stand on a pavement); a
fence does not cross a street, water or a house, and has a gate where it crosses that way. `rules.why_not_thing(what, x, y, turn)`,
`rules.why_not_fence(points, gates)` → "" or a sentence, `rules.free_near(what, x, y, turn)` → the nearest place that is free or None,
`rules.building_fault(piece, values)` → (field, wall, sentence) or None. The same rules run in the tools and at every laying (so for a file too).
The user's own things are laid without asking. `layer.hand` refuses only what the app cannot build (a gable of 60°, gravel on a slope).
Things along streets: 2 m apart or more, at most 6,000 places looked at in all; `states` says when the rest was left out.

## 5. The tools

`WT.TOOLS`, in 0774's `Tool`. READ: `world_summary` `world_near` `world_along` `world_in_view` `world_piece` `world_choices` `world_check` `world_changes`
`world_look` (level Pictures). CHANGE: `world_change_building` `world_change_many` `world_set_windows` `world_set_street` `world_set_ground` `world_set_plants`
`world_put` `world_move` `world_set_fence` `world_take_away` `world_make_again` `world_take_back`.
- `WorldSession(book, layer, sink, run, ai_level, client_view, limits, look, check)`: `call(name, args)` → a dict or `{"refused": a sentence}`.
  `look(x, y, height, direction, angle, width)` gives the picture. `check()` gives 1020a's findings. Without them the tools say so.
- `world_check` returns plain values. `witness` and `other_witness` keep the checker's original references. Use `piece` and `other`
  with `world_piece`. An absent second witness gives an empty string. An unknown, removed or ambiguous target says
  “cannot be edited”. `pieces` and `other_pieces` list the matching editable names, including all candidates for an ambiguous
  reference. Never pick the first by guess. The finished book links rooms and road stamps by their exact checker keys,
  scatter by layer and cell, and patches by the check point. Planner labels alone give no authority to edit a nearby object.
  Pass `written=` after finishing to include `not_confirmed` alongside `set_aside`.
- One change = one card in the `sink`; its proposals carry `value = {"make": "world_edits", "rows": [...]}`. Accept: `WT.accept(layer, proposals, run, about)`
  → the rows' numbers (`proposals` = the card's, or those the user picked). Rows on cards still open count for later changes of the run. The same change for many is one card with one proposal per piece and field.
- The same card accepted twice is one. An area made again counts one change for every house in it.
- `Limits(changes=200, calls=300, pictures=40, rounds=8)`: per run; `limits.words()` is the sentence shown before a run starts.
- `helper_tools.family("world")` finds this module (the one line there). `helper_tools.TOOLS` does not hold them: an AI is offered them only with a
  place in the project – b adds `WT.offered(level, client_view, has_place)` where `blender/helper.py` lists the tools.

## 6. The list as a file (`.frworld`)

`WE.write_file(path, book, rows, run)` / `WE.read_file(path or bytes, book) → FileRead(rows, aside, run)`: JSON text, one row a line, a head with the format, the
place's latitude and longitude and the run. Read as if from a stranger: at most 2 MB and 5,000 rows, no field unknown, no `hand` row, another
place refused, a row about a piece that is not there set aside with its reason. A row needs only `piece`, `field`, `to` (`wall` for windows and shop
fronts) and should say `why`, `source`, `sure`; what is put is `thing/<any word>`, and later rows of the file may speak of it by that name. `WorldFileError` = a plain sentence. The rows come in
as proposals, never straight into the layer.

## 7. What b needs in files that are not 1021a's (nobody has changed them)

1. `place_fit.work_out(make, …, edits=None)`: call `edits(pl)` right after `pl = make()` (before `dry_land`): catalogue, lay, write.
2. `make_place.MADE` keeps `book.to_text()` and `layer.to_data()` (new saved text: `docs/dev/project-format.md`).
3. `real_place.Place` keeps no list of a street's ways (`net.ways`), its land areas or its fences: `catalogue` works them out from the map
   again. When `real_*` is free: hand over `place.ways = net.ways`.
4. Take the stamp and book after **fitting**, including the country's defaults, gardens, paint and final materials.
5. `hand_changes` gives rows to replay. `hand_notes` compares real outlines in either winding from any starting corner,
   openings, the painted ground, ground slots and built extras. Pass further warnings from the live replacement question
   as `question=[...]`, especially colours assigned to individual faces in Blender. Those assignments are invisible to the core.
   Each note says “kept only by the question”. Pass the list as `unresolved=` to both the session and `lay`. A nonempty
   list blocks change cards and replay until the user resolves it. Never clear it just because the hand row list is empty.
6. Pictures for the eye (1021p's finding): give the walls as well as the house – `world_in_view` names both; a blank side is no evidence.
