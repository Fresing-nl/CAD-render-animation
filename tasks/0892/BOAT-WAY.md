# The way to a boat that looks real (0892b, for 0892c – f)

**Start from branch `claude/focused-volta-1xodbn`** (commit `39aaed31` or newer: merge it first; everything is in it: the frame of 0890a, the kit, the pictures tool, the crew vessel he likes).
Read `tasks/0890/SHIP-API.md` for the frame, this page for the look. Example of all of it, as modules of the frame: `ship_parts/boat_crew_foredeck.py` (hull, house), `boat_work_gear.py` (crane, crates, container, shafts: use them), the type `designs/ctv_long_foredeck_2.py`; page: `tasks/0892_page/b/index.html`.

## 1. Look first, build second
1. **Two or three real ones of the type**, from the makers' sheets and brokers' folios (`REF-boats.md`): one gives the outline, another the house front, a third the bow. So nobody can name her. Photos stay in the scratchpad, never in the repository; links go on the page.
2. **Read the drawing in numbers before drawing:** pixels per metre from the length over all, then a list: deck heights, house rings (each corner at each height), window rows (sill, head, posts, lean), rails, fenders. Write them as metres from the transom.
3. **Fit a camera to the photo** (six known points are enough; least squares on place, aim, lens, roll): `tools/boat_pictures.py --design … --shots fit --cam '{"at": …, "aim": …, "lens": …, "roll": …}'`, ours beside it. List the ten largest differences, repair, again. Three rounds at least; **the last list by a subagent that did not build her**. Mine found ten things I no longer saw.
4. **Measure the made mesh with rays**, not the numbers you typed: `tasks/0892_page/measure_ctv.py` is the pattern. Outline ≤ 50 mm, windows ≤ 30 mm and 2°.

## 2. Pieces that are ready: `core/boats/boat_kit.py` (metres; add your own at the end only)

| For | Use |
| --- | --- |
| House | `House([Ring(z, outline), …], r)` leaning, notched · `pane` one window, `panes` a row, in the wall's own metres · `leaf` door with coaming, seal, hinges, dogs · `corner_beads` `moulding` `drip` `grab` `wiper` `louvre` `sign` `wall_lamp` `wall_box` `extinguisher` `hose_reel` · `bands={storey: "frame"}` = the wheelhouse's dark glass band |
| Inside | `console` `chair` `person(…, "SITTING", "OFFICE", helmet=False)`; floor and ceiling = `hull.prism(hull.inset(ring, .14), z0, z1)`, **never a box**: it sticks out where the house is notched |
| Hull | `shell(lines)` one closed body · `strip` rubbing strip in lengths · `bow_blocks` `bow_tubes` · `sheet` + `stay` = bulwark with its brackets · `letters` `hazard` `patch` = paint |
| Deck | `grating` `stairs` `rail` `hatch` `manhole` `pad` `bitts` `fairlead` `coil` `hose` `crate` `raft` `buoy` `hydrant` `cabinet` `cooler` |
| Roof | `pylon` `shelf` `radar` `dome` `flood` `whip` `mushroom` `wind_vane` `camera` |
| Crane | `Crane(at, k=size, slew, boom, jib, out)`: rams on their pins in every pose; `REST`, `WORK`; `cradle()` |
| People | `person(at, turn, pose, outfit, height, look)`: one coverall with folds and tape. Four on board, nobody under a hook |
| Levels | `close()` `light()` `by(close, normal, light)`; inside a module they follow `v`. `boxed(parts)` joins, `blocky(parts, names…)` makes small castings plain boxes at Normal, `dressed(parts)` gives hull, house and roof the paints that show plate |

**In the frame:** draw her whole at one size first. Then her hull with all that is fixed to it = one `Hull` with its own `Form`, the house with its roof gear = one `House`, the rest = things. Each says `limits=(close, near, light)` = what it has + 5 % (`BUDGET` is for ships) and `distant(v)` = its boxes from far away; the type says `whole=(200000, 80000, 8000)`. Compare the parts with the whole drawing point by point (it came to 5 mm).

