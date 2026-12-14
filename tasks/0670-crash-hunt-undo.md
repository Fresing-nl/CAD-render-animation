# 0670 – Crash hunt: undo, redo, file open / save and windows in the real app (findings only)

**Who:** worker · **Status:** done – findings (14 Dec) · **Branch:** `task/0670-crash-hunt-undo`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0670-crash-hunt-undo.md`, `tasks/0670/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

The owner's 7 Dec crash (0565: Ctrl+Z after Paint faces → access violation in a memfile undo) was found by hand.
Before first test users (after the baseline) the app must be very stable. **Hunt systematically in the real app** (the
way the real-app tests start Blender on Linux, with a window – `tools/ui_test_*.py`):
1. List every Fresing operator (`bpy.ops.fresing.*`, ~800) and every function window / modal (`form_window.WINDOWS`,
   the modals 0565 listed). Sort by risk: changes data blocks, runs modal, adds / removes objects, uses handlers / timers.
2. For each (as many as the night allows, highest risk first): run it on the test-tour project it belongs to, then
   **undo, redo, undo twice, undo past its start**, File > Revert, File > Open another project while its window is open,
   New project, quit with "Don't save". Watch for: a crash (`blender.crash.txt`), Python errors in the log, a window
   that keeps drawing on freed data, lost work (the backup offers it?), a stuck modal.
3. Every crash: the shortest sequence that crashes (a script that does it every time), the crash log's top frames, and
   which Fresing code was last on the stack. Python errors: the traceback.
4. Fuzz once: 30 min of random operator + undo sequences on the crane and the ship project (seeded, the seed in the
   report). Then group into fix rows by file set (severity: crash > data loss > error > drawing).

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0670/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0670/`
- [x] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

*14 Dec 2026, Claude Code on the web. Findings only.*

### In short

- **8 ways to crash the app with Ctrl+Z / Ctrl+Shift+Z found**, each with a script that repeats it (0565's kind of crash).
- Worst: the **CNC picks** (Set work zero, Coolant nozzle, Air nozzle). Ctrl+Z during the pick crashes **3 times out of 3**;
  they caused all 5 crashes of the ~110 min of random testing.
- Also: **Quick look**, **Shape the route** (hoses), **Check rotary axes**, crane set-up **Save** and **Check**, then Ctrl+Z.
- Causes: picks keep a pointer that undo frees; some buttons change the project without an undo step; the live hose and
  cable update swaps meshes behind undo's back.
- **No crash** from File > Open / Revert / New with a window or pick open (487 tries) or from quit with "Don't save".
- Small: one Python error ("Clear my usage data?"), one in Measure; picture helpers survive a crashed app (7 GB here).
- Measured in the real app (Blender 5.2.3, Linux, 4-core web machine), test-tour projects of 0.2.523; not on Windows.

### What was run (all in the real app on Linux, 4-core web machine)

The harness is `tasks/0670/hunt_run.py` (outer runner) + `hunt_driver.py` (inside the app). It starts the app the way
the real-app tests do (`--app-template fresing_render --enable-event-simulate`, xvfb, a window). It sends real Ctrl+Z /
Ctrl+Shift+Z / Esc / clicks to the 3D view, writes every step to disk with fsync, restarts the app after a crash or hang
(no step for 75–120 s), and goes on with the next case. `tasks/0670/analyze.py` sums an output folder up.
`op_inventory.py` → `op_inventory.tsv`: all **879** `fresing.*` operators scored by risk (66 modals, 478 with UNDO, 50
function windows).

| Phase | What | Cases | Result |
| --- | --- | --- | --- |
| 1 | Every operator on its tour project: run, undo, redo, Esc, undo ×3 (past its start), redo ×3, a walk over every ID pointer; modals also get 2 clicks + undo / undo / redo while running | 808 (499 really ran: 403 finished, 96 modal; 124 poll false, 168 cancelled) | 1 crash (Quick look), 1 hang (crane Check), 1 Python error (Clear my usage) |
| 2 | Every window / modal open, then File > Revert, File > Open another project, New project, undo past the start; Quit with "Don't save" for every window | 487 (51 quits) | no crash, no Python error; 2 runs stopped by the memory limit were re-run fine |
| 3 | 0565's shape for all 59 modals that start: click 2 parts, a data-changing button in the middle (New group / Add camera), more clicks, Ctrl+Z ×2, redo | 118 (58 ran modal and picked parts) | no crash, no Python error |
| 4 | The 223 cases that changed the project or ran modal, again, with a dangling-pointer check after every step (every object's data, action, material slots, constraints, modifiers, the scene camera checked against the live datablocks) | 223 | 2 crashes (Shape the route, crane Save); dangling material slot after Rotary check; dangling action after Quick look |
| Fuzz | Random fresing operators (45 %, 70 % of them with their window / pick), Ctrl+Z 25 %, Ctrl+Shift+Z 12 %, Esc 10 %, clicks, ID walks; 5 min per seed | **crane** (Learning hub): seeds 6700–6705, then without the known crashes 6710–6715 – about 60 min, ~4,900 steps · **ship** (Lay vessel): seeds 6800–6805 (6801, 6802 run again after the memory limit stopped them), then 6810–6812 – about 47 min, ~3,100 steps | 5 crashes, all C1: crane 6700, 6701, 6703 (Set work zero), 6710 (Coolant nozzle), ship 6802 (Air nozzle); E1 four times, E5 once; nothing new once those picks were left out (crane 6711–6715, ship 6810–6812) |

**About the fuzz runs:** two crane seeds (6712, 6715) ended early because a random step ran "Open with the app's layout" with its default "save first". That saved the crane project and restarted the app, as designed (the button asks first). So seeds from 6711 on started from that saved copy of the crane project. The render queue's background renderer, started by a fuzz step, keeps running after its app ends; that is by design too (a queue runs overnight).

### Findings – crashes (severity 1)

Every crash: Blender 5.2.3 Linux, `exit 139` (segfault) or `134` (abort), its `<project>.crash.txt`. The Linux build
has no symbols, so the C frames are bare addresses. The Python side Blender writes under "Python backtrace" is quoted.
Run a repro with
`BLENDER_USER_RESOURCES=<an installed app's settings folder> ~/venv/bin/python tasks/0670/hunt_run.py --cases tasks/0670/repro/<file> --out <dir>`
(`<tour>` in the file = the folder the test tour was made in, `HUNT_TOUR`).

