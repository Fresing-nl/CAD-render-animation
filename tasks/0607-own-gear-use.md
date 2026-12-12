# 0607 – Own lifting gear O3: use it in a plan

**Who:** worker · **Status:** running · **Branch:** `claude/beautiful-meitner-ipqw4z` (web session)
**Started by:** lead, 11 Dec 2026 (study 0505 picks 10 Dec 21:46; O1 = 0605 (0.2.455), O2 = 0606 (0.2.466) merged)
**Model:** Opus · effort Medium
**Area:** `blender/lifting_rig.py`, `core/lifting_set.py` (the lookup only), `core/lifting_gear.py` (additive: a lifting
tool offered as rigging), `blender/ui_lifting.py` (the own-gear card block `_draw_own_gear` and the Spreader row only),
`blender/ops_own_gear.py` (one new operator), `blender/gear_window.py` (the card's "newer" line only), new
`tests/test_own_gear_use.py`; the visible bits (below).

## Goal

Lifting gear made with **Make lifting gear** (a spreader beam, lifting frame, yoke or special tool) is used like the
built-in gear: picked for a load or as a node in a gear set, hung on the hook **with its own model** (not boxes), checked
with its own WLL per position, per point and its top sling angle limit – and its card says when a newer one is in the
library, with one button to use it. A project never changes by itself.

## Background

- **The owner's picks (0505, 10 Dec 21:46):** `1 both · 2 proposed · 3 use-once · 4 four · 5 model-or-plate` + his note
  (WLL per hole position, a top sling angle limit for adjustable spreaders, the real hole size for the shackle fit –
  0608). Table in `tasks/0505-study-own-lifting-gear.md`; O3's row: "`blender/lifting_rig.py` + `core/lifting_set.py`
  lookup (project → library → built-ins), draw the item's own mesh on the hook instead of boxes; 'newer in your
  library – Use the new one' on its card".
- **The core's calls:** `tasks/0605/OWN-GEAR-API.md` (on `main`) – read sections 3–5 first:
  `LO.use_checks(item, position=None, top_angles=None, load=None, shares=None)` (red `no_position`, `no_wll`,
  `over_wll`, `over_point_wll`, `sling_angle`), `LG.gear_of(item)` with `g.tool`, `g.positions`, `g.top_wll` /
  `g.bottom_wll`, `g.top_bore` …, `LG.own_limits(g, position)`, `LO.read_copy`, `LO.project_ref` / `LO.is_project_ref`
  ("project:<name>"), `LO.newer_in_library(copy, library_data)`, `LO.origin(item)`, `item.up`.
- **What the app does today (grepped 11 Dec, `main` at 0.2.467):**
  - `lifting_rig._draw` (~line 905–940) draws a spreader / frame as **boxes** from its padeyes (`_box`), never its model.
  - `core/lifting_set.default_lookup(ref)` knows only the built-ins and 0479's catalogue: a node `ref` to a saved item
    or a `project:<name>` copy gives "'…' is not in the library: pick the item again." (found in 0505).
  - `lifting_rig.gear(path)` = `GR.find(path, lifting.library())` – the user's library, no project copies.
  - `LG.KINDS` is unchanged, so `LG.is_rigging` does not offer a `lifting_tool` (yoke / special) – 0605 left that to
    this task on purpose.
  - The project copies: `scene.fresing.lifting.own_gear` (`FROwnGear`: `data` = `LO.project_copy` JSON, `mesh` = the
    model in the item's own frame, `revision`) – 0606. A library item's model is the `.glb` beside it
    (`core/lifting_own_model`).
  - The card: `ui_lifting._draw_own_gear` lists the kept gear with Edit… and ✕.
- **No new saved field** (0505: `props.py` additions only in O2). The position in use is a key `position` on the
  spreader node of a gear set (the set's text); a load that uses the plain Spreader field uses the item's own
  `rigging.position`, and its row says which (change it with Edit…).

## Do

1. **One lookup, three sources:** `core/lifting_set` gets `chain_lookup(*lookups)` (first answer wins); the app builds
   **project copies → the user's library → built-ins** (`blender/lifting_rig.lookup(scene)`; a `project:<name>` ref
   reads `LO.read_copy(g.data)`), and every place that works out a set's numbers in a plan passes it (grep
   `numbers(` / `GN.graph` callers – 21 call sites on 11 Dec; the ones outside a plan may keep the default). A ref
   that is in none: today's words.
2. **Offered as rigging:** `LG.is_rigging` / `gear_choices("spreader")` include `lifting_tool` items with
   `rigging.tool`; the Spreader row and the gear strip list **"In this project"** first (the project copies), then the
   library, then the built-ins. An older app's file stays readable (0605 section 4).
3. **Drawn with its own model:** `_draw` puts the item's mesh (the project copy's `mesh`, or the library item's `.glb`
   loaded once and cached per file + revision) at `spreader_rest` × the item's frame (`LO.origin`, `item.up`), with the
   rigging's look; an item without a model keeps today's boxes. It rides with the hook as the boxes do. Look at it on
   the hframe, the yoke and the beam (`tests/data/test_gear_*.step`) – the padeyes under the hook's legs within 1 cm.
