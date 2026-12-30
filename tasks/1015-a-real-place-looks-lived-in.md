# 1015 – A real place looks lived in

**Started by:** lead, 30 Dec 2026, 14:4x (the owner, today: "World gen is also a priority"). From 0863c's own list of what still looks wrong on its pictures.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | Bridges, quays, fences and gardens | Opus · Medium | – (from 0863c's finished branch) |
| **b** | Fronts of houses: windows, doors, chimneys | Opus · High | 0820c and 0863f on `main` (same buildings) |

# 1015a – Bridges, quays, fences and gardens

**Who:** worker · **Status:** open – can start · **Branch:** the session's
**Area:** new `core/place_extras.py` and its tests; one call each in `core/place_fit.py` and `blender/make_place.py`; the reader's lines for fences (`core/mapdata.py`, adds only); guide, tour stop. **Not:** `core/road_decks.py`, `roads.py`, `area_pieces.py` beyond a fault found; the far land (0863d), roofs and ground (0863f), rails (0904g, 0906b)

**Starts from 0863c's finished branch** `claude/exciting-shannon-ssw60e` (green, queued): merge it in first when it is not on `main` yet. Queue only when it **is** on `main`.

Everything exists already and is only not used by a real place: bridges since 0629e (`tasks/0629/ROADS-API.md`), quay walls with bollards, fenders and ladders, and fences with gates since 0860g (`tasks/0860/AREA-API.md`), plants (0818).

1. **Bridges:** `Place.bridges` becomes real decks with piers and railings, joined to their streets at both ends. The free height below by what passes under it. Several beside each other stay apart; one that cannot be built stays a gap and is named. No pier in a street, in water that ships use, or in a railway's way.
2. **Tunnels:** the street goes down between walls and ends at a dark mouth, or stays a gap and is named. The simplest that looks right.
3. **Quays:** where the map says quay or pier, or a harbour's water meets paving, the quay of 0860g with its bollards, fenders and ladders. Otherwise today's bank.
4. **Fences, walls, hedges** of the map at their places, with a gate where a street or path goes through.
5. **Gardens:** behind houses that stand in a row or alone in a village, a lawn, a hedge or low fence, a path to the door, now and then a shed. A guess, and said so. Switched off with one tick; none in an industrial area or a harbour.
6. All of it are ordinary pieces that can be changed or deleted one by one. Make again and "what you changed" know them.
7. **Found by 1011c, mend it here:** a rapid or waterfall the user added is thrown away when the place is made again, and nothing warns (`make_place._stamp` does not know `maker_falls`' choices). It is named like the other things that would go. A test that fails before.
8. 1 km² of town at most 1.3 x the time and memory of 0863c's table.

**Done when:** all points, each with a test · an independent tester with 0863a's ten nasty maps and 20 invented ones by chance: nothing stands in a street · **pictures for the owner's OK** ("WAITING FOR YOU:"): 0863c's village and harbour again, the same cameras, before beside after (`tasks/OWNER-PAGES.md`) · one `[full run]`, report, queue.

## Design (1015a)

- `core/extra_pieces.py`: the new pieces as terrain stamps (bridge, also a jetty on piles; tunnel mouth; hedge / wall / wooden fence;
  garden) and their shapes. The quay and the metal fences are 0860g's own pieces.
- `core/place_extras.py`: `build(t, place, gardens)` after the crossings, before the plants: tunnels, bridges, quays, jetties, fences,
  gardens – each kept clear of what stands already. What cannot be built is named with its reason.
- **An own bridge piece instead of 0629e's decks:** those carry a street of the user's over a street of his; the map's bridges end on
  streets that are drawn already, at given heights, over water or rails, and need a pier plan. `road_decks.py` stays as it was.
- `blender/maker_extras.py`, `ops_extras.py`, `ui_extras.py`: one object per piece, picked, changed or removed one by one.

## Report (1015a)

**Chat / date:** Claude Code on the web, 30 Dec 2026, Opus · Medium.

**What changed:** points 1–7 as asked. Files outside the area, each with one or two lines so that the new pieces are known there:
`ground_cut.py`, `ground_drag.py`, `lifting_around.py`, `web3d_around.py`, `terrain.py`, `real_place.py`, `real_roads.py`,
`ui_real_place.py`.

**Tested and measured** (web machine, 4 cores, no graphics card):
- 1 km² of dense town, 1,150 buildings, both runs side by side, with every check in: 58.2 s and 3.60 GB without, 70.6 s and 3.78 GB
  with the gardens = 1.21 x the time, 1.05 x the memory (allowed 1.3).
- Independent tester (a subagent that did not write the code): the ten nasty maps, 20 maps by chance, 34 worst cases, two more. First
  run: 25 of 66 faulty (quays that dug the other bank away, gates shut across a street, fences through gardens …); now 0 of 66.
- Then 150 more maps by chance: 3 still have a fault: a footbridge's railing in the bend of its own path, a yard lane with some ground
  over it (no piece near), and one of two bridges whose streets lie only 1 m apart (its end reads as a step). Not mended.
- The tests of the area: 235 passed.

**Subagents:** one, the independent tester. **Model and effort:** right; the geometry of the bridges and quays was at its upper end.

**Open points / follow-up tasks:**
- Railway bridges and tunnels are named as left open.
- Harbour picture: a heap of sand at one end of a quay, where the invented ground makes a step of 4 m.
- Two streets that meet at different heights right at a bridge's end (the map reader's): the bridge stays open and is named.