Looks to use (`looks.py`): `plating walls floor trim lift` = paint on plate with seams, streaks, rust, wear · `fender rubber signal grating frame railing coverall jacket`.

## 3. What gives a boat away, worst first (from the comparisons)
- **People** like jointed dolls; a hook over a head. · **Nothing touches the water:** foam and a wet band at the hull. · **White house without a mark:** streaks under rails and lamps, dirt along its foot.
- **Fenders in brown or pale grey:** they are nearly black, in blocks or lengths, with bolts and clamps. · **Glass as a dark hole:** something must stand behind it, and light must come through from the other side.
- **Paint that turns milky in the sun:** little coat (≤ .12) on large hull plates. · **Hoses as one ribbon:** each its own way, two clamps, both ends in something.
- **Thin things that end in the air:** look along every edge of the house at 5x the lens. · **A clean, tidy deck:** lashing pads, crates, a coil, mats, scratches, but no soft blobs.
- **Curtains behind the glass that nobody drew** (work boat): the house was still solid behind its panes. Look through a window at dusk: with lamps inside one must see the skipper and the other windows.
- **Wood grain on steel, marble on a roof:** too strong runs of dirt on small or sloping plates. · **A black side that shines like bare metal:** black paint is satin (`blender/boats.py` sees to it). · **Things that poke through the
  side:** a rope, a pin, a roller; `tests/test_boat_work.py` looks for them slice by slice. · **Draught marks** count from the keel, the same at bow and stern.
- **Everything the same width:** real windows, steps and rails keep their size; a longer boat gets more of them.

## 4. Rules that held
- **Depth:** frame 12 – 16 mm before the wall, glass 24 mm behind the frame, door 60 mm before the wall, strips 100 mm and more. The **grey picture** at Close-up and Normal shows it: what is flat there is wrong.
- **Triangles, heaviest set-up:** Close-up ≤ 200,000, Normal ≤ 80,000, Light ≤ 8,000, Far ≤ 400. Plan `by(…)` from the start; tubes and round posts cost the most. Same size and places at every level.
- **She floats:** the hull's own weight of water against what is said, ≤ 10 % at every length.
- **Smooth where a real one is smooth** (owner 25 Dec): run `tasks/0885/SMOOTH.md` when it is there. Small dents between the frames of a welded hull are meant; name them.
- No names, badges, line's colours, **no cable-lay equipment in any form**.

- **What does not fit is left out in silence** (the frame): try the shortest and the narrowest boat and check that house, crane and drive are still there (`limits` of length and `slim` set so that they are).
- **While building, delete the kept parts** (`<Blender's datafiles>/fresing_render/cache/boats/<module>*.npz`), else the pictures show yesterday's boat.

- **Names:** `K.letters(text, h, place)` tries the place that is meant, then a little fore and aft of it, then smaller; a letter without any place is left out and the log says so (`fresing.boats`). `K.patch` draws the bit
  that finds plate. Neither is ever an error. Look at the longest name (KORVENDAL) on the shortest boat.
- **Three colours are a boat's own** although the big ships have the same words: write `"lining"`, `"skin"`, `"cloth"` as before, `K.dressed` turns them into `boat_lining` … (`looks.py`); a part that does not pass `dressed` gets the
  big ships' colour.

## 5. Pictures and page
`tools/boat_pictures.py --design … --out … --shots bow,side,stern,above,dusk,dusk_stern,wheelhouse,bowfender,crane,crane_work,deck,aft,dry_bow,dry_stern,grey,grey_house,grey_deck` (own `--cam` for what is not a crew vessel) · `--level near --suffix _near` · `--set '{…}'` for set-ups. Looking: width 900, 14 samples, ~50 s each, two at a time. For the page: 1200, 26 samples, ~2 min.
Close-ups for a boat of another shape: `OWN` in the tool. Page: copy `tasks/0892_page/make_page.py` + `count_ctv.py`; tick, remark, Copy bar, 390 px. Tests: `tests/test_boat_kit.py` is the pattern (triangles, one size at all levels, floats, closed, set-ups, moves, people).
