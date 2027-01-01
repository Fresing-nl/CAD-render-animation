# The way a bus is drawn (task 0888b) – for 0888c and d

Worked example: the city bus. `buses/city_ends.py` = front and rear, `bus_parts/sides.py` = windows, panels, arches, `bus_parts/doors.py`, `bus_parts/base.py` = roof edge, `buses/_floors.py` = heights and bays. Tools: `core/vehicles/bus_kit.py`.
**The code stands on `claude/nifty-wright-x9ghjh` until it lands: merge that branch into yours first** (it holds `main` of 28 Dec, 0.2.705). The owner gave his OK on the city bus on 28 Dec; what he wants besides stands in the last part.
Read `tasks/0887/VAN-WAY.md` first (it all counts here too), then `BUS-API.md` (how a type is handed to the frame).

## The order that worked

1. **Numbers from photos.** Fit a camera to each photo with what is known (length, wheelbase, width, tyre), then read glass, doors and joints (`REF-buses.md` part 2). Links only, no picture in the repository.
2. **Heights and bays first** (`_floors.py`): skirt line, lower edge of the glass, band above it, roof edge. They make the bus; nothing on the front saves a wrong band.
3. **The ends** are a van's skin cut off where the sides begin: `nose(…)` = the outline of the middle, `sides(…)` = the half width as the tiles have it, two plan lines (`LOWER`, `UPPER`). Then all words of `van_kit.Sheet` work: `cut`, `sunk`, `strip`, `girdle`.
4. **`End.meet`** lays the end's roof line exactly on the tiles' (`shoulder`). **`End.calm`** gives each pane one even bend, also after thinning. `End.finish(limits, turn=True)` turns a rear round.
5. **The sides** are flat tiles: `Tile.sheet` (turned edge, real joint, dark behind it), `Tile.glazed` (pane, black print, joint).
6. **Measure** `tools/bus_measure.py <type>` (a block in `REAL`), **look** `tools/bus_sheet.py <type> --shots … --keep <folder>`, page `tools/bus_page.py`.

## What makes it real, by how much it helped

- **One black band of glass** from the screen round the corner to the rear: panes glued over the pillars, 10 mm joints of glass, 5 mm in paint, the lower edge falling at the driver.
- **One looks through**: tinted glass (not black), seats, yellow poles, daylight on the other side; at dusk the inside brighter than the street (`Lamp("inside", …, power=150)` per tile).
- **A calm screen.** Look at it in the striped light: a pane with few points tears the mirrored picture.
- **The painted roof edge** (`fairing`), round, 0.25 m above the deck, with the units between. A flat roof with boxes on it says "model".
- **Panes are not flat mirrors**: `Tile.sheet(…, bow=.003)` bends only the shine by 3 mm in the middle, with a lean of its own per size of bay; paint .0014.
- **A broad black print** (80 mm, corners of 75 mm) and dark glass (`tint`): frame and glass read as one.
- **Long lower panels whose joints lie under window joints** (`bus_space.under`), the roof edge without joints. Many short panels look like a garden shed.
- **A round tyre** (96 pieces close by, no blocks at the shoulder) with rings on its side wall, large hand holes, dark nuts.
- **Creases end before a joint** (`ends=.16`), bumpers raised and dark in the middle, a dark floor and dash behind the screen.
- **Two colours**: skirt, arches and bumpers in the second one (`SKIRT`), a line at 0.69 m.
- **Doors as frames**: black frame round each leaf, seal between, bar inside, a dark pillar with arms behind.
- Wheels flush (3 mm before the side), arch with 0.6 m of depth. Letters of lamps behind the glass, not on it.

## Traps

- **Names and logos** (0883k) find their place by themselves: each piece of a side says where its paint is free (`lettering.on_piece`), `along_side` joins them over the bays. Leave some flat paint at least 0.3 m high between two doors.
- **The ends are closed from below** (`city_ends.under_floor`), else the sun shines through the front onto the road.

