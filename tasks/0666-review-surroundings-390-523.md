# 0666 – Independent review: the surroundings and looks merges 0.2.390 – 0.2.523 (findings only)

**Who:** worker · **Status:** done – findings (14 Dec) · **Branch:** `task/0666-review-surroundings-390-523`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0666-review-surroundings-390-523.md`, `tasks/0666/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

Do it the way **0551** did (read `tasks/0551-review-378-389.md` "Do", "How" and its report's grouping): per merge
read its task file's report and its diff (`git log --merges` / the version commits in `CHANGELOG.md`), then hunt for:
wrong results, the big-model rule broken (an action touching all parts – CLAUDE.md, owner 1 Dec), old projects (open
a project saved before the merge – CLAUDE.md section 6), Client view leaks, undo (Ctrl+Z after each new operator – the
0565 crash), errors in words / tooltips / guide, missing PC-check / tour / function-list entries, saved fields not in
`fields.json`, Windows-only paths. **Prove each finding** with a pytest, a real-app script or a minimal repro on the web
machine; unproven ones are listed as "suspected". Independent helper agents (CLAUDE.md "Subagents"), at most 3 at once,
one area each. Group the findings into **fix rows by file set** (the 0551 lesson: one row per file set, each naming what
it waits for), and check first whether a later merge already fixed a finding.

**This review's merges:** every version in `CHANGELOG.md` 0.2.390 – 0.2.523 whose task is in the surroundings, looks,
backgrounds, sea or vessel lanes (e.g. 0617, 0618, 0619, 0620a–e, 0621a–e, 0622a–d, 0627a–b, 0637, 0578, 0404, 0405,
0554, 0403, 0350c) – list them first in `tasks/0666/merges.md`. Extra checks: render cost per look vs the agreed ≤ 1.3 ×
(0344 pick), rebuild in place keeps the user's edits, a workshop drawn round a 100k ship model stays responsive.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0666/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0666/`
- [x] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 13–14 Dec 2026 (branch `claude/cad-render-task-0666-p1cn78`). Findings
only: nothing in the app changed. Three reviewer subagents that wrote none of the code (A: workshop maker 0618, 0619,
0620a–e, 0617 · B: doors 0622a–d, looks 0621a–e, halls 0637 · C: sea 0350c, 0404, 0554, 0405, 0578, vessel 0403, ground
0627a–b); the worker did the shared checks (function list, PC check, tour, guide, `fields.json`, the Client view list)
and the workshop round a 100k-object model, and re-ran one proof of each reviewer (C `c5`, A `client_view_page_fields`,
B `p9`: same output). All three stopped once at the usage limit and finished after it reset (14 Dec, 08:00 UTC). Everything was measured on the 4-core web machine, Blender 5.2.3 as a Python module unless "real
Blender" is said; while the reviewers ran side by side the machine was loaded (load 7–8), so every time is on the high
side. Merges reviewed: `tasks/0666/merges.md`. Findings per merge with file:line, input and proof: `tasks/0666/findings_A.md`,
`findings_B.md`, `findings_C.md`; scripts and what they printed: `tasks/0666/proofs/{A,B,C,W}/README.md`.

### In short

1. **Removing a door is slow on a big model.** Each door joint taken out updates the whole scene, sometimes twice.
   Removing one door took 3 s with 25,000 other objects and 13 s with 100,000; Remove the workshop took 10–20 s at 25,000.
2. **The Client view does not lock the workshop page:** typing eaves, a corner or Detail still changes a locked project
   (the 0551 leak again).
3. **The user's own work is undone without a word:** a material put on a workshop wall is gone after the next corner
   move; "Rebuild all" does not put back a wall moved by hand; a Shift+D copy never follows; a door's Kind change renames
   its joint, so an animation step on it breaks.
4. **Doors:** never made in a second Blender scene; Weather (New / Used / Old) skips them; a sliding gate the check
   passes runs 0.3 m into the corner wall; a door at 180° goes through its own wall.
5. **The sea:** changing the ocean type got 6–7 x slower in 0.2.479 (9–11 s, 17–22 s on a 25k project). The hull foam
   keeps an old outline after a part moves. "Make the fine sea" sticks until a restart if another project is opened
   while it runs. A camera ~700 m away sees the vessel on flat water; above ~145 m a thin grey band shows at the horizon.
6. **Removing the terrain leaves the machine standing on nothing** (the floor stays off).
7. **Looks cost:** all workshop looks together render at 1.20–1.23 x the plain look on an idle machine – inside the
   agreed 1.3 x, with little room left. The Used hall floor is 1.38 x in a close floor shot (0637's own number); no OK
   for that is on record.
8. **Fine:** rebuilding in place matched a fresh build after 650 random changes; 22 odd inputs gave no error; every new
   function has its list entry, PC-check line, tour stop and guide anchor; `fields.json` is complete; no traceback found.

**Counted: 39 findings** (A 14, B 13, C 12), **30 proven** by a script, the rest from reading or a task's own report.
By kind: 16 wrong result, 9 slow, 9 words / cosmetic, 1 Client view, 1 undo (suspected), 2 tests that miss the fault,
1 missing entry. No crash. None was fixed by a later merge (each was run or read on `main` of 13–14 Dec).

### The findings, grouped (details and proofs in `findings_A/B/C.md`)

Severity: **W** wrong result · **S** slow · **L** Client view · **U** undo · **K** words / cosmetic · **T** test that
misses it · **M** missing entry. "P" = proven by a script, "R" = reading.

**Doors (0622a–d) – `maker_doors.py`, `maker_doors_motion.py`, `core/workshop_doors.py`, `joints.py` (remove path)**
- S P · removing a door: `maker_doors.remove` → `joints.remove` per joint → `refresh_couplings` → a whole-scene update
  each, plus the change's own: 2 relations updates per door (3 for a double door, R). 100k: add a door 8 s, remove 12.7 s
  (W); 25k: remove 2.9 s, double door → window 5.9 s, Remove the workshop 9.9–20.5 s (A 11). `refresh_couplings` also
  rewrites every joint's driver in the project.
- W P · a Kind / gate-style change renames the door's joint; only "Open the doors" follows – an animation step, a
  coupling or a CNC axis naming it is left behind (B 0622c-1). The guide says the name is kept (B 0622b-2).
- W P · doors in a second Blender scene: 0 of 7 made (collection by name, B 0622a-1).
- W P (before the baseline) · a workshop from 0.2.464–0.2.484 loses 5 of 7 doors at the first change (B 0622a-4).
- W P · a sliding gate passed by `problems()` runs 0.30 m (its rail 0.35 m) past the corner wall's face (B 0622a-2).
- W P · a swing of 180° (allowed) puts the leaf 90 mm deep into its wall over 0.84 m (B 0622a-3); tooltip "30° to 180°".
- K P · Hinges tooltip "seen from inside the room" is wrong with Other side ticked (B 0622b-1).
- T R · no big-scene test adds / removes a door, sets Detail or removes the workshop (A 13).

**Workshop page and scene (0620a–e) – `maker_workshop.py`, `ops_maker_workshop.py`, `props.py` (`_ws_*` setters),
`ui_maker.py`, `lock.py` / `maker_window.py`**
- L P · with the Client view's lock on the page's fields change the project (eaves, corner X, Detail, plan Fade); nothing
  closes the maker window when the Client view turns on (R) (A 10).
- W P · a material the user put on a workshop part is on 0 faces after an unrelated change (A 7).
- W P · Rebuild all keeps a hand-moved object's transform although its tooltip says it repairs hand changes (A 8).
- W P · a Shift+D copy of a workshop part keeps the tag and never follows a change (A 9).
- U R (suspected) · a live corner drag ended with Esc puts the walls back without an undo step (A 12; needs the real
  app's Ctrl+Z to settle).

**Floor plan and DXF (0619) – `core/dxf_read.py`, `maker_plan.py`, `ops_maker_plan.py`, `props.py` (plan fields)**
- S P · a 363-byte DXF (blocks in arrays in arrays) made 39.7 M lines in 25 s on the main thread: no cap on the total (A 3).
- W P · typed plan X / Y / Turn move the plan but not the walls on it (A 6; 0620b's own open point).
- S P · plan Fade / X / Y / Turn / Scale are `update=` fields: 142 ms a step at 25k vs a 56 ms floor (A 5).
- S P · Set the scale reads the whole packed DXF at every mouse move: 73 ms with 100,000 lines (A 4).

**Workshop core (0618) – `core/workshop.py`**
- K P · an unknown column section ("HEB 300", "IPE 300") is drawn as HEA without a problem line (A 1).
- K R · a roof-light width wider than the slope is narrowed silently, the field keeps the typed number (A 2).

**Workshop looks (0621a–e) – `maker_looks.py` / 0621f's `ui_maker_looks.py`, `core/floor_wear.py`,
`maker_looks_floors.py`**
- W P · Weather (New / Used / Old) re-dresses the workshop's parts but not the doors (B 0621a-1); 0621f's new Weather
  button has the same gap; the weather test looks only at the parts (T, B 0621a-2).
- W P · the truck aisle's wear runs through the room's middle, where Place the machine puts the machine (traffic 0.66 vs
  room mean 0.15; the picture effect not rendered) (B 0621e-2).
- note · each family met ≤ 1.3 x with the others still stubs; together they are 1.20–1.23 x idle (Measurements).

**Halls (0637) – `blender/surroundings.py` (hall part), guide `030-surroundings.md`**
- S P · Floor Used / Clean rebuilds the whole hall and walks every object (`_model_box`): 3.3–3.7 s at 25k vs 0.13 s
  without; the guide says "under a second" (K) (B 0637-1, -2).

**Sea and vessel (0404, 0554, 0405, 0403) – `blender/surroundings.py` (sea part), `core/sea.py`,
`core/surroundings.py`, `vessel_work.py`, `ops_sea.py`, `sea_detail.py`, `core/functions/scene.py`**
- S P · an ocean-type change between a type with a current and one without rebuilds the whole water material (~1,840
  nodes): North Sea → Baltic 1.5 s up to 0.2.462, 10.8 s since 0.2.479, 17–22 s at 25k (C 1).
- W P · the kept waterline's key misses a part moved inside a model and a model hidden: the foam / wake keep the old
  outline, even after a full sea rebuild (C 6).
- W P (real Blender) · opening another project while "Make the fine sea" runs leaves it "running": Make greyed, Cancel
  does nothing until a restart (C 9).
- W P · the waves are drawn round the camera: a camera ≥ ~700 m from a 60 m vessel sees it on flat water while it still
  heaves (C 3).
- W P · the 20 km sea ends short of the horizon above ~145 m: a grey band 0.27° at 240 m (C 4).
- S P · Hs / Tp typed at 25k: 2.1–2.5 s (0554 reported 1.15–1.9 s) (C 7).
- M R · `scene.sea_more` still names Hs inside the More fold (C 8).
- K R · far rings re-sample in 0.5 m steps on a moving camera (C 5); a "Save as" copy shares the fine-sea folder (C 10);
  0403 turns an old +x-bow project's sea by 180° once (C 2 – an old project changing its look by itself).

**Ground (0627b) – `maker_terrain.py`**
- W P · Remove terrain leaves the floor off and the background as sky; only Ctrl+Z restores them (C 11).
- S (0627b's own number) · a brush dab ≈ 200 ms at 25k (C 12).

**Overhead crane (0617)** – S R, small: `workshop_crane.make` walks `scene.objects` twice (A 14).

### Measurements

The workshop beside a big model (worker, `proofs/W/big_scene_workshop.py`, plain one-triangle objects standing in for
the ship, one view-layer update after each change; machine loaded):

| One click on the Workshop page | 25,000 objects | 100,000 objects |
| --- | --- | --- |
| Move a corner / type a room value | 0.40–0.43 s | 1.4–1.7 s |
| Add a column (first one) | 1.6 s | 7.4 s |
| Add a door | 1.9–2.0 s | 7.8–8.2 s |
| **Remove a door** | **3.1–3.3 s** | **12.7–13.0 s** |
| Detail Shell ↔ Full | 2.2–2.4 s | 8.5–9.8 s |
| Lead slider step, doors moving | 0.07–0.10 s | 0.31–0.36 s |

Blender's own floors at 100k on that run: an update after one mesh edit 0.96 s, after one object added or removed
6.6–6.7 s. So a corner move is the floor plus 0.1 s of the app's work (fine); adding a door is one floor (fine);
removing a door is two (the finding). The responsiveness asked for holds for drawing and moving walls; adding or taking
out objects costs Blender's floor, which at 100k is ~7 s a click.

Render cost per look (reviewer B, `proofs/B/p2_render_cost.py`, Cycles on the processor, 480 × 270, 32 samples, CPU
seconds, middle of 3, plain and looks alternating): idle machine – hall corner **1.23 x**, hall inside **1.20 x**, metal
shed corner **1.23 x**; loaded machine 1.28–1.32 x. Within 1.3 x (0344). 0637's Used hall floor: 1.38 x close up, 1.29 x
at 1080p Final (its report).

Other numbers in `findings_A/B/C.md` "Measurements".

### Choices for the owner

1. **Client view and the Surroundings maker:** ★ **close the maker window when the Client view turns on, and lock its
   fields** – a customer has no reason to build a workshop; the alternative (window open, read-only) keeps a page that
   does nothing.
2. **A material you put on a workshop wall by hand:** ★ **keep it through every later change** – a project must never
   change its look by itself; the alternative is "the workshop's looks decide" and a note that hand materials go.
3. **The sea seen from far away (long-lens shots):** ★ **draw the waves round the vessel as well as round the camera** –
   a ship rocking on flat water looks wrong in exactly the shots used for a brochure; the cost is a second patch of
   rings.
4. **The Used hall floor at 1.38 x in a close floor shot:** ★ **accept it (mark it approved slower)** – it is 1.29 x at
   1080p Final, and close shots of only the floor are rare.

### For the lead

Proposed fix rows (number left blank), one owner per file set; what each waits for. 0585g holds `props.py`
(`BLOCK_KINDS`), `animation.py`, `ui_motion.py`, `ops_motion.py`; 0621f holds the new `ui_maker_looks.py`, the calls in
`ui_maker_workshop.py`, its function entries, the workshop tour set and PC-check line.

| Title | Files owned | Waits for | Model · effort |
| --- | --- | --- | --- |
| **Doors right and fast** – one joint batch round door removal (no `refresh_couplings` update per joint), keep a door's joint name through a remake, per-scene doors collection, make a missing door for a claimed opening, gate room check, swing cap; a big-scene test that adds / removes doors and removes the workshop at 25k | `blender/maker_doors.py`, `blender/maker_doors_motion.py`, `core/workshop_doors.py`, `blender/joints.py` (remove path only), `tests/test_maker_doors*.py` | – (a full run: `joints.py`) | Opus · High |
| **Workshop page keeps your work and the lock** – the page's fields refused under the Client view's lock and the maker window closed when it turns on; a user's material kept through a change; Rebuild all puts the transform back; a Shift+D copy dropped or untagged; Esc after a drag pushes a step if parts came or went (prove in the real app first) | `blender/maker_workshop.py`, `blender/ops_maker_workshop.py`, `blender/ui_maker.py`, `blender/maker_window.py`, `blender/lock.py`, `blender/props.py` (`_ws_*` setters) | 0585g (`props.py`); after the doors row if it touches `_hooks_after` | Opus · Medium |
| **Floor plan: safe DXF, plan fields fast and followed** – a cap on the total lines in words (e.g. 2 M); typed X / Y / Turn / Scale follow the walls (`follow_plan`); plan fields as get / set; Set the scale's snap kept per plan | `core/dxf_read.py`, `blender/maker_plan.py`, `blender/ops_maker_plan.py`, `blender/props.py` (plan fields) | 0585g (`props.py`) – the DXF cap can go first alone | Opus · Medium |
| **Sea: type change in place, foam outline fresh, far camera** – the wake's drift nodes always built (a current of 0 does nothing); the waterline key also notices parts moved / hidden inside a model; waves round the vessel too (owner's Q3); the sea mesh reaching the horizon above 145 m; then the hall's Floor Used / Clean swapped in place without `_model_box` | `blender/surroundings.py`, `core/sea.py`, `core/surroundings.py`, `blender/vessel_work.py` | owner's Q3 | Opus · High |
| **Fine sea and terrain: small fixes** – the fine-sea job reset on a project open (`cancel()` + `load_pre`), its folder per saved file; Remove terrain puts the floor and background back | `blender/ops_sea.py`, `blender/sea_detail.py`, `blender/maker_terrain.py` | – | Sonnet · Medium |
| **Looks: weather on the doors, wear round the machine** – Weather re-dresses door parts (an AFTER hook or in `ui_maker_looks`), the weather test checks them; a keep-out round the machine's place in the wear map | `blender/maker_looks.py`, `core/floor_wear.py`, `blender/maker_looks_floors.py`, `tests/test_maker_looks.py` | 0621f (its `ui_maker_looks.set_weather` has the same gap – best fixed inside 0621f before it merges) | Opus · Medium |
| **Words** – Hinges and Swing tooltips, the guide's "joint keeps its name" and "under a second", `scene.sea_more`'s setting, a problem line for an unknown column section and a narrowed roof light | `blender/props.py` (tooltips), `docs/guide/100-scene/070-workshop-doors.md`, `030-surroundings.md`, `core/functions/scene.py`, `core/workshop.py` | 0585g (`props.py`); after the doors row (the guide text follows its name fix) | Sonnet · Low |

Also for the lead: (1) tell 0621f now about the Weather gap on the doors (B 0621a-1) so it lands in its own merge;
(2) 0403's one-time 180° turn of old +x-bow projects' sea – confirm with the owner it is what his Q1 pick meant;
(3) 0621f should time all four looks families together (B), and record the owner's OK for the Used floor if he gives it;
(4) a lesson for the briefs: in this environment a subagent may not write report `.md` files – the reviewers handed the
text back and the worker saved it.

Runs: none on GitHub (tasks/-only pushes, `[skip ci]`).
