# Beside and above the track – how others use it (task 0904f, first half: overhead line and third rail)

For 0904c (the page), 0904f2 (signals, platforms and the rest), 0905e (trains), 0906b (real places). `from fresing_render.blender import
rail_beside`. Everything is metres; tracks and nets: `RAIL-API.md`; the tracks in the scene: `LOOK-API.md`.

| Call | What it does |
| --- | --- |
| `rail_beside.put(scene, Wire())` → `Overhead` | the scene's tracks get their usual overhead line or third rail (a guess from country and use). Without a call there is none. Nothing hangs where there are no tracks; the choice stays |
| `rail_beside.change(scene, kind="de_main", age="WORN", …)` | some choices changed (`rail_wire.Wire`'s fields). A wrong value: `RailError`, nothing changed |
| `rail_beside.set_kind(scene, "t2", "none")` | one track's own kind; `""` = as the others |
| `rail_beside.frame_near(scene, x, y)` → number or None | the gate or post under a click (the objects cannot be selected) |
| `move_post(scene, i, metre)`, `remove_post(scene, i)`, `add_post(scene, track, metre)` | by hand; the numbers of `frame_near` / `overhead(scene).frames`, new after every call |
| `rail_beside.choices(scene)`, `rail_beside.overhead(scene)` | what was chosen; the line worked out (kept: ask as often as you like). None = the user has put none |
| `rail_beside.remove(scene)` | away, with the choices |

It follows the tracks by itself (`rails.put`, a changed terrain, undo, loading) and is ready for a picture with `rails.sync_for_render`:
**0904c calls nothing extra.** One undo step per button is 0904c's.

## For the page (0904c)

- **The list:** `rail_wire_types.LINES` and `THIRDS`: `words` = the plain name, `about` = one sentence; the pictures `tasks/0904_page/f/img/kind_<id>.jpg`
  (640 x 400). `usual(country, use)` = the one to mark "usual here"; `"none"` for sidings, ports and factories, where a line comes only with
  `set_kind`. `Wire.kind` "" = the usual one for every track.
- **Other choices:** `sides` ((track, 1 left | -1 right), …) which side the posts or the third rail stand · `low` ((track, from, to, height), …) the
  wire comes down under a bridge, 1 : 300 to either side · `age` NEW / SLIGHT / WORN · `colour` "" (the kind's) / zinc / green / grey.
- `overhead(scene).problems`: `Problem`s as a net's, in words for the user: the wire too far from the track's middle in a bend; no room for a post.
- Measured (4-core test machine, 25,000 parts beside it): 1 km 0.7 s, 25 km 1.2 s to draw; a post moved 0.02 s / 0.7 s.

## For trains (0905e)

`o = rail_beside.overhead(scene)`; **`o.at("t1", metres)` → (m left of the track's middle, m above the rails' tops)**, two arrays, square to the
(leaning) track; NaN where there is no wire. It is the very wire that is drawn (tested to 3.5 cm), through turnouts, over the place where one
length of wire hands over to the next, up to the buffer. 25,000 metres in 9 ms: ask for a whole film at once. `o.has("t1")` = `consist.Track.wire`.
A bow's strip is 1.6 – 1.95 m wide; the wire stays within 0.35 m of the middle where posts stand as the app puts them (`rail_wire.BOW_MOST` 0.55: said as a
problem). Heights: 4.70 m (GB) … 6.70 m (US). A third rail: `o.third["t1"]` → `middle` (m from the running edge), `face` (m above the rails' tops),
`below` (the shoe presses from below); on which side: `rail_wire_parts.third_pieces(o, "t1")` → [(from, to, 1 left | -1 right)].

## For real places (0906b)

`Wire.given = (("t1", (12.0, 61.5, …)),)`: real posts of a track by its metre; the app then puts none of its own between them. ProRail's beams, arms
and stays are not read: what goes across comes from the kind.

## For 0904f2 (signals, platforms, buffer stops, fences …)

- **A new part** = a function with `@part(name, near, gone)` in `core/rail_beside_shapes.py` (metres, x along the track, two levels); it is drawn a thousand
  times for nothing. Put it down with `rail_wire_parts.Parts.put(name, place, x, z, stretch)`; add your parts to `rail_beside._cells`.
- **Choices:** the text `fr_rail_beside_set` on the collection is `{"wire": {…}}`: add your own key beside it; unknown keys are kept.
- A signal that changes needs a material that reads a number per place (as `fr_rb_colour`), never one object per lamp.
- Long things (platform edge, fence) go best as 1 m parts stretched along x, as the third rail does.

## With the tracks drawn on the Outdoor tab (0904c)

Nothing to call: every change through `maker_rails` ends in `rails.put`, and the line follows (`rails.FOLLOW`). A terrain made after the tracks takes the
line along with them. The tracks on the page get no line by themselves: `rail_beside.put(scene)` is the button's work.
