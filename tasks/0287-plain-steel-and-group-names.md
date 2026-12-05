# 0287 – Plain steel plate look; one look per steel weldment; group names people read

**Who:** worker · **Status:** done, 0.2.357 · **Branch:** `claude/pensive-hypatia-k56umk` (the web session's branch)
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

**Chat / date:** Claude Code on the web (worker), 2 Dec 2026. Branch `claude/pensive-hypatia-k56umk` (the session's
own branch; the brief's `task/0287-plain-steel-plate` was not made).

**What changed:**
1. **Plain steel plate – new look `steel_plate`** ("Steel plate, bare (rolled)", number 88 at the end, picker picture,
   tags, description, rusts like bare steel): satin bare metal, a soft even grain (roughness blotches ~11 cm + a very
   fine relief, both 3-D noise in the part's own space – no UVs, no tiles, no seam), **no tool marks**. Plain steel
   names (Steel, Steel Mild, S235/S355, C45, St37/St52, 42CrMo4 – that one was not found at all before –, Iron,
   Stahl, Staal) now map to it (`core/cad_materials.py`), and "Steel parts" (steel in the part's name) starts with it.
   A cut plate (milling) still shows machined steel, its chips are steel.
2. **Milled marks only where machined:** plain steel on a shaft / pin / spacer / collar / sleeve (type "rod"), a block
   (BLOCK, KLEMBLOK …), or "machined" / "milled" / "gefräst" in the part or CAD name → new group **Machined steel
   parts** (`steel_machined`). Turned / ground / polished names keep their looks. Bushings are their own type (bronze),
   unchanged.
3. **Row 20 – one weldment, one look:** in an assembly named as a weldment (WELDMENT, WELDED, Lasconstructie,
   Schweißbaugruppe …) the generic shapes, tubes and gussets are sorted alike: by their CAD material (bare) or colour
   (paint), never a shaft's or a zinc bracket's look for one of them. Painted steel keeps 0340's meaning. The `POST`
   keyword stays a shaft *outside* weldments ("SENSOR POST", "POST 20X100" are turned rods – existing tests).
4. **Row 24:** a part without a CAD colour in a part type whose other parts carry their CAD colour gets **"No CAD colour –
   Welded frames & structures"** (any such type), only when the coloured twin is in the same sorting; the tour's names
   ("Welded frames & structures #F9A800", `startswith("Welded frames")`) are unchanged – checked in the test.
5. **Row 18:** paint groups keep "Colour #RRGGBB" (owner's answer 7). The picker's title now reads "for Colour #333333
   (RAL 9004 Signal black)" (`colour_words.group_label`; a one-line change in `ui_material_picker.py`). Close colours
   of one kind: **none to merge** – measured on the stress model (small, 56 groups) and the test mill (16): the closest
   two groups of one kind are ΔE 5.1 apart (Electrical components #8C9199 RAL 7045 / #999EA8 RAL 7001 – two RAL
   colours), above the app's "same paint" distance of 5. Left, because nothing is close.
6. **Old projects:** a group keeps the look it has (tested: re-sorting a project whose "S355J2" group is machined steel
   leaves it so). "Use the new Fresing looks" does not offer the plate look yet (open point).
- PC-check line `looks.plain_steel` (MIN_LINES_FULL 184), function list `looks.materials` / `looks.rules` changed
  stamps, guide (3 Looks: "Plain steel …"), `tools/plate_pictures.py` (the owner's pictures).

**Tested and measured** (4-core web machine, Linux):
- Render cost (tools/look_costs.py, 64 samples, 256 px, best of 3): `steel_plate` 1.02 x plain paint, `steel_machined`
  1.07 x the same run – the plate look is **0.95 x** machined steel.
- New tests `tests/test_plain_steel.py` (50): **45 fail on today's main** (every row: names, look, machined split,
  weldment pieces, row 24, row 18 words, the bare weldment import, the painted file, the crane lamp), all pass here.
- Area tests: part types, import settings (+ independent), import options, materials / picker / pictures / tags, looks,
  rule sets, faces, functions, compat fields, chips / machining core, rust – 2,291 passed (2 expected values updated in
  `test_import_settings.py`, 1 in `test_part_types.py`, 4 CAD-name rows).
- PC-check line `looks.plain_steel` OK (4.8 s, bpy module).
- Test tour (`test_tour.py`), welds, model updates, lessons, machining, sections, weather looks, assets pack: 723 passed –
  the tour's group names are unchanged.

**Pictures for the owner's OK** (`tasks/img/`, invented boom 4 m box girder of 12 mm plates in bare "Steel, Mild" + a C45
pin, import detail Normal, Outdoor sun light, 960 px):
- `0287-boom-before-preview.png`, `0287-boom-after-preview.png` – the whole boom, Preview quality
- `0287-boom-before-final.png`, `0287-boom-after-final.png` – the same, Final quality
- `0287-boom-closeup-before.png`, `0287-boom-closeup-after.png` – the top plate from 1 m, Final
- `0287-closeup-contrast.png` – a crop of the two close-ups with the contrast raised: left the milled arcs (swirls), right
  the plate's soft grain
- `0287-pin-machined.png` – the C45 pin: "Machined steel parts", still with its marks

**Second set, 2560 px (lead 3 Dec: the 960 px set was too small to judge)**, Final quality, same boom and light
(`tools/plate_pictures.py --qualities final --res 2560 --close 1,0.3 --suffix -2560 --only boom` – the script's options of branch commit dbe0d77e; main keeps the script of the green `[full run]` commit so the merge ran as a catch-up; 1,226–1,336 s per
whole-boom picture, 289–937 s per close-up, Cycles on the 4-core web machine):
- `0287-boom-before-final-2560.png`, `0287-boom-after-final-2560.png` – the whole boom
- `0287-boom-closeup-before-2560.png`, `0287-boom-closeup-after-2560.png` – the top plate from 1 m
- `0287-boom-closeup-30cm-before-2560.png`, `0287-boom-closeup-30cm-after-2560.png` – the top plate from 0.3 m
- `0287-closeup-1m-crop100-2560.png`, `0287-closeup-30cm-crop100-2560.png` – the middle 1280 px of each close-up at
  100 % (no scaling), before on the left, after on the right

**Open points / follow-up tasks:**
- "Use the new Fresing looks" (0359) could offer the plate look to old projects' plain-steel groups (Assets lane).
- Weldment detection is by the parent assembly's name; a weldment named only by a drawing number is not found.

**GitHub runs:** 3 needed. `[full run]` on e0207e70 green (46942890145); catch-up push 50a7d7a6 (merge of main + 0.2.357) ran
**full** (main brought shared files), green in 24.7 min (47386262835); the first fast-forward was refused –
`! [rejected] HEAD -> main (non-fast-forward)` / `hint: Updates were rejected because a pushed branch tip is behind its
remote` – main had moved by task files only (0503, 0504); merged once more (no run: task files only), fast-forward
`f324de35..4aad5ba7`, main's docs run green (47392504709): release v0.2.357 published, the old-version update on Windows
green, offered to the apps. Lane run of the picture script (92e40ebd) green. Main contains 4aad5ba7. The claim was
waited for ~2.5 h (0492, then 0497 held it). The 2560 px picture options (branch commit dbe0d77e) were set back on the
merge commit so the push could be a catch-up; it ran full all the same.

**Subagents:** none.

**Owner's check:** (after installing 0.2.357) Import one of your own plain-steel assemblies (a boom or a frame in
"Steel, Mild" / S355): its plates show the new satin "Steel plate, bare" with no swirls in 3 Looks; shafts and pins
are in "Machined steel parts" with the milled marks; a weldment is one group. Then run the PC check: the new line
"looks.plain_steel" must say OK.
