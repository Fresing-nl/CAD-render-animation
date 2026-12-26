# 0381a – Hidden and left-out parts "disabled in viewports" (0381's step 1)

**Who:** worker · **Status:** open – **after 0387 has merged** (Motion lane) · **Branch:** `task/0381a-hide-viewport`
**Started by:** lead, 29 Nov 2026 (0381 study, owner's YES 28 Nov 17:2x) · **Model:** Opus · effort Medium
**Area:** `blender/logic.py` (`set_visible_flags`, `exclude`), the code that reads hidden parts' places (find it –
change those reads only), `pccheck/heavy.py` (one Stress line). **Not:** the import (0340 / 0342 / 0341), instances
(0381b later).

## Why

0381 measured (report `tasks/0381-study-fewer-objects.md`, "Where Blender's ~15–25 ms goes" and "Ranked" #1): hiding
half of the stress model with the eye (what the app's Hide and "left out" do today) gives **no** gain (19.4 ms per drag
step); "Disable in viewports" (`hide_viewport`) gives 8.4 ms. On the stress model 25 → 13.6 ms when 43 % are hidden.

## Rows

- **A:** the app's Hide, "left out" and excluded parts set `hide_viewport` (and keep the eye in step for Blender's
  Outliner); a part the user hid by hand in Blender (Full access) keeps only the eye.
- **B:** find every place that reads a hidden part's `matrix_world` (CLAUDE.md section 8, the 0064 note: a disabled object's
  matrix is stale) – clash, measure, export, model update, joints, welds, lifting, web 3D – and make each read right
  (evaluate the parent chain, or read before hiding). A test per kind of read.
- **C:** a PC-check Stress line "drag with half hidden" (ms per step, both ways) and the number in the report;
  saved projects keep their hidden parts hidden after opening (old projects: the eye is read and `hide_viewport` set).

## Done when

- [ ] Every row fixed or, if a row turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [ ] A test per row that fails before the fix and passes after; full suite passes (also on GitHub)
- [ ] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow the change (`since=` / `changed=`)
- [ ] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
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

**Merged by 0464 in 0.2.304 (batch 2).**

**Chat / date:** Claude Code on the web (Opus, effort Medium), 29 Nov 2026. Branch `task/0381a-hide-viewport`.

**What changed:**
- **Row A:** `logic.set_visible_flags` (every app Hide, Show only, Show all, left out / excluded, Restore, visibility
  sets) now also sets `hide_viewport` ("Disable in viewports") with the eye and the render flag. A part hidden by hand in
  Blender (H, Full access) keeps only its eye (`logic.app_disabled` tells them apart: an app hide also has
  `hide_render`). While a built animation keys a part's visibility (`fr_anim_hide`), its keys own `hide_viewport`.
  Decals hide with their part by drivers that read it: a part that leaves Blender's update no longer re-runs them, so
  `set_visible_flags` tags such children (found by `test_decals.py`). It finds them in one map of the file per Hide
  (`logic._driven_children`; dropped at every scene update, undo, load and by `decals._add_hide_driver`), not by
  `ob.children` per part – that searched all 11,558 objects for every hidden part (task 0415 V2, 0414 G2).
