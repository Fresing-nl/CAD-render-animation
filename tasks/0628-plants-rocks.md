# 0628 – Surroundings O2: plants and rocks (0628a – 0628c)

## Lead's review (14 Dec 2026 23:4x) – this file is the brief of 0628a, 0628b, 0628c

- **The owner's answers:** **Q1 ship with the simple shapes now, 0633 makes them real later (owner 14 Dec 23:2x)** ·
  Q2–Q4 asked one by one 14 Dec 23:3x – 23:5x: a new area starts with no plant layers · far trees as simple view shapes with a tick "Full plants in
  the view" · grass only near the camera (15 – 45 m).
- **0627b is merged (0.2.474, 12 Dec)** – the draft's "best taken into 0627b" items are now **0628a's** (the exact
  paint store, store format 2, format 1 still read) and **0628b's** (`AFTER_UPDATE` from `_sync_tiles` / the refill –
  0629b relies on it; if 0629b merges first it does it, say so in your report). The closures warning (96 > 64) of the
  ground material goes to 0633's brief (lead).
- **Contract:** DESIGN "Contract" is what 0629 / 0630 / 0631 / 0632 build on – 0628a writes it word for word into
  `tasks/0628/SCATTER-API.md`.
- **Order:** **0628a now** (no version) → 0628b (after 0628a; `travel_check.py`'s `GREY_HOOKS` after 0711 merged) ∥
  0628c (after 0628a; its own step function in `ui_maker_outdoor.py` – 0629c / 0630b / 0631c add theirs beside it;
  merges after 0628b).
- **0584c's rules apply** (they may post-date the draft): never a version number on the branch – `since="next"`,
  `changes/<task>.md`, the claim by `python3 tools/ci_status.py --claim --when-free` in the background, then
  `tools/stamps.py --land`. Where a piece below says "merged with a version" / "no version", that is the land step's
  job (`--claim --no-version` for an API piece that ships nothing visible).
- **Take files from the prep branch with `git show origin/<prep branch>:<file>`; never merge the prep branch.**
- **Running beside it (14 Dec 23:xx – re-check `git for-each-ref` at your start):** 0623b (`ui_maker_workshop.py`,
  `maker_simple.py`, `props.py` FRMaker, `ops_maker_cranes.py`) · 0623c (`maker_cranes.py`, `maker_workshop_draw.py`,
  `ops_maker_workshop.py`) · 0699 (`maker_doors.py`, `core/workshop_doors.py`, `joints.py`) · 0690 (gear window:
  `gear_nodes.py`, `gear_window.py`, `ops_gear.py`, `ui_gear.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_pictures.py`) · 0691 (`lifting_plan.py`, `lifting_path.py`, `core/lifting_sheet.py`) · 0693 / 0715
  (`paths*.py`) · 0695 (`core/web3d_lead.py`, `web/fr_page.js`) · 0702 (sea) · 0703 (`queue.py`) · 0704 (asset picker
  files) · 0706 (backups) · 0708 (`models_listing.py`, `copy.py`) · 0711 (`travel_check.py`, `pick.py`) · 0713
  (lessons) · 0714 (decals) · 0718 (`web3d.py`, `ui_web3d.py` – merging) · waiting: 0700 (`maker_workshop.py`,
  `ops_maker_workshop.py`, `maker_simple.py`, `props.py` `_ws_*`), 0705 (units), 0623d. In a shared file: your
  functions only; whoever merges second merges `main`.


**Was the draft of prep P0628 (`tasks/0628_prep/`, prototype on `prep/0628-scatter`); now the brief.**

*Written by the prep session of 11 Dec 2026 (`tasks/0628_prep/DESIGN.md`, prototype on `prep/0628-scatter`). The lead
turns this into the real brief(s) `tasks/0628-plants.md` and decides the split, models and order.*

---

# 0628a – Scatter core (pure Python)

**Who:** worker · **Status:** open · **Branch:** `task/0628a-scatter-core` · **Model:** Opus · effort Medium
**Started by:** (chat / date) · **Area:** `core/scatter.py`, `core/plant_shapes.py` (new), `core/terrain.py` (small,
additive), `tests/test_scatter.py`; no version (like 0627a)

## Goal

The plants and rocks of an outdoor area worked out from what the user painted – the same plants every time, on every
PC, after save and open – with a hand-over note the Blender piece and the Outdoor tab build on.

## Background

- Study 0571 (picked 10 Dec 22:22: O2 = yes); its table names `core/scatter.py` / `blender/maker_scatter.py`. Design and
  numbers: `tasks/0628_prep/DESIGN.md` (read it first; "The core" and "Changes to 0627a's core").
- The prototype on `prep/0628-scatter` (`core/scatter.py`, `core/plant_shapes.py`, `tests/test_scatter.py`, the
  `core/terrain.py` diff): take it, then finish and harden it.
- Measured on the web machine: the whole 260 m site 266 ms, a dab with its plants 2.7–24 ms; with 0627a's byte store
  34 of 28,500 plants came or went at reopen, with the exact store 0.

## Done when

- [ ] `core/scatter.py` as in DESIGN.md (`Kind`, `KINDS`, `Layer`, `check_layer`, `candidates`, `grows_on`,
      `density_at`, `points`, `Scatter` with `add` / `remove` / `update` / `to_data` / `from_data`), no Blender, no
      reductions (sum / dot / trig) in what decides a plant.
- [ ] `core/terrain.py`: paint stored exact (store format 2, format 1 still read), `snap_channel`, `drop_channel`,
      `keep(X, Y, reach=0.0)` on every stamp and `Terrain.keep` – **unless 0627b already took them** (ask the lead).
- [ ] Tests: the prototype's 9 + a **golden list** of plants for a fixed small project (a change that moves plants
      fails), store round trip on every layer kind, a removed layer drops its channel, a newer format refused in words.
