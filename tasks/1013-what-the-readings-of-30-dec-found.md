# 1013 – What the readings of 30 December found (1007a, 1007c)

**Started by:** lead, 30 Dec 2026, 05:0x · **Builds:** second AI, `tasks/SECOND-AI.md`, "Building" · one `[full run]` each, at the end; "READY FOR THE LEAD: NNNN".
**Read:** your part here and its finding in `tasks/1007/a/REVIEW-2nd.md` or `tasks/1007/c/REVIEW-2nd.md`, which has the steps to repeat it. First repeat it, then mend it; a test that is red before.
**Looked up in the code by the lead:** a **1**, b, e and g **1** are right as described. The others are taken from the reading.

| Part | What | Model | Starts |
| --- | --- | --- | --- |
| **a** | Lifting at sea: two ways to a wrong green | GPT-6.3 Astra · High | after 0982 and 0999a on `main` (same files) |
| **b** | A gas carrier that would not stand upright is accepted | GPT-6.3 Astra · High | **now** |
| **c** | Ore is drawn high and counted low | GPT-6.3 Astra · Medium | after 0892b and 0890e3 (`ship_space.py`) |
| **d** | Wash keeps its old cross-current | GPT-6.3 Astra · Medium | after 0843b and 0838d (`vessel_work.py`) |
| **e** | One customer's file names travel in another customer's project | GPT-6.3 Astra · High | after 1000h, 0987b, 1006e (`queue.py`, `handlers.py`) |
| **f** | The render server gets only what the picture uses | GPT-6.3 Astra · High | after 0990b (`server/`) |
| **g** | Left-over files and logs that name a customer | GPT-6.3 Astra · Medium | **now** |

# 1013a – Lifting at sea

**Files:** `blender/lifting_ship_rows.py`, `core/lifting_ship_path.py`, their tests. **Branch:** `task/1013a-no-wrong-green-at-sea`
1. **Waves of 1.03 m are read in the chart for 1.0 m** (1007a 1): `SAME_SEA` = 5 cm counts as equal also where the next column carries less, so 103 % reads 74 %, green, and the same sheet says both. The rule of `tasks/0858/SHIP-API.md` holds: the next higher column, always. A height typed as the chart's own stays that column. The sheet names the wave height it used, with two decimals.
2. **The worst moment can lie between the ones looked at** (1007a 2): over 3,000 poses only the neighbourhood of the three worst is filled in, and a chart's step can start elsewhere. Look at every pose where a chart row or a limit changes, or show "not checked"; never green when not everything was looked at. Say what it costs in time for a film of 5 minutes.
3. **The sheet adds the hook block again** in "How it came about" when the chart includes it (1007a 4).
**Done when** also: 300 random lifts at sea, green only where a full look at every pose with your own sum says so.

# 1013b – A gas carrier's round tanks

**Files:** `core/boats/ship_goods.py`, `core/boats/ship_parts/cargo_tanks.py`, `tests/test_ship_goods.py`. **Not:** `ship_space.py` (0890e3 runs there). **Branch:** `task/1013b-round-tanks`
`Cargo.share` lowers the middle of weight in a round tank as if it were a box. The lead's own sum for the reading's ship: tank radius 22.6 m, 80 % full, middle at **19.02 m** over its bottom, the app says 18.04. The ship then has +0.42 m of stability on paper where it is about -0.26, under the app's own limit of 0.15, and nothing is said.
1. The right middle for a ball at every filling, empty to full; the same question for every other shape that is no box (lying cylinders, tanks with sloping sides, holds with hoppers): list them, mend what is wrong.
2. Which ready-made ships change their figures? A table before and after. One that falls under the limit is mended in its ballast or its cargo, not in the limit, and named in the report.
**Done when** also: against 200,000 thin slices, within 1 mm, at 20 fillings.

# 1013c – Ore as it is counted

`core/boats/ship_space.py`, `ship_parts/cargo_hatches.py`: the sum fills the hold to 5.1 m under the water line, the picture shows a heap near the hatch, 5.5 m higher (1007a 5). Draw what is counted; the sea stays out of the open hold. **The look changes: two pictures for the owner's OK before it is queued.**

# 1013d – The wash forgets an old current

`blender/vessel_work.py`, `tests/test_wash_app.py` (1007a 6): current set to 0 after Build, and the foam goes on sliding sideways. Clear a curve that became constant. Every other setting of the vessel's work the same way: change it after Build, compare with a fresh Build, also after saving and opening.

# 1013e – One customer's names in another's project

**Files:** `blender/queue.py`, `blender/handlers.py`, one field in `props.py`; tests. **It holds the owner's work:** no waiting job is lost, whatever happens. **Branch:** `task/1013e-queue-stays-on-the-pc`
Opening or saving any project writes the whole PC queue into it: path, shot and camera of **every** customer's jobs (1007c, first finding). The panel shows the PC queue as today, and nothing of another project is in a file: Save, Save as, Save copy, backups, the render copy, the copy for the server, a project sent to a colleague.
1. The way that asks least: the list is drawn from the PC's queue and never saved. Look what else reads the saved list (a project moved to another PC, an older version, the queue switched to "this project only").
2. **Projects saved before:** foreign rows go at the next save; say it once in What's new.
**Done when** also: two projects with made-up names, every function that writes a file, every file searched for the other's names: none.

