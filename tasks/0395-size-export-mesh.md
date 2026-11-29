# 0395 – Size line and File > Export mesh (hunt 9 row 24, owner 29 Nov)

**Who:** worker · **Status:** done (0.2.291) · **Branch:** `task/0395-size-export-mesh`
**Started by:** lead, 29 Nov 2026 (0380 row 24; owner picked both, 29 Nov 00:4x) · **Model:** Opus · effort Medium
**Area:** Measure lane – `blender/measure.py`, `core/measure.py`, `ui_measure.py`; new `blender/ops_export_mesh.py`
(+ test); additive: one File-menu entry in `ui_topbar.py`, `core/functions.py` entries, `tour.py` stop, the guide.
**Not:** `lock.py` (0388 – Export mesh stays off `lock.ALLOWED`, so the Client view refuses it with the usual words),
`ui_place.py`.

## Why

Since 0367 hid the Item tab, nothing outside Full access shows a part's or assembly's overall size, and the only export
is the 3D page's .glb. Owner (29 Nov): add both.

## Rows

- **A – Size line:** in Measure (and as one line under Place's selection, if Place has a natural spot – read
  `ui_place.py`, change it only if it is free; otherwise Measure only) "Size: 1,240 × 860 × 2,105 mm" (L × W × H in
  the model's axes) for the selected part, assembly or several parts (the box round all of them); world axes or the
  part's own – pick one, say which in the tooltip. Units follow the app's unit setting. Updates on selection; cheap on
  the stress model (measure the draw time).
- **B – File > Export mesh…:** STL, OBJ and glTF (.glb) of the selection or the whole model; scale in mm or m (STL in
  mm by default, glTF in m), the app's looks as materials for OBJ / glTF, hidden / left-out parts out, one file or one
  per part (STL). Uses Blender's own exporters; a plain window (format, what, units, one file or several) with
  tooltips; a progress line on big models (time it on the stress model). Fasteners and welds go along as they show.
  The licence line: the user's own model, nothing from the assets pack is written into STL / OBJ (pictures not at all;
  glTF carries the looks' colours, no pack pictures – 0364's rule).
- Guide chapter lines, function entries, a tour stop, a PC-check line only if it is quick.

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

**Chat / date:** worker, Claude Code on the web, 29 Nov 2026 (branch `ccr-ffc5e60b-3qopgb` – the session's own branch
name, not `task/0395-…`).

**What changed:**

- **A – Size line:** Measure's drop-down shows "Size: 5 000 × 3 000 × 500 mm" under the measure buttons (always one
  row: "Size: select a part, subassembly or model" when nothing is selected – the panel stays still). It is the box
  round the selection's **shown** parts along the **world** X × Y × Z (said in its tooltip), in Measure's units
  (mm whole numbers ≥ 10 mm, else one decimal; m three, inch two decimals; spaces between thousands as the rest of
  Measure). A click copies it (`fresing.measure_size_copy`, allowed in the Client view by the existing
  `fresing.measure` prefix). Tight boxes: a part turned by quarter turns uses its own box, any other its points.
  Kept while nothing changes (key: selection, frame, `logic._TREE["gen"]`, shown-object count). Row A's Place line:
  left out – `ui_place.py` is under **Not** in this brief.
- **B – File > Export mesh…** (`blender/ops_export_mesh.py`, `core/export_mesh.py`): STL / OBJ / glTF (.glb), the
  selection or the whole model, mm or m (STL mm, OBJ and glTF m by default), one STL per part (a folder named after
  the file). File browser with the four choices on its right (tooltips on all). Blender's own exporters on a
  temporary scene; plain Principled materials from each look's solid-view colour / metal / roughness – no picture of
  a look, a sticker or the pack is ever written (`export_image_format="NONE"`, OBJ `path_mode="STRIP"`, no UVs).
  Hidden / left-out parts out, weld beads along, stickers out, modifiers (hoses, cables, tracks) as drawn. Modal job
  with progress in the status bar, Esc cancels. Up to 1 000 parts one object per part (names kept); above that one
  object per subassembly under the model root (Blender's clean-up of 11 228 temporary objects took 48 s). The glTF
  exporter switches the window's scene to the scene it exports – a temporary scene crashed it – so for .glb the
  export collection hangs in the project's scene for that one call (`collection=`).
  Menus: Full access's File > Export (`ui_topbar._draw_export`), the quiet File menu (`quiet._file`, one line +
  `FILE_KEEPS`). The Client view's own File menu has no Export; the operator is not in `lock.ALLOWED`.
- Function list `view.size`, `import.export_mesh`; tour stop `size_export` (set "measure"); PC-check line
  `view.size_export`; guide sections `#measure-size`, `#export-mesh`; new guide picture `measure_menu.png`;
  `ui_test_measure.py` checks the Size line in the real app (17 checks).

**Tested and measured** (4-core web machine, no graphics card):

- `tests/test_export_mesh.py` (10 tests, new – fail before: the modules did not exist): size words, file names, size
  of the base (5 000 × 3 000 × 500 mm), the whole crane = exact point box, a base turned 30° = its points' box (not
  its turned box), hidden part out; STL triangle count and bounds = the shown parts' in mm; one STL per part (hidden
  out, unique names); OBJ / .glb colours = the look's, no `map_` / images; the joined big path; nothing left behind;
  refused with nothing selected and in the Client view; the menus.
- Locally green: test_measure, test_functions, test_user_guide, test_quiet_menus_0367, test_client_view_0388,
  test_fr_mark, test_pccheck (except the `since` check until the version is raised), test_tour (measure stops);
  real app `measure` 17/17, `menus` 34/34; PC-check lines `view.measure`, `view.size_export` OK (1.0 s).
- **Stress model** (11 228 parts, Normal): Size of the whole model 75–113 ms when worked out (first version 320–660 ms,
  then vectorised with `foreach_get`), 1.7 ms when kept; crane 1.1 ms. Export, whole model: STL 5.5 s, OBJ 7.3 s,
  glTF 11.7 s, one STL per part 41 s (11 228 files). Before the per-subassembly join: STL 57.5 s (48.7 s of it
  Blender's `batch_remove`).

**Open points / follow-up tasks:**

- Over 1 000 parts OBJ / glTF carry one object per subassembly, not per part (part names lost there).
- Units of glTF can be set to mm though glTF counts in metres (the tooltip says so); fine for programs that ask.
- No Size line under Place (brief: `ui_place.py` not this task's).

**GitHub runs:** 4 full runs. 1: two bookkeeping checks red (the Client view's allow-list count + 1 for Copy the size;
the measure tour set's version record), cancelled by the fix push; 2: the new stamps said 0.2.287 while the branch was
still 0.2.286 (red in test_pccheck); 3: green (46278024872); 4: the merge of main + 0.2.291 ran full because main had
brought shared files – green (46292229673), main fast-forwarded to it. The claim waited ~2 h behind 0376, 0392, 0361.
Leftover branch: `ccr-ffc5e60b-3qopgb` (the owner can delete it).

**Owner's check:** select a part, open Measure on the top bar and read its Size; then File > Export mesh…, STL,
Whole model, Export, and open the STL in your slicer or Inventor – it should be in mm and the right size.
