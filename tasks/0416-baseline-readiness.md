# 0416 – Baseline readiness audit (findings only): what still stands between today and the baseline

> **Owner's picks 30 Nov 01:0x:** decision 1 – **yes**, 0305's and 0286's build tasks and Sea S2 (0402) may come after
> the baseline, briefed as additions (old fields keep their meaning) · decision 2 – **0341 after the baseline**, as an
> added kind of model, off by default · **0365 (first paint set) after the baseline too**: the baseline = the pack's
> groundwork incl. **0360** (how a project's looks point at the pack) · decision 3 (don't save the sea surface) – not
> asked yet, stays 0350f (later). Lead: 0352 point 1 agreed (the chain stops at a failing step; "a step only fills what
> is still missing") – into CLAUDE.md 6 on the baseline day. 0416a briefed.

**Who:** worker · **Status:** done – findings (29 Nov) · **Branch:** `claude/nice-galileo-t74exc` (the session's branch; brief named `task/0416-baseline-readiness`) (task file + report only,
`[skip ci]`)
**Started by:** lead, 29 Nov 2026 · **Model:** Opus · effort High
**Area:** none – findings only, no code. Read `main` and the running branches named below.

## Goal

Full backward compatibility starts at **the baseline** (CLAUDE.md section 6; owner 25 Nov): the first version with the
assets pack's groundwork and the new materials in. From then on every saved project must keep opening and look the
same, for years. Before the lead sets it, he needs **one checked list** of what is still missing, what each "before the
baseline" task leaves behind, and what saved data would be frozen in a form we regret.

## What to check

1. **Saved data vs 0352's format list.** Walk every property the app saves in a `.blend` project (`props.py`, every
   `PropertyGroup`, custom properties `fr_*` set in code, text blocks, the project folder's own files) and compare with
   0352's list (`tasks/0352-compatibility-kit.md`, `core/compat.py`, `tests/data/compat/README.md`; 0355 adds
   `assets_source`, `assets_version`, `fr_asset`). Per item: listed? choice or derived (CLAUDE.md 6: bakes, caches,
   app-made meshes, liquid, cable shapes, baked light are rebuilt, never upgraded)? **too big** (stored data that could be
   rebuilt)? a name or unit we would regret freezing (vague names, mm vs m, enums stored as numbers)?
2. **The "before the baseline" list** (progress note / TASKS.md): 0340 → 0342 → 0341 → 0287, 0345, 0358, 0359 (running),
   0360, the build tasks of 0305 and 0286 (picks pending), the 0350 rounds (0350a running; b … per lane: Looks after 0340,
   Import, Sea after 0401, Lifting after 0412, Flex after 0409, list (ii) derived data). For each: which saved fields it
   adds or changes, and whether it **must** be before the baseline or could come after as "adds data only".
3. **The 0350 rounds:** read 0352's findings list (i) / (ii) and 0350a's branch (`claude/amazing-cannon-9n70kp`); list
   what each later round must remove, per lane and file, so the lead can brief 0350b … without re-reading 0352.
4. **0352's open points:** the upgrade chain "stops at a failing step" (differs from the brief's "as `_on_load`") – give
   a view with an example; and the README's step 2 (commit `tests/data/compat/format_<n>/`) – is everything ready for the
   day?
5. **New-feature data waiting in the pipeline** (0396's sea picks 0401–0407, 0412 lifting plan, 0408 / 0409 cables, 0305
   animation panel): which of them add saved choices, and whether their names / units should be agreed before the
   baseline.

## Report

An **"In short (for the owner)"** list: how far we are, the few decisions only he can make. Then: (a) the saved-data table
with a verdict per item; (b) the before-baseline task list with must / could-come-after; (c) 0350b … rounds as ready-to-brief
rows by lane (files named, no two rounds sharing a file); (d) a **baseline-day checklist** in order (what the lead and the
releasing task do that day). No code changes.

## Done when

