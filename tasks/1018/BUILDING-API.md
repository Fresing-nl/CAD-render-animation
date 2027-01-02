# 1018a – Buildings: the core's hand-over note

For 1018b (looks), c (drawing), d (thousands), e (place), f (step), g (styles). All of it is pure Python, no Blender, in
`fresing_render/core/`. Metres, degrees. The code is on 1018a's branch until the merge train has landed it; names here stay.

| File | What |
| --- | --- |
| `building.py` | the form: `Building`, `Part`, `Wall`, `Roof`, `Opening`; to data and back; where every window and roof face is |
| `building_gen.py` | kind + number + style → a building; hand changes, "Again", what was changed in words |
| `building_kinds.py` | the kinds as a table |
| `building_styles/<id>.json` | the styles as data, found by themselves; `__init__.py` = the words they may use, and their check |
| `building_life.py` | age, care, what people add, what is behind a window |
| `building_rows.py` | rows, streets, city blocks |
| `building_twins.py` | neighbouring fronts, shared work and the 30 m check |
| `building_check.py` | what is wrong, in plain sentences |
| `building_roof.py`, `building_shape.py` | roofs over any outline; plain 2D geometry |

See any of it at once, without Blender: `~/venv/bin/python tools/building_sheet.py out.png --kind row --style it_old_town --count 12`.

```python
from fresing_render.core import building as B, building_gen as G, building_check as C, building_rows as R, building_life as L
from fresing_render.core import building_styles as ST
b = G.make("row", 217, style="nl_thirties", fixed={"storeys": 3})
b = G.make("shop", 5, "it_old_town", outline=[(0, 0), (8, 0), (8, 12), (0, 12)], fronts=[0, 1], neighbours=[outline, (outline, 9.5)])
C.check(b)                                   # [] or [Fault(code, grave, where, text)]
d = B.to_data(b); b = B.from_data(d)         # small JSON, ~1.2 kB; BuildingError = a plain sentence
```

## 1. The form (1018c reads this)

- **Frame of a building:** x along the main front (left to right seen from the street), y to the back, z up, 0 = ground. In
  the world: `at`, `turn`, `level`; `B.to_world(b, points)`. A drawn building's nearest left corner is (0, 0); a given outline
  stays in the frame it was given in.
