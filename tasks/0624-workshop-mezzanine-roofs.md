# 0624 – Surroundings W4: mezzanine + stairs, saw-tooth roof, roof steel, markings (0624a – 0624d)

## Lead's review (14 Dec 2026 23:4x) – this file is the brief of 0624a, 0624b, 0624c, 0624d

- **The owner's answers to DESIGN §8:** asked one by one 14 Dec 23:3x – 23:5x – Q1 clear saw-tooth glass · Q2 rafters under sloped roofs,
  trusses under flat roofs wider than 15 m (new workshops only) · Q3 galvanised chequer plate · Q4 office under the
  mezzanine later (own task) · Q5 symbols on markings later · Q6 straight stairs with a landing now, quarter turn later ·
  Q7 handrails RAL 1023 · Q8 no roof steel in the Shell view.
- **Lead items:** R1 – **0623a is merged** (no version, 14 Dec): 0624a goes after it, its `ceiling` reads
  `workshop_steel.ceiling`; 0623b / 0623c / 0623d still run or wait – 0624a touches none of their files except
  `maker_workshop.py` (new `add_* / set_* / remove_*` calls only; **0700 owns the rest of that file** – whoever merges
  second merges `main`). R2 – the edit of `test_workshop_independent.py` (the real mezzanine shape) is OK'd.
- **0630a (buildings outdoors) waits for 0624a** – both build in `core/workshop.py`.
- **Order:** **0624a now** → 0624b (after 0624a, 0623b and 0700: `ui_maker_workshop.py`, `props.py`) ∥ 0624c (after
  0624a and 0623c: `maker_workshop_draw.py`; its one tool-button row goes in 0624b's step – agree the place in 0624b's
  file first) → 0624d (after 0624b, 0624c, 0623d: the same tour set). 0624a = no version.
- **The bar (owner):** the maker must look real – 0624d's pictures go to the owner before the claim.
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


**Was the draft of prep P0624 (`tasks/0624_prep/`, prototype on `prep/0624-mezzanine-roofs`); now the brief.**

**Draft – lead review.** Written by the prep of 0624 (14 Dec 2026) from `tasks/0624_prep/DESIGN.md`. The lead turns
these into the real task file(s) and gives the start sentences. The owner's eight questions are in DESIGN.md §8; the
drafts use the ★ defaults.

**Starts when** 0623 is done or at least 0623a is merged (same lane; both edit `core/workshop.py`) – the lead may
instead put 0624a before 0623a (DESIGN §7 R1). **Order** (0585 rules): **0624a** first and alone → **0624b ∥ 0624c**
(two start sentences together) → **0624d**. Each piece takes from the prep branch `prep/0624-mezzanine-roofs` what it
names (`git show prep/0624-mezzanine-roofs:<file>`); **never merge that branch**.

```
0624a API ──► 0624b page ∥ 0624c view tools ──► 0624d tour · PC check · functions · guide · pictures for the owner's OK
```

---

## 0624a – Workshop W4 P0: saw-tooth roof, roof steel, mezzanines, markings in the core (no button)

**Who:** worker · **Status:** open · **Branch:** `task/0624a-workshop-w4-api`
**Model:** Opus · effort High · **Area:** new `core/workshop_steel.py`, `core/workshop_mezz.py`,
`core/workshop_marks.py`; `core/workshop.py` (shared, additive), `core/workshop_looks.py` (shared, additive),
`blender/maker_workshop.py` (change calls only), `blender/floor_wear.py` (walkways, additive), tests.
**Not:** the page, the view tools (0624b / c); 0623's crane code beyond the one `ceiling` call; `ui.py`, `props.py`.

### Goal
The workshop's settings can hold a saw-tooth roof, steel under every roof, mezzanines with stairs and floor markings;
each builds and rebuilds in place, with its problems in plain words – the calls the page and the view use.

