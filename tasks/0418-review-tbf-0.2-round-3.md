# 0418 – Review (findings only): toolbox-format 0.2 round 3 – our OK or findings

**Who:** worker · **Status:** done – findings · **Branch:** `task/0418-tbf-0.2-round-3` (task file + report only,
`[skip ci]`)
**Started by:** lead, 29 Nov 2026 (ToolBox lead through the lead post, 29 Nov 23:41: round 3 pushed, green, OK please)
· **Model:** Opus · effort Medium
**Area:** read only – `smholte/toolbox-format` branch `task/0011-format-0.2`, commit **`2d75031`**: `CHANGELOG.md` section
0.2 "What changed for tool authors" points **1–16** (round 3 = 12–16; FORMAT.md only where a point sends you); Fresing
Render's `core/toolbox.py`, `core/tbf/`, `blender/toolbox_inbox.py`, `ops_toolbox.py`, the installer / uninstaller.
Writes only this task file. No code change – the move to 0.2 (re-pin from `v0.1.1`) is a later task after the tag.

## What to answer

Read **0284's report first** (`tasks/0284-review-toolbox-format-0.2.md`: our review of points 1–11, the changes for the
move, our wishes) – don't redo it; check only whether round 3 changed any of its answers.

1. **Points 12–16** one by one: does the rule fit how Fresing Render works? What must our code do differently at the
   move (file and function)? Anything we cannot do from inside Blender? In particular:
   - **12** `take()` says "not complete" for an empty `job.json` from House Planner's web side (was `bad-job`) – does our
     inbox (`toolbox_inbox.py`) look again later instead of failing the job?
   - **13** a file held by another program is never a verdict; `send_reply()` throws with nothing written – where do we
     call it, and do we retry at the next look?
   - **14** native tool rewrites `toolbox-folder.json` only when older; `ensure_folder()` returns `"newer"` – where do we
     tell the user to update (one message, plain words)?
   - **15** delete a job folder `job.json` first – do we delete job folders anywhere (incl. the uninstaller)?
   - **16** read the changelog's point and answer the same way.
2. **Point 10 (still open):** `alive.json` stays when one of several copies closes, so finished jobs may lose their files
   at once. Can it happen with Fresing Render (two Blender windows, the queue runner, the PC check, Client view)? What
   would the user lose, and is it a blocker for our OK or an open point we can live with until 0.3? Propose the rule
   wording we'd like.
3. **0284's wishes** (the 5-min wait after a restart; the 3D page needing a built-in type): taken in, answered, or still
   open?
4. Run the branch's own tests with our pinned Python (Blender 5.2.3's 3.13) if your machine can; say what ran.

## Report

An **"In short (for the lead's answer)"** at the top: **OK** / **OK with open points** / **findings first** – and the lines
the lead can paste into the reply to the ToolBox lead (at most ~15 lines, numbered by point). Then the table per point
(fits? change at the move, file / function, size). Then the list of changes for the move task (re-pin to `v0.2`).

## Done when

- [x] Points 12–16 and point 10 answered; 0284's answers re-checked against round 3
- [x] Verdict + paste-ready lines for the reply; report pushed to the branch with `[skip ci]`; TASKS.md row "done –
      findings"

