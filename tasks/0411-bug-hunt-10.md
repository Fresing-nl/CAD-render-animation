# 0411 – Bug and friction hunt round 10 (findings only): the 29 Nov wave used together

> **Owner's picks 30 Nov 01:0x (lead's box) and the lead's fix tasks:** row 5 – the 3.05 m clearance is checked against
> everything except the crane's own parts, its rigging, the load and the ground / quay (→ 0424) · row 23 – Animator
> and Video producer get the Vessel at work step, 3D page + Film and the weather extras (→ 0429) · row 13 (lead's
> choice) – no key opens Blender editors in the Client view (→ 0421). Tasks: F1 → 0419, F2 → 0420, F3 → 0421,
> F4 → 0422, F5 → 0423 (+ 0415 V3), F6 → 0424, F7 → 0425, F8 + F12 + rows 24/25 parts → 0426, F9 → 0427, F10 → 0428,
> F11 → 0429; row 7's import copy names → 0345; row 24's second "Welded frames & structures" group → 0287; row 25's
> "Own folder: Ren…" → 0430; the Materials detail cut → 0410.

**Who:** worker · **Status:** done – findings (29 Nov) · **Branch:** `task/0411-bug-hunt-10` (task file + report only, `[skip ci]`)
**Started by:** lead, 29 Nov 2026 · **Model:** Opus · effort High
**Area:** none – findings only, no code. Work on the **newest `v0.2.*` tag at your start** (0.2.293 or newer – say which),
not on `main` (other tasks merge meanwhile).

## Goal

Sixteen releases since 0380's hunt (28 Nov, on `v0.2.270`) – find what broke or got awkward when they are used
together, as 0380 did: as a **sales person** (not technical), a **CAD engineer new to rendering** and a **skilled
animator**, one helper each, each with its own fresh settings folder of the real app.

## Scope

- Everything merged since 0380: 0372 weld check speed, 0374 cable-lay line, 0355 assets bring / keep / update, 0375 sea +
  Vessel at work, 0349 lifting L6b, 0347 coolant B2, 0371 demo kit, 0353 format number on outputs, 0379 PC-check lines,
  0377 start + windows, 0393 3D page window, 0394 lock at quit, 0390 model update keeps names, 0387 animation keeps
  edits, 0378 clash small points, 0388 Client view lock / Back / **F12 = the app's render in Full access**, 0389 messages
  + Client-view Play, 0376 hoses + cables, 0392 coolant Esc / Flow, 0361 pack light pictures, 0395 size line + Export
  mesh, 0391 Animator = Video producer's tools, 0363 pack in Learn; **0357** Settings > Assets if your tag has it.
- **Re-check 0380's rows** (fixed / partly / still there) – especially rows 1–7 (the lift-path crash, animators' keys,
  the Client view leaks, Back from Modeling, Build & play resetting picture quality).
- **The app without the pack and with the test pack** (`tools/make_test_assets_pack.py`): nothing pink, nothing locked,
  the Settings switch.
- Big model: the stress model – import, update, drag, clash, save, web export (numbers next to 0380's).
- Old projects: only "opens without a crash or says re-import" (CLAUDE.md section 6 – the baseline rule).
- Never the owner's files; the private vessel only if your session has `smholte/fresing-render-vessel` attached (skip
  it otherwise and say so).

## Report

A table like 0380's: row, persona, steps to repeat, what happens, expected, how often, severity (crash / lost work /
wrong / friction), lane, file if known. An **"In short (for the owner)"** list at the top. Then proposed **fix tasks
grouped by lane** (F1, F2 …) so two never share a file, model · effort each – and **name every file the running tasks
of the "Running beside it" block hold**, so the lead can order them. No fixes.

## Done when

- [x] The table, 0380's rows re-checked, fix tasks grouped by lane; small pictures in `tasks/img/0411_*`
- [x] Report filled in, pushed to the branch with `[skip ci]`; TASKS.md row "done – findings"

**Running beside it (29 Nov 22:3x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0357** assets P3 (`ui_settings.py`, `prefs.py`, `assets.py`, `ops_assets.py`, `ui_assets.py`,
`core/assets_view.py`, `tour.py`, `gpu_choice.py`, `__init__.py`) – holds the version claim · **0381a** hide_viewport
(`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting.py`,
`lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`) – done, waits for the claim ·
**0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`, `web/fr_tools.js`) – done,
waits for the claim · **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) · **0399** small follow-ups
(`setup_crane.py`, `ops_motion.py`, `tools/make_test_mill.py` + the test-mill STEPs, `tools/machine_parts.py`) ·
**0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done, waits for the claim · **0397 → 0401** Sea S0 / S1
(`surroundings.py`, `core/sea.py`) after 0381a · this wave: **0408** cable-lay sea side (`core/catenary.py`,
`paths_sea.py`, `paths.py`, `core/paths.py`, `core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`,
`paths.py` drum entry) · **0410** picker names (`ui_material_picker.py`) · **0411** hunt 10 (no code) · **0412** Lifting
L7 (new `lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a**
old-project cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`,
`ops_waycover.py`; `handlers.py`, `joints.py`, `machining.py` after 0381a) · **0359** assets P6 (`assets.py`,
`ops_assets.py`, `ui_assets.py`, `assets_looks.py`) after 0357 · **0358** assets P4 (`installer/`, `tools/build_release.py`,
`tools/release_tools.py`, new `assets_install` files; workflows after 0400). **On Monday 30 Nov 0340** (import + looks:
`importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup) starts.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 29 Nov 2026. Hunted on the tag **`v0.2.293`** (e6c8876),
on the 4-core web machine (15 GB, no graphics card). The real app ran under xvfb, so drawing went through llvmpipe and
its times are not the owner's RTX 3090. Three helpers and the stress run shared the machine (load 7–12). Blender as a
Python module was used for the logic checks. **0357 (Settings > Assets) is not in this tag** (it came in 0.2.294 after
the start), so the Settings switch was not checked.

