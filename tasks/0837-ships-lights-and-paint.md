# 0837 – Ships and boats: lights that work, paint, more kinds (0837a – c)

**Started by:** owner, 22 Dec 2026 ("the same for ships, have their light work for the standard ships / boats. And different colours and paint schemes and configurations")
**Private vessel:** no. The app's own ships only: the vessel deck, the vessel at the quay (`core/ship_hull.py`) and the demo's bare ship (`demo_model/vessel.py`). No cable-lay equipment on any of them (CLAUDE.md, section 6).

| Part | Title | Starts |
| --- | --- | --- |
| **a** | Lights on the app's own ships | after 0836a and 0815 |
| **b** | Paint schemes and set-ups of the work vessel | **now** (0815 merged, 0.2.641); beside a (other files) |
| **c1 – c4** | More ships and boats, drawn from real ones (split 24 Dec, table below) | c1 **now**, c2 – c4 after it |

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

# 0837c – More ships and boats, drawn from real ones (split 24 Dec, lead)

**The way of 0836** (the owner, 23 Dec, on vehicles: a task per type, several designs of each to choose from): every part works in two rounds. **Round 1, the choice sheet:** the number of designs in the table, each clearly another ship, not another colour; three cameras (bow quarter at eye height from the quay, side, from above), in grey and in one paint; a page `tasks/0837_page/<part>/index.html` with numbers, ticks and a Copy bar; then **"WAITING FOR YOU:"**. **Round 2:** the designs he took, finished. The rest does not go into the app.

| Part | Types | Designs in round 1 | Model · effort | Waits for |
| --- | --- | --- | --- | --- |
| **c1** | The frame for all, with **crew transfer vessels** and **small work boats / RIBs** | 4 + 3 | Opus · High | **now** |
| **c2** | **Harbour tugs, multicats, pilot boats** | 4 + 3 + 2 | Opus · High | c1 on `main` |
| **c3** | **Platform supply vessels, coasters** | 3 + 3 | Opus · High | c1 on `main` |
| **c4** | **Flat barges, jack-ups** (the car carrier went to 0890b on 25 Dec: a full ship, not only for the distance) | 3 + 2 | Opus · High | c1 on `main` |

> **Closed on 25 Dec 2026 with round 1 of c1.** The owner: "I want the types it shows and even more", with the same treatment as trucks, trailers and vans. It goes on as **`tasks/0892-boats-you-put-together.md`** (boats up to about 100 m) and **`tasks/0890-big-ships-you-put-together.md`**; the frame of c1 lands with 0890a, which starts from `claude/busy-thompson-jz88r7`. c1's session has nothing more to do; c2 – c4 are not started.

**Depth (owner, 25 Dec):** the rule in `tasks/0885-simple-and-detailed-vehicles.md` holds for boats and ships too, with the grey picture on every page. **Big ships are 0890.**

**Rules for every part**
1. From real ones, the way of `tasks/0826/FROM-PICTURES.md`: a general arrangement drawing first, the scale from one known size, checked on a second one. Several real ships of a class, ours a mix that nobody can name. No name, badge, line's colours or reference picture in the repository.
2. Below the water line too: hull, keel, propellers, rudders or jets. The hull is one closed body that 0839c's `Hull` can weigh.
3. Moving things are parts of their own: propellers, rudders, crane, doors, a jack-up's legs, radar.
4. Lights with their right arcs by `core/lamps.py`; the states come with 0837a.
5. Paint schemes, company scheme, draught marks, wear and Random as 0837b has them; the same words and page.
6. Three levels: at most 80,000 / 8,000 / 400 triangles; twenty ships far off cost next to nothing.
7. **No cable-lay equipment on any of them** (CLAUDE.md section 6).

---

# 0837c1 – The frame, crew transfer vessels, small boats

**Who:** worker · **Model:** Opus · effort High · **Status:** open – **can start** (0837b, 0839c merged) · **Branch:** the session's
**Area:** new package `core/boats/` (`__init__.py` = the contract; `designs/<id>.py` one file each, found by name), new `blender/boats.py`, one entry where vessels and props are picked, tests, `tasks/0837/BOAT-API.md`, tour, PC check, guide. **Not:** `core/ship_hull.py` and `ship_setup.py` beyond being read, `surroundings.py`

1. **The contract first,** on `main` early as `BOAT-API.md` (`[skip ci]`): a design = one file with id, title, type, sizes, set-ups that fit, `parts(setup, level)`, lamps, named moving parts, floating numbers (`vessel_kinds`). No list that two tasks would both edit; an id never changes. Look how 0836b's vehicles do it (`claude/gracious-archimedes-jgjw35`, `VEHICLE-API.md`) and use the same words.
2. **In the app:** put a boat on the sea at the clicked place, afloat at her own draught (0840b), moving with the waves; or let her sail a line (0839b). Another design, paint or set-up afterwards from the same place.
3. **Crew transfer vessels:** two hulls, 18 to 30 m, the fender bow that pushes on at a turbine, foredeck with a small crane or containers, wheelhouse forward or aft. **Small boats:** a RIB with console, a landing-craft type with a bow door, a steel work boat.
4. Round 1 sheet for both types in the first third of the work.

**An independent tester:** weight against draught, every set-up of every design, clicked in the real app beside another ship, saved, copied, undone.
**Done when:** the owner's picks finished, his OK on the pictures (day, dusk, in waves), one green `[full run]`, report, queued. c2 – c4 get their sections from the lead when this has landed.

### Report 0837c1 – round 1, the choice sheet (24 Dec 2026)

**State: waits for the owner's picks.** Page `tasks/0837_page/c1/index.html` (7 designs, 42 pictures); nothing is in the app yet.
Round 2 starts from the branch `claude/busy-thompson-jz88r7`.

- **Made:** `core/boats/` (the frame, the shared parts, one file per design), `blender/boats.py`, `tools/boat_sheet.py`,
  `tasks/0837/BOAT-API.md` (on `main`: 0837c2 – c4 can read it).
- **Checked against published drawings** (none kept here; scaled from the length, the other sizes read off): a 26.8 m
  twin-axe-bow boat, a 27.6 m and a 26.0 m catamaran.

  | | drawings | ours |
  | --- | --- | --- |
  | aft deck above the water | 2.0 – 2.5 m | 2.2 (25 m), 2.5 (axe bows) |
  | foredeck above the water | 2.8 – 3.5 m | 2.6 (25 m), 3.1 (axe bows) |
  | wheelhouse roof above the water | 7.2 – 8.0 m | 7.2 (25 m), 7.0 (axe bows) |

  The 30 m, 19 m, RIB, landing craft and work boat: against published main sizes only (length, beam, draught), no side view.
- **Weights from the hulls' own volume** against what the design says: 89.8 / 96, 23.6 / 24, 75.6 / 78, 147.5 / 150, 2.8 / 2.9,
  13.6 / 14, 44.2 / 44 t.
- **Near level** 25,000 – 68,000 triangles (limit 80,000). **Open:** the light level is over its 8,000 for the four crew
  boats (11,400 – 21,200) and the work boat (12,500): cut in round 2.
- **GitHub run 51652969736 (full):** red for one reason, three new saved keys missing in `fields.json`; marked now (its test file
  passes here, 18 tests). Everything else in it was green. No tests of the boats' own yet: round 2, with the independent tester.