- A tile is drawn on the left; on the right it is mirrored. Text must be named "… SIGN LAMPS" (`modular.readable` keeps it readable).
- `resample` closes a line unless told `False`.
- Road lamps have places (R48: `lamps.places`): position lamps within 0.40 m of the side, indicators below 1.50 m – the second pair high up is allowed on a bus and left out of the test by its name (`turn_high`, `stop_high`). A lit sign is the kind `sign`.
- Bays follow the doors: another door pattern gives other bays. Do not tune the picture of one length only; look at two.
- An end takes 5 – 8 s at each level, so tests keep made shapes in one folder (`kept` in `tests/test_bus_frame_d.py`).
- What hangs on the side stays behind the front's joint (x < -0.5): the front goes back round the corner.

## Triangles (whole bus: 300,000 / 60,000 / 6,000 / 300)

The city bus: about 105,000 at Close-up, 47,000 at Normal, 3,200 in Traffic. Limits per piece: `bus_frame.BUDGET`.
**An end far over its limit gets ugly and slow:** the coach's rear had 7,000 at Normal; thinning went round 30 times (22 s), wore the window's edge down from 2,068 to 33 triangles and still kept the panels. With 9,500 it takes 8 s and keeps 600. Print the seconds of each end at each level; more than 8 s = look at its limit.

## A coach (what was new against the city bus)

Worked example: `buses/coach_ends.py` (ends), `bus_parts/high.py` (sides of a high floor, flaps on arms), `mirrors.ear`, the housing `aircon_long` in `things.py`.

- **Where the joints lie is what one sees first.** Windows, luggage flaps and wheel arches end at the same x: `Band(…, fill=True, arches=True)`. The first pane runs over the front wheel arch in one piece. Before that (bays of one width from the front door back) every joint was 0.65 m off and it looked like a toy.
- **The line at 1.45 m** runs along the whole side, the flap hangs under it; above it a second panel up to the glass at 2.08.
- **The black falls in a curve** to the driver's window and the front door (`v.sweep`), the last pane ends in a slant (`v.last`).
- **One tall pane** leaning 10°, bent 0.33 m; the lower front in two parts. Screen and side glass dark (`tint_dark`).
- The second door is a panel with a handle, flush; the front door has the bus's colour at its foot.
- The 3.68 m of a data sheet are over the cooler on the roof, not over the roof (3.44).
- **What the independent look found** (all the author's numbers were right by then): the roof's edge rose 12 cm at the corners, because `End.meet` pulls the form up to the roof tiles' line where it had not got there yet. The form itself must reach the roof's line and the side's face at x = 0: less gone back at the top (`HIGH`), a small corner radius beside the pane, the last two points of the outline under and over it. Print the pane's upper edge as z over y.
- **One sheet where the real one is one sheet**: the band over the flaps has no joint per window (`gap=0, lip=False`, no `bow`), only the flaps have.

## What the owner wants on every type (28 Dec 2026)

Everything that differs on real ones is a choice with a plain name; flaps and covers open, with something behind them. **It is built and works on every type; c and d only do the lines under "Choices and what opens" in `BUS-API.md`.** Draw your front, rear and sides; do not make these a second time.

## Two decks and old ones (what was new, 0888d)

Worked examples: `buses/double_coach_ends.py`, `double_city_ends.py` (two decks), `old_city_ends.py`, `old_coach_ends.py` (panes in rubber); sides in `bus_parts/decks.py` and `old_sides.py`; `REF-buses.md` part 7.

- **Lay the outline over the photo before you look at details.** With the photo worked out as a camera, draw our outline into it: the measured heights were all right while the coach's face was one flat lean. The real one has a kink where the two screens meet.
- **The skin must reach the roof's line in every piece**, corner glass too: `_double.closed` instead of `End.meet` when glass goes up to the roof. Look at the roof's edge straight from behind, and at the levels Normal and Traffic.
- **Turned edges of glass only at Close-up** (`_double.rim`).
- **Two decks cost twice:** the side panes, not the ends, eat the triangles. At Normal: frames with 4 points, corners with one step, no catches.
- **An old bus is drawn by its frames**: rubber 30 mm wide round every pane, sheets that end at mouldings, rivets along the joints, a real step between bumper and body. The old one looks new until the paint is worn.
- **Left-hand traffic mirrors the whole bus**; look once whether plate, sign and number still read.
