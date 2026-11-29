# 0387 – Animation keeps every edit (hunt 9 F2)

**Who:** worker · **Status:** done (0.2.284) · **Branch:** `task/0387-animation-keeps-edits`
**Started by:** lead, 29 Nov 2026 (0380 hunt 9, fix group F2) · **Model:** Opus · effort Medium
**Area:** Motion lane – `blender/animation.py`, `ops_motion.py`, `states.py`, `ui_motion.py`, `ui_video.py` /
`ops_product_video.py` (row 30's words only), the guide's Graph Editor steps. **Not:** `lead_motions.py`,
`turntable.py`, `ops_main.py` (fix row 2 inside `clear_keys` so its callers need no change – 0389 owns
`lead_motions.py`), `logic.py` (0381a after you).

## Why

Hunt 9 (report `tasks/0380-bug-friction-hunt-9.md`, rows table) found that a user's own key changes are lost without a
word in five everyday actions, and that the Build quietly puts Draft / Preview back to Final / HD. Read each row in the
report (steps, measured, cause) before you start.

## Rows

- **Row 2 (first):** a hand-changed built key is lost when a lead motion slider moves, Make turntable, Hide selected,
  Go to a saved scene or Fit camera to the whole motion. `clear_keys` stores the edits (keys + print per animation) and
  the next Build puts them back.
- **Row 3:** a curve on a channel the Build does not key (camera f-stop, a new curve on a motion empty) vanishes at the
  next Build. In `bake`, copy F-curves of tagged actions that are not in the old PRINT; keep PRINT and the edits per
  animation name. The warning text must then be true.
- **Row 7:** Build & play sets Quality / Size back to the start scene's (Draft → Final, Preview → HD) – the next F12
  took ~30 min. The start shot does not put `OUTPUT_KEYS` back at Build (only Go to scene does), or it says so.
- **Row 17:** Graph Editor shows no curves for a picked part (keys sit on the hidden motion empty). A button "Edit keys
  in the Graph Editor" (sets the filters, selects the motion empties) in 6 Animation (Full access); the guide's steps.
- **Row 27:** "Kept your own change…" is only a passing status-bar line; say it in 6 Animation, a line in X's tooltip
  that your changed keys go, and call or remove the unused `edited_text`.
- **Row 20 (moved here from F6, it is your panel):** the "built … Stop it" box in 4 Motion pushes every sub-panel down;
  draw the state on a fixed row, keep the hint row drawn when empty.
- **Row 30's words in your files:** the fold "Make a product video" with the same button under it; the Client view
  queue line "Render animation in 6 Animation" (6 Animation is hidden there – name what the Client view shows).

## Done when

- [x] Every row fixed or, if a row turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [x] A test per row that fails before the fix and passes after; full suite passes (also on GitHub)
- [x] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow the change (`since=` / `changed=`)
- [x] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
      merged with the version claim, released (CLAUDE.md section 7)

**Running beside it (wave 29 Nov):** 0386 CI (tools only) · 0377 Start & windows (`welcome.py`, `editors.py`,
`ops_settings.py`, `__init__.py`) · **0387** Motion (`animation.py`, `ops_motion.py`, `states.py`, `ui_motion.py`,
`ui_video.py`, `ops_product_video.py`) · **0388** Client view (`quiet.py`, `lock.py`, `keys.py`, `core/keys.py`,
`context_menu.py`, `ui_settings.py` Keys tab only, `queue.py` only if row 14 needs it) · **0389** Left panel (`ui.py`
message rows, `ui_left.py`, `lead_motions.py`) · **0390** Import (`reimport.py`) · **0391** Workspaces
(`core/workspaces.py`, `workspaces.py`, `ops_workspace.py`, `ui_top.py`, `compat.py`, `core/compat.py`, `updates.py`,
one line of `tour.py`) · **0392** CNC (`ops_liquid.py`, `liquid.py`) · **0393** 3D page window (`ui_web3d.py`,
`ops_make.py`) · **0394** Projects (`project_lock.py`) · **0395** Size + Export mesh (`measure.py`, `core/measure.py`,
`ui_measure.py`, new `ops_export_mesh.py`, one File-menu line in `ui_topbar.py`) · **0376** Flex (`flex.py`,
`core/flex.py`, `core/flex_kinds.py`, `ops_flex.py`, `ui_flex.py`, `cable_looks.py`) · **0378** Clash (`core/clash.py`,
`blender/clash.py`) · **0382** 3D page light (`web3d_env.py`, `web3d.py`, `core/web3d.py`, `web/fr_page.js`) · **0357**
Settings (`ui_settings.py` except the Keys tab, `prefs.py`; `ops_settings.py` only after 0377 merged) · **0361** Assets
light (`world.py`, `surroundings.py` backgrounds; `web3d_env.py` only after 0382 merged) · **0363** Assets learning +
looks (`learning.py`, `ops_learning.py`, `marine_looks.py`, `toolmarks.py`, `weld_looks.py`, `chips.py`, `decals.py`;
`cable_looks.py` only after 0376 merged) · **0381a** after 0387 (`logic.py`, `pccheck/heavy.py`).
Shared files only additively, each in its own spot: `props.py`, `ui.py` (own panels / rows), `core/functions.py`,
`tour.py`, `pccheck/checks.py`, the guide. **`lock.py` belongs to 0388 this wave:** a task that needs a `lock.ALLOWED`
entry names it in its report and adds it after 0388 has merged (merge `main` first). Whoever merges second updates its
branch to `main`; one merge at a time via `tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 29 Nov 2026.

**What changed:**

- **Row 2 – edits survive whatever takes the Build off.** `animation.clear_keys` now keeps the keys changed by hand
  (and the curves added by hand, row 3) of the built animation under its name in the scene property `fr_anim_edits`
  (packed key arrays + the print of what the steps had made); the next Build of **that** animation puts them back. So a
  lead slider, Make turntable, Hide selected, Go to a saved scene, Fit camera, a model change, building another
  animation … all keep them; only **Stop animation** (the X / "Stop it to move joints by hand", `clear_keys(forget=True)`)
  and Remove animation let them go. Renaming the animation carries them (`props._renamer`). Fixed inside
  `clear_keys`, no caller changed (lead_motions.py / turntable.py / ops_main.py untouched).
  A lead slider or a start scene that moved the joint changes the **first** keys the steps make, so a whole-curve print
  no longer matched: the Build now also stores one 32-bit print per key (`fr_anim_key_prints`, curves up to 2,000
  keys, NumPy, base64) and puts an edited key back **key by key** where the steps still give the same key there;
  a key whose own step changed is replaced and said ("Build replaced your own change …").
- **Row 3 – curves of your own.** Curves in a built action that the Build did not write (the camera's f-stop, a new
  curve on a joint's helper) are kept and come back at the next Build (on a channel the steps key by then: theirs win,
  said). Building another animation no longer says the wrong "steps changed"; it says "Your own change to the keys of
  'Boom up' is kept for its next Build", and Build "Boom up" brings it back.
- **Row 7:** `states.apply_shot(..., output=False)` at Build: the start scene no longer puts Quality / Size / Shape
  back (Go to the scene still does).
- **Row 17:** **Edit keys in the Graph Editor** (6 Animation under Fit camera, Full access only, `fresing.anim_graph`):
  shows and selects the hidden motion helpers of the joints that move the selected parts (all built joints when
  nothing is selected), turns the timeline into a Graph Editor (or uses one that is open), Only Show Selected +
  Show Hidden, View All. The helpers are hidden again when the Build comes off. Guide steps under the new anchor
  `own-keys`; function entry `animation.graph_keys`.
- **Row 27:** the Build's message line says "· your own keys of joint 'Boom' kept"; 6 Animation's state row says
  **Built with your own keys**; an unbuilt animation with kept edits says "Your own keys of … come back at the next
  Build & play" in the hint's place; the X's tooltip (dynamic `description`) names the built animation and "Your own
  change to the keys of joint 'Boom' goes too" (`edited_text`, now used).
- **Row 20:** 4 Motion's built box is gone: one row that is always there under Everything back to CAD position –
  built: the button **Stop it to move joints by hand**; not built: "No animation built: joints move by hand".
- **Row 30 words:** the fold is "Product video settings" (the button under it stays "Make a product video"); the
  queue's line says "Animations: Make (top right) > Render animation" (6 Animation is hidden in the Client view).
- PC check `animation.user_keys`: also the edit after a lead slider, Quality / Size kept, the Graph Editor's target.

**Tested and measured** (4-core web machine, test crane, Blender 5.2.3 as a module):
`tests/test_anim_keeps_edits.py` – 17 tests, one per row / way (lead slider, turntable, Hide selected, Go to scene,
Fit camera, Stop, save + reopen, rename + remove, camera f-stop, curve on a helper, two animations, Quality / Size,
Graph Editor, 4 Motion rows, X tooltip, 6 Animation message, row 30 words); all fail on `main` (the functions or the
behaviour are new). `tests/test_user_keys.py` adjusted (Stop = `forget=True`). Locally the 126 test files that touch
the animation, functions and guide tests, precheck. Screenshots (`tools/ui_screens.py`, tabs 4 and 6): the fold and
button in 6 Animation checked; 4 Motion's body is drawn folded in that tool's picture, its rows are checked by the
drawing test instead.

**Runs:** 2 (+2 job re-runs). Run 46209460281 (`[full run]`): every job green except test group 3, stopped at
GitHub's 40-min job limit at 94 % (two orphan Python processes at the cancel); re-run of that job green in 29 min.
Run 46219006370 (merge + 0.2.284): a full run, not a catch-up – the precheck counted my edit of a comment beside a
`changed=` stamp in `core/functions.py` as a code change (keep a stamp's line otherwise unchanged); group 3 again
stopped at 40 min, at 88 %, in the last files (web 3D page / weld tests, two orphan Python processes); re-run of that
job green in 29 min, fast-forward to `main`, release 0.2.284 published (docs run 46224655457). Other tasks' group 3 took 19–37 min the same night.

**Open points / follow-up tasks:**
- **For the CI lane (0386):** test group 3 is near GitHub's 40-min job limit (33–37 min in other runs) and twice
  stopped at the limit here with two orphan Python processes left – both times while its last files ran (web 3D page
  tests, weld helpers); worth a look whether one of them waits on a helper.
- Row 20's second half (Show on "4 hidden, in use" moves the Learning hub, `ui_top.py`) is 0391's file – not done here.
- No **tour stop** for Edit keys in the Graph Editor: it needs a built animation, Full access and a Graph Editor area;
  the tour's "joint" stop shows the same Build. Its function entry names the PC-check line instead.
- No `lock.ALLOWED` entry needed (the button is Full access only).

**Owner's check:** in Full access build "Boom up", select the boom, press **Edit keys in the Graph Editor**, drag the
last key, then move a lead motion slider and Build & play again: the boom ends where you dragged it.
