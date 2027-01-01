# Doors, windows and other things set freely in a body's walls (task 0893a)

For 0893b, 0893c, 0884e, 0884f and the page 0883m. The code is on `main` with 0893a. The vehicle window (0836g) draws it by itself: `page.Page.add / choose / take` on `body_places`.
The examples are run by `tests/test_body_places.py`. Metres, degrees, per cent.

| File in `core/vehicles/` | What |
| --- | --- |
| `body_places.py` | walls, what can stand on them, what is free, add, move, spread, mirror, drag – knows no trucks and no shapes |
| `bodies/_places.py` | how each thing is drawn and how the walls, the roof and the rear are cut for it |
| `bodies/_inside.py` | what closed bodies have inside: lashing rails, kick plate, lamps, partition, second floor |

## In one minute

- A body has **walls**: `left`, `right`, `rear`, `front`, `roof`. The body says how long and high each is and where nothing can stand (`Wall`, `Keep`).
- What stands there is **one choice, `body_places`**: a `spec.Several`, `["door", {"wall": "right", "at": 2.4, "wide": 0.9}]`, up to 16. **Every number that is not said is worked out.** No new sort of choice was needed.
- `None` = not said: then the body's **short choice** holds (`body_side_door` …). Once `body_places` is said the short choice is gone from `fields(sp)`; choosing the short one again takes the list away.
- `V.board(sp)` = walls and list worked out. Each thing one can do gives a **new list** for `change`, or a `ValueError` with a sentence for the user.

```python
from fresing_render.core import vehicles as V
sp = V.change(V.new("truck", design="truck_town"), body="box", body_length=6.2)
sp = V.change(sp, body_places=V.board(sp).add("door", "right"))                  # the first good place
sp = V.change(sp, body_places=V.board(sp).add("window", "right", at=3.0, up=1.2))   # the free place nearest to there
sp = V.change(sp, body_places=V.board(sp).mirror(0))                             # number 0 on the other side too
V.board(sp).listed()   # [["door", {"wall": "right", "at": 0.4}], ["window", {...}], ["door", {"wall": "left", "at": 0.4}]]
```

## Coordinates of a wall

`at` = from the wall's **front end** to the thing's front edge; rear and front wall: from the **vehicle's left** edge.
`up` = from the loading floor to its lower edge; roof: from 18 cm inside the left edge to the right. `wide` along the wall, `high` up it.
`Wall.flip` = seen from outside its front end is on the right (right side, front wall): a page draws x from the other end.

## The things (`SORTS`)

| id | Named | Goes on | Width | Height | Usual size | Hinge / way | Opens |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `door` | Hinged door | sides, rear | 0.50 – 1.30 | 1.00 – 2.70 | 0.95 × 1.99 | `rear`, `front` edge | 168°, 90° when something stands beside it |
| `double` | Double door | sides, rear | 1.00 – 2.60 | 1.00 – 2.70 | 1.80 × 1.99 | – | both leaves |
| `sliding` | Sliding door | sides | 0.70 – 2.40 | 1.00 – 2.70 | 1.20 × 1.99 | slides to `rear`, `front` | its way along the wall is kept free |
| `shutter` | Roller shutter | sides, rear | 0.50 – 2.50 | 0.40 – 2.50 | 1.50 × 1.99 | – | rolls up |
| `hatch` | Hatch | all five | 0.25 – 1.50 | 0.25 – 1.20 | 0.70 × 0.50 (roof 0.60 × 0.60) | `top`, `bottom`, `rear`, `front` | 88° |
| `flap` | Flap that swings up | sides, rear | 0.80 – 5.00 | 0.40 – 1.80 | 2.40 × 1.00, 0.95 up | `top`, `bottom` | 88° on gas struts |
| `window` | Window | all five | 0.30 – 1.50 | 0.25 – 1.00 | 0.90 × 0.50, 1.15 up | `top`, `fixed` | 40° |
| `vent` | Vent | all five | 0.10 – 0.90 | 0.10 – 0.60 | 0.35 × 0.20 | – | – |
| `lamp` | Work lamp | all but the roof | 0.10 – 0.60 | 0.06 – 0.15 | 0.20 × 0.10 | – | – (a real lamp of `core/lamps.py`) |
| `ladder` | Ladder in the wall | rear, sides | 0.30 – 0.50 | 0.80 – 3.00 | 0.40, floor to roof | – | – |
| `awning` | Awning | sides | 1.90 – 5.00 | fixed | 3.00, under the roof | – | out up to 2.50 m |
| `step` | Fold-out step | sides, under the floor | 0.40 – 1.60 | fixed | 0.70 | – | out |

