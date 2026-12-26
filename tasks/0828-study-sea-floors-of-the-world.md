# 0828 – Study: sea floors and sea plants of the world

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done – findings (22 Dec) · **Branch:** the session's
**Started by:** owner, 22 Dec 2026 (during 0805): "ocean plants and environments for different areas on earth. maybe for a later task?"
**Area:** `tasks/0828/`, `tasks/0828_page/`; a prototype on the session's branch, never merged
**Not:** 0805's files (round 4 runs; read its branch `claude/sweet-brown-s71x0m`) · animals (0806) · moving sand (0795)

## Goal

Pick "North Sea", "Baltic", "Gulf" or a place on the map and get the ground, plants, light and water colour that belong there, at the depth of the work.

## Do

1. **Which areas and depths matter for cable and offshore work first** (North Sea sand waves, Baltic boulders and clay, Norwegian fjord rock, Dogger Bank, US east coast, Taiwan Strait, Mediterranean, Persian Gulf), then the ones that look good (reef, seagrass, kelp forest, polar). What is really seen on survey pictures there, with sources.
2. **By depth:** where light ends, where plants stop, how far a camera sees. Below about 50 m most floors have no plants: say so and show what is there instead.
3. **One list of regions for land and sea?** Read 0818's `core/plant_regions.py` on `claude/determined-johnson-1qa911` and 0801's `core/geo.py`. Propose one table and its fields.
4. **Free maps** for ground kind, depth and habitat (EMODnet, GEBCO and others): licence, size, which bytes are needed (0802's way of reading).
5. **Prototype two floors** on 0805's builder, as different as possible, at 10 m and at 40 m, with a cable on them.
6. **Pick page** with pictures, order and a ★ each.

## Done when

- [x] a table area x depth: ground, stones, plants, water colour, sight, source
- [x] pictures of the two floors at 2560 px; render time beside 0805's
- [x] rows for the build tasks, after 0805
- [x] report below; `tasks/`-only pushes, `[skip ci]`

---

## Report (22 Dec 2026)

**Result.** One floor builder can do the world. 0805's floor became a Persian Gulf floor and a Baltic floor with other colours,
another water and a few new things on the ground. The owner picks on `tasks/0828_page/index.html` (six choices with a ★, and
which areas). The table area x depth, the fields of the region list and the maps: `tasks/0828/AREAS.md`.

**Findings**
1. **Order.** Work areas first: North Sea + Dogger Bank, Baltic, Gulf, Norway, US east coast, Taiwan Strait, Mediterranean.
   Reef, kelp forest and Antarctic later: far more to draw, hardly any cable there.
2. **Depth.** Leafy plants stop at about 8–22 m (Baltic), 10–30 m (Norway), 10–15 m (Gulf), 24–45 m (Mediterranean).
   Below about 50 m no area in the table has them: ripples, shells, burrows and small animals on stones instead.
3. **The water matters as much as the ground.** Today one colour for every sea (`core/sea.UNDERWATER`) and one daylight
   (`LIGHT_FLOOR`, `LIGHT_K`). Both must become values of the area.
4. **One list for land and sea:** one list to pick from, but two fields per place (sea area + coast). 0818's
   `region_at` gets one more answer, `sea`, from a second layer we draw ourselves; 0801's `core/geo.py` stays as it is.
5. **Maps.** EMODnet (depth ~115 m, ground kind; Europe; CC BY 4.0) and GEBCO (depth, world, public domain) may be used.
   NOAA's BlueTopo (US) opens from here, but 0802's reader refuses its three layers – tried on one tile. The ready-made maps
   of sea regions, coral and seagrass may not be shipped, or it is unclear.

**Prototype** (branch `claude/eloquent-lovelace-awxu5t`, on 0805's round 3, never merged): `core/sea_regions.py` (four
floors, seagrass, coral heads, mussels, bladder wrack, Furcellaria), small hooks in `blender/ocean_floor.py`,
`tasks/0828/floors.py` makes the pictures. Shortcut in it: the area's colours are set for the whole session, so two
projects with different areas would share them; a build task makes them values of the scene.

**Measured** (4-core web machine, no graphics card; Cycles; camera ~3 m from the cable on `test_sea.step`; the best of two
renders at 800 x 450, 16 samples; one render at 2560 x 1440, 24 samples):

| Floor | 800 wide | against plain sand | against 0805 Sand | 2560 wide |
| --- | --- | --- | --- | --- |
| Plain sand, 10 m | 12.6 s | 1.00 | 0.79 | – |
| 0805 Sand (round 3), 10 m | 15.9 s | 1.26 | 1.00 | 200 s |
| 0805 Stones and boulders, 10 m | 16.7 s | 1.33 | 1.05 | – |
| 0805 Mud, 40 m | 15.2 s | 1.21 | 0.96 | – |
| Gulf, 10 m | 19.6 s | **1.56** | 1.23 | 248 s |
| Gulf, 40 m | 17.0 s | 1.35 | 1.07 | 211 s |
| Baltic, 10 m | 15.1 s | 1.20 | 0.95 | 199 s |
| Baltic, 40 m | 14.0 s | 1.11 | 0.88 | 190 s |

The two renders of one floor differed by up to 13 %. The sight (Clarity) differs per area too, so this is not the ground
alone. 0805's limit of 1.3 x is for its usual, wider view, which was **not** timed here: the Gulf's seagrass has to be checked there.

**Rows for the build tasks** (all after 0805 is merged; the lead numbers them after the owner's picks; model by the table)

| Task | What | Waits for | Model |
| --- | --- | --- | --- |
| a | **Area list, base:** the table in `core/`, the row Area, water colour + sight + daylight per area as scene values, ground by depth; North Sea, Baltic, Gulf with the prototype's shapes, better coral heads; tour, PC check, guide; test: an older project keeps its look | 0805; picks 1–4 | Opus · Medium |
| b | **Norway:** rock and kelp of 0805 with the area's depths, cold-water coral from 39 m | a | Opus · Medium |
| c | **US east coast, Taiwan Strait, Mediterranean:** sand dollars, boulder fields, murky water, long seagrass, pink stony balls | a | Opus · Medium |
| d | **Area from a place:** the sea layer beside 0818's land layer, "Area: Baltic (from your place)" | a, 0818 | Sonnet · Medium |
| e | **Depth and ground from free maps:** 0802 reads one layer of several; EMODnet / GEBCO depth, EUSeaMap ground, always a proposal; updates `docs/COMPANY-USE.md` | d; pick 6 | Opus · Medium |
| f | **ROV lamps in dark water** | the camera under water (0597); pick 5 | Opus · Medium |
| g | **Reef, kelp forest, Antarctic** | c; the ticks | Opus · High (new shapes, weed that moves) |

**Not certain**
- The publishers' sites are blocked here (403). Facts come from search extracts, except the Wikipedia kelp depths and the
  BlueTopo tile. Assumptions are marked **[A]** in `AREAS.md`: all water colours, all Clarity settings, how deep Baltic mussels
  go, that the Gulf has no plants at 40 m. No source found: how far an ROV camera sees, sight in the Taiwan Strait, the Arctic.
- The coral heads look like stones, the Baltic could have more stones, and the weed does not move.
- Not measured: the owner's PC, the 3D view's speed with seagrass, the saved project's size.

**Tests:** 0805's own test file passes on the prototype (30 tests, 192 s on this machine); the prototype has no tests of its own. No GitHub run (`tasks/` only).
**Model:** Opus · Medium: right for this. No subagents.
