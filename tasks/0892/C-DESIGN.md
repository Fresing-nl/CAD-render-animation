# 0892c – how the crew and fast boats are split (design, 26 Dec 2026)

Read first: `tasks/0892/BOAT-WAY.md` (the look), `tasks/0890/SHIP-API.md` (the frame), `ship_parts/boat_crew_foredeck.py` (the example), `tasks/0892/REF-boats.md` part c (sizes).
The first type of the list, the crew vessel with the long foredeck, is done (0892b). Twelve are left.

| Who | Files in `core/boats/ship_parts/` | Types: files in `core/boats/designs/` (id) | Lengths |
| --- | --- | --- | --- |
| **main** | `boat_fast_hull.py`, `boat_fast_house.py`, `boat_fast_gear.py` | `ctv_wheelhouse_forward_2` · `ctv_large_2` (one axe bow, bridge on top) · `pilot_boat` · `patrol_boat` · `rescue_boat` · `survey_boat` | 15 – 27 · 34 – 74 · 15 – 20 · 14 – 43 · 15 – 20 · 15 – 28 |
| **rubber** | `boat_rubber.py`, `boat_rubber_cabin.py`, `boat_lifeboats.py`, `boat_davits.py` | `rib_console_2` · `rib_cabin` · `fast_rescue_boat` · `daughter_craft` · `lifeboat_closed` · `lifeboat_free_fall` | 7 – 12 · 9 – 12 · 6 – 8.5 · 9.5 – 12.5 · 5 – 15 · 6.5 – 12 |
| **twin** | `boat_axe_twin.py`, `boat_small_waterplane.py`, `boat_landing.py` | `ctv_axe_bows_2` · `crew_small_waterplane` · `landing_craft_2` | 24 – 34 · 22 – 28 · 14 – 37 |

## Rules between us

- **Nobody edits a file that is there already.** `boat_kit.py`: no edits either; a piece of your own stays in your file. Name it so that it can move to the kit later (a function of `at`, sizes, returns `Part`s).
  A fault in the kit or the frame: say so in your report, do not mend it. `looks.py`: no new material; use what is there.
- Kinds: `ctv` for boats that carry technicians, `small` for the rest. `offered=False` on every type until the owner has seen it.
- Module ids are for ever: plain words, no numbers, no maker's name. Check first that no module and no moving part has that id.
- **Numbers from the drawing first** (pixels per metre from the length over all, checked with the beam), as metres from the transom, then code. Mix two or three real ones; never one maker's boat as it is.
- **Each type at two or three lengths, with set-ups** as the module's own choices or things: empty and at work, with and without people, seats, fender, mast, colours from the paint schemes. A longer boat gets more windows, seats, posts.
- **Limits:** Close-up ≤ 200,000, Normal ≤ 80,000, Light ≤ 8,000, Far ≤ 400 with the heaviest set-up; boats under 13 m ≤ 120,000 / 45,000 / 5,000 / 400. Say them in `whole=` and `limits=`.
- **She floats** at the weight that is said, within 10 % at every length; the hull is one closed body; the same size and the same moving parts at every level.
- No service's signs (no police, coast guard, customs, navy; no slanting coloured stripes that belong to one), no names of real boats or makers, **no cable-lay equipment in any form** (also no stern frame over the transom, no big winch or chute on deck).
  Plain words that say what she does ("PILOT", "RESCUE") are fine. No weapons and nothing to mount one on.
- **Look at pictures:** `tools/boat_pictures.py` at 900 wide, 14 samples, **one at a time** (three of us share four cores). The shots `bow side stern above grey dry_stern` fit every boat; for close-ups give `--cam`.
  Compare with the maker's photos (in the scratchpad, never in the repository), list the ten largest differences, repair; at least three rounds per type.
- `tasks/0885/SMOOTH.md`: the check is not on this branch; keep to its section "Draw it smooth" (outlines as true curves, no flats round a corner).
- Tests: `tests/test_boats_<your part>.py` after the pattern of `tests/test_boat_kit.py`: triangles, floats, closed hull, one size at all levels, every set-up made, moving parts have a node, people away when asked. Fast: the shapes made once per file.
