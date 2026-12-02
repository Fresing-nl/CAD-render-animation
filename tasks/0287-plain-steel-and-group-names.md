# 0287 – Plain steel plate look; one look per steel weldment; group names people read

**Who:** worker · **Status:** open – can start (lead 2 Dec 17:xx: 0340 has merged, brief updated from its report) · **Branch:** `task/0287-plain-steel-plate`
**Started by:** lead, 25 Nov 2026 (hunt 0328 F8), brief 2 Dec 2026 · **Model:** Opus · effort Medium
**Area:** `core/cad_materials.py`, `core/part_types_data.py`, `core/rules.py`, `core/colour_words.py`,
`core/materials_lib.py`, `core/toolmarks.py`, `blender/materials.py`, `blender/material_pictures.py`, their tests, the
guide, function-list stamps.
**Not:** `core/import_options.py`, `blender/import_settings.py`, `blender/build.py`, `blender/reimport.py` (0341 – the
Import settings window already shows colour words since 0340); `blender/tour.py` (0450 / 0452 – see point 4);
`ui_material_picker.py` (row 19 was fixed in 0410).

## Why

Plain steel (S355, C45 …) comes in as `steel_machined` today: its face-milling marks tile over big plates as swirls
(owner 30 Nov 22:4x, a boom on his PC). A steel weldment comes in in three looks. Some groups are still named by a hex
code, and a part without a CAD colour gets a second "Welded frames & structures" group. The owner's focus: **looks must
be very good with no set-up.**

## Do

Rows: `tasks/0328-bug-and-friction-hunt-8.md` rows 18 and 20; `tasks/0411-bug-hunt-10.md` row 24 (only the second
group); `tasks/0340-import-settings-popup.md` "Open points" (the owner's answer 7).

1. **Plain steel plate (new look, the default for plain steel):** a part whose CAD material is plain steel ("Steel",
   "Steel, Mild", S235 / S355, C45, St37 / St52, 42CrMo4, "Iron") gets a new **"plain steel plate"** look: satin bare
   rolled plate, soft even grain, **no tool marks**, seamless at 0.2 m on big plates (box- / tri-planar; STEP parts have
   no UVs). The new id goes **at the end** of the material numbers (old projects keep their numbers), with a code twin
   and a picker picture. Render time ≤ 1.3 × `steel_machined`'s, or say so.
2. **Milled marks only where the app can tell a part is machined:** part type shaft / pin / bushing / block, or
   "machined" / "milled" in the CAD name. Turned / ground / polished names keep their looks.
3. **Row 20 – one look for one steel weldment:** parts of one weldment with the same CAD steel colour come in as one
   look and one group (a short tube welded to a plate is a pipe, not a shaft – the `POST` keyword case). Painted steel
   from Inventor keeps 0340's meaning (painted stays painted).
4. **Row 24 – a part without a CAD colour** gets a distinct fallback group name, **not** a second "Welded frames &
   structures" group. `blender/tour.py` finds the crane's yellow group by `startswith("Welded frames")` (~1020) and by
   the name `"Welded frames & structures #F9A800"` (~462): the new name must not start with "Welded frames", and the
   tour's names must not change. Run the tour tests.
5. **Row 18 – names in words:** per the owner's answer 7 (0340), paint groups keep "Colour #RRGGBB"; check what is
   still in hex elsewhere (the picker's title "for Colour #333333" may show the words with the hex in the tooltip) and
   whether close colours of one kind still make separate groups on the stress model and the test mill – merge those.
   Say per point: fixed / already done by 0340 / left, because …
6. **Old projects:** a project made before this keeps its look (CLAUDE.md section 6: a project never changes its look by
   itself; "Use the new Fresing looks" (0359) may offer the new plate look).

## Done when

- [ ] Every point done, or a report line saying why not
- [ ] **Pictures for the owner's OK before merging:** a big welded plate part (the stress model's frame or an invented
      boom) in Normal and Final – before / after, plus a close-up at 1 m; a machined shaft still with its marks. Put
      them in `tasks/img/0287-*.png` and give the owner the list in the report; wait for his OK (the lead asks him)
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, PC-check line where it fits
- [ ] A test per fixed row that fails on today's `main` and passes on your branch (name it in the report)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line

**Running beside it now (lead 2 Dec 17:xx – one owner per file; replaces any older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging / waiting for the claim: **0469** `blender/joint_show.py`, `pccheck/stress.py` · **0470** `tools/ci_precheck.py`,
  `tools/ci_usage.py` · **0424** `blender/lifting*.py`, `core/lifting_zones.py`
- running: **0401** `blender/surroundings.py`, `core/sea.py` · **0447** `blender/hub_progress.py`, `ops_learning.py`,
  `ops_tour.py`, `ui_topbar.py`, `ui_tour.py`, `core/hub_progress.py` · **0450** `blender/ops_web3d.py`, `blender/tour.py` ·
  **0451** `blender/product_video.py`, `ui_motion.py` · **0452** `blender/cameras.py`, `ops_scene.py`, `states.py`,
  `tour.py`, `ui.py`, `ui_motion.py`, `ui_weather.py`, `weather.py`, `core/weather.py` · **0453** `blender/callouts.py`,
  `ops_tracks.py`, `ops_waycover.py`, `place.py`, `tracks.py`, `ui_waycover.py`, `waycover.py`, `workspaces.py`,
  `core/callouts.py`, `core/workspaces.py` · **0460** `blender/lead_motions.py`, `ops_lead_motions.py`,
  `ui_lead_motions.py`, `ui_motion.py`, `core/lead_motions.py` · **0463** `blender/backups.py`, `project_name.py` ·
  **0472** `blender/form_window.py`, `ops_toolbox.py`, `toolbox_inbox.py`, `ui_house.py`, `winplace.py`,
  `tools/ci_real_app.py`, `tools/ui_test_toolbox.py`
- starting now: **0341** `blender/import_settings.py`, `core/import_options.py`, `importer/runner.py`, `blender/build.py`,
  `blender/reimport.py` · **0462** `blender/ops_doublearm.py`, `rotary.py`, `ui_gcode.py`, `ui_machining.py`,
  `ops_toolpath.py` · **0454** `blender/ui_web3d.py`, `web/fr_page.js`, `blender/demo_park.py`, `ops_demo.py`, `usage.py`,
  `ui_usage.py` · **0287** `core/cad_materials.py`, `core/part_types_data.py`, `core/rules.py`, `core/colour_words.py`,
  `core/materials_lib.py`, `core/toolmarks.py`, `blender/materials.py`, `blender/material_pictures.py` · **0474**
  `blender/clash.py`, `core/clash.py`, new `core/clash_pool.py` · **0385** `.github/workflows/assets-release.yml`,
  `tests/test_site.py`, docs
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `CLAUDE.md`, the version files at merge time. `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it
  first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
