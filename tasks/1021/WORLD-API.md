# 1021a – An AI improves the world: the core's hand-over note

For 1021b (in the app), c (the list), d (many houses), and the lead's 0781. Pure Python, no Blender, on 1021a's branch until the
merge train has landed it; the names here stay. Metres, degrees, x east, y north, (0, 0) = the picked point of the place.

| File | What |
| --- | --- |
| `core/world_edits.py` | names that last (`catalogue`), the layer of changes (`Layer`, `Row`), laying (`lay`), onto the place (`write`), `.frworld` |
| `core/world_tools.py` | the tools an AI gets, in 0774's form (`TOOLS`, `WorldSession`) |

```python
from fresing_render.core import world_edits as WE, world_tools as WT
book = WE.catalogue(place, the_map, known=old_book)      # known = the book the project keeps (None the first time)
laid = WE.lay(book, layer)                               # no change to the place: what stands, what is covered, what is aside
WE.write(laid, place)                                    # onto 0863c's Place: right after make(), before crossings / dress
s = WT.WorldSession(book, layer, sink=…, run=…, ai_level=…)      # s.call("world_near", {"x": 10, "y": -20, "radius": 40})
```

**Order at every "Make again":** `kept.make()` → `catalogue(place, map, known)` → `lay` → `write` → the rest of `place_fit.work_out`.
The place is always made fresh from the map; the layer is laid over it again. Nothing of it is ever written back into the map.

## 1. Names that last

`<kind>/<number>` – `building/w336`, `street/w12`, `trees/r7`, `tree/n88`, `fence/w9`, `yard/w61`, `ground/w70`, `water/w3`: the kind and
the map's own number (`w` way, `r` relation, `n` point). Kinds: `building street trees tree fence yard ground water thing`.
- One number, several pieces (a relation of three houses): the biggest has the bare name, the others `building/r7@35,-120` (their place).
- A street is a chain of ways: its name is the lowest number in it (a way that is cut keeps its number in the map; the new half
  gets a higher one).