**What changed:** nothing in the app. This report, five small pictures in `tasks/img/0411_*`, and the TASKS.md row.

### In short (for the owner)

- **No crash this round.** 0380's crash (lifting plan, Go there, Ctrl+Z) is gone.
- **Three ways to lose work:**
  - **Saving over a colleague's open project.** A project a colleague has open ("in use by …") can be saved over with
    Ctrl+S or File > Quit > Save. Nothing in the workspaces Welding / Machine builder shows that it is in use; the line
    sits only in the folded 1 Import (row 1, picture). This is older than this wave, but nobody had tried it.
  - **Learn > Open a copy twice.** With the assets pack, a second "Open a copy" of a Fresing project writes over the
    copy you saved, without asking. The copy lives in a hidden settings folder (row 2).
  - **Client view, Shift+H.** In the locked view, Shift+H hides the whole model. Right-click > Show all does not bring
    it back. Saving keeps it empty. Only Blender's Alt+H brings it back, and that also shows four helper objects
    (row 3, picture).
- **Hand-edited keys are now kept in all the cases 0380 found.** Two new edges still lose them: renaming a joint, and
  adding or deleting a key followed by a lead motion. The message then gives the wrong reason (rows 4, 15).
- **Lifting plan: Clearance is red on every lift.** The 3.05 m power-line distance is also checked against the crane's
  own mats, its own upper frame and the quay (row 5, picture).
- **"Overlaps in the model itself" finds 15 overlaps in the app's own AT-40 crane.** The user cannot fix those. On a
  steel structure the list grows to 394 rows in one flat list (row 6).
- **Size in Measure does not work in the Client view**, although What's new says it does: nothing can be selected
  there (row 8).
- **Big model:** the 11,228-part stress model passes every step, with the same 42 clashes. The model update keeps the
  names now, but renaming the parts one by one cost ~8 s and grows with the square of the part count. "Remove old"
  went from 11.9 s to 37 s (row 10).
- **Good news:**
  - 0380's rows 1–7 all hold.
  - Of 0380's 31 rows, 24 hold, 5 partly, 1 still stands (the panel that jumps), 1 was not re-checked (needs a
    graphics card).
  - 56 old projects (made with 0.2.270) open without an error, and all 52 of their animations build.
  - With the test pack: nothing pink, nothing black, nothing locked. A project made with the pack opens complete
    without it, and renders the same.

![File > Quit on a project a colleague has open: Save is the default, nothing says it is in use (row 1)](img/0411_save_over_colleague.jpg)

### Rows (worst first)

Who: **S** = sales person (Sales, Client view), **E** = CAD engineer (Essentials, Machine builder, Welding), **A** =
animator (Video producer, Animator, Full access), **M** = main session. "(code read)" = the cause found by reading
only; everything else was seen. Repeat cases: hA = sales pass, hB = engineer pass, hC = animator pass. Their scripts
stayed in the session's scratch folder; the cases are written so they can be repeated by hand.