| # | Shortest sequence | How often | Last Fresing code / what dangles | Cause (read from the code) | Repro |
| --- | --- | --- | --- | --- | --- |
| C1 | **Set work zero**, **Coolant nozzle** and **Air nozzle** picks (4 Motion > CNC machine) → Ctrl+Z while the pick runs (the next event the pick gets – a mouse move, even none on the milling project – crashes) | each 3 / 3 on "Milling a slot"; Set work zero on the crane hub undo + redo 1 crash + 1 hang of 3, Build + undo + pick + redo 2 crashes + 1 hang of 3; Esc first, then Ctrl+Z: 0 / 2. Fuzz: crane seeds 6700, 6701, 6703 (zero), 6710 (coolant), ship seed 6802 (air) – 5 of the 5 fuzz crashes. The Tool pocket and Add cable picks, which read the settings afresh at each mouse move, did not crash (0 / 3 each) | `ops_gcode.py:108` (zero) / `ops_coolant.py:58` (coolant) / `ops_gcode.py:791` (air): the `refuse` lambda ← `hover.py:570 look_point` ← `hover.py:712 move` ← `hover.py:697 on_event` ← the pick's `modal` | each `invoke` keeps `c = gcode.settings(scene)` (an RNA pointer into the scene's property group) in the lambda; the pick passes Ctrl+Z through; after the undo `c.tool` reads freed memory at the next mouse move | `set_work_zero_undo.json`, `nozzle_picks_undo.json` |
| C2 | **Quick look** (Make) → Ctrl+Z → Ctrl+Shift+Z | 3 / 3 with a short wait, 2 / 3 without | no Python frame (crash inside the redo); after Ctrl+Z the joint's action "Joint Boom (motion).action" dangles (actions 1 → 0) | `FRESING_OT_make_quick_look` is `{"REGISTER"}` (no UNDO), and `quick_look.make` builds the animation when it is not built (`animation.bake`: new actions, keys) – data made after the last undo step. Build animation itself (has UNDO) + undo + redo: no crash | `quick_look_undo_redo.json`, `quick_look_diag.json` |
| C3 | **Shape the route** (4 Motion > Hoses) → click 2 parts → Ctrl+Z | 1 / 2 crash (exit 139); the other: "ID user decrement error: ME<a CAD part's mesh>", "hose update failed: Mesh 'FITTING VALVE A' is outside of main database", then an abort on redo (`std::bad_optional_access`) | `flex.py:1799 _write_shapes` ← `flex.py:2186 _live` ← `flex.py:3102 _follow` ← `flex.py:3112 _on_depsgraph` | the live hose update makes a new shapes mesh (`sh.data = new`, the old one removed) with no undo step; the next undo keeps the shapes object as it is in memory (unchanged between the two steps) pointing at a mesh the loaded step does not have – exactly 0565's mechanism; the route modal's one undo step comes only at its end | `hose_route_undo.json` |
| C4 | **Crane set-up › Save** → Ctrl+Z | 2 / 3 (exit 139) | `paths.py:2173–2174 _write_shapes` ← `paths.py:2555 _draw` ← `paths.py:4217 _live` ← `paths.py:5138 _follow` ← `paths.py:5148 _on_depsgraph`; "cable update failed: Mesh 'STABILISER BEAM RL' / 'TYRE' is outside of main database" | the cables' live update swaps meshes the same way as C3 (`paths._write_shapes`), and `crane_save` is `{"REGISTER"}` while it clears the animation's keys (`animation.clear_keys`) | `rotary_crane_setup_undo.json` (cases `crane-save-*`) |
| C5 | **Check rotary axes** (4th axis) → Ctrl+Z → Ctrl+Shift+Z | redo crash 1 / 2; after Ctrl+Z the part "BAR D50x240"'s material slot dangles every time (materials 21 → 20) | crash inside the redo, no Python frame | `cnc_rotary_check` sets `bl_options = {"REGISTER"}` (`ops_gcode.py:979`) and so drops the UNDO its base `_CncOp` has; its `invoke` clears the keys and its end builds again | `rotary_crane_setup_undo.json` (cases `rotary4-*`) |
| C6 | **Crane set-up › Check** → Ctrl+Z | 2 / 3: once an abort (`std::bad_optional_access`) at Ctrl+Z, once the app was gone right after Ctrl+Z (no crash file, not killed for memory; the runner saw it as a hang); the third try was fine (its mesh count went 48 → 49 at Ctrl+Z). The check itself took 67 s and 71 s (353 s with 5 apps running) with the window frozen and no Cancel | none on the Python side | `crane_check` is `{"REGISTER"}` and bakes (keys, actions) synchronously | `rotary_crane_setup_undo.json` (case `crane-check-timed`), `crane_check_alone.json` |

