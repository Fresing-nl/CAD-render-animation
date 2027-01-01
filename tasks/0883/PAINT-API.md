# Paint of vehicles (task 0883k) – for who draws, places or chooses them

A vehicle's paint is a small dict in its text; nothing of it changes the shape. `core/vehicles/paint.py` turns it into numbers, one material draws them
(`blender/vehicle_paint.py`), also far away and on vehicles that are only points. **Working on a kind of vehicle you do nothing for paint but the three lines
under "What a shape does".**

## The paint dict

| key | what | example |
|---|---|---|
| `scheme` | one of `paint.SCHEMES` (25): white, one, line, cab, stripes, company, contractor, broad, fine, swoosh, diagonal, fade, letters, old, municipal, rescue, fire_line, fire_slant (0894d), utility, heavy, rental, primer, bare, halves, works (0905b; what a train is offered: `paint.RAIL`) | `"swoosh"` |
| `c1` `c2` `c3` | the scheme's colours, RAL or `#RRGGBB` | `"RAL 5010"` |
| `low` `frame` `wheels` `edges` `tarp` `crane` | that part in a colour of its own (`paint.PARTS`); left out = as it always was | `"RAL 3020"` |
| `vessel` `second` `works` | parts of a body in a colour of their own (0894b): zones 4, 5, 6; which a body has and what they are called: `Body.painted` | `"RAL 6018"` |
| `finish`, `body_finish` | `gloss`, `metallic`, `pearl` (cab only), `matt`; the body also `primer`, `bare` | `"metallic"` |
| `wear` | `washed`, `dusty`, `muddy`, `salted`, `faded`, `worn` (chipped, a machine that works; `paint.worn(wear, sp)` sets the dirt too) | `"salted"` |
| `wear_cab` `wear_body` `wear_frame` | that part's share of it, 0 … 1 | `0.3` |
| `name`, `number` | an invented company (`lettering.COMPANIES`), a fleet number 0 – 99 | `"Tamsloot"` |
| `ink`, `shade` | the letters' colours; left out = one that can be read there | |
| `kit`, `logo_at`, `logo_size` | the user's own company (`company`): its brand kit's logo, or without a logo its name, on `side`, `cab`, `rear`, `flaps` and a body's own spots (`drum`, `tank`: `core/vehicles/spots.py`); `Page.places()` says what this vehicle has | `("side", "rear")` |

`paint.on_trailer(truck, trailer)` = the trailer's text in the truck's paint: one pattern from the bumper to the trailer's rear. The trailer stands at `paint["on"][0]`
metres along the truck's x. Call it again when the truck, its paint or the trailer changes.

`paint.random_paint(seed, sp, use=…)`: `use` = a row of `paint.USES` (motorway, town, site, municipal, rescue, utility, heavy, rental, old, new, van); left out =
worked out from the vehicle. **0883l:** its uses name one of these rows. How often each scheme comes is an estimate, not a count.

## What a shape does

- Material `body` for painted metal, `tarp` for cloth; `chassis`, `rim`, and on the body `alu` / `galv` take the frame's, wheels' and edges' colour by themselves.
- `zone` 0 cab, 1 body, 2 its rear (hatched, squares end there), 3 crane (`modular.model_of` sets it), 4 vessel, 5 second colour, 6 works (0894b).
- **Ready paints** of a body: `Body.ready` = `paint.Ready(id, label, paint, choose)`; the page's button takes paint and choices together and leaves the logo.
- `trait "waist"` = the height of the two-colour line on the cab; the schemes count from it.
- **Places for letters are found, not drawn:** `lettering.free` looks at the finished shape from the left, the right and behind and keeps the largest flat painted
  rectangle of each (`meta["places"]`). Something that sticks out in the middle of a side splits the place; a gap up to 15 cm does not.
- **Contour tape:** `contour.asked(tonnes, length, width, …)` says what the rule wants, `contour.side` / `contour.rear` give the strips, `contour.problems` checks them.
  `Semi.tape(…, top=…)` and the closed semi-trailers box, curtain and refrigerated (long ones) use it; a flat, low, tank or skeletal trailer needs only the line.

## The numbers (`paint.NAMES` → `fr_v_…`)

`paint.numbers` says what each is. Three zeros = "not said", so a vehicle from before 0883k looks as it did. A colour that may be left out is kept as 1 + colour (`said`).
`vehicles.numbers(sp, lib)` gives them for a point of a crowd; without `lib` there are no letters. **A new scheme** = a line in `SCHEMES`, in `USES`, and a branch in
`numbers` that uses the numbers there are; `colour_at` is the same formula in Python and `tests/test_vehicle_paint.py` compares the two: change both.
**A new name** goes at the end of `COMPANIES`; then `tools/make_vehicle_letters.py`. Invented, and a number of 01632 960 000 – 999.

Not shown far away (beyond ~120 m): the frame's, wheels' and edges' own colours. Pictures: `tools/paint_sheet.py`.

## Buses (0888g)

`schemes(sp)` gives a bus only what suits one (`paint.BUS`); without a word on its work it takes the row "city bus", "coach" (types with "coach" in their id) or "old bus" of `USES`. Its names are those of `lettering.COMPANIES`
with "coach" or "city bus" in their last column. It gets no number from the paint: a bus has its fleet number among its choices.
