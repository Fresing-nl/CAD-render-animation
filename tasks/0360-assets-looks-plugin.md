# 0360 – Assets pack P7: the Looks plug-in (materials and finishes ask the pack first)

**Who:** worker · **Status:** done (0.2.362) – was: waits – after 0287 has merged (same `ui_material_picker.py`, `data/look_costs.json`, the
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

**Chat / date:** Claude Code on the web (worker, branch `claude/dazzling-cannon-8xevjf`), 4 Dec 2026. Released as 0.2.362.

**What changed:**
- **1 Base look** (`materials.build_nodes`): `assets_looks.material_look` asks `material:<id>`; when the project or the
  pack answers, the group "FR pack look" (Colour in; Colour / Metallic / Roughness / Normal out, optional Coat Normal,
  Tangent, Anisotropic, Alpha) takes the place of the variation / marks / bump / peel block. Colour, wear, rust,
  Adjust, tool marks, finish, weather, section and fade stay the app's own around it. "code", no pack, or a group that
  does not fit its contract → today's block, node for node. A cut face whose tweak changes the base look
  (`machining.cut_look`: roughness, marks, colour) keeps the code look (`materials.TWEAK_KEEPS_PACK`).
- **2 Finishes** (`finishes.apply`): `assets_looks.finish_look` asks `finish:<id>`. Roughness and Metallic go in, and
  every other input takes its value by name from the finish's pattern numbers (Pitch, Angle …). The code's
  `fr_finish_web` numbers are kept, so Web 3D sees the same finish. A clear coat follows one rule for materials and
  finishes: the group's Coat Normal, else its Normal; carbon's coat stays smooth (`finishes.SMOOTH_COAT`).
- **3 is_current** compares `fr_look_src` (`assets_looks.look_src_current`):
  - a code look is always current, so it never swaps itself for a pack look;
  - a pack look is current while each pack group in it is still this project's copy of the stamped version, so there
    is no rebuild at a reload, with the pack, without it, or with a newer pack on the PC;
  - `build_nodes` stamps the material (`stamp_material`);
  - the ids are in `assets_looks.GROUP_IDS` (`_look_ids`), so 0359's window offers them for a code project's groups.
- **4 Picker** (`ui_material_picker.pack_look`, `assets_looks.picker_look`): a pack look shows the pack's 256 px
  picture and the "Fresing" mark (a chequered ball, `SHADING_TEXTURE`) in the grid and in the details. Without a pack
  nothing changes. Answers are kept for one draw; the disk is asked once per picture and pack version.
- **5 Costs:** `tools/look_costs.py --pack <folder>` times each pack material and finish against its code twin on the
  swatch. It fails (exit 1) when a look is above 1.3 × without `approved_slower`, or when the pack look was not used.
- **6 Web 3D:** a pack look bakes like its code look (test: the crane exported at 512 px with and without the pack).
- **7** PC-check line `assets.looks` (crane + test pack: pack groups and stamp, picker mark, a probe node kept over
  two reopens with and without the pack, no pack = code looks); `MIN_LINES_FULL` +1. Guide: #assets-pack paragraph
  "Materials and finishes from the pack" + the picker's Fresing mark; picture `use_new_looks.png` made again (it now
  lists Hull, Deck).
- **0359's tests:** the crane's Deck (paint_satin) is now offered too (`test_assets_use.py`,
  `ui_test_use_new_looks.py`, `test_assets_bring.py` – a subset check instead of `== []`).
- **Outside my files, additive, each with a line saying why:**
  - `core/assets_small.sockets_of` gives material and finish ids their contract from `assets_pack.SOCKETS`;
  - `blender/assets._restamp` calls `assets_looks.restamp_materials()`. After an update where an item's file did not
    change, its materials take the new version; otherwise the unchanged look was built again (review finding 2).
- Not changed: `tools/ui_test_material_picker.py` (0487 had it while this task was built). It needs nothing from this
  task: its 28 checks pass, and its draw time includes the new `pack_look` (that test uses no pack).