**Running beside it (29 Nov 23:2x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) – holds the version claim (0.2.295) ·
**0381a** hide_viewport (`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`,
`surroundings.py`, `lifting.py`, `lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`)
– done, waits for the claim · **0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`,
`web/fr_tools.js`) – done, waits for the claim · **0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done,
waits for the claim · **0399** small follow-ups (`setup_crane.py`, `ops_motion.py`, `__init__.py`, `tools/make_test_mill.py`
+ the test-mill STEPs, `tools/machine_parts.py`) · **0359** assets P6 (`assets.py`, `ops_assets.py`, `ui_assets.py`,
`assets_looks.py`) · **0408** cable-lay sea side (`core/catenary.py`, `paths_sea.py`, `paths.py`, `core/paths.py`,
`core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`, `paths.py` drum entry) · **0410** picker names
(`ui_material_picker.py`) · **0411** hunt 10 (no code; branch `claude/charming-darwin-uzpcg4`) · **0412** Lifting L7 (new
`lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a** old-project
cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`, `ops_waycover.py`;
`handlers.py`, `joints.py`, `machining.py` after 0381a) · **0413** house re-pin (`tests/data/house/`, the example house,
the tour's house stop) · waiting: **0397 → 0401** Sea S0 / S1 (`surroundings.py`, `core/sea.py`) after 0381a, **0358**
assets P4 (`installer/`, `tools/build_release.py`, `tools/release_tools.py`) after 0400. **Monday 30 Nov: 0340** (import +
looks: `importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup), then 0342 → 0341 → 0345.
Research beside each other (no code on `main`): **0414** open-points re-check · **0415** Stress view speed · **0416**
baseline readiness · **0417** next Blender version · **0418** tbf 0.2 round 3 review.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker session (Claude Code on the web), 29 Nov 2026. Read: `toolbox-format` branch `task/0011-format-0.2`
at `2d75031` (CHANGELOG 0.2 points 1–16, R1–R5 and the round-3 review fixes; FORMAT.md 2, 6.3, 6.4, 7.4;
`tbf/folder.py` `ensure_folder`, `take_up`, `send_reply`, `job_age`, `clean`, `_delete`), Fresing Render `main` at
`446a543`: `core/toolbox.py`, `core/tbf/detect.py`, `blender/toolbox_inbox.py`, `ops_toolbox.py`, `lock.py` (ALLOWED),
`ui_house.py`, the installer and uninstaller, `pccheck/checks.py` `house.toolbox`, task 0284's report. No code changed.

### In short (for the lead's answer): **OK with open points**

No rule of round 3 that does not fit Fresing Render; nothing that must change in the format before the tag. Point 10 is
**no blocker**. Round 3 shows two faults in **our** code that the move fixes (a held file can end a house `wrong-type`
today; a held manifest sends the bake to Documents instead of back) – ours, not the format's. Lines to paste:

1. **12** Fits. Our reader already takes an empty `job.json` as "not there yet" (no status, the next look tries again;
   test `test_an_empty_job_json_is_not_there_yet`). Nothing to change but the 30-day clean by the newest file (P25).
2. **13** Fits, and it finds two faults in our own code: (a) our copy of `detect.py` (0.1.1) reads a held `.hpscene` as
   "not a zip", so a virus scan at the wrong moment ends a house `wrong-type` – fixed by copying 0.2's `detect.py`;
   (b) our own `send()` takes a held manifest as "none", and the bake then goes to Documents instead of back to House
   Planner. At the move the reply waits (job stays `working`, the result kept) and is sent again at the next look.
3. **14** Fits. On `"newer"` Fresing Render stops watching its inbox (it would refuse newer jobs as `bad-job`) and says
   once, in the status bar and the House panel: "The other Toolbox tools are newer than this Fresing Render – update
   Fresing Render to take houses from House Planner again." The installer prints the same line.
4. **15** Fits. We delete job folders in three places (inbox clean-up, `uninstall()`, the Windows uninstaller); all
   three will delete `job.json` first.
5. **16** Fits; every copy of Fresing Render can do every job, so no `mine` is needed. One case of ours we will handle
   ourselves: a copy in the Client view cannot press Bake now – it will leave new and left jobs alone instead of holding
   them (no format change).
6. **10** No blocker. Several copies happen (each start from the shortcut is a process; two windows of one Blender,
   the render queue and the PC check are not extra copies). With 0.2 we stop deleting `alive.json`: House Planner says
   "open" up to 30 s too long – harmless. A finished job losing its files at once loses the user nothing (House Planner
   keeps the house; the bake goes back as a reply or into Documents). Wording wish, text only: "Whether `alive.json` is
   there never decides that a job has ended or was left; only the status does (6.3, 7.1)."