`open` = 0 – 100 for each; the body's own "Stands: open" opens everything on that side.
A `door`, `double` or `sliding` whose sill lies at the floor brings **its step by itself** (`step`: `auto`, `none`): two treads where nothing hangs, one where a side guard or a tank hangs, none above a wheel.
A new sort: a line in `SORTS` and a function in `DRAW` (`bodies/_places.py`).

## What one can ask and do (`Board`)

| Call | Gives |
| --- | --- |
| `items`, `item(k)` | every thing in its place, all numbers worked out (`Item`: sort, wall, at, up, wide, high, end, top, open, step …) |
| `faults` | {number: sentence} of those that cannot be |
| `free(wall)` · `free(wall, up=, high=)` · `free(wall, sort="door")` | free stretches [(from, to)] over the whole height · at that height · where its front edge can be |
| `can(wall)` · `why_not(sort, wall)` | which sorts still fit · why not, "" = it does |
| `add(sort, wall="", at=None, up=None, **own)` | at the first good place, or the free one nearest to `at` |
| `move(k, at, up, wall="")` | to the nearest free place |
| `resize(k, wide=, high=, at=, up=)` | refused when there is no room |
| `take_out(k)` · `spread(wall)` | without it · the same distance between all of a wall |
| `mirror(k)` · `mirror_wall(wall)` | this one on the other side too · the other side as this one |

What **gives way by itself**: posts, ribs, rails, rivets, scuff plates, tape, roof bows, the sticker; the rear doors open to 100° instead of along the side when something stands in the last 1.3 m.
What is **kept free**: corner posts, the cab, the cooling unit, a tail lift put away against the rear, wheels (for steps), and the rear altogether unless it is the closed wall (`body_rear="wall"`).
When another choice changes (shorter body, tail lift, larger unit) a thing in the way **moves to the nearest free place**, and goes only when there is none; `change_said` says it. What the user says in one go stays: it is refused instead.

## For the page (0883m)

`outline(k)` = its four corners (at, up) · `marks(k)` = lines to draw in it (which edge has the hinges, which way it slides) · `pluses(wall)` = where a "+" goes ·
`hit(wall, at, up)` = `(k, "move" | "front" | "rear" | "top" | "bottom")` under the mouse · `drag(k, part, at, up)`:

```python
b = V.board(sp)
k, part = b.hit("right", 0.8, 1.0)
d = b.drag(k, part, 0.8, 1.0)          # the mouse goes down
got = d.to(2.1, 1.0)                   # it moves: the list for here, on 5 cm, always one that can be
sp = V.change(sp, body_places=got)     # it is let go: one change, one undo step
```

While dragging draw `body_places.Board(b.walls, got)`; it costs well under a millisecond and makes no shape.
The page needs no word about trucks: `b.walls`, `SORTS`, `Sort.fields()` have the names and ranges. More than 16 things: "at most 16".

## A body that takes things (0893b, 0893c, 0884e)

```python
from . import _places as S
MODULE = Body("box", "Box", make, fields=(..., S.PLACES), walls=walls, stands=stands, short=("side_door",), high=lambda v: SUB + high(v) + S.tops(v), ...)
def walls(v, lay):  return S.walls(v, lay, high(v), W)              # {id: Wall}; own ones: body_places.Wall / Keep
def stands(v):      return [["door", {"wall": "right", "at": .38}]]  # what the short choices come to, while places is not said
```

In `make(v)`: `v.places` is `None` (draw as before) or a tuple with every number worked out. A body with `_closed.py`'s walls:
`things = S.Things(b, v)` · `S.side_wall(b, style, things.holes("left"))` inside `b.only(1)` · `S.cut_front`, `S.cut_roof` after `front`, `roof` · `S.rear_of(...)` instead of `rear` · `things.draw()` · `things.sticker(m)` last. `box.py` is the example.
Only some sorts: `S.P.field_(sorts=("door", "window"))` and `Wall(..., sorts=...)`. One sort that cannot be there, with its reason: `Wall(..., nots=(("vent", "Vent: with it the truck is too high"),))`. A curtain side takes nothing: `Wall(..., closed="The side is a curtain; …")`. A wall that lies elsewhere (a cabin over the cab, a side that slides out): draw it inside `S.apart(b, "left")` or give `frame_of` one more case.
**Pull out what is rare:** a `Field(..., group="More of the body")` stands under "More". Automatic numbers say what they come to in `Body.says(v)`.
**Do not:** give a new choice another first option than what the body looked like before; reuse a field id with another meaning in another body (`body_…` choices with the same id travel from body to body).

## What can be set, body by body

**Bold** = the standard. ✓ = there now · b, c = for 0893b, 0893c to make (or to strike with a reason).