**Tested and measured** (4-core web machine, Intel Xeon @ 2.30 GHz, Blender 5.2.3 / bpy):
- `tests/test_assets_looks_pack.py` (new, 16 tests, ~26 s): no pack and a code project with the pack give today's
  trees; in a pack project only the pack's ids change; group + stamp + coat; finish numbers; bad group → code; old
  project unchanged; no rebuild at reload (1.0.0 / none / 1.1.0); no swap by itself; 0359 swap + 1.1.0 update keep a
  probe node (swapped and restamped); cut faces; clear coat; picker (no disk at a second draw); Web 3D; look_costs.
- Neighbouring files: 521 passed (assets_*, finishes, material picker, materials look, toolmarks, look adjust, compat
  fields, functions). Real app: `uselooks` 21/21, `materials` (picker) 28/28. Tooltip check `--strict` clean.
- **Without a pack, nothing changes:** all 87 library materials' trees and `fr_` keys match `main`, compared by
  signature against a `main` worktree. The reviewer checked separately: 343 trees (88 materials × plain / wear + rust /
  Adjust + every cut look) → 0 differences, nothing stamped or brought.
- `look_costs.py --pack` on the test pack (256 px, 32 samples):

  | look | code | pack | ratio |
  | --- | --- | --- | --- |
  | knurl_diamond | 1.56 s | 1.14 s | 0.73 × |
  | cast_iron | 1.24 s | 1.32 s | 1.06 × |
  | paint_marine_growth | 1.81 s | 1.37 s | 0.76 × |
  | paint_satin | 1.26 s | 1.34 s | 1.06 × |

  All are within 1.3 ×. These are the test pack's made-up groups; the real pack is measured again in 0365.
- Picker draw with the test pack: ~4.4 ms for 88 entries before the disk fix; the real-app median stays under 20 ms.
- PC-check line `assets.looks`: OK locally in 5.4 s.

**Runs:** 2 full runs, both green.
- the branch's `[full run]` (47399799391, 51 min);
- after the claim, the merge of `main` + 0.2.362 (47430641332, 37 min). It ran full, not as a catch-up, because `main`
  brought core shared files (0402, 0499).

Main then moved by two study tasks (task files only); that merge started no run, and the fast-forward ran in docs mode
and published the release. The claim waited ~2 h behind 0402, 0499 and 0498.

**Independent review:** a general-purpose subagent that had not written the code read the diff against the brief and
CLAUDE.md section 6, and ran its own scripts. It found 2 bugs and 3 risks. Fixed, each with a test:
- (1) a cut face's tweak was hidden by the pack group;
- (2) unchanged looks were rebuilt after a pack update (restamp);
- (3) a pack paint's clear coat lay smooth, and carbon's would not have;
- (5) the picker asked the disk at every draw;
- the nit that `look_costs` did not put back each scene's stored source exactly.

Not changed: (4), see the open points below. "What held up" is in its report; summary: no difference without a pack,
no new saved field, no load handler.

**Open points / follow-up tasks:**
- **Review risk 4 (0355 / 0359 design):** take a project whose source is "pack" that was built on a PC without the
  pack (or with the switch off). Its groups keep the code look and stay current. The next colour or wear change then
  brings the pack look, and "Use the new Fresing looks" does not list them, because `changes` asks the kinds only for
  code projects. Suggested follow-up in the Assets lane: offer such groups in 0359's window, or keep the code look
  until the user picks the pack's.
- A pack finish keeps the code's `fr_finish_web` numbers. 0344 2.3 speaks of the pack's own far numbers; the 3D page
  caps are P12 = **0364**, next in this lane.
- The PC-check line `assets.looks`, like `assets.small`, fails when the owner has switched the assets pack off in
  Settings.
- `look_costs.py --pack` leaves its swatch scene in the file (shared by design, `material_pictures.build_scene`).
- Leftover branch: none (`claude/dazzling-cannon-8xevjf` is the session branch).

**Owner's check:** nothing to do unless you want to see it. Without the assets pack (today: no pack is released yet),
nothing changes on your PC: open a project you know and render it; it looks exactly as before. Once a pack is
released (0365), "Use the new Fresing looks" (Fresing menu) will also list your groups' paints and metals, and the
Materials window will show a small chequered ball next to the looks that come from the pack.
