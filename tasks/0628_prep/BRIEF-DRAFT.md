# DRAFT – lead review · 0628 Surroundings O2: plants and rocks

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

---

# 0628b – Plants in Blender

**Who:** worker · **Status:** open · **Branch:** `task/0628b-plants-blender` · **Model:** Opus · effort High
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

- [ ] Layers: add (a kind, or a picker prop through `asset_use.prop_collection` – the "FR lib" collection instanced as
      it is), remove (its channel and object go), settings; the layers JSON on "FR plants" (`fr_scatter`, choice).
- [ ] Points written only for layers whose plants changed (`maker_terrain.AFTER_UPDATE`); also after `_sync_tiles`
      (load, undo, resize). Undo: the next use works the points out again.
- [ ] Save small: point meshes emptied in `save_pre` (after the terrain's), refilled in `save_post` / a timer; open:
      made again (0.34 s for ~57k points measured).
- [ ] "FR scatter": camera culling with reach margin, a ring for shadows, Far, LOD detailed / light, a **view shape**
      in the 3D view, Cull in view. Grass near the camera only (fade 15–45 m), no shimmer when the camera moves (test:
      clumps that stay seen keep their place), and its memory measured on a 1 km site (DESIGN.md R3).
- [ ] Travel check: a project with a scattered picker prop lists it (0512's question); Grey box swaps the layer's source
      for a grey box of the prop's size in the copy and back after; Leave out leaves the layer empty in the copy.
- [ ] PC check Full line (`scene.plants`: a painted test area renders with trees, bushes, rocks, grass – a picture) and
      a Heavy line (10k / 100k trees: render time, memory, the view's frames per second – **the owner's graphics card**).
- [ ] A tour stop (the Outdoor set: painted trees / rocks), 0 clashes (plants are not in the clash check).
- [ ] `fields.json` recorded and marked (choice / name / derived / stamp, DESIGN.md "Data").
- [ ] Tests (bpy module): same plants after save + open; dab changes only its tiles' points; culling count; picker prop
      keeps `fr_lib`; grey box and restore; an old project without plants opens.

## Not in this task

The Outdoor tab's step and brush (0628c), the shapes' realism (0633), plants on the 3D web page (O8, later).

---

# 0628c – The "Plants and rocks" step on the Outdoor tab

**Who:** worker · **Status:** open · **Branch:** `task/0628c-plants-tab` · **Model:** Opus · effort Medium (guide text
and tooltips may go to a Sonnet subagent) · **Area:** `blender/ops_maker_scatter.py` (new), the new step in
`blender/ui_maker_outdoor.py`, the plants' dots in `blender/maker_map.py`, `core/functions/scene.py`,
`docs/USER-GUIDE.md` + pictures; merges after 0628b

## Goal

On the Outdoor tab the owner adds "Trees", "Bushes", "Rocks", "Grass" (or a prop from the picker) and paints where they
grow with the terrain's brush; erase, density, size, a new seed ("shuffle"), and the Map shows them as dots.

## Done when

- [ ] Step "Plants and rocks" after the ground layers: list of layers (name, kind icon, count), Add ▾ (the kinds +
      "A prop from the picker…"), Remove; the picked layer's settings under the list (density, size, shuffle,
      show in view); one blue button per section rule kept.
- [ ] The Plants brush: paint / erase on the picked layer, radius and strength as the terrain's brushes, one undo step
      per stroke (CLAUDE.md §8, task 0565: a modal that passes keys pushes a step after each change).
- [ ] Map view: plants as dots in the layer's colour (≤ 2,000 dots a layer, thinned evenly).
- [ ] Tooltips, function entries (`since=`), guide chapter with pictures, a lesson step if the Outdoor set has a lesson,
      the panel stays still.

---

## For the lead

- Owner's questions (DESIGN.md): plain shapes until 0633? start with no layers? simple shapes in the view? grass only
  near the camera?
- 0627b items: the closures warning (96 > 64) of its ground material; `AFTER_UPDATE` not called from `_sync_tiles`; the
  exact paint store best taken into 0627b before its merge.
- 0629 / 0631 briefs: copy DESIGN.md's "Contract" (stamps' `keep(reach)`, channel prefixes, slot kinds).