- **Parts** `b.parts` – `main` first. Each has an `outline` (counter-clockwise), `yards` (clockwise), `heights` (floor to
  floor, ground first), `base` (its floor above 0), `knee` (wall above the last floor), `on` (the part it stands on, "" = the
  ground), `body`: `walls` · `round` (many facets, draw smooth) · `posts` (a roof on columns: petrol station, platform),
  `taper` (top size to foot size, about the outline's centre; `B.rings_at(p, z)`). Parts touch, they never overlap.
- **Walls** `p.walls[i]` belong to `B.wall_edges(p)[i]` (outline's edges, then each yard's). `role`: `front side back party
  joint yard` (party = shared with a neighbour, joint = against another part). `rows` = one string per storey, one letter per
  bay; `gable` = letters above the eaves; `margin` = wall before the first and after the last bay.
- **`B.openings(b, p, i)`** → `[Placed(letter, kind, storey, bay, u0, u1, z0, z1)]`: u along the wall from its first corner, z
  above 0. Never work the bays out yourself. `placed.slot(p.id, i)` = its name, `main/0/2/1` (part / wall / storey / bay; gable
  = `g`).
- **`ST.piece(b, letter)`** → every word that says how to draw it (section 3); the sizes stand in `b.openings[letter]` (`kind`,
  `w`, `h`, `sill`, `share`: > 0 = that share of the bay wide). **`ST.details(b)`** → eaves, verge, bands, plinth …
- **`B.roof_faces(p)`** → `[Face(edge, stage, kind, points)]` without the overhang. `kind`: `slope` · `gable` (upright, wall
  look) · `top` (flat). `edge` = the wall it stands on, −1 = a flat top; `stage` 0 is at the eaves (a mansard has 2, a barrel
  6). Overhang: `roof.overhang` past the walls at the eaves (level, measured sideways), `roof.verge` past the walls in
  `roof.ends`. **No overhang over a `party` wall.** `None` = no roof (the check says so). A flat roof: one `top` face per hole-free
  outline; with yards use the rings. `roof.parapet` = wall above it.
- **`roof.dormers`** `{"wall", "at", "w", "h", "form": flat | gable | hip | round, "letter"}`: `at` = middle along the wall, `h` = the
  dormer's front above the point 0.35 m over the eaves. **`roof.chimneys`** `[x, y, along x, along y, above the ridge]`.
- **`b.looks`** slot → look (section 2); `p.looks` lays over it for one part. `gable` missing = the wall's. A flat roof takes `flat`.
- **`b.plot`** `{"front": m from the plot's edge to the front, "fence": none | hedge | low wall | wall | iron | timber | mesh | kerb}`.
- **`b.left_out`** sentences: what was wanted and gave way. `b.wall` = wall thickness. `b.year`, `b.care`.
- Three levels: *block* = `rings_at` + `roof_faces` + chimneys + parts; *light* = the rows as a texture or flat panels, boxes and balconies
  as volumes; *full* = every piece. Depth first for what changes the outline: bay windows (`box`), balconies, dormers, eaves.

**Letters.** Capitals are fixed: `W` window · `D` front door · `X` back door · `S` shop window · `G` gate · `B` balcony door · `A`
gallery door · `C` stair window · `H` tall window · `O` open bay · `L` louvre · `N` blind or tiny window · `-` nothing. Small letters are the style's.

**Kinds of opening:** `window door shop gate balcony open louvre blind`.

## 2. Looks (1018b makes these)

A look is `"<family> <colour> <more>"`: colour a name or `#rrggbb` (small letters). `more` is free (bond, size, pattern) and may be ignored.

| Slot | Families |
| --- | --- |
| `wall` · `ground` (the ground storey, missing = the wall's) · `base` (plinth) · `gable` `chimney` | brick render_smooth render_rough limewash stone_ashlar stone_rubble half_timber boards_upright boards_lying shingles wall_tiles curtain_wall concrete concrete_panel block sheet sandwich |
| `roof` `flat` | tiles_pan tiles_barrel tiles_flat tiles_interlock tiles_concrete slate reed sheet_seam sheet fibre_cement shingles bitumen gravel green_roof glass sandwich |
| `frame` `door` `shutter` `gutter` `rail` | timber plastic steel aluminium iron zinc copper stone paint |
| `trim` (bands, sills, surrounds) | both the wall's and the part's families |

Two colours in one look: the first is the field, the second the lines (`half_timber white black` = white panels, black timber).
Colour names used so far: red brown dark yellow white cream grey black oak green blue orange. `building_styles.WALL_LOOKS` … is
the list; a new family is added there. A look nobody made yet: take the family's nearest and its colour, never fail.

`L.wear(b)` → `{"dirt", "moss", "fade", "damp", "repairs"}` 0 … 1 for the shaders. `B.place_number(B.number_of(b), "main/roof")` →
0 … 1, the same on every PC: the shade of this house's brick, of this window's curtain.

## 3. A style

One file `fresing_render/core/building_styles/<id>.json`; nothing else to edit. **`ST.problems(json)` says in plain sentences what
is wrong** – run it until it gives `[]`, then look at the drawn sheet. Read `nl_thirties.json` and `it_old_town.json` beside this.
Everything a style does not say comes from `plain.json`.

| Key | What |
| --- | --- |
| `id` `version` `name` `about` | id = the file's name, small letters and `_`. A better version of a style that is **released**: a new file `<id>.2.json` with `"version": 2`; the old one stays |
| `places` `years` `settings` | `["NL", "IT-52"]` or `["*"]` · `[1922, 1940]` · of city town suburb village country port industrial mountain coast |
| `fits` | kind → how well (0 … 1). **The kinds the style knows.** Any other kind keeps its own shape and colours and takes only the style's pieces |
| `beside` `never_beside` | style ids that go well / never beside it |
| `sources` | sentences: where each number comes from, with date and link; "from memory, NOT CHECKED" where that is so |
| `openings` | letter → piece. A capital: only what differs from `plain`. A small letter is the style's own: needs `kind w h sill` |
| `details` | eaves, bands … (below) |
| `colours` | list of sets: `{"share": 60, "wall": …, "base": …, "trim": …, "roof": …, …}`; a look, or looks with shares `{"brick red": 5, "brick brown": 3}` |
| `own` | slots each house of a row draws for itself (usually `["door"]`) |
| `life` | thing → how many times as often as usual (0 = never) |
| `rows` | rules for every kind the style knows |
| `all` | values for every kind the style knows – they win over the kind's own, so only what is true of a church as of a house (roof slope, overhang, wall thickness) |
| `uses` | the same per use: `home shop work public farm store` (storey heights, bay width, ridge) |
| `kinds` | the same per kind; also a **new kind**: `"windmill": {"like": "church", …}` |

**Layers**, the later wins: the kind → the style's `openings` / `details` → `rows colours own life` → `all` → `uses[use]` → `kinds[kind]`.
Openings and details are laid over key by key; `rows` and `parts` are **added behind** what is there; the rest is replaced. `"without": ["annex"]` takes a part of the kind away.

**Values of `all`, `uses`, `kinds`** (a pair = the least and the most):

- *Size:* `w d` (main part) · `storeys` · `h` storey height · `ground_h` · `plinth` floor above ground · `knee` · `plan` shares of rect L T U ring · `wing` width of an L's leg · `wall` thickness · `shape` round / octagon · `taper`.
- *Front:* `bay` · `ground_bay` · `side_bay` (m from window to window) · `margin` · `openings` · `rows`.
- *Roof:* `roofs` shares of flat gable hip halfhip mansard gambrel mono spire barrel · `pitch` · `pitch2` (mansard's upper slope) ·
  `cut` (mansard: m up to the bend; halfhip: the gable's share of the height) · `ridge` shares of along / across (the front) · `overhang` · `verge` · `parapet` (flat) ·
  `roof_most` m high at the most (a wide building gets a flatter roof) · `dormers` {chance count w h form letter} · `chimneys` {chance count at: ridge | party | gable, size, above}.
- *Street:* `party` 0 free, 1 a pair, 2 a row · `group` how many · `alike` · `mirror` every second one turned round · `setback` · `gap` · `fence` shares · `fronts` one / all.
- *Inside:* `stair` home / common / none · `light` how many m from a windowed wall is still light (0 = no matter).
- *`parts`* – more volumes: `id`, `side` left right both front back top, `at` middle · front (the wall's left end; for a side part: towards the street) · back (the other end) · end (one of the two by chance), `w d` or `wx dx` (share of the main part), `gap_to`, `chance`, `storeys h roofs pitch …`, `rows`, `body`, `more` (storeys above the main part's), `spot` on top: middle front corner corners, `only`: only on this roof, `given`: what differs on a given outline. A part takes `bay` `margin` `pitch` … of its own; without `storeys` it has one, without `h` its floors lie level with the main part's. In a pair (`mirror`) `back` = at the shared wall, `front` = the outer end. A part that stands before the front door sends the door to the next bay.
- *`colours`*, *`details`*, *`without`*. *`looks`* in a part = its own looks: `"looks": {"wall": {"half_timber white black": 3, "wall_tiles red": 1}}`.

**A rule** (`rows`): `{"on": "main", "rows": "ground", "put": "e", "at": "every", "chance": 0.8}`; they run in order, each on what the ones before it left.

| Key | Values (first = when left out) |
| --- | --- |
| `on` | `front` · `main` (the main front only) · `side` `back` `yard` · a list of them. Front, back and yard start full of `W`, sides empty (`-`) |
| `rows` | `all` · `ground` · `upper` · `top` · `gable` · a storey's number (0 = ground) · `[2, 5]` |
| `put` | a letter · `"AW"` = in turn · shares `{"n": 3, "o": 1}` |
| `at` | `every` · `first last end ends middle one odd even` · `door` (the bay above or at the front door) · `beside door` · shares; `middle` with `"step": 15` = one every 15 m |
| `over` | which letters it may replace: `"W"` · `"S-"` · `"*"` |
| `chance` `each` | 0 … 1, drawn once per `wall` · or per `bay` |
| `min` `storeys` | only in a wall with so many bays · in a building with so many storeys `[3, 9]` |

**Room a piece needs:** its `w` + 0.3 m in a bay; bay = (wall − 2 × `margin`) / number of bays, open shutters come on top. A piece too wide for a narrow part falls back to `else`
without a word: give the part a smaller `margin`. **Choices that belong together** (a two-storey bay window, both of one form): first `{"rows": "all", "put": {"e": 3, "r": 2}, "at":
"beside door", "min": 2}`, then `{"rows": "upper", "put": "f", "over": "e"}` and the same for `r`. **The door on a fixed side:** `W` over `D` at every, then `D` at `first` (counted before a house is turned round,
so both halves of a pair have it at the outer end). `gb_thirties.json` does all of this.

A piece that does not fit its bay or storey gives way to its `else` letter, then to a plain one – never half a window. A door is always put in.

**Words of an opening:** `kind w h sill` (w may be `{"share": 0.86, "least": 1.6}`) · `else` · `leaves` · `bars` `bars_across` · `top` (share of the height that is an
upper light) · `glass` clear leaded frosted mirror stained · `opens` fixed casement sash tilt slide pivot fold roll leaf · `head` flat segment round pointed ·
`depth` m back in the wall · `frame` m · `lintel` none soldier stone concrete timber arch keystone · `ledge` none stone tile brick concrete timber metal ·
`surround` none band moulded quoins timber, `surround_w` · `shutters` none louvred panel board roller (their room beside the window is kept free) · `rail` none bars ornate glass parapet (a French window) ·
`over` none fanlight canopy porch pediment cornice awning hood, `over_d` · `beside` none light lights · `panel` none flush panelled glazed half_glazed boarded sheet grille ·
`balcony` {d, form: slab brackets posts loggia gallery, rail: bars ornate glass parapet, over: m past the door} · `box` (bay window) {d, form: square slant round, roof: flat · pitched · balcony (its roof is one) · "goes on" (up to the bay window above it) · gable (a small gable of
its own over it), look: the slot its wall below the window takes (wall ground gable trim base frame)} · `recess` m: the door stands so far back behind an open arch or frame of `head`'s form (an English porch).

**Words of the details:** `eaves` none gutter box_gutter cornice brackets rafters · `verge` flush overhang bargeboard stepped neck bell spout raised · `ridge` tile cap none · `coping` none metal stone tile balustrade ·
`bands` none floor sill lintel stripes, `band_h` · `cornice_h` · `corners` none quoins pilasters timber boards · `plinth_h` `plinth` flush proud · `ground` plain rusticated tiled arcade columns ·
`form` masonry panels frame curtain ribbon · `downpipes` none round square · `chimney_top` plain band pots hood.

Any word may be a choice with shares (`{"flat": 3, "round": 1}`), any number a pair: the building draws one, for all its windows alike.

## 4. A kind

`building_kinds.KINDS`: detached semi row flats gallery tower block shop hotel petrol office industry carpark church school station
farm barn silo. The values are those of section 3 and stand above the table's `BASE`; `LEAST` = the thinnest wing and the least ground of a given outline; a part must be at least 2 × `wall` + 1 m thick (1.6 m with walls of 0.3 m). `K.spec(kind, style)` =
everything laid together (never change what comes back). `ST.fitting(kind, place="NL", year=1934, setting="town")` → `[(style, how well)]`.

## 5. Making, changing, again

- `G.make(kind, number, style="", outline=None, yards=(), fronts=None, neighbours=(), fixed=None, design=None, avoid=(), walls_near=None, rules, style_version, mirror=False)`.
  Given outline: any shape up to 60 corners, crossing or too thin ones raise `BuildingError` with a sentence. On a given outline only parts on top are added.
- **`fixed`** (wishes): storeys w d h ground_h pitch plinth roof ridge plan care year attic (`G.WISHES`). `h`, `ground_h` … hold for any number.
- `design` = the number alike houses share; `number` = each one's own (door colour, care, curtains).
- `G.change(b, path, value)`: a wish, `kind` or `style` → made again; `"main/0/1/2"` → a letter; `"things/main/0/1/2"` → a thing, "" = nothing;
  `looks/wall`, `openings/W/w`, `openings/W/head`, `details/eaves`, `main/roof/overhang`, `main/heights/0`, `plot/fence` … Gives a new building; a wrong path or value raises.
- `G.again(b)` → the next number on the same ground with every change; what no longer fits stands in `b.dropped`. `G.said(b)` → all changes in words.
  A drawn building that stands in a row or street, or was made with neighbours, keeps its **outline** too (kept in `b.made`); one that stands alone may get another size.
  To let it grow again: `G.change(b, "w", …)`, `d` or `plan`. `G.whole(b)` → `(outline, yards)` it was made on, before a wing was cut off as a part of its own.
- `G.beside(b, neighbours)` → the same building with other neighbours (a house was put next to it): shared walls, windows and eaves follow. **Tell a building
  its neighbours when you place it**, also those that stand further off: the next "Again" then stays off them.
- Junk of any kind (NaN, wrong types, a spoilt file) raises `B.BuildingError` with a short sentence, never another exception. A wish that has to give way, a neighbour on
  the same ground and an absurd height are said in `b.left_out`: show those sentences to the user.
- **Save** `to_data(b)`. `b.made` holds number, rules' and style's version: the same number gives the same building in every version that keeps them
  (`tests/data/building_golden.json`). Rules change only as a new version beside the old one – from the first release that shows buildings.
- For thousands: a building is worked out in about 0.7 ms; keep kind, style, number, outline and `made`, not the whole data, where nothing was changed by hand.

## 6. Row, street, block

- `R.row(number, kind, style, count=0, fixed, at, turn, level, width=0, avoid, before, after)` → `[Building]` left to right, joined. Kinds in pairs (`party` 1): never more than one pair.
- `R.street(path, number, kinds={"row": 3, "semi": 1}, styles=None, width=9, sides=(1, -1), place="NL", year=1934, setting="town", clear=[outlines], fixed, levels=f(x, y))`
  → `Street(buildings, left_out)`. `styles` = an id, a list, or shares `{"gb_thirties": 3, "plain": 1}`; none: what fits place and year – one main style, a second one, rarely a stranger; `never_beside` holds.
  The path may be drawn as finely as a map does: what bends little is one piece, and a house keeps off the road as it really runs. `b.plot["front"]` = metres from the road's
  edge to the front wall.
- `R.block(outline, number, kinds, style, corner="shop", depth=0, storeys=None, chamfer=0)` → `[Building]` round an open yard; too small → `BuildingError`.
- Buildings of your own outlines (OSM): `G.make(…, outline, fronts, neighbours)`; `G.near(outline, yards, neighbours)` → `[[wall, u0, u1, height, m away]]`. Under
  0.3 m = a shared wall, under 2 m no window looks at it, above the neighbour's height it does.

### All five sets on a new house (1036g)

Pass `varied=True` to `row`, `street` or `block` for the numbered windows,
doors, roofs, walls, fences, shops and close finishes together. Without it
the original drawing remains available. The planner uses the fitted choices
on each storey. A deliberate shared design can change as a group.

For a separate plot, keep `b = building_gen.varied(b)` after setting its
forecourt and before growth or planning. For tiled streets, use
`varied=True, plan=False`, then `plan_area` once for the whole place. Keep
the returned houses. The existing recipe carries the selection through a
file and Again. Never select a catalogue on load or from the camera.

### 6a. Plan new fronts before drawing (1018x)

`row`, `street` and `block` plan the finished placement once by default. A street
returns `repeats` and `runs` as well. A run is one pavement in walking order.
Pass `repeats=[]` (keep the list) to a row or block for its findings. Use
`plan=False` for the old choices, or to defer planning until the neighbouring
streets and squares are in place.

For a real place, make all the new houses on their actual plots first. Keep
one Building per plot. Supply the pavements in physical order across square
boundaries. Close a loop by repeating the first house at the end. Include a
short pair as a run where the end of one street leads into the next.

```python
# Both streets were made with plan=False. Map tiles hold the actual buildings.
notes = R.plan_area([west, east], [square_a, square_b],
                    runs=[map_pavement, [west.runs[0][-1], east.runs[0][0]]],
                    fixed=stored, groups=[(["terrace", "shade"], one_cafe)])
```

Plan the connected place **once**, then split the result for drawing, cameras,
export or storage. The order of the input streets and squares does not matter.
When extending a place, include accepted houses from the 30 m margin and
the next plot even across a wide gap as `fixed`. They stay as they were.
Independent calls without the other side of a seam cannot see each other.
For an edit or Again on a single plot, pass the other houses as fixed.
A standalone `G.make` or reading a file never invokes the planner.

- `building_twins.plan(buildings, runs=..., groups=..., fixed=...)` works on the
  given objects. Include fixed members in buildings too. `audit=True` counts
  without changing anything. `describe(b)` returns shapes by (part, wall).
  Parallel front walls of a projecting gable and its main house count together.
- Next door compares windows on each floor, entrance, bay and cap, shutters,
  roof group, fence, balcony, rail, shop, terrace and shade separately. The
  whole comparison includes their arrangement, storeys and wall treatment.
  Front centres **less than 30 m** apart in plan count, including opposite
  sides and corners. The number locates a choice. It never counts as a shape.
- In an `alike` design the windows, bay, balcony, rail and roof belong together.
  A style can put a family name such as `"window"` in its existing `own` list
  to release it, or `"share/fence"` to share a private layer too. The layer
  names are in `building_twins.FAMILIES`. Existing look slots in `own` still
  select individual colours. A group supplied above marks a known shared
  construction such as a single canopy. It does not impose a new design.
- Keep the returned **Building** data for a planned front. The number alone
  cannot reconstruct the neighbours' choices. They live in opening words,
  details, wall rows and plot, with `planned` and, for a moved display,
  `shop_end` in the generation record. No edit is invented. A grown building
  is fixed context. Plan before growth.
- Each `Repeat` has `family`, `here`, `other`, `metres`, `reason` and
  `intentional`. A place is (x, y, style, kind, number, part, wall).
  Filter intentional rows separately. A remaining match means the available
  list and bounded local search found no better arrangement. Keep the house
  and use the locations to decide where another construction is needed.

## 7. Life

`L.things(b)` → `[Thing(what, slot, number)]`: awning, shutters closed, aircon, flower box, boarded, broken pane, washing, plants, chairs, dish, sign (a **blank** board: no
real shop names), solar, roof window, antenna, vents, climber, scaffold; slot = a window, a wall (`main/0`) or a roof (`main`). `L.behind(b, slot)` → `{"curtain", "lamp":
(on, off) hours or None, "warm", "deep"}`. Nothing of it is stored but the year, the care and hand changes.

## 8. The check

`C.check(b, neighbours=())` never raises. `Fault.grave` True = cannot stand like this. Codes: read number parts storeys outline walls thin overlap floats on rows letter wide high air party
covered gable door stair dark roof hole dormer chimney opening style kind care look neighbour broken.
Layouts add layout, bays, pier, run, threshold, steps, axes, profile and angle.

## 9. What a style can place (1018t)

Use these in a kind, use or `all`. Metres, degrees, storeys and bays counted from zero. Each
`layout` replaces the earlier one. Leave it out to keep the old rules. The examples below are
separate choices. Combine the keys you want in one object.

```json
{
  "storeys": 3,
  "w": 8.3, "margin": 0.5, "plinth": 0.9,
  "rows": [
    {"on":"main","rows":0,"put":"DWW","over":"*"},
    {"on":"main","rows":1,"put":"WBW","over":"*"},
    {"on":"main","rows":2,"put":"AAW","over":"*"}
  ],
  "layout": {
    "bays": [1.6, 3.5, 2.2],
    "pier": 0.32,
    "levels": [
      {"h": 4.2, "wall": 0.55, "finish": "stone_ashlar grey"},
      {"h": 3.6, "wall": 0.38, "finish": "brick red"},
      {"h": 3.1, "wall": 0.26, "finish": "boards_upright cream"}
    ],
    "runs": [
      {"kind": "shop", "storey": 0, "first": 1, "last": 2},
      {"kind": "canopy", "storey": 0, "first": 0, "last": 2, "d": 1.8},
      {"kind": "balcony", "storey": 1, "first": 0, "last": 2, "d": 1.2, "rail": "bars"},
      {"kind": "gallery", "storey": 2, "first": 0, "last": 1, "d": 1.4, "rail": "glass"}
    ],
    "steps": [{"storey": 0, "bay": 0, "ground": 0, "w": 1.4, "landing": 1.1, "going": 0.28}]
  }
}
```

- **Bays** divide the width inside the margins of the main front in these proportions. The
  same centres apply on each floor. The pier is the minimum solid gap (default 0.24).
  A letter too wide takes the usual smaller substitute or a blank. A front too narrow for
  the pattern keeps the ordinary spacing. Use the existing rows to choose the letters.
  On a 5.70 m front, `"margin":0.2` and `"layout":{"bays":[1.8,3.5]}` put the
  centres at 1.10 and 3.75 m. Choose a door and a wide window in that order.
- **Levels** give the height, thickness at openings and outside finish independently.
  Missing values and subsequent floors use the usual choices. Fixed heights win.
  A short building ignores surplus levels. The building's wall remains the default.
  The outside face stays on the outline. The frame sits halfway into the specified
  wall (up to 0.8 m). The check allows for the thickest level when testing clear width.
- **Runs** name both end bays, inclusive. Use balcony or gallery doors in the row for
  access to one deck with one guard and two returns. Choose bars, glass or parapet.
  A canopy stands above the highest head. A shop or `{"kind":"entrance","storey":0,"first":0,"last":1}`
  makes one wide opening with S or D in the first bay and blanks in the rest. Leave a
  separate door beside a shop. A missing end, blocked opening or missing access leaves
  the run out. The same bays can have a canopy above the opening.
  Where a stair landing meets the end of the front, add `"exit":"first"` or
  `"exit":"last"` to a gallery. The slab crosses the margin to the end of the
  wall and the guard stops at the outer corner there. The run must include that
  end bay or it is left out. Only use this with a landing supplied by the style.
- **Steps** join a door threshold to the ground outside. Use `"plinth":0.9` on the kind
  for a raised floor, or `"ground":0.9` in the step for a flight down to a door at zero.
  An upper door with steps can be the only entrance. For a wide entrance put the
  steps on its first bay and allow the full door width. Equal levels need only the landing. Without
  a door, width or room in front there is no flight. Reserve the approach on the plot.
- **One chimney per pair** uses `"chimneys":{"at":"shared","chance":1,"count":1,"size":0.75,"above":0.95}`.
  The left house owns the shaft on the common wall. An unpaired house has none.
  To give both dimensions, replace size with `"w":0.9,"d":0.65`. A pair without
  enough common wall has no shaft. Use the existing pots detail on the owner.
- **Posts** use `"body":"posts","layout":{"axes":{"x":[1,5,9],"y":[1,4],"size":0.18}}`.
  Each crossing carries a square post and the frame above. Distances start at the
  part's minimum x and y. Also works on a posts part. Keep the axes inside the roof.
  An unusable grid leaves the ordinary posts. For a pad and braces add `"pad":0.32`
  and `"knee":0.75` inside axes. The pad must fit around the post. The knee shortens
  to fit the beam and post. Pads appear from light and braces from full.
- **Dormers** use `"dormers":{"chance":1,"count":1,"face":"back","bay":1,"letter":"W","w":1.8,"h":1.25}`.
  Choose front or back. Count bays along that wall, on the top storey. A missing bay,
  a flat roof or a slope too short leaves it out, without moving to the other face.
- **Cladding ends** use `"layout":{"corners":{"w":0.12,"d":0.022},"verges":{"front":1.5,"back":1.2}}`.
  Two boards cap the meeting edges in the trim look. A short or shared wall skips
  the trim. Verge distances apply to free gable ends of the named roles, other ends
  keep the usual distance.
  For a different finish on one exposed wall add
  `"cladding":[{"wall":1,"finish":"brick brown"}]` inside layout. Count edges from
  zero in outline order before mirroring. This overrides the level finish on that
  wall. Missing, party and internal walls leave the request out.
- **Round walls** use `"layout":{"angles":[{"angle":90,"storey":1,"put":"L"}],"profile":[1,0.8,1.1]}`.
  Zero faces the street, 90 faces right. The angle places the centre of a cut.
  Each profile number gives the size at the top of that storey relative to the foot
  of the whole tower. Each stage starts at the preceding rim. Omit the profile for
  the usual taper. Use on a round body. Missing floors, an occupied position or
  a cut too large for the shell leave the request out. An angle list replaces the
  ordinary row on each named storey. A cut crossing a joint uses both facets.
  The profile needs one ratio per level and 0.3 to 1.5 both overall and per step.
  Otherwise leave the profile out or divide a steep change over more levels.
  The upper parts are called `main_stage1`, `main_stage2` and so on. Each owns
  a single storey numbered zero. The top part carries the roof.

**For port buildings** use these controls together or separately.

- On a round kind use `"layout":{"inscribe":true,"sealed":true,"apron":true}`.
  On a supplied plot inscribe fits a polygon inside the space clear of walls and
  yards, up to the kind's width. It tries the centre and a grid of points. It
  refuses a site with no room for a radius of 1.05 m. Sealed leaves the shell blank
  apart from requested angle cuts and needs no entrance. Apron leaves the approach
  free of garden paths and fencing. For a tank deck below its rim use the existing
  flat roof with `"parapet":1.2`.
- On a hall with `"plinth":1.25`, use `"layout":{"thresholds":[{"bay":0,"z":0}]}`
  for a ground-level gate or door on the main front. A missing gate or insufficient
  headroom leaves the opening at its usual height. Give an attached part its own
  `"plinth":0` to put its whole floor at ground level.
- A row rule such as `{"on":"side","at":"near front","rows":1,"put":"W","over":"*"}`
  selects the end bay nearest the main front on either return. Use `"near back"`
  for the other end. An empty row stays empty.

**By hand.** `G.change(b, "layout", {"bays":[3,2,4],"pier":0.4})` fixes the whole
main layout. It takes the place of the style's layout even after Again. The same
dictionary works in `fixed["layout"]`. Read the fitted data in
`b.details["layout"][part.id]` and its wall in `b.details["layout_front"][part.id]`.
Use `B.openings` for actual positions. Letter and height edits keep their normal
paths. Writing a letter in a bay consumed by a shop or entrance breaks the wide
opening back into individual bays. The check names a run or landing that no longer
fits. A new draw never covers up a hand-edited letter.

**A piece that needs the whole drawing** (1018g4, g5). Register
`PIECES = {"building/my_style": dress}` in your own piece file. The call
`dress(b, drawn)` runs once after the level has been chosen, even at block.
Return the finished Drawn. Use its actual level and keep within the limits of
[the drawing note](DRAW-API.md). Do not call draw again from dress.