- [ ] Saved-data table complete (say how you found every field – grep patterns used)
- [ ] Task list with must / after; 0350b … rows; baseline-day checklist
- [ ] Report filled in, pushed with `[skip ci]`; TASKS.md row "done – findings"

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
baseline readiness · **0417** next Blender version.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 29 Nov 2026 (one session, findings only; branch `claude/nice-galileo-t74exc`).
Read at `main` = 0.2.294 (+ the lead's 0414–0417 briefs), the running branches `claude/amazing-cannon-9n70kp` (0350a),
`task/0381a-hide-viewport`, `claude/confident-ritchie-cfhdyz` (0359, no code pushed yet), and the study branches of 0305
and 0286.

### In short (for the owner)

- **How far:** the safety net is in place (0352: every save carries a format number, the upgrade chain, test projects,
  look-only for newer projects). What still stands between today and the baseline: **5 must-do tasks that change what a
  project stores** (0340, 0342, 0345, 0360, and one new small task 0416a that turns the "format list" into a checked
  file), **the old-project cleanups 0350a–e**, and **one day of baseline steps** (list (d)). 0341, 0287, 0358, 0365,
  0305's and 0286's build tasks, Sea S2 and lifting L7 can come **after** the baseline if they only add data (most do).
  With the import lane's order (0340 → 0342 → 0345) that is realistically **2–3 weeks**, not days.
- **What a project file is made of** (the demo "Vessel in a wind park", measured here): 10.5 MB = **54 % the CAD
  shapes** (kept, so a project opens on a client's PC without the STEP), **39 % shapes the app makes itself** (the sea
  surface alone ~3.5 MB, cable shapes ~1 MB), **3 % your choices** (joints, looks, steps, settings: ~0.3 MB).
- **Decisions only you can make:**
  1. **May 0305's animation-panel / exploded-view build tasks, 0286's library build tasks and Sea S2 (ocean types) come
     after the baseline?** On 25 Nov you put 0305 and 0286 before it. My advice: yes, after – each can be built so it
     only *adds* to a project, and none has picks yet, so waiting for them holds the baseline back by weeks.
  2. **0341 "one object per sub-assembly"** changes what a part *is* in a project (several parts inside one object).
     Before the baseline (then it is part of the frozen format), or after as a separate, added kind of model? Advice:
     after, as an added option – it is off by default.
  3. **Smaller project files:** the app could stop saving the sea surface (and later the cable shapes) and make them
     again when a project opens: the demo goes from 10.5 to about 6 MB, opening takes a few seconds longer. Worth it?
     (Not urgent – it can also be done after the baseline, because these shapes are never upgraded.)

### How every saved field was found (grep patterns)

- **Property groups:** an AST walk of every `class …(bpy.types.PropertyGroup)` under `fresing_render/` (84 groups, 1,423
  properties) and every `bpy.types.<ID>.<name> = Pointer/CollectionProperty(…)` and `setattr(bpy.types.…)` –
  registered on Scene (`fresing`, `fresing_decal`, `fresing_welds`, `fresing_measure`), Object (`fresing_person`,
  `fresing_decals`), Mesh (`fresing_decals`); WindowManager groups are not saved in the project. The same walk on the
  tree of `v0.2.260` (what 0352 mapped) gives the difference below.
- **Custom properties:** `grep -rhoE "[\"']fr_[A-Za-z0-9_]+[\"']" fresing_render --include=*.py` – 561 keys today, 529 at
  0.2.260; the 32 new ones read one by one. Also attributes (`attributes.new`), text blocks
  (`grep -rn "bpy.data.texts"`), packed pictures (`\.pack()`).
- **Enums:** every `EnumProperty` in a property group (146 with a fixed list, 37 with a function), checked in Blender
  (bpy 5.2.3) for what is stored: **the item's number, not its name** (`scene["tg"]["e"]` = 2 for the third item).
- **Sizes:** `tools/make_compat_project.py` (the 8 test projects, 66 s) and `tests/demo_made.py` (the demo, 72 s) made
  in this session; each file opened in bpy and saved again with one kind of data removed at a time.

### (a) Saved data against 0352's list – verdicts

0352's Table 2 (task file, made at 0.2.260) is still right for everything it lists. **But "0352's format list" is only
that table in a task file**: 0355's fields never went into it, and nothing checks that a new field is listed. Verdicts:
**keep** = a choice, freeze as it is · **derived-ok** = worked out again, never upgraded, fine to keep saving ·
**too big** = derived and large, worth not saving (a 0350 round or later) · **fix name** = change before the baseline ·
**add to summary** = the compat test projects do not compare it yet.

| item (where) | in 0352's list? | kind | verdict |
|---|---|---|---|
| `scene.fresing` import / looks / scene / motion / machining / sea / lifting groups (all of 0352 Table 2's choice rows) | yes | choice | keep |
| `FRSceneSettings.assets_source`, `assets_version` (0355) | **no** | choice | keep – add to the list |
| `fr_asset` `{id, pack, version, contract, sha}` on materials, node groups, images, worlds, objects (0355) | **no** | choice (the record of a brought pack item) | keep – add to the list; **add to summary** for node groups / images (the summary reads only objects, scenes, meshes' groups and materials) |
| `fr_look_src` (`code` / `pack:<v>`) on group materials (0355, 0360 compares it) | **no** | choice | keep – add to the list |
| `FRClash.model_overlaps` (0378) | no | choice | keep |
| `FRClash.in_model` (count found) | no | derived | derived-ok – add to `NOT_CHOICES` |
| `FRCoolant.liquid_on`, `liquid_detail`, `liquid_eevee` (0346) | no | choice | keep |
| `FRFlex.id_band`, `fill_cables` (0374/0390) | no | choice | keep (enum `id_band`: its numbers are the places in `BAND_COLOURS` – add colours only at the end) |
| `FRLifting.path_anim`, `set_down`, `has_set_down`, `path_clearance`, `allowable_kpa`, `mat_size`, `clearance_m`, `zone_margin`, `data_box`, `show_reach/zone/footprint` (0348, 0349) | no | choice (show_* = view choice) | keep |
| `FRLifting.path_result` (JSON of each check's worst moment) | no | derived | derived-ok – add to `NOT_CHOICES` |
| `FRWeld.cad_gap` (0368, measured from the CAD) | no | derived (like `cad_length`) | derived-ok |
| scene `fr_anim_edits` (0380: the user's own changes to built keys, kept across Build) | no | **choice** (hand work) | keep – note: base64 of float32 arrays + Blender's own enum numbers (interpolation, handle types) – the same numbers Blender writes in its own files, so stable; **add to summary** (today only its length is compared) |
| scene `fr_anim_key_prints` (one 32-bit print per built key, ≤ 2,000 keys a curve) | no | derived | derived-ok, but **freeze the print formula**: if it ever changes, every built key looks "changed by hand". 74 KB on the demo |
| scene `fr_anim_kept`, `fr_vw_built`, `fr_lead_rebuild`; object `fr_anim_hide` (0381a), `fr_graph_shown` | no | derived / state | derived-ok |
| scene `fr_liquid_cache` (absolute path of the bake), `fr_liquid*` tags, `fr_chain`, `fr_chain_m` (0346/0347) | no | derived | derived-ok (the bake itself is next to the project, keyed by fingerprint) |
| `fr_hose_band` / `fr_hose_len`, `fr_plain` (attributes, 0390/0375) | no | derived | derived-ok |
| `fr_lift_data_box` (tag on the hook block) | no | choice (the label) | keep |
| `fr_liquid_lab` (scene JSON, tour set only) | no | test rig | not user data – mark derived |
| scene `fr_format`, `fr_saved_by` (0352) | – | stamp | **fix name** before the baseline: `FRSceneSettings.saved_by` = the PC user who saved last (0333), `fr_saved_by` = the app version – two "saved by"s that mean different things. Rename the stamp to `fr_app_version` now (free: no kept project yet) |
| G-code program copies (text blocks "FR program …", `fr_gcode_path`, `fr_gcode_sig`) | **no** | choice (a safety copy of the user's file) | keep – add to the list and the summary (texts are not compared) |
| "Credits" text of mesh models (`mesh_import.py`) | no | derived (from the models' credits) | derived-ok |
| Painted faces `fr_face_sets` / `fr_face_groups` / `fr_face_copy` on **meshes** | yes | choice | keep – **add to summary**: the summary reads mesh *property groups* only, not mesh custom properties, so a change in how painted faces are stored would pass the compat test |
| Light-look pictures "FR Light product studio" etc. (`world.look_image`, packed 2048 × 1024 float) | **no** | derived (made from `studio.env_pixels`) | derived-ok on disk (~120 KB each, compressed), 33.6 MB in memory and in an uncompressed save; 0361 replaces them by name with the pack's. Never upgrade them; a changed look = a new name |
| Sea surface "FR Sea: …" mesh (demo: 13 MB raw, ~3.5 MB of the 10.5 MB file) | yes (list ii) | derived | **too big** – Sea round after 0401 / 0405 (S5 makes a camera-following sea anyway) |
| Cable shapes "FR cable shapes …", `fr_cable_places` (demo: 1.5 MB mesh + 1.9 MB array raw) | yes (list ii) | derived | **too big** (second) – Flex round after 0409 |
| CAD meshes + `fr_face_starts`, `fr_axes`, `fr_ax_lo/hi` (demo 54 % of the file) | yes | derived from the STEP | keep saving: a project must open on a client's PC without the STEP |
| Build keys (demo: 15,696 keys, 0.19 MB) | yes | derived | derived-ok (small) |
| The rest of list (ii) (`tree`, `found`, `report_*`, `clash.rows`, `web3d.last_*`, `house.last_*`, `queue_dir/pid`, rig objects …) | yes | derived | derived-ok: small; **no cleanup round needed** – mark them derived in the list (0416a) so they never get a step |

**Names, units, numbers we would regret freezing:**
1. **Enums are stored as numbers** (checked in bpy). 140+ drop-downs store the item's *position* in their list: inserting
   or reordering an item after the baseline silently changes old projects (e.g. a light look or a mill-bit shape). The
   compat test catches it only where a test project set a non-default value. Dynamic lists are already safe (materials:
   `materials_lib.UIDS`; finishes, hose / cable kinds, tool numbers: fixed numbers; the ID band and the person's pose /
   outfit lists number by place – same rule). **Rule + test before the baseline:** freeze
   name → number of every stored enum in a checked-in file; new items only at the end or with a fixed number.
2. **Defaults are not stored.** Blender saves only values the user changed; a property left at its default reads the
   *new* default in a later version. Changing a default after the baseline = changing old projects. Rule: a changed
   default needs a chain step (it writes the old default into projects of the old format); the precheck can compare
   defaults with the baseline's frozen list (same file as 1).
3. `fr_saved_by` vs `saved_by` (above).
4. `FRAnimBlock.speed_mms` (mm/s) next to `speed_mmin` (m/min) – readable only with the description. Units are mixed but
   always stated in the description (lengths with `unit="LENGTH"` = metres, 112 of them; CNC feeds mm/min, joint
   slides mm, lifting m). Not worth a rename; the descriptions are the contract – keep them.
5. 82 settings hold a **name** (joints, cameras, parts by name: `FRAnimBlock.target_name`, `aim_name`, `FRQueueJob.camera`)
   and others an id (`part_uid`). Parts got ".001" names after a model update until 0345 – **0345 must check every
   name reference survives an update** (its brief already lists the hooks; add this list).

### (b) The before-baseline tasks – must / could come after

| task | saved data it adds or changes | verdict |
|---|---|---|
| **0340** paint / bare + import popup | per-model import choices (finish, colour rows Paint / Material + look, welds, detail, up axis) – new stored structure on the model root | **must** – a new stored structure; agree its shape in the brief: one property group per model (not JSON in an `fr_` string), colours keyed by hex, looks by material id |
| **0342** popup options | adds part size, fasteners Include / Simple / Leave out, sub-assembly ticks, floor, "next time" (user's default in Settings, not the project) to 0340's per-model store | **must** (same store as 0340; ideally designed with 0340's group so 0342 only adds fields) |
| **0341** speed options | per-model switches (only adds) **plus** "one object per sub-assembly" = several parts inside one object | **could come after** if merged models are an added kind (per-slot ids, off by default); else must (owner decision 2) |
| **0345** model update keeps objects | identity: which old object is which part, `fr_mesh_of` names; possibly a stable part id | **must** – part identity is the thing every other saved choice points at |
| **0287** colour names, weldment look | new group names for *new* imports; no stored field changes | could come after |
| **0360** Looks plug-in | `fr_look_src` in `is_current`, pack groups in group materials | **must** – defines how a project's looks point at the pack (the baseline's own definition) |
| **0359** Use the new Fresing looks (running) | uses 0355's fields, adds none | in by then (running) |
| **0358** pack lives (installer) | nothing in the project | could come after (no project data) |
| **0361–0363, 0364, 0365** pack plug-ins / first set | which datablocks carry `fr_asset`; new projects use pack looks | could come after (projects take copies; "Use the new looks" moves them) – unless "the new materials in" in the baseline's definition means 0365's first set: lead to say |
| **0305** build tasks A–L | A (steps start together / last whole) and C (exploded state shared with the sequence, saved as a pose) may **re-mean** `FRAnimBlock` start / duration and `explode_*`; D–L only add | could come after **if** A and C are briefed as additions (new fields, old ones keep their meaning) – owner decision 1 |
| **0286** build tasks 1–8 | projects keep copies of online assets with licence / source | could come after: use `fr_asset` with added keys (`source`, `licence`, `author`, `url`) – only adds. **Name clash:** its task 2 proposes a new `blender/assets.py` / `core/assets.py`; `blender/assets.py` exists since 0355 – the lead renames it in the brief |
| **0396 S1 / 0401** sea's one description | none (brief: S1 adds no saved setting) | after is fine |
| **0396 S2 / 0402** ocean types + controls | the type + controls = new saved choices; today's `sea_*` on `FRSceneSettings` | could come after if S2 adds its own group (`scene.fresing.sea`) and reads today's `sea_*` as "Custom"; agree the names (Hs in m, Tp in s, spread in degrees) in its brief |
| **0412** lifting L7 | none (drawings made on demand) | after is fine |
| **0408 / 0409** cable rounds | none (shapes derived) | after is fine |
| **0381a** hide_viewport | `fr_anim_hide` (derived), a load-time sync of `hide_viewport` from the app's own hide (kind b) | in by then (done, waits for the claim) |
| **0350a–e** old-project cleanups | removes (c) code | **must** (a, b at least; c–e may trail by days – they remove code, they add no data) |
| **0416a** (new) the checked format list | – | **must** – see (d) |

### (c) The 0350 rounds – ready to brief

0350a is running (`claude/amazing-cannon-9n70kp`, work in progress: `gcode.py`, `toolchange.py`, `props_scale.py`,
`weather.py`, `workspaces.py`, `waycover.py`, `ops_waycover.py`, `props.py`, `__init__.py` done; still open in its own
brief: `joints.upgrade_drivers`, the load-time call of `machining.lock_interface`, its three `handlers.py`
`_upgrade_steps` rows – after 0381a). The rows below share no file with each other **except `handlers.py`**
(`_upgrade_steps`), which 0350a, b and c each touch one after another – never two at once.

| round | lane | remove (file: function – old range) | old-project tests to rewrite or drop | waits for |
|---|---|---|---|---|
| **0350b** | Import + Looks (they share `build.py`) | `build.py`: `ensure_bases` (< 0.2), `repair_uids` (< 0.2.44); `logic.py`: `upgrade_looks` (< 0.2.237, `LOOK_VERSION` < 4); `materials.py`: the LOOK_VERSION < 4 branch only (the stamp stays for current looks); `rule_sets.py`: `on_load`'s < 0.2.13 / < 0.2.8 branches; `handlers.py`: `_upgrade_steps` rows "matrices", "part IDs", "looks", "rule set" | `test_same_step_twice.py`, `test_looks_fixes.py`, `test_materials_look.py`, `test_material_picker*.py`, `test_finishes_independent.py`, `test_machining_fixes.py` (only their old-project cases) | 0340 merged (`build.py`, `materials.py`), 0381a (`logic.py`, `handlers.py`), 0350a (`handlers.py`); **before 0360 and 0342** (both open `materials.py` / `build.py` again) |
| **0350c** | Sea | `surroundings.py`: `refresh_view_cuts` (0.2.153 only) + the old "FR view cut" group; `handlers.py`: its call | `test_sea_view_cut.py` (old case) | 0397 and 0401 merged (`surroundings.py`), 0350b (`handlers.py`) |
| **0350d** | Lifting | `lifting.py`: `upgrade` (< 0.2.166, `joints_only`) in `_load_post` | `test_lifting_with_rest.py` (old case) | 0412 (`ui_lifting.py`, `lifting_zones.py`) and 0381a (`lifting.py`) merged |
| **0350e** | Flex parts | `paths.py`: `version_names` (< 0.2.125), `version_anchor` (0.2.104–0.2.112, stamp `fr_cable_anchor`), `version_settle` (≤ 0.2.109, stamp `fr_cable_settle`), `version_scene`; `spool.py`: `upgrade` (< 0.2.139, `fr_spool_draw`); `kinds.py`: `band_changed`'s "made before 0.2.286" branch | `test_paths_kept.py`, `test_spool_full.py`, `test_spool_full_independent.py` (old cases) | 0408 and 0409 merged (`paths.py`, `spool.py`) |
| **0350f** (optional, later) | Sea / Flex derived data | stop saving the sea surface (rebuilt at open, kind b) and the cable shapes / `fr_cable_places` – measured on the demo first | – | owner decision 3; after 0405 (sea follows the camera) and 0350e |

Not a round: the small derived fields of list (ii) – they are marked "derived" in 0416a's list instead (no code change).
No new kind (c) code appeared since 0352 except `kinds.band_changed` (in 0350e); the new load handlers since 0.2.260
(`compat`, `lifting_path`, `lifting_zones`, `liquid`, `liquid_lab`) are cache-forgets (kind d), and 0381a adds one
kind (b) (`logic.sync_disabled`).

### 0352's open points

**1. "The chain stops at a failing step" – agree, with one rule added.** Example: format 3 → 4 moves the sea state from
`sea_state` (a drop-down) into a new group `sea.type`; 4 → 5 then works out `sea.hs` from `sea.type`. A project at 3
whose step 3 → 4 fails (say a scene linked from another file): *if the chain went on* (as `_on_load` does), 4 → 5 reads
an empty `sea.type`, writes the height of a calm sea and stamps the project 5 – the user's rough sea is gone for good,
because no later version runs 3 → 4 on a project stamped 5. *Stopping* leaves it at 3 with one plain line; a fixed
version runs 3 → 4 and 4 → 5 again. The added rule (for `Step`'s docstring and the CLAUDE.md line): **a step only fills
what is still missing** – between the failure and the fix the user may have saved the project with new-format values
set by hand (the scene stays stamped 3), and the fixed step must not overwrite them.

**2. README step 2 – almost ready; four things missing for the day.**
- **Projects stamped 1 before the baseline** look like baseline projects: every project saved since 0.2.264 says format
  1, also those from before 0340 / 0345 / 0350. If the baseline keeps `FORMAT = 1`, the chain will later run its steps
  on pre-baseline projects as if they were baseline ones. **On the day: raise `FORMAT` to 2 and set `BASELINE_FORMAT =
  2`** (no step needed – below the baseline the chain does nothing), then make `format_2/`.
- **Pre-baseline projects say nothing.** Below the baseline (or no stamp) `check_open` is silent; CLAUDE.md 6 asks for
  one plain line. On the day add: "Made with a test version before 0.2.X: it opens, but re-import the model or Build again
  if something looks wrong." (Saving such a project stamps it with the new format – acceptable by the rule, the line makes
  it visible.)
- **Nothing checks that a new saved field is listed** (0355's were not): 0416a below.
- **Size:** a kept folder is ~5.6 MB per format number (8 projects 4.4 MB + `summary.json` 1.2 MB + pictures). Fine
  for git, but say in the README that a release raising `FORMAT` adds ~6 MB to the repository.
The precheck (`check_compat`), the maker and `tests/test_compat_projects.py` are otherwise ready: setting the constant
and committing the folder is all they need.

### New-feature data in the pipeline (names to agree before the baseline)

- **Sea S2 (0402):** the ocean type and its controls – one group `scene.fresing.sea` with `type` (enum, fixed numbers
  from the start), `hs` (m), `tp` (s), `spread` (degrees), `current` (m/s, direction degrees), `depth` (m); today's
  `sea_*` read as type "Custom". S4's detail (Low / Medium / High) and bake: the setting is a choice, the bake a cache.
  S6 one bigger wave: time (s) + place (m) – additions.
- **0412 lifting L7:** nothing saved (drawings on demand) – confirmed by its brief.
- **0408 / 0409 cables:** nothing saved (shapes derived).
- **0305 animation panel:** see (b) – A and C must be additions, not new meanings of `start`, `duration`, `explode_*`.
- **0340 / 0342 / 0341:** one per-model group, decided once in 0340's brief so 0342 / 0341 only add fields.

### (d) Baseline-day checklist (in order)

Before the day:
1. All "must" rows of (b) merged; 0350a and 0350b merged (c–e may follow within days – they only remove code).
2. **0416a – the checked format list** (Compatibility lane; Sonnet · Medium; files: `core/compat.py` or a new
   `core/compat_fields.py`, `blender/compat.py` (summary), `tests/test_compat_fields.py`, `tests/data/compat/fields.json`,
   `tools/ci_precheck.py` one line): (i) every property-group field and every `fr_` key written in code is listed as
   choice / derived / stamp – a new one without a line fails a test with "add it to tests/data/compat/fields.json";
   (ii) the name → number of every stored enum and every default frozen in that file, a changed number or default fails
   (from the baseline on: only with a chain step); (iii) `NOT_CHOICES` + `FRClash.in_model`, `FRLifting.path_result`;
   (iv) the summary also reads mesh `fr_face_*` custom properties, text blocks (G-code copies) and `fr_asset` on node
   groups / images / worlds; (v) rename the stamp `fr_saved_by` → `fr_app_version`. ~half a day.
3. The lead confirms what "the new materials in" means (0360 only, or 0365's first set too).

On the day (the releasing task, with the version claim):
4. `git pull`; check `main` green, the claim free.
5. `core/compat.py`: `FORMAT = 2`, `BASELINE_FORMAT = 2` (see open point 2), `STEPS` still empty.
6. `blender/compat.py`: the one plain line for projects below the baseline / without a stamp (+ a test).
7. `~/venv/bin/python tools/make_compat_project.py tests/data/compat` → commit `tests/data/compat/format_2/`
   (8 projects, `summary.json`, pictures) and `tests/data/compat/fields.json` as written in this version.
8. CLAUDE.md section 6: write the baseline version and `FORMAT` 2 where it says "the lead writes that version number
   here"; remove "Before the baseline …" bullets that no longer apply; add the two rules (enums only at the end / fixed
   numbers; a changed default needs a step) and 0352 point 1's "a step only fills what is missing".
9. README of `tests/data/compat/`: the ~6 MB per format number; the version that made `format_2`.
10. CHANGELOG: "From this version on, every project you save keeps opening and looking the same in later versions.
    Projects from earlier test versions open, but may need a re-import."
11. `[full run]`, green, version claim, merge, release; `python3 tools/ci_precheck.py` passes with the new folder.
12. After the release: **0351** remakes the owner's two projects in this version; the lead updates TASKS.md (Compatibility
    lane: "baseline 0.2.X, format 2") and the progress note.

**What changed:** only this task file (the report) and TASKS.md's row. No code.

**Tested and measured** (4-core web machine, `main` 0.2.294, Blender 5.2.3 as a Python module):
- 8 compat test projects made in 66 s: crane 387 KB, copies 506, mill 463, tools 430, cylinder 495, cables 896, house
  183, lifting 949 KB; `summary.json` 1.2 MB. Each holds the packed light picture "FR Light product studio": 33.6 MB in
  memory; crane saved uncompressed 34.8 MB, without the picture 2.0 MB; compressed 387 → 268 KB without it.
- Demo "Vessel in a wind park" made in 72 s: 10,498 KB. Removing in turn: actions (Build keys, 22 actions, 15,696 keys)
  → 10,312; packed pictures → 10,262; the 27 app-made meshes → 6,118; derived `fr_` arrays → 6,021; every mesh → 297 KB.
  Largest custom property: `fr_cable_places` 1.9 MB raw (one key).
- Enum storage checked in bpy: an enum set to its third item is stored as `2`.

**Open points / follow-up tasks:**
- **0416a** (new, must before the baseline) – the checked format list, enum / default freeze, summary gaps, stamp name;
  brief in (d) step 2.
- **0350b–e** rows ready in (c); 0350f optional (owner decision 3).
- 0340's brief: decide the per-model store's shape (one group; colours by hex; looks by material id) so 0342 / 0341 add.
- 0345's brief: add the 82 name-holding settings to the "every hook is checked" list.
- 0286's build task 2: rename its proposed `blender/assets.py` (taken by 0355).
- Owner decisions 1–3 above.

**Owner's check:** none needed (findings only); the three decisions above.
