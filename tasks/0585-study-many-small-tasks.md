# 0585 – Study: many small tasks at once – where tasks collide today and how to cut a feature into parallel pieces (findings only)

**Who:** worker · **Status:** done – findings (10 Dec) · **Branch:** `task/0585-study-many-small-tasks`
**Started by:** lead, 10 Dec 2026 03:3x (owner: GitHub Team → Enterprise Cloud on 10 Dec, 500 jobs at once; research
overnight, the lead compares 0583 / 0584 / 0585 in the morning) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0585-study-many-small-tasks.md`, `tasks/0585/` and this
task's TASKS.md row, each `[skip ci]`. No version, no claim, no app code.
**Not:** the test-job layout (0583); the claim / merge-queue / version mechanics (0584 – CHANGELOG and the version files
are 0584's; mention them only as a count).
**Running beside it:** 0583 and 0584 – findings only, no shared files.

## Owner's picks (10 Dec 2026 17:57, in the worker chat) – read this first

**All ★** ("I'll go with all your recommendations for 0585"):

| # | Choice | Pick |
| --- | --- | --- |
| 1 | Wave 0 before the next big feature wave | **Yes** – 0585a–e (counters computed, stamps at the claim, declared on the class, one file per area, registration by discovery), in a quiet moment, ~2 days |
| 2 | Code tasks at once as the normal level | **Up to ~15 once Wave 0 is in** (20+ for fix waves of small tasks); the CLAUDE.md start-sentence rule "fewer than about four" changes with it |
| 3 | Cut every feature bigger than one session into an API piece + 3–5 pieces | **Yes** – after Wave 0 is in (until then one task per feature, as the worker advised: cutting before it multiplies the counter conflicts); small fixes stay one task |
| 4 | Wave 1 registries | **Settings sections now** (0585f, before 0536b / 0549b), **step kinds before the Screen step** (0585g, before 0579d), **panel slots when a wave needs them** (0585h) |

For the lead: 0585b goes into / right after 0584's build, 0585a's real-app groups half with 0583 if it rewrites `GROUPS`
(report, "For the lead"). Briefs of 0585a–h by the lead.

## The owner's words (10 Dec 03:0x)

> "Spread each task much wider and do many small jobs."

Today a "lane" runs one task at a time and big shared files queue whole features behind each other (e.g. the colours
chain 0477a → 0502 → 0476a → 0481a, all in `prefs.py` / `ui_settings.py`; `lock.py`; `ui_header.py`; `ui_motion.py`).
With 500 test jobs and faster merges (0583 / 0584), the next limit is **how many tasks can run at once without touching
the same lines**.

## Do

1. **Hotspots from history:** for every task merged 25 Nov → 9 Dec (`git log` on `main`, the "merge main" commits and
   the task reports): which files each task changed, which files appear in most tasks, and **where "merge main" had to
   resolve conflicts** (re-do merges with `git merge-tree` on the branch heads if they still exist). Rank the top 20
   files / one-line shared entries (`form_window.WINDOWS`, `lock.ALLOWED`, `MIN_LINES_FULL`, the function list, the
   guide's pages, PC-check line versions, `props.py`, `ui.py`, `prefs.py`, `ui_settings.py`, `keys`, …) by how many
   tasks waited or conflicted on them.
2. **For the top 10: how to make them additive** (each new task adds a file or a block instead of editing shared
   lines): a registry per module, settings rows declared next to their feature, guide / function-list entries per file,
   … – what each change costs, what it could break, and which can be done by one small task before the big waves.
3. **How the lead should cut a feature into 3–6 parallel pieces:** rules (core in `core/` with tests first, then UI,
   guide + PC check, …), what each piece needs from the others, and **two worked examples on real open rows** (pick
   two from TASKS.md that are "brief later (lead)", e.g. 0553b / 0553d or 0549a) – the pieces, their file sets, which
   run at once.
4. **How many at once:** with your proposed changes, how many code tasks could run beside each other without sharing
   lines (from the current open rows), vs. today's lanes.
5. Proposed build tasks (file sets, model · effort, order) and **"Choices for the owner"** (≤ 4 questions, a ★
   recommendation each).

## Done when

- [x] the report: In short, the hotspot table (file, tasks touching it, conflicts, hours waited), the additive designs,
      the cutting rules + two worked examples, how many at once, proposed build tasks, Choices for the owner, "For the
      lead"; scripts + results in `tasks/0585/`
- [x] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Worker, 10 Dec 2026 – findings only.** Scripts and results in `tasks/0585/` (README there). Window 25 Nov – 9 Dec:
1,923 commits, 230 tasks that changed code or documents, 646 merges of `main` into a branch – every merge done again
with `git merge-tree` (exact); waits read from TASKS.md's 739 versions (an upper bound).

### In short

- **Real code almost never collides. One-line shared entries do.** 245 of 646 merges had a conflict; only **16** had
  one in real code. The rest were the version line / CHANGELOG (0584's) and **counters, stamps and list ends** that
  nearly every task edits: `MIN_LINES_FULL` (68 hunks), `MIN_CHECKS` / `GROUPS` in `ci_real_app.py` (125 hunks), the
  tour's `changed=` stamps and `tour_versions.json`, `lock.ALLOWED`, `form_window.WINDOWS`, the `CLASSES` chain.
  **Since the version claim (29 Nov): 123 of 467 merges conflicted, 109 of them only on such lines**, and ~22 tasks'
  catch-up became a full run because the conflict sat in `tools/ci_*.py` (the precheck counts it "settled by hand").
- **The lanes are why code does not collide – and they cost waiting.** 56 tasks spent **~2,100 h** in a "waits – after
  X (`file.py`)" status (upper bound). The big ones: `prefs.py` + `ui_settings.py` (the Colours chain: 289 h),
  `reimport.py` (174 h), `ui_top.py` (141 h), `ui.py` (133 h), surroundings / sea (131 h), the step kinds in
  `animation.py` / `ui_motion.py` / `ops_motion.py` (198 h over 8 tasks), `lock.py` (66 h).
- **Cutting wide already works when the pieces carry no shared one-liners:** the Big models wave (0468 T1–T6, one file
  set each, no new functions): **1 conflict in 18 merges**. The Exploded views wave (0480a–i, user-visible): **10 of 19
  merges conflicted – every one on the counters, tour stamps and lists.** On 30 Nov 22 small fix tasks ran at once
  with 7 conflicted merges in 58.
- **Proposal:** a "Wave 0" of 5–7 small tasks (~2 days, quiet moment) takes the counters, stamps and lists out of the
  branches (computed, declared on the class, or one file per area) – it removes ~90 % of today's conflicts. A "Wave 1"
  of three registries (Settings sections, step kinds, panel slots) removes the biggest waits. Then the lead cuts a
  feature into a small API piece + 3–5 pieces with their own files: from today's open rows **~22–25 code pieces could
  run at once without sharing lines, vs ~11 today** (median 7 ran at once in the window, peak 24).
- The next limits after that are not files: the owner's starts by hand, the lead's briefs (rows sat 114 h at "brief by
  the lead"), the one-at-a-time claim (0584) and the owner's PC tests.

### 1. Hotspots (`rank.md`, `classify.txt`, `hunks.txt`, `waits.txt`, `lines.txt`)

Ranked by tasks that hit a conflict on it or waited for it (a task counted once per row). "Conflicted merges" = merges
of `main` into a branch with a conflict in that file, all window / since 29 Nov.

| # | File / shared entry | tasks touching | conflicted merges (all / since 29 Nov) | tasks that hit a conflict | tasks that waited | hours waited |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Version line + CHANGELOG heading (0584's – counted only) | 175 | 145 / 27 | 59 | – | – |
| 2 | PC-check counters `MIN_LINES_FULL / HEAVY / TOUR` (`tools/ci_check_pccheck.py`) | 92 | 78 / 61 | 58 | 0 | 0 |
| 3 | Real-app lists `MIN_CHECKS`, `GROUPS`, `TESTS` (`tools/ci_real_app.py`) | 85 | 71 / 64 | 54 | 0 | 0 |
| 4 | Test tour stamps: `tour_versions.json` + `@tour_set(… changed=)` + stops (`tour.py`) | 71 | 39 / 36 | 31 | 2 | 89 |
| 5 | TASKS.md rows (the lead's file; every worker changes its row) | 279 | 29 / 12 | 23 | 0 | 0 |
| 6 | Client view list `lock.ALLOWED` + its counter test `len(allowed) < N` | 33 | 11 / 10 | 11 | 5 | 66 |
| 7 | Registration: `__init__.py` imports + the `CLASSES` chain (not the version) | 173 | 14 / 13 | 14 | 1 | 0 |
| 8 | Step kinds: `animation.py` / `ui_motion.py` / `ops_motion.py` | 34 | 2 / 2 | 2 | 8 | 198 |
| 9 | Single-file waits: `paths.py`, `logic.py`, `ui_assets.py`, `ops_web3d.py` | 31 | 1 / 1 | 1 | 7 | 303 |
| 10 | Function list `core/functions.py` (entries, id lists, `since=` / `changed=`) | 127 | 6 / 6 | 6 | 0 | 0 |
| 11 | PC check `checks.py` / `heavy.py` / `stress.py` (end of file, `since=`) | 126 | 5 / 5 | 5 | 1 | 45 |
| 12 | Function windows `form_window.WINDOWS / POPUPS` | 19 | 5 / 4 | 5 | 1 | 20 |
| 13 | User guide `docs/USER-GUIDE.md` (+ `guide_questions.json`) | 171 | 5 / 5 | 5 | 0 | 0 |
| 14 | `surroundings.py` + `core/sea.py` | 12 | 1 / 1 | 1 | 3 | 131 |
| 15 | Settings: `prefs.py` + `ui_settings.py` (+ `app_colour.py`) | 14 | 0 / 0 | 0 | 3 | 289 |
| 16 | `CLAUDE.md` (Things learned) | 36 | 4 / 1 | 3 | 0 | 0 |
| 17 | `ui_top.py` (What's next card, tabs) | 12 | 0 / 0 | 0 | 2 | 141 |
| 18 | `ui.py` (2 Structure, 3 Looks, 5 Scene panels) | 24 | 0 / 0 | 0 | 2 | 133 |
| 19 | `reimport.py` (+ `build.py`) – the model update | 14 | 0 / 0 | 0 | 1 | 174 |
| 20 | `core/part_types.py` | 1 | 0 / 0 | 0 | 1 | 131 |
| – | `props.py` (saved settings) | 57 | 0 / 0 | 0 | 0 | 0 |

What the numbers say:
- **Rows 2–7, 10–12 are one-liners**, not code: per task a counter raised by 1–3 (`MIN_LINES_FULL` 92 tasks, never an
  added line – `lines.txt`), a stamp raised to the new version (`since=` / `changed=` in 125 of 127 tasks that touched
  the function list), or an item added at the end of a list (`lock.ALLOWED` 100 entries, `WINDOWS` 44, `POPUPS` 23,
  `GROUPS` lines of 25 names). Git cannot merge two tasks that raise the same number or append to the same line.
- **Cost:** each such conflict is minutes of a worker's usage, and since 29 Nov ~22 catch-ups ran full (~30 min
  instead of ~20, ~330 slot-minutes instead of ~150) while the task held the claim – every other merge waited behind
  it. They did **not** turn runs red: the five precheck failures of the window were all "someone took your version
  number" before the claim (`ci_failures.txt`).
- **Rows 8–9, 14–20 are waits, not conflicts:** the lead kept these files to one task at a time, so git never saw a
  clash – the tasks queued instead. `props.py` (57 tasks, zero conflicts) shows that a big file where every task adds
  its own block at its own place is already fine; `ui.py`, `ui_top.py`, `ui_motion.py` and the Settings files are
  waited for because tasks *change* shared panels, not because they add.
- `TASKS.md`: 739 commits in 15 days (~50 a day) and 29 conflicted merges; this task's own "running" push raced 0584's
  within two minutes.

### 2. The top 10 made additive (each new task adds a file or a block instead of editing a shared line)

| # | Hotspot | Additive design | Cost | What it could break | Before the waves? |
| --- | --- | --- | --- | --- | --- |
| A | `MIN_LINES_*` | The judge counts the line ids the PC check **declares at the same commit** (the precheck already counts them: `full_pccheck_lines`) and wants every id in the report. A line that disappears from the source: the precheck compares the ids with `main`'s and refuses a drop unless the id is in `tools/pccheck_removed.txt` (append-only, rare) | small – tools only | the guard "a line silently gone" moves from a number to a list – stronger, but a crash before the list is read must still fail ("DID NOT FINISH" stays) | yes – 0585a |
| B | `MIN_CHECKS`, `TESTS`, `GROUPS` | Each `tools/ui_test_*.py` carries `META = {"checks": 42, "about": "…", "group": None, "alone": False}` at its top (read with `ast`, no Blender). `TESTS` / `MIN_CHECKS` are built from the 97 scripts; `GROUPS` keeps only the pinned groups (pccheck, pccheck-b, tour, tour-b) and packs the rest from `ci_times.json`, as the pytest groups already are | medium – 97 headers (mechanical) + `ci_groups` packing | tests that leave preferences changed for the next test in the same settings folder (Things learned) – `alone=True` or keep today's groups as pins for one week; lane picking reads the same names | yes – 0585a (with 0583 if it rewrites the real-app groups) |
| C | version stamps (`since=` / `changed=` in functions, PC check, tour sets / stops, `tour_versions.json`) | **No branch writes a version.** New entries say `since=NEXT`; a set's `changed=` comes from its fingerprint (the tool already has it); a function's "visibly better" `changed=` from a per-task file `changes/NNNN.toml` (ids). The claim step (0584's tool, after merging `main`) writes the numbers and the record – the only writer | medium | 0553a's report: today the record must be written while building and a stamp may not be newer than the app – both rules change with it; the catch-up's "stamps only" check (`stamps_only`) must accept NEXT → number | yes – 0585b, inside / after 0584's build |
| D | `lock.ALLOWED` + counter, `form_window.WINDOWS / POPUPS` | Declared on the operator class: `fr_client_view = "<why it is safe>"`, `fr_form = "window"` or `"popup"`; the sets are built at register from the classes. The counter test becomes "every allowed operator says why" + the list printed in the test log | medium – ~167 one-line class attributes in their `ops_*.py`, one move | the Client view's safety: an operator allowed by mistake – an independent test agent and the reason string; `ALLOWED_PREFIXES` stays | yes – 0585c (quiet moment) |
| E | `__init__.py` imports + `CLASSES` chain | Modules with `CLASSES` found by name (`blender/ops_*.py`, `ui_*.py`, a short list of others); **panels ordered by `core/places.py`** (it already holds the order); the update notice first and the test tour on top by a flag | medium | registration order (sub-panel order, the notice on top – Things learned); a test compares the registered class order with today's, exactly | yes – 0585e |
| F | `core/functions.py` | One file per family `core/functions/<family>.py`; the id lists (`"help.fr_mark", …` lines that conflicted) become fields on the entry (`headline=True`, `order=`); `functions.ALL` unchanged for its readers | small – a move | the precheck's `read_repo()` / site / guide links read the same API; order of entries within a family kept | yes – 0585d2 |
| G | `pccheck/checks.py` (12,057 lines, 248 lines) / `heavy.py` | `pccheck/lines/<area>.py`, imported in name order; a line's place in the run by `order=` and `needs=` (a line that needs another) | small – a move | the run order and the two CI halves (`ci_pccheck_lines.py` reads ids – unchanged) | yes – 0585d1 |
| H | `tour.py` (9,735 lines, 65 sets, 179 stops) | `blender/tour_sets/<set>.py` – each set's build and stops together; `tour.py` = the framework | medium | `tour_versions.py` fingerprints are taken from function source: a pure move must give the same fingerprints (the tool reads the new files) – checked by the move's test | yes – 0585d3 |
| I | Settings (`prefs.py` + `ui_settings.TABS`) | A tab is drawn from **sections** registered by feature modules (`ui_settings.section("colours", order=20, draw=…)`); a feature's preferences declared in its own module and put on `FRESING_AP_prefs` before it is registered – names and the kept settings file unchanged | medium | nothing saved in projects; the settings file (`settings_store`) keys must stay the same names – a test lists them before / after | Wave 1 – 0585f, before 0536b / 0549b |
| J | Step kinds (18 + 12 + 12 `kind ==` branches in `animation.py` / `ui_motion.py` / `ops_motion.py`, ~30 more elsewhere) | `blender/steps/<kind>.py` registers `StepKind(id, number, label, bake, draw, summary)`; the three files dispatch; the enum built from the registry **with explicit numbers** (`fields.json` freezes them) | large | saved enum numbers (a test against `fields.json`), bake order between kinds | Wave 1 – 0585g, before 0579d (Screen step) |

Not in the top 10 but cheap: `CLAUDE.md` "Things learned" (36 tasks, 4 conflicts) – new bullets go at the end of their
topic, not the end of the file; the guide's split per chapter is already planned (**0537b**) and removes row 13; the
panel bodies that tasks change (`ui.py` 2 Structure rows, `ui_top.py` What's next card, the step settings box) get
**slots** (`ui.slot("structure.rows")`, a feature registers its rows) when the first wave needs them (0585h).

### 3. How the lead cuts a feature into 3–6 parallel pieces

Rules:
1. **Cut by file set.** Each piece names the files it owns; two pieces that run at the same time never share a file
   (new files and the registries of section 2 excepted).
2. **API first and small.** When pieces need common code, a first piece (P0) adds only that: the pure-Python core in
   `core/` with its tests, the operator names, a per-user store, key ids – merged within a day. The others start when
   it is on `main` (a piece that only *calls* P0 waits for P0, not for its siblings).
3. **Each piece carries its own visible bits** – function entry, guide section, tour stop, PC-check line, lesson step –
   in its own area file (after Wave 0). Before Wave 0: one last "integration" piece does them all, or the counters
   keep clashing (the 0480 wave).
4. **Speed and Windows-only work are pieces of their own**: they need a measurement or an independent review, and
   another model / effort.
5. **One session, one full run, ≤ ~8 existing files.** A brief that lists more is cut again.
6. **Big shared files** (`props.py`, `ui.py`, `ui_motion.py`, `animation.py`, `reimport.py`, `handlers.py`): at most
   one piece of a wave edits each, until its registry exists; adding a block at its own place (as `props.py` shows)
   is fine.
7. **The brief draws the order** as a small graph with "may run beside" lines, and the lead gives the start sentences
   of one layer together.

**Worked example 1 – Click pick T2 / T3 / T4 (0553b, 0553c, 0553d).** Today: T2 and T4 may run side by side, T3 after
T2 – at most 2 at once, 3 sessions in a row for T3. Cut:

| Piece | What | Files (owned) | Needs | Model · effort |
| --- | --- | --- | --- | --- |
| P0 | the level API: `levels_for(chain)`, `breadcrumb`, `step(±1)`, `set_start_level`; per-user store `<config>/fresing_pick.json`; key ids Page Up / Down in `core/keys.OWN` | `core/pick.py`, new `core/pick_store.py`, `core/keys.py`, `blender/pick.py` (only `set_start_level`), `tests/test_pick_core.py` | – | Sonnet · Medium |
| P1 | the level row Part · Sub · 1 · 2 · 3 · Top + breadcrumb in the 3D header (also the Client view) | new `blender/ui_pick_header.py` (appended to the header – `quiet.swap` keeps appended items), its function entry / guide / tour stop / PC-check line | P0 | Sonnet · Medium |
| P2 | Page Up / Down in Settings > Keys; 2 Structure's "Click selects" row out | new `blender/ops_pick_keys.py`, `keys.py`, `ui.py` (the one row) | P0 | Sonnet · Medium |
| P3 | 0553d (1): a kept member list per tree node, select / deselect without `select_set` per object | `logic.py`, `tree_maps.py`, `blender/pick.py` (select path) | – | Opus · Medium |
| P4 | 0553d (2): the hover box index built after a load / in idle time (0.85 s now on the first click at 100k) | `hover.py` (its own load handler, not `handlers.py`) + the owner's PC measurement | – | Opus · Medium |
| P5 | 0553c: Alt+click "Pick from list" (0476a's drawing piece read only) | new `blender/ops_pick_list.py` | P1 | Sonnet · Medium |

Layer 1: **P0 ∥ P3 ∥ P4** (3 at once); layer 2: **P1 ∥ P2** beside P3 / P4 (up to 4); layer 3: P5.

**Worked example 2 – Modes M1 + M2 (0549a, 0549b).** Today: M1 is one task over 14 files; M2 waits for M1 **and** for
0536b and 0557 because of `prefs.py` / `ui_settings.py` / the Fresing menu – 1 at a time, and the Settings chain has
already cost 289 h. Cut (0549's own inventory gives the file groups):

| Piece | What | Files (owned) | Needs | Model · effort |
| --- | --- | --- | --- | --- |
| P0 | one place for the colours: `core/ui_colours.py` (tables, `shades(c, ground)`), `blender/ui_colours.py` (reads the theme), `tools/colour_inventory.py` + the checklist test in "report" mode (strict in the last piece) | new files only | – | Opus · Medium |
| P1 | Make's icons + the Fr mark | `core/make_icons.py`, `make_icons.py`, `ui_topbar.py` (the mark) | P0 | Sonnet · Medium |
| P2 | own boxes, dim sheet, hub / set-up | `hub_progress.py`, `place_popups.py`, `ui_setup.py`, `highlight.py` | P0 | Sonnet · Medium |
| P3 | 3D texts' under-line | `joint_show.py`, `lifting.py`, `lifting_path.py`, `people.py`, `ops_route.py` | P0 | Sonnet · Medium |
| P4 | M2 core: `core/modes.py` + `blender/modes.py` (Dark, Blender Light, Fresing Light; applied at every start) | new files | P0 | Opus · Medium |
| P5 | Follow Windows (winreg + 10 s timer) – Windows code, independent review | new `blender/modes_windows.py` | P4 | Opus · Medium |
| P6 | Settings > Colours → Look section + Fresing menu > Look ▸; checklist strict; guide / tour / PC check | a section file (after 0585f), `ui_topbar.py` (menu entry) | P1, P4 | Sonnet · Medium |

Layer 1: P0; layer 2: **P1 ∥ P2 ∥ P3 ∥ P4** (4 at once), then P5 beside them; layer 3: P6 (with 0585f it no longer waits
for 0536b / 0525). "Nothing changes in Dark" is checked per piece (the guide pictures the same).

### 4. How many at once (`concurrency.txt`, today's open rows)

History: code tasks running at once had a median of **7**, 90th percentile 18, peak **24** (7 Dec); on 30 Nov 22 small
fixes ran at once. Conflict share rose with the user-visible waves (7–8 Dec: 41 of 123 merges).

From the open rows (running: 0525, 0548, 0578; startable or brief-ready: 0480h, 0532c, 0534, 0535, 0536b, 0536e, 0536f,
0549a, 0551g, 0553b, 0553d, 0572c, 0579b; waiting on a sibling: 0480j, 0536c/i, 0549b, 0553c, 0579c–f):

| | code tasks at once without sharing lines | held back by a file |
| --- | --- | --- |
| **Today (lanes)** | **~11**: 0525, 0548, 0578, 0480h, 0532c, 0536e, 0549a, 0553b, 0553d, 0572c, 0579b – and each merge still has ~1 in 2 chance of a counter conflict (the 0480 wave) | 0536b (0525's Settings files), 0536f (0578's sea, 0532c's `paths.py`), 0551g (0579b's `travel_check.py`), 0534 (0480h's exploded views), 0549b (Settings) |
| **After Wave 0** | the same ~11–12, merges clean (the 0468-wave pattern); 0535's tour set no longer clashes | as today |
| **After Wave 1 + cutting** | **~22–25 pieces**: 0553 as 4, 0549 as 4–5, 0579b–e as 3, Units 0536b / e / f by area as 3, 0525 ∥ 0536b ∥ 0549b (Settings sections), 0579d beside the other step kinds | only real code dependencies (the cable-lay chain 0532c → d → g → h, 0536c after 0536b) |

### 5. Proposed build tasks

**Wave 0 – take the one-liners out of the branches (quiet moment, ~2 days):**

| Task | What | Files | Model · effort | Order |
| --- | --- | --- | --- | --- |
| **0585a** | counters computed (A) + real-app `META` per script and packed groups (B) | `tools/ci_check_pccheck.py`, `ci_real_app.py`, `ci_precheck.py`, `ci_groups.py`, the `tools/ui_test_*.py` headers, `tests/test_ci_tools.py`, CLAUDE.md s2 / s5 / s6 | Opus · Medium | day 1; with 0583's build if that rewrites the real-app groups |
| **0585b** | stamps at the claim (C): `NEXT`, fingerprints, `changes/NNNN.toml` | `tools/tour_versions.py`, `ci_precheck.py`, `ci_status.py` (claim step), new `tools/stamps.py`, `core/functions.py` / `pccheck` accept `NEXT` | Opus · Medium | after 0585a (same `ci_precheck.py`); inside 0584's build if it changes the claim |
| **0585c** | declared on the class (D): `fr_client_view`, `fr_form` | `lock.py`, `form_window.py`, ~167 class lines in `ops_*.py`, their tests | Opus · Medium + independent test agent | day 1, merged the same day |
| **0585d1 / d2 / d3** | one file per area: PC check (G), function list (F), tour sets (H) | `pccheck/lines/`, `core/functions/`, `blender/tour_sets/` + the readers | Sonnet · Medium (d3 Opus · Medium) | d2 day 1, d1 + d3 day 2; each a move merged the same day; 0537b (guide) beside them |
| **0585e** | registration by discovery (E) | `__init__.py`, `core/places.py` (read), a registration-order test | Opus · Medium | day 2 |

**Wave 1 – registries for the big files, each before the wave that needs it:** **0585f** Settings sections (I) – Opus ·
Medium, before 0536b / 0549b; **0585g** step kinds (J) – Opus · High, before 0579d; **0585h** panel slots (2 Structure
rows, What's next card, step settings) – Sonnet · Medium, when the first wave needs them.

### Choices for the owner

1. **Do Wave 0 before the next big feature wave?** ★ **Yes** – 5–7 small tasks over ~2 days in a quiet moment; they
   take away ~90 % of the merge conflicts (109 of 123 since 29 Nov) and the full runs they force. / No – keep fixing
   conflicts by hand.
2. **How many code tasks at once as the normal level?** Today's rule for start sentences says "fewer than about four";
   in practice 7 (median). ★ **Up to ~15 once Wave 0 is in** (20+ for fix waves of small tasks) / about 7 as now /
   no limit.
3. **Cut every feature bigger than one session into an API piece + 3–5 pieces?** ★ **Yes** – more start sentences to
   paste (one per piece) and more short briefs, but each piece finishes in a day and several run at once / No – one
   task per feature, lanes as now.
4. **Wave 1 registries:** ★ **Settings sections now** (before Units 0536b and Modes 0549b – 289 h waited on those
   files), **step kinds before the Screen step (0579d)**, panel slots when a wave needs them / all three now / none.

### For the lead

- **0584 overlap:** 0585b (stamps at the claim) is version mechanics – fold it into 0584's build or run it right after;
  the CHANGELOG / version rows of the table are counted only. **0583 overlap:** 0585a's real-app groups packing is
  test-job layout – if 0583 rewrites `GROUPS`, give that half to it and keep the counters half here.
- Numbers to trust: conflicts (exact, re-done merges). Hours waited: an upper bound read from status cells that name
  a file – a wait often also waited for a brief or the owner's pick. The "~22 catch-ups made full" takes each task's
  last merge as its catch-up merge.
- The cutting rules only pay off with briefs that are short and per piece: rows already sat **114 h** at "brief by the
  lead" in the window. A brief template per piece (files owned, API it needs, done-when, model) would keep that down.
- TASKS.md itself is a hotspot (739 commits, 29 conflicted merges, push races): a generated overview from the task
  files' headers would remove the races – the lead's call.
- Not done: no code changed, nothing measured on a model, no subagents used.

**Runs:** none (findings only; `tasks/`-only pushes with `[skip ci]`).