7. **Our 0.1 wishes** stay open and are fine for 0.3: the 5-minute wait after a restart (our panel will say "comes back
   in N min"), and a built-in type for Fresing Render's 3D page (own types may not use `head_matches`).
8. **Tests:** the branch's Python tests ran green with Blender 5.2's Python 3.13 (301 passed); the browser tests were
   not run here (no Playwright for Python on this machine).

### Per point

| Point | Fits? | What Fresing Render does today (v0.1.1) | Change at the move – file / function | Size |
| --- | --- | --- | --- | --- |
| **12** empty `job.json` | yes | `read_doc` raises `OSError` for an empty file; `_new_jobs` skips it (`except OSError: continue`), writes no status; `_adopt`, `begin` the same | none for the reading; `Inbox.clean` by `job.json`'s `created`, else the newest file (P25, already listed in 0284) | – |
| **13** a read error is no verdict | yes | (a) `core/tbf/detect.py` `zip_index` / `Sniff.names` / `zip_json` swallow `OSError` → "not a zip" → `take()` ends the job **`wrong-type`** (final) when Windows Defender holds the fresh `.hpscene`; (b) `read_tool` returns None on `OSError` → `all_types` drops a tool's own types, `send()` raises `ValueError` "no readable manifest" → `Inbox.reply` keeps the bake in Documents and ends `done` "kept as …"; (c) a held `status.json` read in `_held` / `begin` / `_adopt` / `clean` is "try again" already | (a) copy 0.2's `detect.py` (passes `OSError` on; `take()` → next look); (b) `read_tool` passes `OSError` on; `Inbox.reply`: on a read error leave the job `working` ("Sending the bake back…", rewritten every 2 min), keep the result out of the temp folder (today `toolbox_inbox.tidy_bake` deletes `run["temp"]` 0.2 s after the bake – move the `.hpbake` to the kept folder first) and call `reply` again from `look()`; only a `ValueError` (House Planner does not take it) keeps it in Documents. `toolbox_inbox._finish_bake` (line ~420) is the one caller | medium (~60 lines + tests) |
| **14** marker newer | yes | `ensure_folder` writes the marker only when missing (never over another version) | `core/toolbox.ensure_folder` as the reference (`ok/made/moved/newer`, `OSError` when held = try again); `Inbox.start`: `"newer"` → `problem` = the line in paste point 3, `started` False, no manifest written, no inbox watched (a 0.2 reader would end newer jobs `bad-job`); `toolbox_inbox`: report it once per start (`report()`) and show it in the House panel even with no job (`ui_house` polls on `to_show()` only: add `problem`); installer (`Install-FresingRender.ps1` ~line 425) prints it | small |
| **15** `job.json` first | yes | `core/toolbox._remove_tree` deletes in folder order: `Inbox.clean` (job folders), `uninstall()` (the whole tool folder), `send()`'s clean-up after a failed send (`job.json` is written last there, so fine); `Uninstall-FresingRender.ps1` deletes `tools\nl.fresing.render` with one `[IO.Directory]::Delete(…, $true)` | `Inbox.clean` and `uninstall()`: per job folder `job.json` first, then the rest (the reference `_delete`; nothing else when `job.json` cannot go now); the uninstaller: first every `inbox\*\job.json` (plain files only, links skipped as now), then the folder – needs the independent Windows review of section 6 | small |
| **16** `mine` | yes | n/a | none for the format. Our own case: a copy whose project is in the **Client view** cannot press Bake now (`fresing.toolbox_start` is not in `lock.ALLOWED`) but today still claims new jobs and would hold them. At the move: `_new_jobs` skips claiming while the Client view lock is on, and `take_up(…, mine=lambda job: not client_view)`; the panel says "Leave the Client view to bake the house waiting" | small |

### Point 10 – several copies and `alive.json`

- **Can it happen:** yes – two starts from the shortcut are two Blender processes, each with its own `Inbox` on the
  same folder. Not extra copies: a second window of one Blender (one process, one `Inbox`), the render queue and the PC
  check (background Blender: `toolbox_inbox.wanted()` is False; the PC check's `house.toolbox` and the test tour use a
  Toolbox folder of their own).
- **alive.json:** with 0.2 we stop calling `remove_alive` (`toolbox_inbox.closing`, `use_folder`). Effect: House
  Planner may say "Fresing Render is open" up to 30 s after the last copy closed; the house waits in the inbox either
  way. Today's `_others()` check (which leaned on the delete) goes with the 5-minute take-up.
- **Files gone at once (P30):** `Inbox.finish` deletes a final job's files right away (keeps `job.json`, `status.json`,
  `cancel.json`). What is lost: only Fresing Render's copy of the `.hpscene` in the inbox. House Planner keeps the
  house; the bake goes back as a reply job, or into Documents\Fresing Render\House bakes. After a `failed` bake House
  Planner sends again – as today.
- **One real loss, rare:** a copy blocked by one long bake step (> 5 min, a big atlas on the processor) cannot rewrite
  its `working`; a second copy then takes the job up and ends it `failed`; the first copy's reply job still arrives at
  House Planner, its `done` is not written over the final. Correct by the format; noted in 0284 already.