Seed 6703's crash had no Python frame, but it came right after a Set work zero pick and Ctrl+Z, so it is counted as C1.
Other picks that keep something from `invoke` in their hover callbacks and may do the same: `ops_paths.py` / `ops_doublearm.py`
(`context` kept), `ops_drawn.py` (`scene` kept), `ops_lifting_rig.py`, `ops_callouts.py` – not crashed here.

### Findings – errors and other (severity 3–4)

| # | What | Where measured | Detail |
| --- | --- | --- | --- |
| E1 | **"Clear my usage data?"** draws nothing under its title, and a Python error goes to the console at every draw | phase 1 + fuzz seed 6702 (2 ×) | `ops_usage.py:208` `label(..., icon="WARNING")`: `TypeError` – Blender 5.2.3's label icons have no `WARNING` (they have `ERROR`, `WARNING_LARGE`). The confirm button still works |
| E2 | **Background picture helpers outlive a crashed app** | after the OOM kills of this hunt: 17 `blender --background … material_picture_runner.py` with parent 1, ~0.42 GB each, ~7 GB together | `material_picker._adjust_tick` starts one helper per group whose adjusted look is due (`subprocess.Popen`); nothing kills them when the app ends (`unregister` only stops the timer). After a normal quit they end once their picture is made (expectation, not measured); after a crash they hang on. Expectation for the owner's PC: with many groups, memory is left behind after every crash |
| E3 | Crane set-up **Check** blocks the window with no progress and no Cancel | 67 s and 71 s with 2–3 apps running, 353 s with 5 (phase 1 counted it as a hang) | see C6 |
| E4 | `make_window` with an empty output name raises "No output is called ''" | phase 2 (a window opened by the harness with no output picked; a user cannot do this from the UI) | the only error in 325 phase 2 cases; harmless |
| E5 | **Measure** (`fresing.measure_key`) started outside a 3D view raises a `TypeError` | ship fuzz seed 6804 | `ops_measure.py:66` `start(context)` passes `kind=""`, which is not one of the tool's kinds; the M key itself is only in the 3D view, so a user reaches it only from a menu or script that calls it elsewhere |

