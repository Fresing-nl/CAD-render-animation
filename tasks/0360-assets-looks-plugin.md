# 0360 – Assets pack P7: the Looks plug-in (materials and finishes ask the pack first)

**Who:** worker · **Status:** waits – after 0287 has merged (same `ui_material_picker.py`, `data/look_costs.json`, the
material lists); then can start · **Branch:** `task/0360-assets-looks-plugin`
**Started by:** lead, 3 Dec 2026 (0344 plan row P7; 0355, 0340, 0363 done) · **Model:** Opus · effort High
**Area:** `blender/materials.py` (`build_nodes` ~387: its base-look block; `is_current` ~660), `blender/finishes.py`
(`BUILDERS` ~905), `blender/material_pictures.py` + `blender/ui_material_picker.py` (pack pictures + a "Fresing" badge),
`blender/assets_looks.py` (`GROUP_IDS` – additively), `tools/look_costs.py` / `data/look_costs.json`, the Web 3D bake
check (find where `web3d.py` / `lightbake.py`'s `Baker` reads a material's look – additively), their tests, guide.
**Not:** `assets.py` and `core/assets_*.py` (call 0355's interface – a missing piece goes in the report, or additively
with a line why), the small looks (0363, done), light / HDRI (0361), surroundings / props / people (0362), the 3D page
caps (P12 = 0364, after this task), the installer (0358), any new look or picture of the pack itself (S1 = 0365).

## Why

Fresing's own looks are being rebuilt as files Fresing owns (owner 25 Nov, 0343 / 0344): the **assets pack**. 0355 made
the bring / keep / update machinery, 0363 wired the small looks; the main materials and finishes still build only
today's code looks. This task lets every material and finish ask the pack first – **invisible without a pack**, and
**a project never changes its look by itself** (CLAUDE.md section 6). It is part of the baseline groundwork (0416 (b)).

## Do

Read first: `tasks/0344-study-assets-pack-plan.md` (P7 row ~694, the owner's picks at the top), `tasks/0355-*.md`
"Interface" (~119 – `assets.get`, kinds, swap, stamps, `materials.look_src_of / set_look_src / look_src_matches`),
`tasks/0363-*.md` (how `assets_looks.through` puts a pack group into a code material – same pattern), `tasks/0359-*.md`
~124 (`GROUP_IDS`), CLAUDE.md section 6 (assets pack rules, old projects).

1. **`build_nodes`:** when `assets.get(scene, "material:<id>")` answers "project" / "pack", the base-look block is the
   pack's node group (Colour in; Colour, Metallic, Roughness, Normal out); colour / wear / rust / Adjust / finish stay
   the app's own around it. "code" or any failure → today's block, bit for bit (test: a project without the pack
   renders the same as today's `main`).
2. **Finishes:** `BUILDERS` ask `finish:<id>` the same way.
3. **`is_current`:** compares `fr_look_src` (`code` | `pack:<version>`), so a pack look is not rebuilt at every load and
   a code look is not swapped for a pack look by itself – only through "Use the new Fresing looks" (0359): add the ids
   to `assets_looks.GROUP_IDS`.
4. **Picker:** a pack look shows its pack picture and a small "Fresing" badge; with no pack, nothing changes.
5. **Costs:** `look_costs` measures pack looks too; the owner's rule: a pack look ≤ 1.3 × its code look's render time
   (0344 pick) – the test pack's looks checked against it.
6. **Web 3D:** a pack look bakes like its code look (the bake check of today passes with the test pack).
7. Test everything **with and without the test pack** (0356's test pack); a pack-only id falls back to its code id.

## Done when

- [ ] Points 1–7 done, or a report line saying why not
- [ ] Tests with and without the test pack: same renders as `main` without it; with it the pack group is used,
      `fr_look_src` stamped, no rebuild at reload, 0359's window offers the swap; an old project opens unchanged
- [ ] An **independent review** (a second session reads the diff against this brief and CLAUDE.md section 6) before the
      merge
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (nothing changes on his PC without a
      pack – a known project renders the same)

**Running beside it now (lead 3 Dec 17:xx – one owner per file; replaces any older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- green, taking the claim: **0453** `blender/callouts.py`, `ops_tracks.py`, `ops_waycover.py`, `place.py`, `tracks.py`,
  `ui_waycover.py`, `waycover.py`, `workspaces.py`, `core/callouts.py`, `core/workspaces.py` · **0450**
  `blender/ops_web3d.py`, `tour.py` · **0447** `blender/hub_progress.py`, `ops_learning.py`, `ops_tour.py`,
  `ui_topbar.py`, `ui_tour.py`, `core/hub_progress.py` · **0385** `.github/workflows/assets-release.yml`, `tests/test_site.py`
- re-running: **0462** `blender/ops_doublearm.py`, `ops_gcode.py`, `ops_toolpath.py`, `rotary.py`, `toolpath.py`,
  `ui_coolant.py`, `ui_machining.py` · **0451** `blender/product_video.py`, `ui_motion.py` (+ `props.py` additive)
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py`
- starting: **0345** `blender/reimport.py`, `build.py`, `remove.py` · **0467** `blender/ops_render_view.py`, new
  `blender/render_view_settings.py`, `ops_main.py` (`RenderStill`'s start line only) · **0475** `blender/hover.py`, new
  `core/boxes.py` · **0402** `core/sea.py` (types), new `blender/ui_sea.py`, `blender/surroundings.py` (`sea_spec`),
  `blender/ui.py` (the sea rows only), `blender/ui_vessel_motion.py` (its Sea row), `core/locations.py` +
  `blender/ui_locations.py` (the new kind) · **0360** (after 0287) `blender/materials.py`, `finishes.py`,
  `material_pictures.py`, `ui_material_picker.py`, `data/look_costs.json`
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge time.
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Open points / follow-up tasks:**

**Owner's check:**
