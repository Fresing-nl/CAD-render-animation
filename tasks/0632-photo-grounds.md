# 0632 – Surroundings O7: a ground swatch takes a photo ground (one task)

## Lead's review (14 Dec 2026 23:4x) – this file is the brief of 0632

- **The owner's answers to DESIGN §5:** asked one by one 14 Dec 23:3x – 23:5x – Q1 the kind is kept, one click offered · Q2 the repeat breaker
  on the colour picture, always (≈ 1.3 ×) · Q3 texture materials only · Q4 the swatch takes the photo's name.
- **Q5 (lead):** "tiling at 0.2 m" = the photo at its real size without a visible grid – as the prep read it.
- **F1** (closures) → 0633's brief; **F2** (Metallic on parts' texture materials) → the Looks lane (row later, lead).
- **Waits for 0711 merged** (it owns `travel_check.py`). `ui_material_picker.py` / `ops_material_picker.py`: 0704 owns
  the asset picker's other files – no overlap; still, no other Asset libraries task in those two files meanwhile.
  0631b's wet band goes into `ground_looks.py` after you.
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


**Was the draft of prep P0632 (`tasks/0632_prep/`, prototype on `prep/0632-photo-grounds`); now the brief.**

*Written by the prep session of 13–14 Dec 2026 (`tasks/0632_prep/DESIGN.md`, prototype on `prep/0632-photo-grounds`).
The lead turns this into the real brief `tasks/0632-photo-grounds.md`, answers §6 of the design and gives the start
sentence when it can start. One task, no pieces: the work is small (two new modules from the prototype, three
additive hooks, one page row, the window's target) – a split would cost more hand-overs than it saves.*

---

# 0632 – Surroundings O7: a ground swatch takes a photo ground from the Assets window

**Who:** worker · **Status:** can start (lead, 15 Dec: what it waited for has merged; who runs beside you: TASKS.md, "Wave 15 Dec") · **Branch:** `task/0632-photo-grounds` · **Model:** Opus · effort Medium
**Started by:** (chat / date) · **Area:** new `core/ground_photo.py`, `blender/ground_photo.py`; additive in
`blender/ground_looks.py`, `maker_terrain.py`, `ui_maker_outdoor.py`, `ops_maker_terrain.py` (Surroundings maker lane)
and `blender/ui_material_picker.py`, `ops_material_picker.py`, `travel_check.py` (Asset libraries lane – **no Asset
libraries task may run in these three files meanwhile**); tests, tour, PC check, function list, guide.

## Goal

In Surroundings maker > Outdoor > 3 Ground, any swatch can take a photo ground (Poly Haven, ambientCG, a texture of
Mine / the company) from the Assets window: drawn at its real size, no seams at the terrain's tile borders, no grid of
repeats from a crane's height, at most 1.3 × the render time of the app's own ground looks. The swatch keeps its kind.

## Background

- Study 0571's pick **O7 = yes** (10 Dec 22:22: "now, not later – realism"); `ground=app` stays the standard.
- **Read first:** `tasks/0632_prep/DESIGN.md` (the design, numbers, findings F1 – F5, the owner's answers to Q1 – Q4 –
  the lead adds them here) and `tasks/0627/TERRAIN-API.md` §3 (slots: the look changes, the kind stays).
- **Take from `prep/0632-photo-grounds`:** `fresing_render/core/ground_photo.py`, `fresing_render/blender/ground_photo.py`,
  `tests/test_ground_photo.py`, `tests/test_ground_photo_blender.py` as they are (review them as someone else's code);
  the hooks in `blender/ground_looks.py` (`_slot_groups`), `blender/maker_terrain.py` (`set_photo`, `slot_colour`) and
  `blender/travel_check.py` (`_grey_outputs`) as written. The prototype's switches `BREAKER`, `BREAK_COLOUR_ONLY`,
  `NO_METAL` become fixed by the owner's Q2 answer (★: breaker on the colour only; Metallic always unlinked).
- Measured (web machine, 4 cores, Cycles CPU, 640 × 360): photo plain 1.0 – 1.3 ×, breaker on the colour 1.26 – 1.34 ×,
  on every map 1.6 – 1.8 ×, Metallic left linked 1.5 – 2.1 × the app's looks; a slot change 0.09 – 0.13 s.
- Nothing new is saved: the id is the Materials window's entry key in `Slot.look` (terrain settings JSON / store), the
  material is 0273's `project_materials` copy. `tests/data/compat/fields.json` stays as it is (`compat_fields.py`
  must say so).

## Done when

- [ ] **The slot group** (`blender/ground_photo.py`): the material's tree copied, world position for Object / Generated /
      UV, Metallic unlinked, Surface → BSDF, the repeat breaker per Q2, the swatch from the colour picture, `fr_lib` on
      the group, remade only when its key changes; a material not in the project → the kind's look + one plain line.
- [ ] **The page** (`ui_maker_outdoor.py`, More): under "<swatch> is [kind]" a row **Look: <name> · Pick… · App look**
      (App look only for a photo); the swatch's colour and name follow (Q4); the kind offer when the name suggests
      another kind (Q1 ★: a button "Make it <Kind>", never by itself); the photo's size line (`size_note`) under it
      when there is one; the panel stays still (CLAUDE.md 6: the row is always drawn).
- [ ] **The Assets window's target** (`FRMatPickState.target` – window manager, never saved): Pick… opens
      `fresing.materials(tab="MATERIALS", target="terrain:<slot>")`; its Use reads "Use for <swatch> (ground)" and calls
      `maker_terrain.set_photo` (one undo step, the button's own); the double click does the same; a part look is
      refused in words (Q3 ★); the target clears when the window closes or 3 Looks opens it. A "⤓" item downloads first
      and is then used for the same slot (0508's `run_use` path).
- [ ] **No seam, no grid** (tests): a tile border and a repeat line rendered top-down at 1 cm a pixel show no step
      (`tasks/0632_prep/seam_check.py` as a test with a made-up texture); the breaker's twin present per Q2.
- [ ] **Cost** measured again with `tasks/0632_prep/measure_blender.py` (Poly Haven's three CC0 1k textures, downloaded
      in the session; never committed): ≤ 1.3 × the app's looks in both views, the numbers in the report.
- [ ] **Travel check:** one row per photo ground (the group, the library's name and licence); "Grey stand-in" draws the
      slot grey, not black (F3); "Leave out" for a client copy likewise; a project copy opens with the photo.
- [ ] **Save → reopen** with the picker's cache emptied: the photo slot draws the same (packed pictures); undo / redo
      of Use and of App look bring the slot's look back (real app).
- [ ] **Real-app test** `tools/ui_test_photo_ground.py` (`META` header): Pick… opens the window on Materials with the
      target, Use on a test texture of Mine (made at test time from generated pictures – no download in CI), the swatch
      changes, Ctrl+Z, App look.
- [ ] **Tour stop** in the tour set "outdoor" (`blender/tour_sets/outdoor.py`): "A photo ground on a swatch" (shot),
      its `changed=` raised; **PC-check line** `maker.terrain_photo` (next to `maker.terrain` in `pccheck/lines/scene.py`: a Mine texture on
      slot 1, a small render, `ctx.picture`, render time vs the app look as `ctx.metric`); **function entry**
      `scene.terrain_photo` (`core/functions/scene.py`, family "scene", after `scene.terrain_brushes`) with guide anchor; the **guide** section in
      `docs/guide/100-scene/090-outdoor-terrain.md` (its "photo grounds come later" sentence replaced); a line in
      `docs/SEARCH-WORDS.md` ("texture", "Poly Haven" → this section); a question in `tests/data/guide_questions.json`.
- [ ] Tooltips for every new button (`tooltip_report.py`); `docs/COMPANY-USE.md` unchanged (no new network use – the
      download is 0509 / 0510's) – say so in the report.
- [ ] One `[full run]` green, then the claim, the catch-up, the fast-forward (CLAUDE.md section 2).
- [ ] Report filled in, with F1 / F2 passed on as follow-up lines (the lead decides where).

## Not in this task

- "Must look real" – edges where grounds meet, variety, far fade, height blending (0633). The closure count of the
  terrain material (F1) – 0633's single-Principled mix.
- Metallic on parts' texture materials (F2) – the Looks lane.
- Presets of outdoor areas and their photo copies (0634), the horizon ground (0638), the 3D page (O8, later).
- `core/terrain.py` – no change needed (TERRAIN-API: a slot's look is any text).
- The Assets window's own lists, downloads, Keep… (0508 – 0510): only the target and its Use.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 15 Dec 2026. No subagents (none needed; the independent tester was skipped –
no Windows-only code). Branch `claude/cad-render-task-0632-2et66r` (the session's name); files taken from
`prep/0632-photo-grounds` with `git show` / `git apply -3`, the prep branch never merged.

**What changed:**
- `core/ground_photo.py` (no Blender: ids, kind guess, size note, breaker numbers, `takes` = the part-look refusal,
  `swatch_name`, `offer_kind`, `target_slot`) and `blender/ground_photo.py` (the slot group: the material's tree copied,
  every coordinate input → world position, the colour picture's turned twin mixed by noise – always on, owner Q2 –,
  Metallic unlinked and 0; `make_test_texture` = a made-up 64 px texture of Mine for tests, tour and PC check).
- Hooks: `ground_looks._slot_groups`, `maker_terrain.set_photo / app_look / look_info / photo_keys / slot_colour`,
  `travel_check._stand_in` greys the group's outputs (a stand-in is grey, not black).
- The page: More under 3 Ground → "Look: <name> · Pick… · App look", a problem / size line, the offer
  "Looks like grass – make it Grass" (owner Q1: never by itself). Operators `fresing.terrain_app_look`,
  `fresing.terrain_make_kind`.
- Assets window: `FRMatPickState.target` ("terrain:<n>"), its header line, the box "Use for <swatch> (ground)" (refused
  in words for a part look, owner Q3), the download path ("⤓" items download then go on the swatch), the target
  forgotten when the window closes. `material_picker.used_by_project` also counts ground photos (a shared file of the
  Looks lane – only that union was added).
- Tests `test_ground_photo.py`, `test_ground_photo_blender.py` (incl. a Cycles render across a tile corner: step ≤ 0.002
  with world position; with object coordinates it is 0.033 – the test fails as it should), `test_ops_maker_terrain.py`;
  real-app test `tools/ui_test_photo_ground.py` (12 checks); tour stop `outdoor_photo` (set outdoor); PC-check line
  `maker.terrain_photo`; function `scene.terrain_photo`; guide section `#terrain-photo`; search words (merged into the
  terrain-paint row – the list's limit of 100 rows was reached) and a guide question.
- `docs/COMPANY-USE.md` unchanged: nothing new reaches the network (the download path is the Assets window's own).

**Tested and measured** (web machine, 4 cores, no graphics card):
- Real-app test 12/12 (31 s); the PC-check line alone OK in 6.5 s (a photo change 122 ms on the crane's Small terrain);
  tour stop and the outdoor set's clash test pass; neighbour suites (terrain, ground looks, picker, travel check) pass.
- **Cost – the 1.3 x target is NOT met on this machine.** `tasks/0632_prep/measure_blender.py` (Cycles, processor,
  640 x 360, 24 samples, three Poly Haven CC0 1k textures – downloaded to the session's scratch folder only, never
  committed – on the three slots, interleaved rounds against the app's own looks): high view 1.57–1.65 x, low view
  1.36–1.47 x (single rounds 1.27–1.81 x; the app's looks alone vary ±0.1 x between rounds). For comparison on the same
  runs: the photo without the breaker 1.42 / 1.24 x, without the bump 1.28 / 1.13 x, without the ARM map 1.22 / 1.25 x.
  The prep's 1.26–1.34 x was not reproduced (its own script and prototype on today's main gave 1.50 / 1.46 x). Kept the
  owner's design (breaker always, owner Q2). The graphics card's cost can only be measured on the owner's PC.
- Runs: 2 – one `[full run]` (one job re-run: `test_drum_side_0409_independent` 1.51 s vs 1.5 s, a timing box) and the catch-up after the claim (0.2.567; run as full; re-runs of two jobs: the lift drawing's drag test on a runner drawing 0.5 s a frame, and `test_lead_dropdown`'s 5 ms box – 0.8–0.96 ms here on the branch and on main alike). Then `main` moved by task files only: merged, fast-forwarded.

**Open points / follow-up tasks:**
- **Cost (lead / owner):** 1.36–1.65 x on the processor here. Choices if it must come down: no bump from the height
  picture on grounds (~ -0.3 x), or a measurement on the owner's RTX 3090 first.
- **F1** (closures): the terrain material's mix of eight slot groups – 0633's single-Principled mix.
- **F2** (Metallic on parts' texture materials) – the Looks lane.
- Found while reading (not tested, older than this task): the travel check's Leave out / Grey remaps the users, but a
  fake-user FRM copy with its packed pictures still goes into a project copy – the same for 3 Looks' picker materials.
