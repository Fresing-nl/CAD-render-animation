# 0841 – The camera under water

**Who:** worker · **Model:** Opus · effort Medium · **Status:** running (22 Dec); its hook in `surroundings.py` goes in last, after 0805 and 0815 · **Branch:** the session's
**Started by:** owner, 22 Dec 2026 (0597 picks: group F; "shafts off")
**Area:** new `blender/underwater.py`, one hook in `world.py`, one in `surroundings.py`, rows in the sea's More fold, `props.py` (adds), functions, tour, PC check, guide
**Not:** what lies on the floor (0805) · floors and plants of other seas (0828) · foam and wet band where water meets steel (0646)
**Private vessel:** no.

## Goal

Put a camera under the ship and it looks like the sea: the bright window overhead, the hull fading into the haze, light dancing on the sand. Half in, half out works too.

## Read first

0597's report point 7 · `tasks/0597/under/README.md`, `NOTES.md`, `underwater.py`, pictures `under_hull`, `split_day`, `under_bed`, `tropical` · 0805's report on its branch: it mends the glowing seabed and owns the floor's look; agree on who lights the floor.

## Do

1. **By itself:** a camera under the surface sees water, one above does not, also when it goes through in the film. Nothing to switch on.
2. The water's body in the ocean type's colour, the surface from below as glass with the window overhead, the hull mirrored in it, light weaker with depth, floating specks.
3. **Dancing light** on floor and hull: a tick, on.
4. **Light shafts (slow):** a tick, **off from the start** (owner's pick; they doubled the render time).
5. **Half in, half out:** the water's edge runs across the lens without a black band. The far sea was too pale here in the study: mend it.
6. **Clarity in words:** the study's 4 m showed nothing at 6 – 8 m. Show beside the slider how far one sees the hull; the start value from the ocean type.
7. The foam round the hull was a solid sheet from below: let light through.
8. EEVEE: a fair likeness; name what is missing. Pictures without an underwater camera cost nothing extra.
9. **Pictures for the owner's OK before queueing:** under the hull, a pile, the floor at 10 and 30 m, half in, Tropical, night with work lights, each with its render time.

## Done when

- [ ] the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [ ] at most 1.9 x the same view today without the shafts, on the web machine
- [ ] `changes/0841.md`; one green `[full run]`; report; queued

---

## Report

**Status 23 Dec 2026:** built, with six looks; waits for the owner's OK to them (`tasks/0841/looks.jpg`). `main` with 0805's floor is
merged in. Not queued, no `[full run]` yet.

**Round 2 – a choice of looks (owner, 23 Dec: "There should be different options to choose from … to fit different animation types
and styles")**
- New drop-down **Look under water** under Water clarity: As the ocean type (from the start, the picture of round 1), Clear, Deep
  blue, Bright turquoise, Murky green, Plain. A look = numbers in `core/underwater.LOOKS` (colour, sight, daylight kept, brightness
  up / down, darkening with depth, dancing light, floating bits). Stored by number: new ones at the end.
- A saved scene keeps its look (`states.WORLD_KEYS`), so one film can use several; Build says so when it puts another back.
- The line "A hull shows up to … away" counts the look. The ticks Dancing light and Light shafts stay the user's.
- Tour stop `under_water_looks`, PC-check line extended, guide table with `img/under_water_looks.jpg`.

| Look (same view, 640 x 360, 40 samples, one core each, three at a time) | Render time |
| --- | --- |
| As the ocean type | 278 s |
| Clear | 306 s |
| Deep blue | 317 s |
| Bright turquoise | 290 s |
| Murky green | 289 s |
| Plain | 355 s |

- As the ocean type is what it was: the same view before and after differs by noise only (PSNR 58 dB). Clearer looks cost more (the
  light runs further): Plain 1.28 x the standard look, so with the 1.85 x below about **2.4 x today's view – over the 1.9 limit**; Clear about
  2.0 x, Deep blue about 2.1 x (worked out from the two measurements, not measured against today's view).
- 0805's floor seen from under water: right in light and colour (`fl10` in two looks). Its stones and plants are only made with the
  cut-away, so a camera under water sees the bare ground: a follow-up for the ocean-floor lane.
- The looks in EEVEE were not rendered.
- `tests/test_tour.py`: the sanity limit on the number of stops went from 260 to 300 (`main` stood at exactly 260).

**What changed**
- New `core/underwater.py` (numbers, no Blender) and `blender/underwater.py` (the look). A camera under the surface switches it on
  by itself, frame by frame; above the surface the sea's material draws what it drew before.
- The water's body fades and colours by the ocean type; the surface from below is glass with the window overhead and the
  hull mirrored; daylight falls with depth; specks; the foam lets light through (80 % clear).
- 5 Scene & Render > Background & surroundings > More: **Dancing light** (on), **Light shafts (slow)** (off), and the grey line
  "A hull shows up to … away" beside Water clarity.
- Half in, half out: no black band. The far sea ends in a wall of water colour 150 m from the camera, so it is no longer pale.
- EEVEE: a likeness of its own. It lacks the bend of the light at the surface, the mirrored hull, the dancing light and the shafts.
- Function entry, tour set "under_water" (2 stops), PC-check line `scene.under_water`, guide section with picture, search words.

**Pictures** (`tasks/0841/`, all on one sheet: `all_pictures.jpg`; 1280 x 720, 16 samples, processor, one thread each, four at a time on the 4-core web machine)

| Picture | Render time |
| --- | --- |
| `hull_today` – the same view with today's sea | 154 / 167 s |
| `hull` – under the hull, North Sea | 297 s |
| `half_in` – half in, half out (clarity 20 m) | 227 s |
| `pile` (clarity 20 m) | 360 s |
| `floor_10m` / `floor_30m` | 292 s / 311 s |
| `tropical` | 339 s |
| `night` with three work lights | 348 s |
| `shafts_off` / `shafts` – the same view without and with light shafts | 345 s / 566 s |

`half_in`, `pile`, `floor_30m`, `night` and the shafts pair were made before the last change to the dancing light (wider,
softer lines); the others after it.

**Tested and measured**
- Tests on the web machine, `main` with 0815 merged in: all sea tests, the underwater tests (11), guide, functions, undo rule, colours,
  saved fields, the two tour stops with 0 clashes, the PC-check line (32 s): all pass. GitHub's `[full run]` follows the owner's OK.
- Speed: 297 s against the mean of 154 and 167 s = **1.85 x** (limit 1.9); an earlier pair 317 / 171 s = 1.86 x. Against the faster of the
  two runs it is 1.94 x, so there is no room to spare. With shafts 1.6 x on top of that.
- Camera above the water: 13.4 s new, 13.7 s today; the two pictures differ by noise only (PSNR 49 dB).
- A film frame by frame through the surface: right on both sides. Undo / redo in real Blender 5.2.3 (background): no dangling data.
- EEVEE in software drawing (no graphics card here): 480 x 270 in ~30 s. A fault found on the way: the 40 km sheet in its
  shadows kept it from finishing; the sheet casts none in EEVEE now. Speed on the owner's RTX 3090 is not measured.

**Open points**
- Light shafts are drawn, not worked out: they also shine through a hull. Work lights light the hull, but show no beams in the water.
- At night a line one pixel high, about 3 of 255 steps brighter, stays at the horizon; cause not found (not the far
  sea's wall, the floor or the sky).
- The 3D view turned by hand under the surface, not through the camera, shows the sheet as before.
- Stones and plants on the floor for a camera under water (0805 makes them only with the cut-away).

**Model and effort:** Opus · Medium, right for it.