4. **Checked with its own numbers:** `check_hang` adds `LO.use_checks` with the position in use, the top legs' angles
   to the plumb and **the real share per bottom point from the hang** (`shares=`); its red rows stop Hang on the hook
   like the other red checks; the plan sheet shows the position, its WLL and the sling-angle limit.
5. **"A newer one is in your library":** on the project copy's card (`_draw_own_gear`) and on its node card in the gear
   window – `LO.newer_in_library`'s sentence + **Use the new one** (`fresing.own_gear_use_newer`: replaces the copy and
   its mesh, `revision` + 1, one undo step, refused in the Client view). Never by itself, never at load.
6. **Visible:** the guide's own-gear section gets "Use it in a plan" (pictures: a yoke on the hook – 2560 px wide +
   a 100 % crop); the function entry `changed=`; a PC-check line `lifting.own_gear_use` (the yoke hung on a test load,
   its checks, the draw time) – in `pccheck/lines/<area>.py` if 0585d1 has merged, else `pccheck/checks.py`; the
   function entry in `core/functions/lifting.py` if 0585d2 has merged, else `core/functions.py`; tooltips.
7. An **Owner's check** in the report (his PC, click by click): his own spreader from 0606's check, Use once, pick it
   for a load, Hang on the hook – does the model hang right, do the checks read right.

## Done when

- [ ] A set node with a `project:` ref and one with a library path give their numbers (tests that failed before)
- [ ] The hframe, yoke and beam hang with their own model; the padeyes under the legs within 1 cm (test)
- [ ] `use_checks` rows in Rigging and on the plan sheet, with real shares (a test where an off-centre load overloads
      one bottom point's own WLL and nothing else)
- [ ] Use the new one: one Ctrl+Z puts the old copy back; an old project without own gear opens unchanged
- [ ] Guide, function entry, PC-check line, tooltips; green on GitHub; merged with a version (CLAUDE.md 7; the claim
      with `python3 tools/ci_status.py --claim --when-free`)

## Not in this task

0608 (the importer's hole radius); a yoke's hole picked over the CoG of load + yoke (G4); tools that turn the load
(after tandem); the company's own sling colours / sizes (row 0657); slings round a part (0604a–f – **0604b, c, e wait for
this task**: `core/lifting_set.py`, `gear_window.py`, `lifting_rig.py` are yours until you merge; keep your changes
there to what this brief names). **Running beside it:** 0604a (new `blender/lifting_wrap.py`, `props.py`, one line in
`blender/lifting.py` – stay out of those), 0637 / 0627b (`props.py`), 0620b–d, 0585d1 / d2, 0647, 0653 – no shared file.

---

## Report (filled in by the chat that did the task)

**What changed**
- **One lookup, three sources:** `core/lifting_set.chain_lookup(*lookups)`; `lifting_rig.lookup(scene)` = the project's
  copies (`project:<name>`, `LO.read_copy`, read once per text) → the user's library → built-ins + catalogue. Passed by
  every place that works out a set's numbers in a plan: Rigging (`_set_gear` → `GP.as_gear`, `solve`, `rigging_mass`,
  `top_length`), the Lifting gear window (Put on the load: `problems`, `place` / `place_spreader`, the gear drawn at
  rest), its canvas rating (`gear_nodes.solve`), its words page, the strip's tooltips, the plan sheet's gear list
  (`lifting_plan.gear_of`). Not passed (outside a single-load plan, unchanged): the multi-crane sets (`lifting_multi_sets`).
- **A set node's `position`** (0 = first): `LS.position_row`; `spreader_bottom` takes that position's points and
  `numbers` its WLL; a position the item does not have → the item's own (as an older app reads it).
- **Offered as rigging:** `LG.is_rigging` takes a `lifting_tool` with `rigging.tool`; `LG.SPREADER_KINDS`;
  `gear_layout.item_node` makes it a spreader piece. The Spreader row lists **In this project** first (enum headings),
  then *Library and built-ins*; the gear strip gets a first group **In this project** (`GL.strip_items(…, project=)`,
  `gear_nodes.project_items`).
- **Its own model on the hook:** `lifting_rig._draw_own_model` – the project copy's mesh or the library item's `.glb`
  (read once per file + mtime + revision, `model_of`) at `h.poses[1] @ spreader_rest`, the rigging's spreader look,
  smooth by angle; no model → today's boxes. `own_drawn(load)` finds it (no new key on the object).