| # | who | what you did → what happened | what should happen | how often | smallest repeat case | kind | hurts | lane | proposed fix (one line) | where |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | E | Open a project a colleague has open (their `.inuse`, fresh). In Welding / Machine builder nothing says "In use by" – the line is only in the folded 1 Import; the left panel shows an old message saved with the file. Change something, **Ctrl+S** or **File > Quit > Save** (the blue default) → **saved over the colleague's project**. `fresing.save` checks only the newer-project rule (code read, confirmed) | Saving over a project someone has open is refused ("In use by anna.berg – Save As…"); the in-use state on a fixed row in every workspace | 1 of 1 seen; Ctrl+S by code read | hB: copy a .blend, write `<file>.inuse` of another user, open, change, Quit > Save | **lost work** (a colleague's) | 3 | Projects (shared folder) | Refuse in `fresing.save` as `compat.refuse_save` does; warn in `save_pre` for Blender's quit dialog; the in-use line on the left panel's message row | `project_name.py` `FRESING_OT_save.execute` ~149; `project_lock.py` `other_user` ~75 / `warning` ~134; `ui.py` ~259 (only place drawn) |
| 2 | S | With the pack: Learn > **Open a copy**, change, Ctrl+S (saves into `<config>/fresing_learning/Fresing project <id>.blend`, a hidden folder), Learn > Open a copy again → **the saved work is overwritten** without a question (the file was not dirty). The pack's file stays untouched (same sha256 / mtime) | Open a copy gives an unsaved project (Ctrl+S asks where), or a new numbered file | 1 of 1 | hA: as described | **lost work** | 3 | Learning / Assets | Load the copy, then clear the file path (an untitled project) – or number each copy | `learning.py` `project_copy` ~173; `core/assets_small.copy_name` ~90 |
| 3 | S | **Client view, Shift+H** over the view → all 38 parts hidden ("38 object(s) hidden"). Right-click > **Show all** does nothing (it only undoes the view-only hides). Ctrl+S saves it empty; reopened still empty. **Alt+H** brings it back and also shows "Joint Boom (motion)", "Joint Trolley (motion)" and both cylinder helpers | The customer cannot empty the locked view; Show all always brings everything back; helpers never show | 2 of 2 | hA: Client view, mouse over the view, Shift+H, right-click > Show all | **lost work** (a locked project's look) | 3 | Client view lock | Send H / Shift+H / Alt+H to the app's view-only hide / Show all outside Full access (as the right-click menu does) | `lock.py` `BLENDER_KEYS` ~500 (H keys left to Blender); `context_menu.py` `ctx_show_all` |
| 4 | A | Build "Boom up", change the last Boom key (0.611 → 0.444), **rename the joint** "Boom" → "Boom arm", Build again → key back at 0.5236, "Build replaced your own change … : the steps that make them changed" (no step changed) | A joint rename keeps the edit | 2 of 2 | hC (module): as described, with the joint renamed while built or after Make turntable | **lost work** | 2 | Motion (animation) | Key the stored edits and prints by the joint's id instead of the helper's object name "Joint X (motion)" | `animation.py` `_built_curves` ~458 (`OB:<name>`), `_stash` ~593, `_keep_edits` ~627; `joints.py` `rename` ~1610 |
| 5 | E, A | Lifting set, "Lift Pump skid", **Check along the path** → **Clearance red** on every set-down point tried: "0.77 m: FR shackle Pump skid C (FR shackle Pump skid C) to Tour crane mat 4, 3.05 m needed – red, your limit is 75 %"; at frame 1 "UPPER FRAME … to FR Quayside: contents 1.15 m". The hook bar reads "38 % · clearance: red", the plan "worst red" | The 3.05 m (power lines) is not checked against the crane's own mats, carrier, rigging and the quay; a lift the chart and mats allow is not red. Words without "%" and without the name twice | 2 of 2 | hB: tour set "lifting", Check along the path | wrong | 2 | Lifting | Leave the crane's own parts, its rigging and the surroundings out (or check only parts marked as hazards – owner); plainer words | `lifting_zones.py` `clearance_for` ~266 (`obstacle_objects`); `core/lifting_zones.py` words ~460–475 |
| 6 | E | 6 Animation > Clash check, tick **Check overlaps in the model itself**: lifting set → 29 rows, **15 in the app's own AT-40** (chassis × cab 380 mm, × bonnet 380, bonnet / cab × tyre 367, × rim 150, hook block × hook 63, six 1 mm lugs …), 12 in test_loads (container shell × corner castings 25 mm ×8, IBC cage × eyes 5–6 mm). Stress small: **394 rows** in one flat list (HEB × deck plate …, median 8 mm), the check 18.6 → 59.7 s. Hub crane: 0 (good) | Built-in cranes and loads are clean; a structure's member-into-member nodes grouped ("HEB 300 × DECK PLATE: 28 pairs") | deterministic | hB: lifting set / stress small, the tick | wrong / friction | 2 | Clash + Lifting models | Fix the lifting_model and test_loads shapes; group model rows by name pair, deepest first | `lifting_model/mobile.py`, `common.py`; `blender/clash.py` model rows ~1909; `ui_clash.py` ~143 |
| 7 | E | File > **Export mesh…** OBJ / glTF of the crane → names "BASE.001", "BOOM.001"; a bolt "ISO 4762 M24 x 60 - 12.9" becomes "…- **12.004**" (grade gone); materials "paint_satin.001". STL one-file-per-part names are right. The import's own copies already eat the ".9" (seen in Full access) | Names as in CAD | 3 of 3 | hB: crane, Export mesh, OBJ, Whole model, `grep "^o "` | wrong | 2 | Export / Import | Rename nodes / "o" lines after writing (or give the originals a temporary name); the import keeps "…12.9" | `ops_export_mesh.py` `_copy` ~163, `steps` ~323; the import's copy names in `build.py` (0340's) |
| 8 | S | Client view, click the boom, open **Measure ▾** → "Size: select a part, subassembly or model" stays grey: nothing can be selected there. In Sales: "Size: 7 750 × 900 × 875 mm", the click copies it. What's new 0.2.291 says it works in the Client view | Size of the clicked part, or of the whole shown model | 3 of 3 | hA | wrong | 2 | Measure / Client view | When locked, size the part under the last click or the whole shown model; or take the promise out | `measure.py` `selection_size` ~1291; `lock._hold` ~280 |
| 9 | A | Coolant: Build & play (the work-out starts), change **Flow** or **Detail** while it runs → it finishes with the old setting (56–82 s), then the result is dropped; the left panel says "Coolant liquid worked out in 59 s", the status "Not worked out for this Build yet", nothing drawn; it starts again only at a frame change, from 0 % | A change during the work-out restarts it at once (or right after); never "worked out" for a dropped result | 2 of 2 | hC: tour "liquid", Draft, Build & play, Esc, change Flow, wait | wrong / friction | 2 | CNC (coolant) | `settings_changed` while running: cancel and `request()` again, or a restart flag `_start_timer` honours | `liquid.py` `settings_changed` ~1371, `_start_timer` ~1095; `ops_liquid.py` modal ~100 |
| 10 | M | Stress model update (0.9 % changed): **"remove old" 37.0 s** (0380: 11.9 s; model update 131 s vs 137 s). 0390's `_take_names` renames one object at a time; measured alone (module, bare objects): 2,000 renames 0.27 s, 5,000 1.55 s, **11,000 7.9 s** – it grows with the square of the count. The rest of the gap is likely the machine's load (**suspected**) | Keeping names costs a second or two | 1 of 1 | M: `tools/ci_stress.py`; the rename loop alone in a module script | friction (speed) | 2 | Import (reimport) | Measure `_take_names` on the stress model; rename only where needed, in one pass Blender does not re-sort, or name the new objects right when they are built | `reimport.py` `_take_names` ~977, "remove old" lap ~1129 |
| 11 | A | Full access, select BOOM, **Edit keys in the Graph Editor** → the timeline strip becomes the Graph Editor, ~60 px tall in an 1800 × 1400 window; with the channel list and side panel ~25 px is left for the curve, which looks flat | Curves at a size you can work with | 1 of 1 | hC: hub, Build "Boom up", the button | friction | 2 | Motion | Open it maximised (or the strip taller while it is a Graph Editor); Back / Esc returns | `ops_motion.py` `_graph_area` ~1240, `anim_graph` ~1213 |
| 12 | S | With the pack: Fresing > **Learn…** (776 × 581) → the "Fresing projects" list is ~30 wheel steps below the edge, after ~60 tour sets with test words ("Coolant liquid – six checks", "Import again and Up axis") and cut titles ("…the KB-20 from its bare ST…") | Fresing projects in sight at once | 1 of 1 | hA: `FRESING_ASSETS` = test pack, Learn… | friction | 2 | Learning | Draw Fresing projects right under the lessons; fold the long sample list | `ops_learning.py` `draw_lessons` ~380–433 |
| 13 | S | Client view, a stray key turns the main view into a Blender editor: **Shift+F4** Python console, **Shift+F7** Properties, **Shift+F11** Text editor, **Shift+F12** Dope Sheet – the app offers no way back (only Shift+F5). **T** hides the left panel (Play), **N** the side panel, **Ctrl+Space** maximises (timeline gone) | The main view stays the 3D view in the Client view | 4 of 4 | hA: Client view, mouse over the view, Shift+F7 | friction | 2 | Client view lock | Swallow the Shift+F keys, T, N and Ctrl+Space outside Full access, or let the lock's guard put the 3D view back | `lock.py` `BLENDER_KEYS`, `_guard` ~349 (only the Outliner) |
| 14 | S | **Left panel jumps at every message** (0380 row 20 still stands): under Live preview the message grows from 2 to 4 lines (lead motion set aside) and shrinks to 1 ("'Boom and trolley' is back"); Workspace and the Learning hub move 20–40 px each time; Sales' "Show" on "4 hidden, in use" removes that line | The panel stays still (CLAUDE.md rule) | always | hA: Client view, a lead slider, then Back to start | looks | 2 | Left panel | A fixed-height message row (2 lines, the rest as tooltip); keep the "hidden" row drawn | `ui_left.py` `FRESING_PT_left_quick.draw` ~410 |
| 15 | A | Add or delete a key (the count changes), or edit the first key, then move a lead slider → Build drops the **whole** edit, also the added key: "the steps that make them changed" | Keep the keys the steps still give alike (match by frame); the true reason ("a lead motion moved the joint's start") | 2 of 2 | hC (module) | lost work | 1–2 | Motion (animation) | `_merge_keys` matches keys by frame when the counts differ; reword the message | `animation.py` `_merge_keys` ~403, message ~690 |
| 16 | A | Add a key beyond the end (frame 76, end 51), take the Build off, Build → the key is kept but **frame_end stays 51**: it never plays or renders, unsaid | The end stretches to the last kept key (as for G-code keys), or a line says so | 1 of 1 | hC (module) | wrong | 1 | Motion (animation) | After `_keep_edits`: `frame_end = max(frame_end, last key)` | `animation.py` `bake` ~1596 |
| 17 | A | Workspace list > **Full access**, then Fresing > **Back to the Fresing window** → lands in **Essentials** (the default), not the workspace left; the tooltip promises "the workspace it was in before". Only Show all of Blender remembers it | Back returns to the workspace left | 2 of 2 | hC: hub in All functions → Workspace > Full access → Back | friction | 1 | Quiet window / workspaces | Store the workspace left when the list switches to Full access | `quiet.py` `KEEP` ~983 / ~1012; `ops_workspace.py` pick |
| 18 | A | Kept edits of an unbuilt animation: 6 Animation says "Your own keys … come back at the next Build & play" with no way to drop them (only Build, then X); X on animation B leaves A's kept edits although its tooltip says they go; right after an edit 6 Animation still says "Built · Space plays it again" | A "Forget" beside the hint; X's tooltip names only its animation | always | hC (module + panel) | small | 1 | Motion | A forget button on the hint row; reword X | `ui_motion.py` ~1258–1265; `ops_motion.py` anim_clear ~1257 |
| 19 | S | Client view after a lead motion: the play button "Back to start to play" is cut to "**Back to sta…**"; after Build & play in Sales and back the button still says it (the `fr_lead_rebuild` flag stays, also in the saved file) and the sliders 70 %; **Space** still runs the playhead while the Build is set aside (nothing moves) | Whole words; the flag goes with a Build; Space does Back to start + Play or nothing | always; 1 of 1; 2 of 2 | hA | small | 1 | Left panel / lead motions | Shorter label; clear the flag when the animation is built again (seen from `lead_motions`); Space while set aside → Back to start | `ui_left.py` `play_button` ~339, `client_play`; `lead_motions.py` `took_off` ~194, `rebuild` ~255 |
| 20 | S | Client view: **Ctrl+G** adds an empty collection to the locked project (2 → 3); Ctrl+L and Shift+S open Blender's menus (no effect); **F9** opens Blender's "Adjust Last Operation" (after Ctrl+Numpad0: "Set Active Object as Camera"); F11 opens an empty picture window | Swallowed like Shift+A | 1 of 1 each | hA | small | 1 | Client view lock | Add Ctrl+G, Ctrl+L, Shift+S, F9, F11 to `BLENDER_KEYS` | `lock.py` ~500 |
| 21 | E | Hoses set: the CAD hose "HYDRAULIC HOSE ARM" starts as Kind "As drawn so far", so the **ID band row is not there** until Hydraulic is picked (then it works). A drag chain read from CAD: "60 x 20 mm (width x height)" then "Nearest standard size: Chain **25 x 50**" (the other way round) | A part named HYDRAULIC HOSE starts as Hydraulic (or a hint shows the band); one order | 4 of 4; 3 of 3 | hB: tour sets "hoses", "chains" | small | 1 | Hoses (0376) | Guess the kind from the name; write the size width × height | `kinds.py` `has_band` ~299; `ui_flex.py` ~93, `cad_links_text` ~103 |
| 22 | A, E | Lift path animation: every "Lift · Luff / telescope k/6" name appears **twice** (luff and telescope share it); the timeline markers are cut to "Lift · Luff /". The count "9 steps (15 joint moves)" matches now | One name per block | deterministic | hB: lifting set, Propose | small | 1 | Lifting | "… 1/6 luff" and "… 1/6 telescope" | `core/lifting_path.py` `_write` ~248 / SUB |
| 23 | A (owner) | Animator and Video producer lack the **Vessel at work step** (`animation.vessel_step`), the **3D page / Film** (`web.export`, `web.film` – Sales has them) and the weather extras as functions (night lights, lightning, mist, hail, heat), which the Thunderstorm / Sea mist / Hail / Hot presets they have do set | Owner decides | deterministic | `core.workspaces.shown_functions(builtin("animator" / "video"))` | friction | 1 | Workspaces | Add the ids to `TASK_WORKSPACES` | `core/functions.py` ~118–135 |
| 24 | S, E | **Small edges:** a newer project (look-only) still offers "Switch to theirs: Machine builder" in the Workspace list; Help > Make demo project…, Cancel, then **Make it** at once is refused ("still stopping … in a moment") although the stop took < 0.5 s (a second press builds, 92 s); a new part without a CAD colour (crane rev B's BOOM.LAMP) gets a **second "Welded frames & structures"** group next to "… #F9A800"; Render this view in Sales showed Blender's "Frame:1 \| Time … \| Mem" over the picture 3.5 s after the end (2 of 2, no mouse move – **suspected**) | Each as plain as the rest | 1 of 1 each | hA, hB | small | 1 | several | Skip the line while `compat.blocked()`; let Make it wait for the stop; a distinct fallback group name; the render-info tick from the render-done handler | `ops_workspace.py` ~153; `ops_demo.py` `execute` ~197; the rules (0287 / 0340); `quiet.py` `render_info` ~501 |
| 25 | all | **Words and edges:** coolant Ctrl+Z note "press Cancel (or Esc) first" (Esc no longer stops it); the lead-motion message in Sales "…took the built animation off (its keys would put the joints back at the next frame)"; the splash What's new box splits "11" / "changed" over two lines; the Materials detail "Semi-gloss paint in …achines and frames" cut in the middle (and "for Colour #333333", 0328 row 18); Make > 3D page "Own folder: Ren…"; File > New project's tooltip "Open the default file."; "Build replaced your own change…" only in the status bar, not in the message row | Plain and whole | always | hA, hB, hC | small | 1 | several (each file's task) | A word pass per file in the task that owns it | `longjob.py` `undo_note` ~20; `lead_motions.py` `BUILT_OFF` ~169; `welcome.py` `SPLASH_WIDTH`; `ui_material_picker.py` ~205–215 (0410); `ui_web3d.py`; `quiet.py` file menu; `ops_motion.py` anim_build |

![Client view after Shift+H: the view is empty; right-click > Show all does not bring the model back (row 3)](img/0411_client_shiftH_hides_all.jpg)
![Lifting set: the lift at its C5 moment, "38 % · clearance: red" (row 5)](img/0411_lift_clearance_red.jpg)
![Edit keys in the Graph Editor: the curves in a ~25 px strip at the bottom (row 11)](img/0411_graph_editor_in_timeline_strip.jpg)
![Client view left panel: start / after a lead slider (4-line message, "Back to sta…") / after Back to start (row 14, 19)](img/0411_client_left_panel_jumps.jpg)

### 0380's rows re-checked

| 0380 row | fixed by | result |
|---|---|---|
| 1 lift path, Go there, Ctrl+Z crash | 0349 | **holds** – Ctrl+Z as a real key twice, Ctrl+Shift+Z, Check, Go there C1, Ctrl+Z: no crash, the result stays |
| 2 edits lost by lead slider, turntable, hide, go to scene, fit camera | 0387 | **holds** – every case kept the edit (real app + module), also another animation and back, save + reopen, undo / redo round Build; new edges rows 4, 15, 16 |
| 3 new curves dropped; edits per animation | 0387 | **holds** – f-stop curve kept, two animations keep their own edits |
| 4 Client view Menu Search / F3 | 0388 | **holds** – F3 swallowed, Menu Search gone from Edit; new leaks rows 3, 13, 20 |
| 5 Client view lead motion loses Play | 0389 | **holds** – set aside, Back to start gives it back, Play plays; also after save + reopen and Sales and back; edges row 19 |
| 6 Back from Modeling | 0388 | **holds** – all 11 Blender tabs → Back → the app's layout; new: Back after Full access from the Workspace list goes to Essentials (row 17) |
| 7 Build & play resets Quality / Size | 0387 | **holds** – Draft / Preview stay; Go to scene puts Final / HD back |
| 8 messages only under 1 Import | 0389 | **holds** for the newer-project note and the last message (Sales, Video producer, Client view); not for "In use by" (row 1) |
| 9 `.inuse` left at quit | 0394 | **holds** – Quit and Don't Save remove it; a colleague's two `.inuse` files stay byte for byte; the window's X not tried (no window manager) |
| 10 AT-40 C1 green vs C5 red | 0349 | **holds** – C1 6.53 t = 38 %, C5 83 kPa = 42 %, both green at frames 1–996 |
| 11 hand-changed lift key not stale | 0349 | **holds** – "Changed since it was checked" |
| 12 ".001" names after an update | 0390 | **holds** – crane A→B→A→A and stress small A→B→A: no new ".00x"; cost row 10, export names row 7 |
| 13 update says nothing about changed shapes | 0390 | **holds** – "14 parts changed shape …", Select changed parts selects 14 |
| 14 Ctrl+F12 starts the whole queue | 0388 | **holds** – only "Boom up" ("2 other jobs … still wait"); a second Ctrl+F12 while rendering waits its turn |
| 15 3D page colours of the weldment | → 0382 | not re-checked (0382 not merged; needs a graphics card) |
| 16 3D page Export below the edge | 0393 | **holds** – Export / Open page first, before and after Build, ticks on |
| 17 Graph Editor curves hard to find | 0387 | **partly** – the button shows the right curves, but in a 60 px strip (row 11) |
| 18 Esc stops the coolant | 0392 | **holds** – Esc stops playback only, the work-out goes on |
| 19 F12 in Full access is Blender's | 0388 | **holds** – the app's render; Blender's under Render > Blender |
| 20 panel jumps | – | **still stands** (row 14); 4 Motion's "built" box is gone (0387) |
| 21 newer-project copy, two popups | 0391 | **holds / partly** – the note says the copy stays look-only, no colleague popup; "Switch to theirs" still listed (row 24) |
| 22 colleague window | 0391 | **holds** – "Someone signed in to their PC as 'anna.berg' …", one Close, Switch to theirs in the list |
| 23 Animator / Machine builder contents | 0391 | **holds** – Animator has all 90 of Video producer's functions; Builder keeps its looks, no "hidden, in use" after import + Sort; gaps for the owner row 23 |
| 24 size, Export mesh | 0395 | **holds** in every workspace but the Client view (row 8); Export STL / OBJ / glTF, mm and m, per part, hidden parts out – sizes right; names row 7 |
| 25 lift pieces names, animation after Remove | 0349 | **partly** – numbered, but each number twice (row 22); Remove takes the animation |
| 26 coolant Flow / Cancel tooltip | 0392 | **holds** – Flow restarts after a finished work-out; Cancel's tooltip right; during a work-out row 9 |
| 27 "kept" only in the status bar | 0387 | **holds / partly** – "Built with your own keys" in 6 Animation, X's tooltip says it; a loss is still only in the status bar (row 25) |
| 28 "Model updated" twice; Client Play ⇄ Pause | 0389 | **holds** – once; Pause while playing |
| 29 Graph Editor stays after Back; Keys button | 0388 | **holds** – the timeline comes back (also in a project saved in Full access); the Blender keys button only in Full access |
| 30 words | several | **partly** – right-click menu "Fresing", "Product video settings", 3D page "Animation" / "Motion sliders", Keys "` (left of 1)" fixed; new words row 25; not every 0380 word re-read |
| 31 "_RestrictData" line at every start | 0371 | **holds** – in none of the helpers' console logs |

### Big model: the stress model

The PC check **Stress** (`tools/ci_stress.py`, the full model: 11,228 placed / 1,995 unique parts, 206 MB STEP) ran on
the shared 4-core machine while the three helpers worked. **Every line OK**; three "slow" against the owner-PC limits,
as in 0380 (solid view and live preview on llvmpipe, the update).

| step | 0411 (v0.2.293) | 0380 (v0.2.270) |
|---|---|---|
| Model made | 82.2 s | 88.6 s |
| Import at Draft | 99.9 s, 2.12 M triangles | 133.6 s |
| Import at Normal | 91.8 s, 4.14 M triangles; from cache 8.1 s | 168.9 s |
| Lists, search, groups | 2.0 s | 2.2 s |
| Select all, hover | 0.7 s; hover 7.8 ms (slowest 17.8 ms) | 0.7 s; 7.5 ms |
| Solid view (llvmpipe) | first picture 15.5 s | 14 s |
| Live preview | first picture 21.6 s | 58 s |
| Joints + Build | 10.5 s (build 1.06 s); playback 29.7 ms/frame | 9.8 s; 23 ms |
| **Joint drag** | **16.1 ms a step** (slowest 36 ms) | 18.1 ms |
| **Clash check** | **64.3 s, 845 moments, 42 clashes** | 61.6 s, 791 moments, 42 |
| **Save / open** | 0.61 s / 1.85 s, 16.9 MB | 0.84 / 2.5 s |
| Backup / undo after Sort | 0.54 s / 0.78 s | 0.7 / 1.05 s |
| Render 4K (CPU, small) | 37.2 s | 43 s |
| **Web export** | **61.1 s, 8.6 MB** | 69 s |
| **Model update** (0.9 % changed) | **131 s** (build new 6.6 s, take apart 4.6 s, **remove old 37.0 s**) | 137 s (5.9 / 5.0 / 11.9 s) |

Peak memory: the app 4.06 GB (web export); with the STEP reader's helpers 5.5 GB (the update). Small stress model with
real clicks (hB): import 48.6 s, update A → B 30.4 s (0380: 40.7 / 47.5 s on a lighter machine), B → A from the cache
3.3 s.

### Old projects (baseline rule: open without a crash, or say "re-import")

The whole test tour was built with **0.2.270's own code** (0380's tag; 56 projects in 310 s, no errors) and every
project was opened in 0.2.293 (Blender as a module, the app's load handlers on): **56 of 56 open**, no traceback and no
error line, none look-only; **all 52 animations build** without an error.

### The app with and without the assets pack

The made-up test pack (`tools/make_test_assets_pack.py`, 37 files) with `FRESING_ASSETS`, three users:
- Without the pack nothing changes: no Fresing projects in Learn, the photo list without Fresing photos, the code looks.
- With it: a new project takes "pack 1.0.0"; marine growth and the Product light come in as packed project copies
  ("FRP …"); the Learn window lists Fresing projects (below the edge, row 12); Open a copy leaves the pack's file
  untouched (sha256 and mtime) – but overwrites the user's copy (row 2).
- Renders with pack looks (Draft, 320–480 px): 0 pink pixels, 0–6 black of 129,600. Reopened **without** the pack the
  same datablocks and pictures are inside and the render is the same (hB: identical).
- An older project (code looks) opened with the pack stays on its code light (the look does not change by itself).
- Nothing locked or greyed in the Materials window or the photo list.

### Measured, no row

All on the shared 4-core web machine, real app unless "module".

| What | Result |
|---|---|
| First start (0377) | set-up window 588 × 665 whole; New Main Window opens tidy; another Blender workspace tidied 1.4 s later |
| Crane import / update A→B | 3.8 s / 3.9 s (0380: 6.3 / 11.9 s) |
| Weldments (0372) | CAD welds 3.7 s, "6 welds from the CAD file"; gap weldment 2.3 s, 1 weld |
| Clash, without / with model overlaps | Boom up 6.9 / 7.1 s; Every function 23 / 24 s; lifting 9.8 / 10.2 s; stress small 18.6 / 59.7 s; no false rod-in-barrel row (0378) |
| Lift path Check along | 269–285 moments in 3.5–4.0 s |
| Export mesh (crane) | every format < 1 s; STL / OBJ / glTF sizes right in mm and m |
| Copy / paste with ropes (0374) | test_paths_a: 1 cable + 1 drum came along; test_spool: 2 + 2; the window says so |
| Sea change with spray (Bft 6 → 6.5 → 7 → 6) | Simple 0.43 / 3.69 / 1.42 s (7 adds white caps); Detailed 0.97 / 0.79 / 0.68 s |
| Coolant work-out, Draft | liquid set 56–82 s; 4th axis 188 s (37,112 liquid vertices at the end); trunnion 93 s (39,370) |
| Vessel at work after Build (0375) | taken off with a message the left panel shows in every workspace |
| 3D page (crane, 3 lead sliders) | export 12.8 s, 0.3 MB; opens "ready" in headless Chrome at once, no format note (0353) |
| Render this view, Draft Preview | 23.1 s; with pack light + photo 15.6 s; reopened without the pack 14.6 s |
| Demo (0371) | Cancel after 20 s stopped everything in < 0.5 s; Make it again 92 s (after one refused press, row 24) |
| Client view keys (69 tried) | swallowed: F3, X, Delete, F2, Ctrl+F2, Ctrl+, , Shift+A, Tab, Ctrl+Tab, Ctrl+P, I, K, Shift+M, Shift+D, Ctrl+J, Ctrl+A, Ctrl+Shift+S; no change: G, R, S, Ctrl+C / V, numpad, Alt+G, A, M, W, Q, Ctrl+Z; leaks rows 3, 13, 20 |

### Grouping into fix tasks (for the lead)

Two fix tasks never share a file. Order: F1, F2, F3 (the lost-work rows), then the rest. Files held by tasks running
now are named; "after X" = wait for X's merge.

- **F1 – Never save over a colleague's open project** (Projects, **Opus · Medium**) – row **1**.
  Files: `project_name.py`, `project_lock.py` (+ its `save_pre`). The in-use line on the left panel goes with F5
  (`ui_left.py`). Free now.
- **F2 – Learn: the copy is a new project; Fresing projects first** (Learning, **Sonnet · Medium**) – rows **2**, 12.
  Files: `learning.py`, `ops_learning.py`, `core/assets_small.py`. Free now (0359 holds `assets.py`, `ops_assets.py`,
  `ui_assets.py`, `assets_looks.py` – not needed).
- **F3 – Client view lock round 3** (Client view, **Opus · Medium**) – rows **3**, 13, 20, 8, and row 19's Space.
  Files: `lock.py`, `context_menu.py`, `measure.py` (row 8 – **after 0381a**, which holds `measure.py`). The Python
  console / Properties staying reachable in the Client view is the owner's choice (row 13).
- **F4 – Animation keeps edits, round 2** (Motion, **Opus · Medium**) – rows **4**, 15, 16, 18, 11, row 25's
  "Build replaced …" message.
  Files: `animation.py`, `ui_motion.py`, `ops_motion.py` (**after 0399**, which holds `ops_motion.py`). Fix row 4
  inside `animation.py` (keys by joint id) so `joints.py` (0381a, then 0350a) needs no change.
- **F5 – Left panel stays still; Client view play** (Left panel, **Sonnet · Medium**) – rows **14**, 19, F1's
  in-use line, row 25's `BUILT_OFF` words.
  Files: `ui_left.py`, `lead_motions.py`. Row 19's flag is cleared from `lead_motions` (it sees the animation built
  again), not in `animation.py` (F4's).
- **F6 – Lifting clearance and names** (Lifting, **Opus · Medium**) – rows **5**, 22.
  Files: `lifting_zones.py`, `core/lifting_zones.py`, `core/lifting_path.py` – **after 0381a and 0412** (both hold
  `lifting_zones.py`); or give the rows to 0412 if it is still building. The owner may say what counts as an obstacle
  (only parts marked as hazards / power lines?).
- **F7 – Clean built-in models; model rows grouped** (Clash + Lifting models, **Opus · Medium**) – row **6**.
  Files: `lifting_model/mobile.py`, `common.py` (+ `data/lifting/*` made again with `tools/make_lifting_cranes.py`),
  the test_loads maker, `blender/clash.py`, `ui_clash.py`. Free now.
- **F8 – Export mesh names** (Export, **Sonnet · Medium**) – row **7**. File: `ops_export_mesh.py`. The import's own
  "…12.004" copy names are in `build.py`: give that part to **0340** (Import, starts Monday 30 Nov).
- **F9 – Coolant: a change during the work-out** (CNC, **Sonnet · Medium**) – row **9**, row 25's undo note.
  Files: `liquid.py`, `ops_liquid.py`, `longjob.py` – **after 0398** (holds `liquid.py`, has the version claim now).
- **F10 – Model update: keep names without the cost** (Import / reimport, **Opus · Medium**) – row **10**.
  File: `reimport.py`. Measure first on the stress model (`_take_names` alone). Order it beside 0340 (`importer/`,
  `build.py`), which does not hold `reimport.py`.
- **F11 – Workspaces and quiet window small points** (Workspaces, **Sonnet · Medium**) – rows 17, 23 (after the
  owner's choice), row 24's "Switch to theirs" and render-info text, row 25's File > New tooltip.
  Files: `quiet.py`, `ops_workspace.py`, `core/functions.py` (one entry each, additively), `workspaces.py` (**after
  0350a**, which holds it) – only if `take_in` must change; the line in the list is in `ops_workspace.py`.
- **F12 – Hoses and chains small** (Hoses, **Sonnet · Low**) – row 21. Files: `kinds.py`, `ui_flex.py`. Free now
  (0408 / 0409 hold `paths*.py`, `spool.py`, not these).
- **Words to the tasks that own the files:** the Materials detail cut → **0410** (`ui_material_picker.py`, running);
  `welcome.py` splash width, `ui_web3d.py` "Own folder: Ren…" (0382 holds `web3d.py`, not `ui_web3d.py`),
  `ops_demo.py` Make it after Cancel – one small Sonnet · Low task, or each with the next task in its lane.
  The second "Welded frames & structures" group → with **0340 / 0287** (rules).

**Running beside it at the end (29 Nov ~23:30):** 0357 merged (0.2.294 – its files are free again); **0398** holds the
version claim (0.2.295); 0381a, 0382, 0400 done and waiting for the claim; 0359, 0399, 0408, 0410, 0412, 0350a, 0413
running (branches seen on GitHub).

### Helpers, runs, not tried

**Helpers** (Opus, none wrote to the repository; each had its own fresh settings folder of the real app 0.2.293):
- **hA, the sales person:** a colleague's crane hub project in Sales and the Client view; 69 keys in the Client view;
  lead motions, Play / Pause, save + reopen; the newer-project note and the colleague window; the 3D page window and
  page; Measure's size line; Learn with and without the pack, Open a copy; renders with pack light and photo; the
  demo's Cancel + Make it.
- **hB, the engineer:** first start; crane and stress small import + update A → B → A; weldments; size line and every
  Export mesh format; clash with and without model overlaps; the lifting plan (0380 rows 1, 10, 11, 25); hoses,
  chains, ropes, copy / paste with drums; Machine builder; the lock at quit and a colleague's `.inuse`; pack looks.
- **hC, the animator:** 0387's kept edits in every case of 0380 plus edges; Edit keys in the Graph Editor; all 11
  Blender tabs and Back; F12 / Ctrl+F12 with jobs waiting; Animator vs Video producer; coolant on the three liquid
  sets; Vessel at work and the sea with spray; pack light.
- **The main session:** the stress model; the 0.2.270 tour projects opened in 0.2.293; the rename cost of row 10
  (module); read the code of rows 1, 2 and 3 to confirm their causes.

**Runs:** none. Findings only; the pushes touch only `tasks/` and `TASKS.md` (`[skip ci]`). The report is on the
session's branch `claude/charming-darwin-uzpcg4` (not `task/0411-bug-hunt-10`); it can be deleted once read.

**Not tried:**
- A Windows PC and a graphics card: window places, the window's X, page colours (0380 row 15), GPU renders.
- A real Explorer drag onto the view; mouse drags of keys in the Graph Editor (edits were made from Python with an
  undo push).
- Plan sheet… in a browser (the file was written, 11.9 KB); the ID band in a render (nodes and settings checked).
- Every top-bar menu entry of the Client view one by one (File and Edit only).
- Settings > Assets (0357 – not in the tag); the private vessel (not attached to this session).

**Owner's check:** – (findings only; the owner picks the fix tasks and answers rows 5, 13 and 23)