# 1015b – Fronts of houses (when 0820c and 0863f are on `main`)

Windows, doors, sills, gutters, chimneys and house numbers on the plain buildings of a place, by kind, age and country, from a number so that it stays the same. Near: real depth; far: a picture. Ten looks for the owner to pick from first. The lead completes this brief when it can start.

# 1015e – Who lives here: the placing

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1015e-who-lives-here`, from 1015a's finished branch `claude/wizardly-hamilton-edl371` · **Area:** new `core/garden_life.py`, `core/garden_life_rules.json`, new `core/yard_life.py`, tests, `tasks/1015/LIFE-API.md`. **Core only,** no Blender. 1015p runs beside you and fills `tasks/1015/REF-things.md` on `main`: build on your own first numbers, marked guess, and take its ways, rules and shares over before you finish; the files of others get one line each at the very end, when 1015a and 1015c are on `main`

1. **Every household is somebody:** from house, plot, country and number: who (p's eight ways and their mixes), how tidy (0 to 1), how much money, how old the garden; neighbours differ, one street has its own spread. One slider for the whole place: Tidy · Usual · Messy, one for how much stands there.
2. **The garden is laid out** from its real outline: terrace at the back door, path to the gate, lawn, beds along the fence, shed in a far corner or at the side, drive and garage at the street. No garden in the shape of another one beside it.
3. **Sheds and garages:** where the map or a register has one, that one, with its true outline and turned as it is; else by share. Garages at a drive that leads to a street.
4. **Things by p's rules** (next to what, how far, how turned): bikes lean on something, toys lie where children were, chairs stand round their table, worn grass under a swing. Things may touch, never stand in each other, never block door, gate or path; round things roll to the low side.
5. **Quays and yards** (`yard_life.py`) the same way by kind of work: rows with aisles a forklift can drive, heaps against walls, a place where things have been forgotten; swept ways and the crane's rails stay free.
6. It hands over plain data (thing by 1015c's and d's names, place, turn, size, wear, number, why, `sure` or `guess`); a name that is not there yet gets the nearest one and stands on the list "wanted".
7. Same number, same garden; what the user moved or deleted stays so when the place is made again. 1,000 gardens in under 5 s.
**An independent tester** with 0863a's nasty maps and plots of 20 m² to 5,000 m². **A drawn sheet from above** (lines, no Blender): 40 gardens of one street, and three yards: a person must be able to say who lives where.
When it is done: report, "READY FOR THE LEAD: 1015e".

## Design (1015e)

- One caller per plot. `core/garden_life.py` owns the shared footprint checks, deterministic household, garden and handover. `core/garden_life_rules.json` holds the editable guesses. `core/yard_life.py` lays out working yards. No saved fields or Blender changes.
- The builder owns those files, the sheet, API note and garden and yard tests. The independent tester owns only `tests/test_life_break.py`, checking nasty maps and plots from 20 to 5,000 m² against the public contract in [LIFE-API](1015/LIFE-API.md).

## Report (1015e)

30 Dec 2026 · second AI · `task/1015e-who-lives-here` from 1015a at `eda81465c`. Requested model and effort were GPT-6.3 Astra · High. The session identifies itself as GPT-6 Codex and does not expose the exact picker label or effort. High was appropriate for the geometry and independent checks.

- [Plan sheet](1015/life.svg) · [API, inputs and repeat commands](1015/LIFE-API.md). All ten 1015p patterns appear on the same invented street. The three yards handle containers, steel and bulk. The core accepts place-wide order and amount, keeps registered outlines, reserves routes and replays edits supplied by the caller. The shares and dimensions are picture estimates.
- On the Linux cloud machine (4 CPU quota, AMD EPYC 9V74), 51 new tests and 34 existing 1015a tests passed. I also ran those four test files in a separate copy of 1015a at `3d2ca86dc` with 1015e added. All 90 tests passed there, including five added by 1015a.
- The speed check kept 1,000 plans in memory, 12 m wide by 16–18 m deep, angled routes, shared street, supplied frontage, usual amount. Offline 13,912 objects in 2.85 s. With 1015c's catalogue 13,644 objects in 4.09 s. A separate rectangular test with that catalogue took 11.52 s before caching and 3.94 s after. No rendering included.
- One independent tester wrote 16 tests, including a house in each of 0863a's ten nasty maps, notched plots from 20 to 5,000 m² and a diagonal crane rail. Its extra probes found a gate over a real shed, disconnected paving, collisions with 1015a roofs, a sideways garage, lost swing clearance and missing chairs after moves, balls inside trampoline clearance and widely separated bins. Corrected on this branch. In a separate stress check the builder found a ball corner past a sloping edge, changed the tolerance to a distance and checked 15,591 objects on 1,000 rotated plots. No other agents or merged work.
- Final [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52825940467) on `77342f994`. Eight tests failed in five suites. All eight test names and errors match the [1015a base run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52779860322) after ignoring a memory address. They cover the tour label, unit fields and tooltips, the guide image size, guide search and app search. The [lead assigned these to 1015a](https://github.com/Fresing-nl/CAD-render-animation/blob/main/tasks/answers/2026-12-30.md#1015a--before-it-lands). No new failures.
- Four requests including three superseded before a verdict after local failures with 1015d substitutions, rotated corners and the 1015c speed target. Stage pushes also started lane runs.
- Live checks on separate catalogue branches. All 14 work types against 1015d (through `2bdf1c2d7`), each on a 1 ha yard. Fixed wrong spelling matches and empty rows with fixed-size substitutes. Checked 570 objects on 40 plots against 1015c (`1cc11d982`, catalogue unchanged at `6a6d0c7df`). **Before bringing c and d together**, resolve their duplicate `hose_reel` ID. It stops the combined catalogue loading. Reproduction in LIFE-API.
- The app call waits for 1015a and 1015c on main as specified. No Blender, saved-project, shared app files, guide or release changes. The caller supplies permitted, projected records and keeps edits. No imagery recognition or network lookup.
- Pushed only this branch. The lead owns the queue. When combining with main, keep main's newer 1015 brief and the 1015a and 1015e reports.