- **Its own checks:** `own_rows` = `LO.use_checks` with the position in use, the taut top legs' angles and the real
  share per bottom point (each bottom leg's force, matched to the item's points in its own frame). One row **Own gear**
  in `rig_result['checks']` – title = name, position, WLL, sling-angle limit – so Rigging and the plan sheet show it
  (the sheet's rigging rows are made from `rig_checks`); its red checks **refuse Hang on the hook** with their words.
- **A newer one:** `newer_words(row)` (`LO.newer_in_library` against the library item of the same name, highest
  revision) on the Equipment card and on the selected node's line in the gear window's words page; **Use the new
  one** = `fresing.own_gear_use_newer` → `lifting_rig.use_newer` (copy + mesh from the `.glb`, `revision` + 1, one undo
  step, refused in the Client view as every operator without `fr_client_view`). Nothing at load.
- An old project without own gear: the hang's key is unchanged (the project copies' stamp is added only when there are
  any) – no "changed since it was hung".
- Visible: guide *Make your own lifting gear > Use it in a plan* (pictures: the yoke on an AT-40's hook, 2560 px, + a
  100 % crop); function `lifting.own_gear` `changed=`; PC-check line `lifting.own_gear_use` (shared set-up
  `lifting_rig.own_gear_example`); tooltips for the new operator and the Spreader row.

**Tested** (web machine, 4 cores, bpy module): `tests/test_own_gear_use.py` 16 tests – chain lookup; a `project:` ref
and a library path give their numbers (both failed before: "not in the library"); position on a node; a lifting tool
as rigging + strip; hframe / yoke / beam hang with their own model, every padeye of the drawn model **0.0 mm** from its
leg (measured from the drawn points by a rigid fit, limit 10 mm) and it moves with the hook; the yoke's and beam's
bottom points lie on a round face's axis of the model; off-centre beam 5 t, CoG 1.2 m out, lugs 3 t each →
`over_point_wll` only (shares ~3.5 / 1.5 t, 50 % of its 10 t WLL), hang refused; the same load in the middle → row ok
and on the plan sheet; a set node with a `project:` ref hangs the copy; Use the new one + one undo puts the old copy
back; no model → boxes; an old load's hang key unchanged. Neighbouring files: 585 passed (gear layout / nodes / points /
window, lifting set / snap / library / plan / rigging / multi sets, own gear). PC check `lifting.own_gear_use` OK: Use
once + hang 0.75–1.46 s, the model drawn in 2.4–2.9 ms (yoke, 792 triangles).


**Runs: 4 full + 1 merge.** 1st full red (the new PC-check line's `since=` above the version; 0606's independent test
still said "an own tool is not rigging" – changed: it is now, that is this task). 2nd full green after re-running one
job (`test_drag_is_no_slower_with_the_plan`, 0.453 vs 0.447 ms limit; profiled: none of this task's code runs in that
drag – noise on the runner). Catch-up after the claim ran **full** (main had split the function list and the PC-check
lines into files per family / area: the entry and the line moved there by hand) and was red on the two frozen dumps
(`tests/data/functions_dump.json`, `pccheck_dump_0585d1.json` – written again with `--write`, only this task's entry
and line changed) and the same drag test again (0.50 vs 0.49 ms). 4th full green. Then main brought only task files:
merged and fast-forwarded (docs run on main).

**Version 0.2.471.** No subagents. Files beyond the brief's list: `gear_nodes.py`, `ui_gear.py`, `ops_lifting_rig.py`,
`lifting_plan.py`, `core/gear_layout.py`, `tests/test_lifting_own_independent.py` (0606's), the two dumps. Not touched:
`lifting_wrap.py`, `props.py`, `blender/lifting.py`; no new saved field.

**Open:** the drag-speed test sits close to its 5 % limit on busy runners (failed twice here, ~1 % over) – worth a
wider margin or a median over more steps (Lifting lane).

**Owner's check (your PC, after Update now to 0.2.471):**
1. Fresing > Help > Fresing Render PC check… → Full. The line "Own lifting gear in a plan …" says **OK**.
2. Open a project with a load and a crane (or Help > Make test tour project, set "Lifting").
3. 8 Lifting plan > Lifting equipment > **Make lifting gear…**: pick a spreader / yoke STEP, confirm the points, type the
   WLL, click **Use once**.
4. 8 Lifting plan > Rigging > **Spreader**: the list starts with "In this project" and your gear. Pick it, click
   **Hang on the hook**. You should see your gear's own shape on the hook (not grey boxes), the sling legs on its points.
5. Under the checks there is a row **Own gear** with its WLL; it is green for a centred load.
6. Make the load heavier than one point can carry (or move its balance point far to one side) and click Hang on the
   hook again: it is refused with "… over its own WLL".
