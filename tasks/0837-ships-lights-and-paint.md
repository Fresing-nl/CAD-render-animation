# 0837 – Ships and boats: lights that work, paint, more kinds (0837a – c)

**Started by:** owner, 22 Dec 2026 ("the same for ships, have their light work for the standard ships / boats. And different colours and paint schemes and configurations")
**Private vessel:** no. The app's own ships only: the vessel deck, the vessel at the quay (`core/ship_hull.py`) and the demo's bare ship (`demo_model/vessel.py`). No cable-lay equipment on any of them (CLAUDE.md, section 6).

| Part | Title | Starts |
| --- | --- | --- |
| **a** | Lights on the app's own ships | after 0836a and 0815 |
| **b** | Paint schemes and set-ups of the work vessel | **now** (0815 merged, 0.2.641); beside a (other files) |
| **c** | More ships and boats, drawn from real ones | after b; the kinds' numbers come from 0839c |

One green `[full run]` each, `changes/<part>.md`, pictures for the owner's OK before queueing, report, queued.

# 0837a – Lights on the ships

**Who:** worker · **Model:** Opus · effort Medium · **Area:** new `core/ship_lights.py`, `blender/surroundings.py` (the calls), the demo ship's stage, one row in Weather & time > Night lights, tour, PC check, guide

1. **Navigation lights by the rules** (COLREG 21 – 27, 30; read at the source): the state is chosen or Auto from Vessel at work: under way · at anchor · at the quay · **working and unable to give way** (red – white – red one above the other, as a ship laying cable shows). Heights and spacing from Annex I, by the ship's length.
2. **Deck:** floodlights on the house, masts and crane, the work deck lit, walkway lamps, helideck perimeter if there is one, search light, lit windows (some dark, by a seed), the glow on the water.
3. Auto from dusk, as the floodlights today; each group on its own switch.
4. Lights ride with the ship's motion; reflections on the sea at night in Cycles and EEVEE.
5. Render time of the night quay and the open sea before and after.

# 0837b – Paint and set-ups of the work vessel

**Who:** worker · **Model:** Opus · effort Medium · **Area:** `core/ship_hull.py`, `blender/outdoor_looks.py`, the panel row, tests, guide

1. **Paint:** hull, boot-top, underwater, house, deck, cranes and gear each a colour; eight ready schemes as seen offshore (red, blue, green, orange, black or white hulls with a white or cream house), and the company scheme from the brand kit with logo and an invented name. Draught marks, wear and rust from 0815 stay on any colour.
2. **Set-ups:** house forward or aft, helideck, deck crane, bulwark or rail, cargo rail, lifeboats, funnel shapes, length 40 – 160 m.
3. Choose, **Random**, change later: the same page and words as 0836g if it is there.
4. Today's ship is the start value; older projects are unchanged.

## Report 0837b (23 Dec 2026)

**What changed**
- **Row Ship** in Background & surroundings (Vessel deck, Harbour quay, Look Real): eight schemes + Company colours + Own colours, **Random** beside it, a lock for the paint and one for the set-up; the fold **Ship: paint and set-up** with every colour, name, home port, logo and the set-ups. What does not fit is left out and said there. Hidden in the Client view.
- `core/ship_setup.py` = the settings, schemes, company scheme and Random without Blender; `core/ship_hull.py` draws the set-ups; `blender/ship.py` = settings, paint (object properties read by the materials: no new build), logo, panel, Random. Saved settings `props.FRShipLook` (`scene.fresing.ship`); saved scenes and templates remember her.
- **Deck cranes drawn twice:** the owner found the first ones wrong (a thin boom, the jib a loose stick over it). Now a folded knuckle boom: pedestal, slew ring, king with cab and winch, a deep level boom, the jib under it, a boom rest. Cargo rail, bollards and containers stop at a crane's foot (`Layout.standing`, `surroundings.runs_into`).
- Tour stop `ship_setup`, PC-check line `scene.ship_setup`, function `scene.ship`, guide section + two pictures, `changes/0837b.md`, 28 tests in `tests/test_ship_setup.py`.
- Pictures: `tasks/0837/b1` – `b4*.jpg` (`tasks/0837/pictures.sh`); the owner's OK 23 Dec, on the second drawing of the cranes.

**Tested and measured (4-core web machine, small test crane, no graphics card)**
- Today's ship: all 46,608 shapes of the compared layouts equal to `main`'s; render time unchanged.
- A new paint 0.0 s (nothing is built), a new set-up 0.2 – 0.7 s (the first ship with cranes in a fresh project up to ~2 s).
- 240 combinations of ship, machine size and background: nothing on deck runs through a crane; 160: nothing outside the hull, no broken numbers.

**Merging `main`:** task 0839b had brought another `FRShip` and another `_ship_changed` into `props.py`. Git merged both names without a word; the second one silently took over (a set-up choice no longer built the ship). Mine are now `FRShipLook` / `_ship_look_changed`. `--settle` therefore names the renamed saved fields: on purpose (`--as-merged`).

**GitHub runs:** three lane runs while building (one red: a tour title 2 letters too long, and the row shown in the Client view where Random cannot work), then ONE `[full run]` on 70fcf466 (51317088270): green after one re-run of its only red job, real-app `tourui` over its 600 s box on an AMD EPYC 7763. Not from this task: its tour part takes 1.2 s of that test (measured on the web machine); the test is at its limit for every task and needs a split (0839b said so too).

**Sent back by the train (23 Dec 12:53) and queued again:** one conflict with main in `blender/outdoor_looks.py` (0800's ground colours and the ship's looks at the same lines): both kept, looks version 3. The shared lists settled by the tool. Then a second `[full run]` on c4879aba (51428787586): 170 jobs, one red: real-app `startupdate` over its 600 s box (313 – 502 s on eight other runs that day; it builds nearly the whole tour); one re-run of that job on the same code: 340 s, the run green. A test for the lead to watch or split, as `tourui`.

Queued with `--as-merged`: the check names 26 rows, all this task's own changes since the first merge – 23 settings renamed `FRShip` → `FRShipLook`, `FRSceneSettings.ship` pointing at them, the tour title shortened, `scene.ship` added to the Client view's hidden list. Compared with main: every saved field and hidden function of main is there.

**Sent back a second time (23 Dec 22:02) and queued again:** the exhibition stand (0643) stores its settings at the same places as the ship (saved scenes, templates, queue, the layout's call, guide pictures); both kept, `scene.ship` moved to order 1454 in the function list (1459 was the stand's). Third `[full run]` on dfae4936 (51453495116): green at the first try.

**Model and effort:** Opus · Medium was right for paint and set-ups; the first cranes show that drawn things need a close-up look at each part, not only pictures of the whole ship.

**Open**
- Random was run as a command and in the tests, not clicked in the real app.
- The gap round the letter I in the ship's name is a bit wide; it was so before and stays, so today's ship does not change.
- `core/ship_setup.py` and `blender/ship.py` are not yet in CLAUDE.md's section 3 (the lead's file).

# 0837c – More ships and boats, drawn from real ones

**Who:** workers, one per set · **Model:** Opus · effort High · the lead splits it once b is merged

The way of 0826 (`tasks/0826/FROM-PICTURES.md`): real ships of a class as reference (general arrangement drawings, photos, class sizes), ours a mix that nobody can name. Likely first, for the owner's work: crew transfer vessel, harbour tug, platform supply vessel, multicat, flat barge, jack-up, small work boat and RIB, coaster, pilot boat, car carrier in the distance. Each with 0837a's lights, 0837b's paint and its floating data for 0597.