- What the user or an AI put there: `thing/<run>.<n>` (n = the row's number in the layer), `fence/<run>.<n>`.
- One plant of a painted layer: `tree/woods:12,-7` (layer and cell of the plant grid; not listed in the book, `book.piece` finds it).
- `known`: a piece whose number is new but which lies where an old one lay keeps the old name (a house drawn again, a way cut in
  two, a courtyard added). `book.renamed` = {the name it would have: the name it keeps}.
- Two alike and near that `known` cannot tell apart: `piece.alike` names the other one, and `book.notes` says it.
- **The project keeps the book:** `book.to_text()` → a compact text, `WE.Book.from_text`. Without it the names still stand as long as
  the map's numbers do.

`Piece`: `name kind words thing at size area street values sources refs walls alike` – `values` = what the place shows now per field,
`sources` = where each came from (`map` `floors` `lanes` `guess`), `refs` = where it is in the place (`rooms`, `stamp`, `rings`).
`book.piece(name)`, `book.near(x, y, r, kinds)`, `book.along(street, reach)`, `book.find(words)`.

## 2. The layer

`Row(no, run, piece, field, to, was, why, source, sure, by, wall, at, base)` – one change of one field of one piece.
- `source`: `photo` · `above` · `usual` · `asked` · `hand`; `sure`: `sure` · `likely` · `guess`; `by`: `ai` · `hand`. An AI's word is a guess and is
  shown as one (`WE.source_words(row)` → "seen on a photo, likely").
- `layer.add(rows, run)`, `layer.hand(piece, field, to)` (the user's own change), `WE.hand_changes(before, now)` (rows for what the
  user changed in the tabs), `layer.take_back(run= / kind= / piece= / nos= / field=)` → how many, `layer.put_back(nos)`.
- **The user's row always wins**, whatever came later. Between AI rows the later wins; take it back and the one under it shows again.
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
| building | `kind` `style` (1018's ids) `storeys` `roof` `pitch` `walls` `roof_look` `windows` (one wall: `wall` = compass degrees, rows of 1018's letters, ground floor first) `shop` (a wall) `year` `care` `number` `gone` |
| street | `surface` `markings` `along` ({thing, every, side}) |
| ground, yard | `ground` `wear` `number` |
| trees, ground, yard | `plants` (broadleaf · conifer · bush) `density` `height` `gone` |
| tree | `gone` |
| fence | `style` `height` `gone`, put: a line with gates |
| thing | put, `at` `turn` `gone` |

`WE.FIELDS[field]` = its words, its kinds, its check. `WE.choices(field, piece)` = what fits. Looks are 1018's words: `"brick red"`. Until 1018's files are in,
the lists are kept in `world_edits` itself (`_styles()` asks `building_styles` first).
**What `write` can draw today** (0863c's plain houses): storeys → eaves, roof flat / pitched / mono, pitch, wall and roof material, windows and
doors in walls, a building away, a street's surface and markings, ground paint, plants away / thinner / another kind, a single
tree away. Everything else stays in the layer and in `laid.values`; `write` returns it as `Written.waits` {field: how many}.

## 4. The rules

`WE.Rules(book, laid)`: a thing stands inside the square, not in a street, a building, water or another thing, and not in front of a
door (1.2 m wide, from the front wall to the street); a fence does not cross a street or a house, and has a gate where it crosses
that way. `rules.why_not(...)` → "" or a sentence, `rules.free_near(...)` → the nearest place that is free. The same rules run in
the tools, at every laying and for a file.

## 5. The tools

`WT.TOOLS`, in 0774's `Tool`. READ: `world_summary` `world_near` `world_along` `world_in_view` `world_piece` `world_choices` `world_check` `world_changes`
`world_look` (level Pictures). CHANGE: `world_change_building` `world_change_many` `world_set_windows` `world_set_street` `world_set_ground` `world_set_plants`
`world_put` `world_move` `world_set_fence` `world_take_away` `world_make_again` `world_take_back`.
- `WorldSession(book, layer, sink, run, ai_level, client_view, limits, look, check)`: `call(name, args)` → a dict or `{"refused": a sentence}`.
  `look(at, towards, width)` → bytes of a picture (b's), `check()` → 1020a's list; without them the two tools say so.
- One change = one card in the `sink`; its proposals carry `value = {"make": "world_edits", "rows": [...]}`. Accept: `WT.accept(layer, card)` → the rows'
  numbers. The same change for many is one card with one proposal per piece and field.
- `Limits(changes=200, calls=300, pictures=40, rounds=8)`: per run; `limits.words()` is the sentence shown before a run starts.
- `helper_tools.family("world")` finds this module (the one line there). `helper_tools.TOOLS` does not hold them: an AI is offered them only with a
  place in the project – b adds `WT.offered(level, client_view, has_place)` where `blender/helper.py` lists the tools.

## 6. The list as a file (`.frworld`)

`WE.write_file(path, book, layer, runs)` / `WE.read_file(path, book) → (rows, notes)`: JSON text, one row a line, a head with the format, the
place's latitude and longitude and the run. Read as if from a stranger: at most 2 MB and 5,000 rows, no field unknown, no `hand` row, another
place refused, a row about a piece that is not there set aside with its reason. `WorldFileError` = a plain sentence. The rows come in
as proposals, never straight into the layer.

## 7. What b needs in files that are not 1021a's (nobody has changed them)

1. `place_fit.work_out(make, …, edits=None)`: call `edits(pl)` right after `pl = make()` (before `dry_land`): catalogue, lay, write.
2. `make_place.MADE` keeps `book.to_text()` and `layer.to_data()` (new saved text: `docs/dev/project-format.md`).
3. `real_place.Place` keeps no list of a street's ways (`net.ways`), its land areas or its fences: `catalogue` works them out from the map
   again. When `real_*` is free: hand over `place.ways = net.ways`.
4. `place_fit.changed` compares stamps: rows laid by the layer must not count as the user's – take the stamp after `write`.
5. The user's own changes in the tabs: `hand_changes(before, now)` with the two `catalogue`s of the same map.