| Body | There now | To come |
| --- | --- | --- |
| **Box** `box` ✓ | things in five walls (**none**) · walls **smooth**, sheets between posts, ribs · rear **two doors**, roller door, closed wall · quick side door **none**, right, left, both · height 2.00 – 3.00 (**2.50**) · length 3.80 – 9.60 (**6.20**) · inside **empty**, pallets · *More:* posts per wall 3 – 20 (**one per 0.61 m**), rear frame **aluminium**, stainless, galvanised, roof **closed**, lets light in (a hatch: a thing on the roof), lashing rails **none**, 1, 2 rows, lashing points 0 – 24 (**0**), kick plate 0 – 1.20 (**0**), lamps inside **none**, round, strips, partition **none**, closed, with a door + its place (**0.4 of the length**), second floor **none**, front half, whole + its height (**about 1.20**) | – |
| **Refrigerated** `reefer` ✓ | as the box without posts and light roof · unit **over the cab**, under the floor · finish **smooth**, stainless rails · height 2.20 – 3.00 (**2.65**) · length 4.20 – 9.60 (**7.20**) · rear frame **stainless** · *More:* rooms **one**, two (a thick wall with a door, a second evaporator), meat rails **none**, with hooks | – |
| **Furniture** `furniture` ✓ | as the box without posts · over the cab **no**, yes · walls **smooth**, with a band · quick doors on the right **one**, two, none · rear **two doors**, roller door, closed wall · height 2.40 – 3.05 (**2.80**) · length 4.80 – 9.60 (**7.20**) · inside **empty**, furniture | – |
| **Curtain** `curtain` ✓ | roof **fixed**, slides together to the front, the rear or both, lifts 0.50 m, whole cover slides; open 0 – 100 % · curtain **straps**, smooth, over drop sides · posts per side 2 and more, fixed or sliding · side boards 0 – 4 (**0**) · sides open 0 – 100 % · front wall and closed rear take things (the sides say why not) · lashing points, kick plate | – |
| **Beverage** `beverage` ✓ | swinging wall 0 – 100 %, shutters in 2 – 6 bays (**as the length gives**), all as wide or a narrow one at the front or rear, each 0 – 100 % · middle wall **yes**, no · rear **two doors**, roller door, closed wall · roof and closed rear take things | – |
| **Livestock** `livestock` ✓ | decks 1 – 3 (**as the height gives**) · gates 0 – 4 · slats **as before**, all open, lower or upper row, shut · ramp 1.60 – 2.40 m · closed front part 0 – 2.40 m, takes a door and a window | – |
| **New with 0893b** ✓ | `car_box`, `race_team`, `horse_box`, `food_truck`, `stage`, `mobile_room`, `parcel`, `money`, `catering`: their walls take things; what belongs to the body itself (a ramp, a stage side, the part that slides out) says so in a sentence | – |
| Flat bed `flat` | floor, front wall, width, load (0883h) | c: lashing rings per side (**one per 0.7 m**), rail **none**, one along each edge · stakes 0 – 6 per side (**0**) and height · front wall's height |
| Drop sides `drop_side` | look, side height, stakes, sides up / down, load (0883h) | c: boards per side (**as the length gives**), each **up**, down · stakes taken out · front wall · rings · cover **none**, on hoops |
| Tipper `tipper` | shape, height, look, cover, position (0883h) | c: tailgate **hinged above**, below, two doors, chute · ladder, boards on top 0 – 0.40 (**0**) · kind and amount of load (0898) · tipped 0 – 50° (**0**) |
| Three-way tipper `tipper_three` | look, height, position (0883h) | c: boards **hinged below**, above · tailgate as above · angle · rings in the floor · load |
| Hook lift `hook_lift` | container, height, position, angle, doors (0883h) | c: container's length 4.0 – 7.0 (**as the truck**), kinds (flat, tank, workshop, crane, closed – the closed ones take things) · net or cloth on top |
| Skip loader `skip_loader` | skip, position (0883h) | c: size 5 – 10 m³ (**7**) · arms' length · load |
| Container carrier `container` | 20 ft, high, none, doors (0883h) | c: length 10 – 24 ft (**20**) · number 1, 2 · twist locks shown · load side doors: kind "opens at the side" |
| Swap body `swap` | box, curtain, none, legs, doors (0883h) | c: the box's walls take things as the box · legs' height |
| Timber `timber` | stakes, height, logs, load (0883h) | c: pairs of stakes (**as the length gives**) and their places · wood, length, thickness, how full (its own point in the task) · front wall |
| Beaver tail `beavertail` | floor, width, ramps (0883h) | c: ramps' length 1.8 – 3.2 (**as now**), width, one wide or **two** · winch **none**, yes · rings · ramps 0 – 100 % |
| Steel and pipes `long_goods` | floor, post height, load (0883h) | c: posts' number and places · bearers · load's length, number, thickness · front wall |

Two choices look no different on some bodies, and the page says so in words: "posts" only shows on a box of sheets between posts; everything inside only shows when a door is open or there is a window.
