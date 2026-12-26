# DRAFT – lead review · 0632 Surroundings O7: a ground swatch takes a photo ground

*Written by the prep session of 13–14 Dec 2026 (`tasks/0632_prep/DESIGN.md`, prototype on `prep/0632-photo-grounds`).
The lead turns this into the real brief `tasks/0632-photo-grounds.md`, answers §6 of the design and gives the start
sentence when it can start. One task, no pieces: the work is small (two new modules from the prototype, three
additive hooks, one page row, the window's target) – a split would cost more hand-overs than it saves.*

---

# 0632 – Surroundings O7: a ground swatch takes a photo ground from the Assets window

**Who:** worker · **Status:** open · **Branch:** `task/0632-photo-grounds` · **Model:** Opus · effort Medium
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