- [ ] An **independent tester** (an agent that did not write the code) tries to break it from DESIGN.md: plants on a
      pad's reach, tile seams, huge / tiny cells, 8 layers, empty terrain, NaN-free on cliffs; findings fixed.
- [ ] `tasks/0628/SCATTER-API.md`: the functions, data and units 0628b / 0628c and 0629 / 0631 call; the contract
      (DESIGN.md "Contract") word for word.
- [ ] Report filled in; merged without a version (a pure-core piece, like 0627a).

## Not in this task

Blender files, the Outdoor tab, `maker_terrain.py`. The shapes' looks (0633).

## Report – 0628a (14 Dec 2026, Claude Code on the web, branch `claude/great-keller-rne79z`)

**What changed** (no version – a pure-core piece):
- `core/scatter.py` (from the prep prototype, finished): layers (`Layer`, refused in words), 6 kinds, one candidate per
  cell from an integer hash, density = paint × ground × slope × stamps' `keep(reach)` × density – only element-wise
  IEEE operations (own `up_z` instead of `Terrain.normal`'s sum). `Scatter`: `add`, `remove` (drops the channel),
  `change` (all or none), `update` (also the tiles near a stamp that came / went / changed, kept pending until every
  layer saw them), `to_data` / `from_data` (newer or damaged refused in words).
- `core/plant_shapes.py`: `shape(kind, variant, lod)` – DETAILED / LIGHT and a new **VIEW** version ≤ 40 triangles.
- `core/terrain.py` (0627b did not take them): store **format 2** (`FRT2:`, paint float32 exact; `FRT1:` still read),
  `snap_channel` in `channel_dab`, `drop_channel`, `keep(X, Y, reach)` on every stamp, `HEIGHT_MAX` (heights finite),
  stores with non-finite heights / paint outside 0 … 1 refused. 0627's tests: 4 lines changed (FRT2 is now current).
- `tasks/0628/SCATTER-API.md` (with DESIGN's Contract word for word); `tasks/0627/TERRAIN-API.md` changes section.

**Tests:** `tests/test_scatter.py` 23 (the prep's 9 + golden list `tests/data/scatter_golden.json` of 667 plants in a
plain-arithmetic project, store round trip of every kind, the old store, removal, settings change, a moved pad,
cliffs, 8 layers, the hash, shapes); `tests/test_scatter_breakers.py` 40 by an **independent tester** (a subagent that
did not write the code). It found 8 faults, all fixed: a stamp change lost when a layer was changed / added in
between; broadleaf / conifer `reach` smaller than their own crowns (4.0 / 2.5 → 7.0 / 4.0; measured crowns 7.1 /
4.2 m); NaN heights and paint outside 0 … 1 accepted from a store; a huge raise overflowing to inf; bare Python errors
for a bad rect, a bad tile list, a shape variant out of range. Locally all terrain / maker / scatter files: 684 passed.

**Measured (web machine, 4 cores):** the whole 260 m site, 5 layers painted at 0.5 (~28,700 plants): 0.43 s (prep:
0.27–0.33 s on its site); a channel dab + its plants r 3 / 8 / 25 m: 4.5 / 4.7 / 38 ms.

**Runs:** 4 full runs + 1 lane run. Full 1 red on two things outside this task (a date pinned in `test_stamps_breaker.py`, fixed on main by 0695; the `liftdrawing` flake); full 2 red on the job count 146 > 145 (raised on main by 0698); full 3 red only on the `lessoni` flake, green after re-running that job. After the claim, the land merge brought shared core files from main, so the catch-up came out as a lane run; the merge got its own `[full run]` (full 4), red only on the timing test `test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan`, green after re-running that job. Merged without a version on 15 Dec. **Left open:** `Layer(kind="bush", source="kind:boulder")` is allowed (a shape of another kind –
on purpose); `Pad.keep` at exactly 0.5 + reach is ~1e-30, not 0 (no plant can grow there). Leftover branch:
`prep/0628-scatter` (the owner may delete it).

---

# 0628b – Plants in Blender

**Who:** worker · **Status:** done · **Branch:** `claude/task-0628b-plants-rocks-setoof` · **Model:** Opus · effort High
**Area:** `blender/maker_scatter.py` (new); additive: `blender/maker_terrain.py` (hook calls only),
`blender/asset_use.py` (`prop_collection`), `blender/travel_check.py` (`GREY_HOOKS`), `pccheck/lines/scene.py`,
`pccheck/heavy.py`, a tour set, `tests/data/compat/fields.json`

## Goal

Painted plants and rocks show in the view and in renders, culled to the camera, saved small; a picker prop (a rock
scan, a CC0 tree) can be a layer and keeps its `fr_lib` stamp.

## Background

- DESIGN.md "Blender", "Picker props", "Measured". The prototype `blender/maker_scatter.py` has both node groups
  ("FR scatter" with culling, "FR grass") working in Blender 5.2.3 as a module; no save hooks, no travel-check hook.
- 100k trees: 79.6 s / 128 MB culled, 99.3 s / 169 MB not (web machine, 960 × 540, 16 samples); rocks almost free.
- The view is the risk: 100k light trees = 246 M triangles – a third "view" shape per kind (≤ 40 triangles) and the
  tick Cull in view.

## Done when

- [x] Layers: add (a kind, or a picker prop through `asset_use.prop_collection` – the "FR lib" collection instanced as
      it is), remove (its channel and object go), settings; the layers JSON on "FR plants" (`fr_scatter`, choice).
- [x] Points written only for layers whose plants changed (`maker_terrain.AFTER_UPDATE`); also after `_sync_tiles`
      (load, undo, resize). Undo: the next use works the points out again.
- [x] Save small: point meshes emptied in `save_pre` (after the terrain's), refilled in `save_post` / a timer; open:
      made again (0.34 s for ~57k points measured).
- [x] "FR scatter": camera culling with reach margin, a ring for shadows, Far, LOD detailed / light, a **view shape**
      in the 3D view, Cull in view. Grass near the camera only (fade 15–45 m), no shimmer when the camera moves (test:
      clumps that stay seen keep their place), and its memory measured on a 1 km site (DESIGN.md R3).
- [x] Travel check: a project with a scattered picker prop lists it (0512's question); Grey box swaps the layer's source
      for a grey box of the prop's size in the copy and back after; Leave out leaves the layer empty in the copy.
- [x] PC check Full line (`scene.plants`: a painted test area renders with trees, bushes, rocks, grass – a picture) and
      a Heavy line (10k / 100k trees: render time, memory, the view's frames per second – **the owner's graphics card**).
- [x] A tour stop (the Outdoor set: painted trees / rocks), 0 clashes (plants are not in the clash check).
- [x] `fields.json` recorded and marked (choice / name / derived / stamp, DESIGN.md "Data").
- [x] Tests (bpy module): same plants after save + open; dab changes only its tiles' points; culling count; picker prop
      keeps `fr_lib`; grey box and restore; an old project without plants opens.

## Not in this task

The Outdoor tab's step and brush (0628c), the shapes' realism (0633), plants on the 3D web page (O8, later).

## Report – 0628b (15 Dec 2026, Claude Code on the web, branch `claude/task-0628b-plants-rocks-setoof`)

**What changed.** `blender/maker_scatter.py` (new, on 0628a's `core/scatter.py`): the collection "FR plants" (layers
JSON in `fr_scatter`), one point object per layer (tag `fr_scatter_layer`) with the "FR scatter" modifier (inputs
Detailed / Light / View collections, LOD, Reach, Ring 30 m, Far 2 km, Cull, Cull in view, Full in view); grass as one
object with "FR grass" (Collection Info of the terrain tiles, far tiles deleted, Distribute Points on Faces per tile,
a hash of the spot as the random id, thinning 15 → 45 m, frustum). Points written only for the layers `Scatter.update`
says changed (`maker_terrain.AFTER_UPDATE` → `on_tiles`), also after a read-back in `maker_terrain.current()` (open,
undo) and after `_refill` / `refill_empty` (hook lines in `maker_terrain.py` – **0629b relies on these: they are in
this task**). Point meshes emptied in `save_pre` (after the terrain's), refilled in `save_post` / a timer; open and
undo work the points out again. `asset_use.prop_collection(item)` factored out of `use_prop`; `add_prop_layer`
scatters it (keeps `fr_lib`). `travel_check.GREY_HOOKS` (new list, one loop in `_apply_one`) + `maker_scatter.grey_hook`:
Grey box swaps the layer's Detailed / Light / View to a grey box of the prop's `fr_size` in the copy, Leave out to an
empty collection; both put back after. `ops_maker_scatter.py`: `fresing.plants_add(kind)` / `plants_remove(layer)` –
needed for the function entry; **0628c extends this file** (its brief names it as new). PC check `scene.plants` (Full)
and `heavy.plants` (Heavy), tour stop `outdoor_plants` (Outdoor set; `outdoor_terrain` gets `changed`, its text names
the plants), function entry `scene.plants` (order **1515**: 1496–1510 are all taken – the lead may want to renumber
the maker block before 0629b / 0632 add theirs) + guide section `#terrain-plants`, SEARCH-WORDS row (the list's sanity
bound raised 100 → 110 in `tests/test_guide_search.py`), two guide questions, `fields.json`: `fr_scatter` choice (the
sea's material key of the same name was "derived" – now one key, marked choice), `fr_scatter_layer` name,
`fr_scatter_shapes` stamp, `fr_scatter_view_of` / `fr_up` / `fr_var` / `fr_yaw` derived. The layer and terrain META
are written again on add / remove (`maker_terrain._put_meta`, a private call) so an undo's read-back keeps the channel.

**Tests.** `tests/test_maker_scatter.py`, 18 tests (bpy module, ~30 s): layer object / channel / JSON, remove,
refusals, change / shuffle, a dab writes only its layer (`written == [id]`), save + open bit for bit (save_pre empties),
project stays small, undo read-back, ground removed and made again, damaged / newer JSON refused and kept, a project
without plants opens, culling (camera looking away → 0; the ring keeps shadows), view shapes vs Full in view, grass no
shimmer (≥ 97 % of clumps keep their place after a 5 cm move, exact back), picker prop keeps its stamp and the travel
check lists it, grey box / leave out and restore, `set_up_test` twice the same, every model walk leaves the plants out
(build, clash, logic.Tree, model roots, part count, web 3D, bounds). Tour: Go + check of both Outdoor stops, the set's
clash test (0 clashes).

**Measured (web machine, 4 cores, processor).** Test area (120 m at 0.5 m, 6 layers): plants made 1.0–1.1 s; the app-made shapes 0.2 s
(were 3.0 s: `plant_shapes.leaf_cards` now draws all leaves at once, the same leaves to 2e-15 m); a bush touch 8–21 ms
with its tiles; draft render 320 × 180 ~1 s. Save: the points AND the app-made shape meshes (tag `fr_scatter_shape`,
~3.5 MB) are emptied in `save_pre` and made again after the save / at open – the Outdoor test project 3.9 MB → under
1.2 MB (the first full run was red on `test_compat_projects`' size bound). **R3** (1 km at 1 m, 1.05 M points, grass painted r 450 m): 680 MB before grass, 819 MB after its
first evaluation (0.08 s, 18,008 clumps near the camera), a camera move 0.03–0.05 s; 1 km at 0.5 m (4.2 M points):
+35 MB for the grass, a move 0.025 s. **Heavy** (`heavy.plants`, 2.45 km at 2 m, broadleaf + conifer): 10,675 trees
worked out 1.4 s, a camera move's evaluation 2.8 ms, Solid picture 0.53 s, render 960 × 540 draft 15.8 s (processor);
92,453 trees 3.9 s, 6.0 ms, 0.54 s, 18.9 s; peak memory 2.6 GB (with the 1.5 M-point terrain). The view's frames per
second on the owner's graphics card: only his PC can show it (the line gives the Solid picture and a camera move's work).

**Runs.** Full run 1 red: the compat test project's size (above) and `heavy.plants` stopped Blender on GitHub's
Windows (no graphics card: the Solid-view picture crashes there, as `heavy.import_stages` knew – now only with a
graphics card, and the render on the processor there). Full run 2 (49631386329) green after re-running one job twice:
`test_drum_side_0409_independent`'s wind-speed time box (1.52 / 1.59 s against 1.5 s on slow runners; 1.03 s here;
nothing of it changed). Landing (0.2.569, run 49648776250, full: the Outdoor set's tour file and
`pccheck/lines/scene.py` merged by hand with 0632's photo-ground stop / line – the plants stop now order 296.7, the
line 2587; 0632's stop text names the rocks on its gravel and gets `changed`) green after re-running one job twice:
`test_lead_dropdown`'s 5 ms draw box (5.9 / 5.6 ms; passes locally on the branch and on main). 5 runs in all.

**Open.** The terrain material's Cycles warning "Maximum number of closures exceeded: 96 > 64" (0627b's ground
material; 0633 / the lead). The Outdoor tab's buttons, the Plants brush and the Map's dots are
0628c's.

---

# 0628c – The "Plants and rocks" step on the Outdoor tab

**Who:** worker · **Status:** done (16 Dec, 0.2.592) · **Branch:** `claude/happy-babbage-m8u844` · **Model:** Opus · effort Medium (guide text
and tooltips may go to a Sonnet subagent) · **Area:** `blender/ops_maker_scatter.py` (new), the new step in
`blender/ui_maker_outdoor.py`, the plants' dots in `blender/maker_map.py`, `core/functions/scene.py`,
`docs/USER-GUIDE.md` + pictures; merges after 0628b

## Goal

On the Outdoor tab the owner adds "Trees", "Bushes", "Rocks", "Grass" (or a prop from the picker) and paints where they
grow with the terrain's brush; erase, density, size, a new seed ("shuffle"), and the Map shows them as dots.

## Done when

- [x] Step "Plants and rocks" after the ground layers: list of layers (name, kind icon, count), Add ▾ (the kinds +
      "A prop from the picker…"), Remove; the picked layer's settings under the list (density, size, shuffle,
      show in view); one blue button per section rule kept.
- [x] The Plants brush: paint / erase on the picked layer, radius and strength as the terrain's brushes, one undo step
      per stroke (CLAUDE.md §8, task 0565: a modal that passes keys pushes a step after each change).
- [x] Map view: plants as dots in the layer's colour (≤ 2,000 dots a layer, thinned evenly).
- [x] Tooltips, function entries (`since=`), guide chapter with pictures, a lesson step if the Outdoor set has a lesson,
      the panel stays still.

## Report – 0628c (15–16 Dec 2026, Claude Code on the web, branch `claude/happy-babbage-m8u844`)

**What changed.** Step **5 Plants and rocks** on the Outdoor tab (`ui_maker_outdoor.draw_plants`; the later steps now
6 Roads · 7 Water · 8 Buildings): the layers as a list (a swatch in the layer's colour, "Name · count" – grass "near
the camera" –, an eye), **Add ▾** (`FRESING_MT_plants_add`: the six kinds + "A prop from the picker…"), **Remove** (the
picked layer); under it, always drawn and greyed with no layer (the panel stays still), the picked layer's **Density**,
**Size** (× the kind's own sizes), **Shuffle** (seed + 1), **Show in the view** (the layer modifier's viewport switch);
More: **Grows like** (for a prop) and the view's two ticks (0628b's Full in view / Cull in view); then the **Plants
brush** Paint / Erase with Size and Strength (the terrain brushes' own settings). No blue button added.
`ops_maker_scatter.py` (0628b's file, extended): the picked layer in memory per scene (`picked` / `pick`), the settings
as get / set fields on `FRMakerOutdoor` (`plants_density`, `_size`, `_show`, `_grows`, `_full_view`, `_cull_view` – added
at the end, nothing stored: `fields.json` "derived"), operators `plants_pick`, `plants_shuffle`, `plants_view`,
`plants_add_prop` (a search list of the picker's library / own props on this PC; with none it opens the Assets window on
Props; the kind guessed from the name – pine → conifer, oak → broadleaf, rock → boulder), and **`plants_brush`**, a modal
made like the terrain brush (ring on the ground, `T.Stroke` dabs Spacing × radius apart, each dab
`Terrain.channel_dab` of the picked layer towards Strength × pen pressure – never lower –, Erase towards 0, Ctrl the
opposite, [ ] size, one undo step "Plants stroke" per stroke, no UNDO flag; starting either brush ends the other).
`plants_stroke(scene, lid, points, …)` = one stroke as the mouse makes it (tests, PC check). **Map:** `dots` / `draw_dots`
– each shown layer's plants as dots in its colour, ≤ 2,000 a layer (every k-th in the core's tile order), kept until
the plants change; `maker_map.draw_view` draws them over its picture. Function entry `scene.plants_brush` (order 1516;
`scene.plants` changed), guide section `#plants-brush` with the picture `docs/img/maker_plants.png`, SEARCH-WORDS row
names it, two guide questions. Tour: stop `outdoor_plants_tab` (shot of `outdoor_plants`, its check: the six rows and
every layer's dots); `outdoor_plants`' text no longer says "a later update". PC check Full `scene.plants_brush` (order
2589). No lesson: the Outdoor set has none.

**Tests.** `tests/test_plants_tab.py` 12 (bpy module, ~7 s): add picks the new layer, remove the picked one; a stroke
paints only the picked layer, Erase leaves nothing where it went; Strength = how thick, a weaker stroke never thins; a
path cut into 3 or 40 points gives the same plants bit for bit; refusals in words; Density / Size / Shuffle / Show
through the page's fields; the two view ticks reach every layer; quiet defaults with no layer; Grows like on a prop;
the kind guessed from names; the Map's dots (≤ 2,000, a quarter of the dots in each quarter of a painted disc, kept
while the plants stand, none for grass or a hidden layer); the page drawn with and without layers – the same rows under
the list. **Real app** `tools/ui_test_maker_plants.py` (new, META 11 checks, ~30 s here): Add Bushes, the Plants brush
dragged with the simulated mouse (37 bushes, only along the drag), Esc, Ctrl+Z takes the stroke back (layer kept, 0
bushes), a Ctrl drag erases (26 → 13, none left there), Shuffle, View: Map with the dots – 11/11. PC check line
`scene.plants_brush` OK locally (a mouse move with its plants 6 ms mean, 10 ms at most, web machine, 4 cores). Locally
also: test_tour (outdoor stops, every set builds), test_functions, test_user_guide, test_guide_search, the three split
dumps (rewritten with `--write`), test_compat_fields, test_ci_tools (the plan: 144 jobs ≤ 148), tooltip report (0
missing, no new weak ones), precheck.

**Open.** Erase takes a layer's painting away fully under the brush's middle (the core's `channel_dab(erase=True)` has
no strength); Strength only shapes Paint. The guide page is 16.1 MB (warning above 15 MB; this picture adds 0.16 MB).
`tests/test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` (`undo_core`) fails on the web machine on
`main` as it stands (0.2.591) too – not seen on GitHub; for 0631's lane.

**Merge.** 0.2.592 (released from `main` @ f5d446f4). The land step met 0631c's new `STEPS` table on `main`: step 5 is
now one of its entries (`draw_plants_step`), drawn in `LATER`'s order like 7 Water; without a terrain every later step is
listed greyed (0631c's rule). **Runs: 5 on GitHub** – 3 full runs on the branch (1st red: the terrain page test still
wanted "Plants and rocks – a later update", plus the real-app libraries test once at random – green here 48/48 and in
later runs; 2nd red: `tools/colour_inventory.py` needed a row for the ring and dots), the catch-up after the claim (red:
main's new undo rule test, task 0722 – `plants_pick` reads the layers, which may rebuild the terrain after an undo, so it
now has `UNDO`), then one full run green (code changed after the merge).

---

## For the lead

- Owner's questions (DESIGN.md): plain shapes until 0633? start with no layers? simple shapes in the view? grass only
  near the camera?
- 0627b items: the closures warning (96 > 64) of its ground material; `AFTER_UPDATE` not called from `_sync_tiles`; the
  exact paint store best taken into 0627b before its merge.
- 0629 / 0631 briefs: copy DESIGN.md's "Contract" (stamps' `keep(reach)`, channel prefixes, slot kinds).