### Background
- DESIGN.md §3 (saved data), §4 (interfaces), §5 (numbers) are the contract.
- Take from the prep branch: `fresing_render/core/workshop_steel.py`, `workshop_mezz.py`, `workshop_marks.py`, the
  changes in `core/workshop.py` and `core/workshop_looks.py` (`git diff origin/main prep/0624-mezzanine-roofs --
  <file>`), `tests/test_workshop_0624.py` (split per module, keep every check), the two edits in `tests/test_workshop.py`
  (kinds 22 → 28) and `tests/test_workshop_independent.py` (the real mezzanine shape – lead OK'd, DESIGN R2).
- Measuring script: `tasks/0624_prep/proto_render.py`.

### Do
1. Bring the prototype in; tidy what the prep left rough (`_sheared` members, the saw-tooth bands' code in
   `_build_saw`).
2. **Check the stair and rail numbers at their source** (EN ISO 14122-3 / a free summary of it; DESIGN R3) and put the
   source in the module's docstring; tests follow the source.
3. Looks (0621's style): steel powder-coated RAL 7035, handrails RAL 1023 (Q7), treads and deck galvanised chequer plate
   (Q3), deck underside = 0621's `deck_liner`; the saw-tooth glass clear (Q1 – its own look, daylight must show inside:
   a render test with the hall's floor brighter under the glass than under the solid face).
4. `maker_workshop.py`: `add_mezzanine` / `set_mezzanine` / `remove_mezzanine`, `add_stair` / `set_stair` /
   `remove_stair`, `add_marking` / `set_marking` / `remove_marking` – each one `_change(scene, edit, mezzanine= |
   marking=)`; one undo step per call (CLAUDE.md 8, memfile undo).
5. Walkways are people lanes in 0621's floor wear (`floor_wear.py`, additive).
6. If 0623 is on `main`: its `ceiling` reads `workshop_steel.ceiling`; add `mezz_runway` (a mezzanine under a crane's
   sweep) if 0623 has not.
7. Hatch far away (DESIGN R6): look at a far picture, pick a far fade or wider stripes.
8. **Measure at 25k objects** (0620's big case): first rebuild after the new kinds' slots, then a mezzanine change.
9. An **independent tester** (agent that did not write the code) breaks it from DESIGN.md §3–4.

### Done when
- [ ] Every prototype test kept, split per module; the independent tester's tests pass; full suite on GitHub green
- [ ] A workshop dict without the new keys builds exactly as on `main` (parts, triangles, UVs)
- [ ] Stair / rail numbers from a named source
- [ ] Mezzanine change ≤ 0.05 s and marking change ≤ 0.05 s in the example; the 25k numbers in the report
- [ ] Report filled in

---

## 0624b – Workshop W4: the page (rows, mezzanines, markings)

**Who:** worker · **Status:** open · **Branch:** `task/0624b-workshop-w4-page`
**Model:** Opus · effort Medium · **Area:** `blender/ui_maker_workshop.py`, `props.py` (FRMaker get / set fields –
additions only), tests. **Not:** the view tools (0624c's `ops_maker_mezz.py`).

### Goal
On the Workshop tab the owner picks a saw-tooth roof and the roof steel per room, adds a mezzanine along a wall with a
stair, and adds / edits floor markings – every change shows at once.

### Do
1. Room rows: Roof gets **Saw-tooth**, with **Teeth** (0 = auto), **Glass angle**, **Glass faces the other way**;
   **Roof steel** None / Rafters / Trusses (a new workshop starts as Q2 ★).
2. Step **Mezzanines**: the list, **Add along a wall** (`workshop_mezz.along_wall` – room, side), the picked one's
   Length, Depth, Deck height, Turn, Rails; its stairs (edge, place, width, run) with Add / Remove.
3. Step **Floor markings**: the list, kind (Line / Walkway / Zone / Hatched area), width, line width, colour;
   Remove. (Drawing one is 0624c's; the page lists what is drawn.)
4. Fields are get / set on FRMaker (never `update=`, CLAUDE.md 8); problems show beside their row (0620's way).
5. Tooltips (style guide), `tools/ui_screens.py` pictures checked, layout rules of `blender/ui.py`.

### Done when
- [ ] Every new row changes the workshop through 0624a's calls, one undo step each (a test undoes them)
- [ ] Tooltip check clean; screenshots looked at
- [ ] Report filled in

---

## 0624c – Workshop W4: drawing mezzanines, stairs and markings in the view

**Who:** worker · **Status:** open · **Branch:** `task/0624c-workshop-w4-view`
**Model:** Opus · effort Medium · **Area:** new `blender/ops_maker_mezz.py`, `blender/maker_workshop_draw.py`
(additive: outlines), the Workshop tab's tool buttons (one row, agreed with 0624b in the brief), tests.

### Goal
The owner draws a mezzanine with two clicks, puts a stair on an edge with one, and draws a walkway or a hatched zone
as a chain of clicks on the floor.

### Do
1. **Draw mezzanine:** two corners, snaps from `workshop_trace.Snapper` (walls, columns), the outline and its size shown
   while the mouse moves; turned to the room's ridge unless the first edge says otherwise.
2. **Add stair:** hover an edge of a mezzanine, the stair's outline shown (`workshop_mezz.stair_outline`), click places
   it; Tab changes the run (out / left / right).
3. **Draw marking:** a chain of clicks; Enter or a double-click ends, a click on the first point closes it; the kind
   picked before.
4. Drag a mezzanine to move it (one undo step at the end; the modal rules of CLAUDE.md 8 – a step after every change
   when keys pass through).
5. Real-app test with simulated clicks (CLAUDE.md 8: first click into a region is eaten).

### Done when
- [ ] Each tool makes the same dict as 0624a's calls (a test compares)
- [ ] Undo after each tool works (no crash; memfile rule)
- [ ] Report filled in

---

## 0624d – Workshop W4: tour, PC check, functions, guide, pictures for the owner

**Who:** worker · **Status:** open · **Branch:** `task/0624d-workshop-w4-visible`
**Model:** Sonnet · effort Medium · **Area:** tour set "maker" (its file in `tour_sets/`), a PC-check line file,
`core/functions/<family>.py`, the guide's workshop file, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`,
guide pictures.

### Goal
The owner can find, learn and check the new parts, and judge their look.

### Do
1. Tour stops: saw-tooth roof, roof steel, mezzanine with stair, floor markings (`since=`, `changed=` on the set).
2. PC-check lines: a workshop with each roof kind (flat, pitched, mono, saw-tooth) rendered **outside and inside**
   (`ctx.picture`) – the study asked for them; a mezzanine change timed (`ctx.metric`).
3. Function entries with guide anchors; guide sections; search words (mezzanine, platform, entresol, stair, trusses,
   saw-tooth, north light, walkway, floor marking); questions in the top 3.
4. Pictures for the owner's OK (full size): the three roofs outside and inside, the mezzanine, the markings.

### Done when
- [ ] Precheck clean (every stop, line, anchor named); tour clash test 0
- [ ] Guide built; questions in the top 3
- [ ] Pictures handed to the owner; report filled in