**Not found:** no crash or Python error from File > Open / Revert / New while a window or pick was open. No stuck modal:
every pick ended on Esc or on a file change. No drawing on freed data was seen (no draw-handler error in any log). No
lost work after "Don't save": Blender wrote `quit.blend` every time, and the app's File menu keeps Recover > Last
Session (the app's own backups are off under simulated events, so they were not tested). 0565's own sequence (Paint
faces, 2 clicks, New group, Ctrl+Z ×2) stays fixed (phase 3, 2 / 2). The 12 other modals 0565 listed as still changing data while letting Ctrl+Z through did not crash in
phases 1, 3 and 4, but they are unchanged in the code (no follow-up task ran), so the risk stays.

### Read in the code, not crashed here (the same pattern as C2 / C5 / C6)

An Explore pass over all operators without UNDO that reach `animation.bake` or create / remove datablocks; each is a
candidate for the same crash. Tested directly and fine: Preview, Fit camera, Back to start, Arm check, Rotary 5-axis.
Not reached in the hunt (denied because they render, export, go online or open files, or need data the tour lacks):
`make_estimate_start(_paced)` (→ `email_clip` nested), `learn_view` (→ `tour_go` nested without undo), `learn_lesson` (its
timer runs `lesson.run` → Build with no push), `lesson_do` (no push when `do()` raises), `space_key` in the Client view
(→ `lead_back_to_start` nested), `save_copy` / `web3d_export` (`travel_check.apply`), `render_view` / `render`
(`world.apply` makes worlds), `toolbox_start`, `liquid_bake`, `rebake` (started from a timer), `sea_fine_make` /
`sea_fine_delete` (rebuild the sea), `library_add_texture_size`, `from_project_read`, `gear_save`,
`lifting_plan_sheet`, `library_add_own(_kind)`, `toolpath_save_as`.

### Files in `tasks/0670/`

`op_inventory.py` + `op_inventory.tsv` (the 879 operators, risk score, UNDO / modal / window / adds / timers / file ops),
`make_cases.py` (phase 1 / 2 / 3 case lists, the tour-project map, the deny list), `hunt_driver.py`, `hunt_run.py`,
`analyze.py`, `repro/*.json` (one file per crash above), `results/` (each phase's summary and each fuzz seed's last
steps).

### Choices for the owner

1. **Make "every button that changes the project gets an undo step" a rule with a check?** ★ Yes – C2, C4, C5 and C6 are
   all a button without UNDO that changes data. A test that lists every `fresing.*` operator that changes datablocks
   without UNDO (from `op_inventory.py`) keeps it that way.
2. **Should a pick (Set work zero, Add joint, Shape the route …) end itself when you press Ctrl+Z?** ★ Yes – end the pick
   and then undo. It is simpler and safer than making every pick survive an undo, and it is what Blender's own tools do.
3. **Fix the crashes before the first test users, ahead of new features?** ★ Yes – C1 crashes 3 times out of 3 with a
   normal mistake (Ctrl+Z during a pick).
4. **Run this crash hunt again after each big wave (about every 2 weeks)?** ★ Yes, as a findings task – one night of
   machine time and no owner time; the harness is ready in `tasks/0670/`.

### For the lead

Proposed rows (number left blank). They are split by file set, so the first four can run side by side.

| Title | Files owned | Waits for | Model · effort |
| --- | --- | --- | --- |
| Picks end on undo: every hover pick ends itself at Ctrl+Z / an undo (`hover.py` an `undo_pre` handler), and keeps no RNA pointer across events – zero, coolant, air first (C1) | `blender/hover.py`, `blender/ops_gcode.py` (the picks + `cnc_rotary_check`'s UNDO, C5), `blender/ops_coolant.py`, real-app tests from `repro/set_work_zero_undo.json` and `nozzle_picks_undo.json` | – | Opus · High |
| Live hose and cable updates are undo-safe: no mesh swap without an undo step (resize in place or push one), skip while undo loads (`undo_pre` / `undo_post`) (C3, C4) | `blender/flex.py`, `blender/paths.py`, real-app tests from `repro/hose_route_undo.json` and the crane-save cases | – | Opus · High |
| Quick look and the crane set-up push their undo steps: `make_quick_look`, `crane_save`, `crane_check` (UNDO, or bake through the Build operator); crane Check as a job with progress and Cancel (C2, C4, C6, E3) | `blender/ops_video.py`, `blender/quick_look.py`, `blender/ops_setup_crane.py`, `blender/setup_crane*.py` | – | Opus · Medium |
| Small: the usage box's icon (E1), Measure's empty kind (E5), stop the picture helpers when the app ends (`atexit` / `unregister` kill) (E2) | `blender/ops_usage.py`, `blender/ops_measure.py`, `blender/material_picker.py` | – | Sonnet · Medium |
| The undo rule as a test: every `fresing.*` operator that adds / removes datablocks or bakes has UNDO or a documented push; then fix the rest of the list above (`learn_view`, `lesson_do`, `learn_lesson`'s timer, `space_key`, `make_estimate_start*`, `sea_fine_*`, `library_add_*`, `from_project_read`, `gear_save`, `toolpath_save_as` …) | `tests/test_undo_rule.py`, the operator files it names | the four above, 0579d | Opus · Medium |
| 0565's follow-up: the 12 modals that change IDs while passing Ctrl+Z through push a step per change or swallow undo | the 12 modals' files (0565's report), incl. `ops_motion.py` | 0579d merged, the first row (hover) | Opus · Medium |
| Crash hunt again as a findings task after the fixes (the harness in `tasks/0670/`) | `tasks/` only | the rows above | Opus · High |

**Running tasks' files (14 Dec, 10:3x):** 0585g has merged (0.2.524). Running now: 0579d (the Screen step – `blender/steps/`,
`props.py` `BLOCK_KINDS`, the keys at Build in `animation.py`), 0585f (Settings sections), 0621f (workshop looks). None of the
first four rows touches their files. The undo-rule row and the 0565 follow-up may touch `animation.py` / `ops_motion.py`
(Build, picks), so they wait for 0579d.

**Measured where:** everything in the real app (Blender 5.2.3, Linux, under xvfb, 1800×1200, software drawing) on the
4-core web machine, on the test-tour projects made by 0.2.523 (`main` at the start; 0585g's 0.2.524 merged during the
hunt and changes none of the code above). Two to five apps ran at once, so times are slower than on one PC. Five runs
were stopped by the machine running out of memory (exit 137, partly from the leftover helpers of E2). They were
re-run and are not counted as crashes.

**GitHub runs:** none – every push of this task was `tasks/` only with `[skip ci]`. No app code was changed.