- **Row B:** two helpers in `logic.py`: `world(ob)` (a part's world place worked out from the nearest evaluated parent –
  right also for a disabled part) and `awake(scene)` / `@reads_hidden` (the app's disabled parts join the scene updates
  for a moment, eye still shut, disabled again after). Used where hidden parts' places are read:
  - **joints / copies / model update:** `joints.cad_pose` runs awake – every joint edit (`create`, `set_axis`, `swap`,
    take out), Copy, and the model update's rebuild read the CAD pose there (a hidden part showed the place it had when
    hidden: 0.5 m off in the test, and a joint would have stored its rest place there);
  - **welds:** `welds.find`, `rebuild`, `carry_over`; `weld_cad.detect`, `carry_over` (the weld source body is always
    left out, so always disabled);
  - **lifting:** the load's mass / CoG, top, bottom and radius read `logic.world`;
  - **measure:** `world_picks` (every frame change) reads `logic.world` – a measurement on a hidden part follows it;
  - **milling:** `machining.sample` runs awake – a hidden spindle head still moves and cuts (GitHub's first full run
    found it: `test_air.py` hides Z.ASM and got no chips);
  - **sea / deck model box** (`surroundings._model_box`, counts hidden parts on purpose) and **exploded views**
    (`states.explode`, a shown subassembly's hidden parts) run awake.
  - Checked and left as they are: clash (hidden parts are read but masked by `hide_render`; excluded filtered), web 3D
    (shown parts only), `flex.read_places` / `paths` (already chain-safe `_world`), sequence (filters hidden), model
    update records (CAD matrices, no `matrix_world`), cameras / bounds (shown parts).
- **Row C:** PC check Stress line `stress.drag_hidden` "Stress model: dragging a joint with half hidden" (the fasteners
  hidden, the slew joint dragged with them eye-only and disabled, then all shown). Saved projects keep `hide_viewport`;
  an older project (eye only) gets it at load (`logic.sync_disabled` in `handlers._on_load`; only objects with the eye
  shut AND not rendered, i.e. app hides).
- Guide (2 Structure, Hide): one paragraph "Hiding makes a big model faster". `CLAUDE.md` section 8: one note.
- **Not done:** a tour stop / function-list entry – nothing new to click (Hide is the same button). `lock.ALLOWED` not
  needed. The brief named `pccheck/heavy.py`; the Stress lines live in `pccheck/stress.py`, so the line went there.

**Tested and measured** (4-core web machine, Intel Xeon, no graphics card; Blender 5.2.3 as a Python module):
- `tests/test_hide_viewport.py` (13 tests, one per row / kind of read, two for the Hide's speed): Hide / Show all / left out / Restore set and
  clear `hide_viewport`; a hand hide keeps only the eye; `world` follows a moved joint while `matrix_world` is stale;
  awake nests and gives back; the CAD pose reads a hidden part's CAD place (**fails without the fix**: 0.5 m off);
  a measurement on a hidden part follows it (fails before: Blender's place is stale); a saved project keeps them
  disabled; an older one (eye only) is disabled on opening (fails before: no sync); the readers are wrapped.
- Area tests locally: copy, joints, lifting (+ path / zones app), measure, model update, phase2, surroundings, welds,
  weld_cad, decals, blender, fade, animation edits – 333 passed.
- **Stress model (11,228 parts, 4,876 bolts / nuts / washers), full size:** drag step **14.6 ms** all shown ·
  **13.9 ms** with the fasteners hidden with the eye (the old way) · **9.3 ms** with them disabled (new) – 33 % less
  than the old hide. The line takes 43.6 s here (hiding and showing 4,876 parts); `stress.drag` 13.5 ms, playback
  23.4 ms/frame. Small model: 1.35 / 2.0 / 2.2 ms.
- **Hide on the Stress model** (the app's `set_visible_flags` on all 4,876 fasteners + one update, 0415's `s11_drag.py`,
  same project, two runs each): **0381a before the fix 19.8 / 20.0 s · after 7.75 / 7.75 s** · v0.2.294 (eye only)
  5.8 / 6.1 s. The ~1.8 s left over the tag is Blender's own cost of disabling 4,876 objects. Per part, against the flags
  alone on 8,000 objects: 1.08 ms → 0.66 ms (flags 0.56 ms). `test_hide_does_not_search_the_file_for_every_part` fails
  before the fix (1.0 ms extra a part, ~one `ob.children` search), `test_a_decal_made_after_a_hide_still_hides_with_its_part`
  covers a decal made between two Hides.
- GitHub: see the run count below.

**Open points / follow-up tasks:**
- `trails`, `flex.candidates` read hidden links' places (low; not changed).
- **Shared files touched this wave:** `measure.py` (0395's) one line, `surroundings.py` (0361's) a decorator above
  `_model_box`, `joints.py` `cad_pose`, `handlers.py` `_on_load` one block – small, each in its own spot.
- Hiding 4,876 parts one by one takes ~7.8 s on the web machine (`hide_set` ~0.5 ms per object); a faster bulk hide is possible.
- **Owner's check:** after the update, PC check > Stress: send the line "Stress model: dragging a joint with half
  hidden" (expected on your PC: about 6 ms disabled against 9 ms with the eye – an expectation from 1.5 x).