- **Verdict:** open point we can live with until 0.3, **not a blocker**. Wording wish (text only, 6.4): "Whether
  `alive.json` is there never decides that a job has ended or was left behind; only the status does (6.3, 7.1)."

### 0284's answers re-checked against round 3

| 0284 said | Round 3 | Now |
| --- | --- | --- |
| folder mark: rewrite when another version | R3: only when **older**; newer = tell the user | row corrected (point 14 above) |
| empty `job.json` already "not there yet" | R1 confirms | unchanged |
| P20 short file → `bad-job` at once | unchanged (an empty `job.json` is the only exception) | unchanged |
| `_adopt` → 5-min take-up | point 16 adds `mine` | + the Client view case |
| P25 clean by `created` | R4: and `job.json` first | + point 15 |
| W3 refused write kept and retried | `send_reply` throws with nothing written on a read error | our `reply()` must retry (point 13b) – **new** |
| `detect.py` / `names.py` copied | R2: `detect.py` passes read errors on | copy it – fixes a fault of today (point 13a) – **new** |
| point 8: read `status.json` before every write; skip when final | a status that cannot be read now = not written (not final) / throw (final) | same change, now also for a held status |
| wish: 5-min wait after a restart | not taken in (6.3 unchanged) | open, fine for 0.3; panel line "comes back in N min" |
| wish: built-in type for the 3D page (+ iges, 3mf, mp4) | not in `types.json` (15 types, unchanged) | open, fine for 0.3; `ext:` works meanwhile |

### Changes for the move task (re-pin `v0.1.1` → `v0.2`)

1. Copy 0.2's `tbf/names.py`, `tbf/detect.py`, `types.json` into `core/tbf/`; `VERSION` "0.2"; a 0.2 tool reads no 0.1
   file – House Planner and Fresing Render move together (a 0.1 job left in the inbox ends `bad-job`, "another version").
2. `ensure_folder` → `ok/made/moved/newer`; `"newer"`: no inbox, one message (status bar + House panel + installer).
3. `read_tool` / `all_types` / `send`: `OSError` passed on = try again; `Inbox.reply` retried from `look()` with the result
   kept outside the temp folder; `ValueError` only → Documents.
4. Left jobs: `unfinished()` + `take_up()` at start and once a minute instead of `_adopt` / `_others`; `mine` = not in the
   Client view; `_new_jobs` claims nothing in the Client view.
5. Held jobs: rewrite the status every 2 minutes (also `waiting`), read it before every write, never over a final one
   (`_write`, `_flush`); text cleaner of the reference.
6. P20 `bad-job` at once (drop `SHORT_WAIT`); P21 `cancel.json` before taking → `cancelled`; P5 "same in capitals" + NFC in
   `take` / `send`; `safe_name` avoids device names.
7. Clean-up and deletes: `job_age` rules (P25), `job.json` first in `Inbox.clean`, `uninstall()` and the Windows uninstaller
   (independent review: Windows code).
8. Stop `remove_alive` (two calls); drop the tests that expect the delete; keep W3's kept-write behaviour.
9. Tests: a held `.hpscene` (`OSError` in detect) is not `wrong-type`; a held manifest at reply time sends later, once; a
   newer marker; `job.json` first; the Client view leaves a job alone; the PC check's `house.toolbox` and the tour stop
   still pass.

**What changed:** this task file only (report). No code.

**Tested and measured:** toolbox-format `2d75031` on this web machine (4 cores, Linux), Python 3.13.18 (Blender 5.2.3's
version), jsonschema 4.26.0, pytest 9.2.0: `pytest tests --ignore=tests/test_web.py --ignore=tests/test_real_folder.py`
**301 passed in 25.6 s**; `tools/make_samples.py --check`: up to date. Not run: `test_web.py`, `test_real_folder.py`
(browser tests; no Playwright for Python here) – the ToolBox lead reports the branch green on GitHub. Nothing of
Fresing Render run (read only).

**Open points / follow-up tasks:** the move task (list above) after the `v0.2` tag; point 13a is a fault of today's
0.1.1 code (rare: a scanner holding the house file at the moment of the type check) – the move fixes it, an earlier
fix is not worth a task of its own. The two 0.1 wishes go to 0.3.

**Work and runs:** one worker session, no subagents; pushes `[skip ci]` / task files only (no GitHub run).

**Owner's check:** none needed.