# 1013f – The server gets what it needs

`blender/server_link.py`, `server/sender.py`, `docs/COMPANY-USE.md`: a logo of a switched-off print base went to the server (1007c, second finding), because every file field is taken along. Only files **this** job reads; the list is shown before sending, with sizes. Better one file too many with its name on the list than a render that fails for a missing one: tests for every kind of file a render uses.

# 1013g – Left-over files and logs

**Files:** `blender/material_picker.py`, `material_picture_runner.py`, `blender/last_picture.py`, `docs/COMPANY-USE.md` and `fresing_render/licenses/COMPANY-USE.md` (kept the same), in `docs/guide/190-troubleshooting.md` only the paragraph on the picture log (1005 has the rest). **Branch:** `task/1013g-left-over-files`
1. A material picture that fails leaves its folder with the customer's names in the temp folder. It goes, a short reason without paths stays.
2. **Help for support without other customers in it:** a button or menu line that copies the part of the log of the last picture, with folder, user and project names replaced, and shows it before it is copied. The guide says to send that.
3. The company page: the network table as 1007c found it (both probes, pack check, links, shared folders, loopback, resume), rows numbered once.

# Later, brief by the lead

After 1010, 1000a, 1006j and 1006e: names of left-out parts in the print folder · names of exploded views in the 3D page · "Clear import cache" counts what is really gone · remembered words and test pictures · redirects of libraries · **"Delete this customer from this PC"** (the owner says first whether he wants it).

---

## Reports

### 1013a – Lifting at sea · 30 Dec 2026

`task/1013a-no-wrong-green-at-sea` from main `81467f07e`, with 0999a and 0982 at `6760b4199`. Code and tests at `54c3b3f56`. The lead queues it. No change to the multi-crane files.

Repeated 1007a findings 1, 2 and 4 before the fixes.

- **Wave height.** Calm with the 0.90 t box gave green at 74% on 1.00 m. The scene has 1.027638 m. With 1.03 m entered, both rows in the exported PDF now give red at 103% on 1.00 t. The sheet shows Hs 1.03 m and the 1.50 m column. The higher of the scene and the entry counts. Only a chart height stored as the same Blender float counts as an exact entry. If rounding in Crane use crosses a step, it cannot stay green.
- **Every frame.** In the 3,001-pose example the old search picked frame 901 at 71.7%. Frame 1501 reaches 14.00010 m and takes 8.60 t against 8.00 t, red at 107.5%. All six rows now check every pose in batches of up to 600. Rounding no longer combines tips 0.2 mm apart or different boom and tilt rows. If a batch comes back with a pose or row missing, the check stops and the rows go grey. Cancel leaves the unfinished rows grey. Saved sea checks from before the fix ask to be run again.
- **Hook block.** With the block included in the chart the printed sum now gives 0.90 t load plus 0.03 t rigging, amber at 93%. The 0.10 t block still counts for lifting off. Also checked the still-water fallback and charts with different block rules on the same lift.

**Independent chart checks.** The committed test reads the next wave column and radius and adds the masses at every pose of 300 seeded lifts. A second local run used 300 more lifts of 3,001 to 3,400 poses each, seed 3071013, a heaving deck, two boom charts, a single change of boom and heights up to and beyond the last column. All 959,131 poses counted. The worst uses and colours matched, 165 green, 70 amber, 65 red. These are chart tests with short sea samples. The separate motion tests compare the six rows with individual pose calculations.

**Five minutes at 25 fps.** On the Linux Cloud machine (AMD EPYC 9V74, four-core quota, one OpenBLAS thread, no other local tests running), `SP.run(SP.worst(...))` took 37.6 s before for 3,020 poses and 81.1 s after for all 7,500, an extra 43.4 s. Same public CV-95 Calm motion, 0.04 s steps, ten minutes to settle and ten counted, active winch, `way(7500, hs=1.03)` from the path test. This measures the six rows only, excluding building the film, clearance and PDF export. All six worst frames agreed on that smooth path.

**Checks.** Linux, Python 3.13, Blender 5.2.3 LTS as a module. All 300 tests in the six `tests/test_lifting_ship*.py` files passed together on the final code. Guide built and checked, precheck passed. No physical lift or local Windows test. The task table specifies GPT-6.3 Astra · High. High was appropriate for the chart boundaries and independent checks. The session identifies itself as GPT-6 Codex and does not expose a more precise model or effort setting.

**GitHub.** One explicit [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52805626730) on `54c3b3f56`, green on attempt 2. On attempt 1 all six jobs containing ship tests passed. Job 44 passed pytest but ran out of its 19 minutes during the packaged self-test. On retry it passed in 16.7 minutes and the verdict passed. The first stage push had also triggered a broad run (52803308670), superseded by the final push.
