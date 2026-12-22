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

**Who:** worker · **Status:** done (15 Dec 2026) · **Branch:** `claude/funny-pascal-3faee4` (the session's)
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
- [x] Every prototype test kept, split per module; the independent tester's tests pass; full suite on GitHub green
- [x] A workshop dict without the new keys builds exactly as on `main` (parts, triangles, UVs)
- [x] Stair / rail numbers from a named source
- [x] Mezzanine change ≤ 0.05 s and marking change ≤ 0.05 s in the example; the 25k numbers in the report
- [x] Report filled in

### Report (0624a)

**What changed.**
- The prototype of `prep/0624-mezzanine-roofs` is in, merged with 0623a's `check()`, and tidied (`_sheared`,
  `_outward`, `_build_saw`). New core modules:
  - `core/workshop_steel.py`: rafters, trusses and purlins; `ceiling`, `lowest`, `default_steel`.
  - `core/workshop_mezz.py`: mezzanines with straight stairs; `along_wall`, `new_id`, `entry`.
  - `core/workshop_marks.py`: line, walkway, zone and hatch; `new_id` = "mk1" …
- Surface kinds 22 → 28: steel, deck, deck_under, handrail, tread, marking, all at the end.
- Stair and rail numbers are from **EN ISO 14122-3** (stairs: risers ≤ 0.19 m, 2 × rise + going 0.60–0.66 m, going
  0.21–0.31 m, one flight up to 4 m, then flights ≤ 3 m with landings ≥ 0.8 m; head room 2.3 m) and **14122-3 guard
  rails** (1.1 m top rail, knee rail, 0.15 m toe board, ≤ 0.5 m clear gaps, posts ≤ 1.5 m). The standard itself is
  paid; the numbers were read from three free summaries (gt-engineering.it, cedanismani.com, item24) on 14 Dec 2026.
  All three agree, and they are named in the docstring of `workshop_mezz.py`.
- Looks (0621's style):
  - steel RAL 7035, handrails RAL 1023;
  - treads and deck "Galvanised chequer plate" (new recipe in `blender/maker_looks_steel.py`);
  - deck underside `deck_liner`;
  - saw-tooth glass clear (`roof_light` in a saw-tooth roof resolves to `glass_clear`).
  Render test (Cycles, bpy module): the floor under the glass ~0.6, under the solid face ~0.28.
- `maker_workshop.py` gets nine change calls, each one `_change(…)` and one undo step (a test undoes each one):
  - `add_ / set_ / remove_mezzanine`;
  - `add_ / set_ / remove_stair`;
  - `add_ / set_ / remove_marking`.
  A wrong value is refused in words, and nothing changes.
- **Walkways are people lanes** in `core/floor_wear.py` (`WALKWAY` 0.55). A walkway change remakes the floor's wear
  map (`maker_looks_floors.walkways`); any other marking change only re-tells the markings object where the map lies.
- **Crane runway:** 0623's `ceiling` reads `workshop_steel.lowest`, the lowest thing under a band, with breaks. A rail
  under trusses fits lower. `mezz_runway` is new: a mezzanine's rail top that reaches the hook block (+0.5 m).
- **Hatch far away (R6):** wider stripes, not a far fade. With 0.1 m stripes, a hatch 25 m away in a 960 px picture
  blurred into a solid patch; 0.2 m stripes still read as stripes. `HATCH = 0.2` m is the least stripe width.

**From the independent tester** (an agent that did not write the code; 187 tests in
`tests/test_workshop_0624_independent.py`). It was stopped by a restart of the web machine before it wrote its own
report; its tests found these faults, all fixed:
1. A stair running along an edge left the deck's edge open beside its landing, over a 3 m drop, and the landing had
   no guard rail on its open sides. Now the deck rail opens only over the landing, and the landing has rails on its
   end and outer side.
2. Head room over a mezzanine was read only at its corners and middle, so a saw-tooth valley between them (1.78 m)
   was missed. Now it is the lowest point over the whole deck, and over a stair's top.
3. A stair past the end of its edge is now said (`stair_edge`).
4. Out-of-range values were replaced silently. Now each one is said as well:
   - a mezzanine's length, depth or deck height, a stair's width, unknown rails;
   - a mezzanine without a name, and two mezzanines with one name;
   - a marking's kind, width, line or look;
   - a saw-tooth's glazing angle (60–85°) and its teeth (≤ one per 2 m);
   - an unknown roof steel.
5. A marking with no length or area (a double click, or a zone through three points on one line) drew faces without
   area. It is now said and not drawn. A marking's name in a sentence was "nan" or "{}"; it is now quoted or left out.

Three of its tests were corrected, and they are marked in the file:
- two landing tests looked at x = 15 while the deck stands at x = 20, and counted a rail only where a post stood;
- "along_wall fits every room" asked a mezzanine to fit 3.35 m under the trusses of a flat 20 m roof at 5 m eaves.
  That cannot fit, so the test now asks that it is said.

**Tested.**
- Every prototype check is kept, split per module:
  - `test_workshop_sawtooth.py`, `_steel.py`, `_mezz.py`, `_marks.py`;
  - `test_workshop_0624.py`;
  - `test_maker_workshop_0624.py` (bpy).
- A dict without the new keys builds exactly as on `main`: every `test_workshop.py` case × detail has the same
  fingerprint (parts, triangles, UVs).
- Web machine (4 cores), all green: the workshop core, mezzanine, marking and steel tests (330), 0618 / 0620–0623
  tests (866), and the bpy maker and looks tests (66).
- GitHub: the full run of 3248af3ef.

**Measured** (web machine, 4 cores, bpy module):
- In the example: a mezzanine change takes 0.0075–0.008 s and a marking change 0.005 s (limit 0.05 s).
- At 25k objects (0620's big case):
  - first build: 5.28 s;
  - first rebuild of a saw-tooth room with trusses on meshes made before 0624 (6 slots fewer): 0.099 s, or 1.339 s
    with Blender's scene update, with 0 slot rewrites;
  - mezzanine change: 0.015 s, or 0.16–0.17 s with Blender's update;
  - walkway change: 0.028 s, or 0.17–0.18 s with the update.

**Subagents.** One independent tester (above). It did not write the code, and its findings were fixed by the
worker.

**Runs.** Lane runs while building, then two `[full run]`s: the first (3248af3ef) was red only in `tests/test_stamps_breaker.py` (its date crossed midnight; main already had task 0695's fix), the second after merging main (fe1fa521e) green. The land merge (fe6ac4097) ran as a lane run, green; `main` fast-forwarded to 125359e5d on 15 Dec. No version is raised (claim `--no-version`).

**Open.**
- Nothing of this shows a button yet (0624b page, 0624c view tools).
- Quarter-turn stairs (Q6), an office on the deck (Q4) and floor symbols (Q5) come later.
- A mezzanine's own problems name the edge in English words (front / right / back / left) as the page will.

---

## 0624b – Workshop W4: the page (rows, mezzanines, markings)

**Who:** worker · **Status:** done · **Branch:** `claude/epic-lamport-ft6ar6`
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
- [x] Every new row changes the workshop through 0624a's calls, one undo step each (a test undoes them)
- [x] Tooltip check clean; screenshots looked at
- [x] Report filled in

### Report (0624b)

**What changed**
- `blender/ui_maker_mezz.py` (new): steps **7 Mezzanines** and **8 Floor markings** and the room rows of W4. The
  Workshop tab's steps are now 1 … 10 (7 Mezzanines, 8 Floor markings, 9 The machine, 10 Building). Operators
  `fresing.ws_mezz_add` / `_remove`, `ws_stair_show` / `_add` / `_remove`, `ws_mark_remove` (REGISTER + UNDO).
  Step 7 calls `ops_maker_mezz.draw_row` above its list when 0624c is in (greyed buttons until then), as 0624c's
  report asks.
- `props.py`: Roof gets **Saw-tooth** (enum item 4, at the end); switching the roof clamps the pitch into the new
  kind's range in the same change (pitched 6° → saw-tooth 10°). 22 new FRMaker fields, all get / set (no `update=`),
  recorded in `tests/data/compat/fields.json` as derived: room Teeth / Glass angle / Glass faces the other way /
  Roof steel; Add along a wall's room + side; the picked mezzanine's Length, Depth, Deck height, Turn (+ auto),
  X, Y, Rails (Open / All / None); the picked stair's edge, place, width, run; the picked marking's kind, width, line
  width, colour.
- **Q2 ★ (a new workshop's roof steel):** `ui_maker_mezz.new_steel` gives rooms new in a change
  `workshop_steel.default_steel` – used by Draw walls (`apply_chain`), From a drawing layer and the simple maker.
  A room already there keeps its choice.
- **Fix:** a problem with an angle printed degrees as radians ("the roof angle is 343°…"): `maker_workshop._show`
  now takes degrees (0624a's convention); `core/workshop_doors.py` swing problems now give degrees too.
- Guide: `docs/guide/100-scene/050/060/070/080` – renumbered steps, the new rows, steps 7 and 8. `changes/0624b.md`.

**Tested**
- `tests/test_ui_maker_mezz.py` (14 tests): every new row writes the workshop and is one undo step (rooms,
  mezzanines, stairs, markings each undone), Q2 for new workshops (pitched → rafters, flat 30 × 20 → trusses,
  12 × 10 flat → none), refused values said on the item's line, Client view lock changes nothing, steps draw with
  and without a workshop. Locally with 0624c's branch merged in a worktree: 35 passed (its tool row draws there).
- Local: workshop / maker / doors / cranes / compat tests 320 passed; `tooltip_report.py --strict` clean.
- Real-app screenshots of the rooms, step 7 and step 8 at UI scale 1 and 1.25 looked at (no cut labels after the
  Rails relabel; at 1.25 the page scrolls, as since 0623b).

**Runs:** 3 full runs + 1 catch-up-sized full run. Full run 1 red: the new page file was missing from `tools/colour_inventory.py`'s theme-alert list (fixed). Full run 2: `test_lead_dropdown` timing (5.3 ms vs 5, known flaky) – that job re-run, green. After the land step (0.2.578; conflicts with 0625a / 0631c in `props.py`, `fields.json`, `colour_inventory.py`, both sides kept) a full run: the `switch` real-app piece red (known flaky, nothing of this task), re-run, green.
**Subagents:** none (the page is one file plus props; no Windows code).
**Open:** tour stop, PC-check line, function entries, guide pictures – 0624d's. Picking an item in the view comes
with 0624c.

---

## 0624c – Workshop W4: drawing mezzanines, stairs and markings in the view

**Who:** worker · **Status:** done (no version) · **Branch:** `claude/vibrant-brown-f2mn6j`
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
- [x] Each tool makes the same dict as 0624a's calls (a test compares)
- [x] Undo after each tool works (no crash; memfile rule)
- [x] Report filled in

### Report (0624c)

Worked on the session branch `claude/vibrant-brown-f2mn6j` (the web session's branch; tools run with `--task 0624c`).
No version (nothing has a button yet – the row is 0624b's to place). Runs: one full run (green the first time, 10 min) and the land's lane run; merged 16 Dec.

**What changed**
- `core/workshop_mezz_view.py` (new, no Blender): what the view tools ask – `Snapper` (a room's inside wall faces and
  their corners, columns, other decks' corners, then the plan's lines, else a 5 cm grid), `from_corners` = two corners
  → (room, the settings `add_mezzanine` takes: x, y, length, depth, turn, deck, a first stair on the longest free edge
  with no problem); a deck is turned only when the first edge is drawn more than 1° off the room's axes. `stair_at` =
  the stair under the mouse (edge, place on 10 cm, run), red with the check's own sentence when it does not fit;
  `MarkChain` = a marking's clicks (Enter, a double click, the last point clicked again, or a click on the first point
  ends / closes it); `dragged` = a deck's new place while dragged (corners catch on faces / columns / other decks).
- `blender/ops_maker_mezz.py` (new): **Draw mezzanine** (`fresing.ws_mezzanine`: two clicks; a press on a deck drags
  it, one undo step on release), **Add stair** (`fresing.ws_stair`: hover an edge, Tab = out / left / right, click),
  **Draw marking** (`fresing.ws_marking`, kind Walkway / Line / Zone / Hatched area, remembered). Built on
  `ops_maker_workshop._WsTool`: `bl_options` empty, an undo step after every change (`_push`), Ctrl+Z swallowed while a
  drawing is half done, else passed through. `draw_row(layout)` = the one row of buttons.
- `blender/maker_workshop_draw.py` (additive): DRAW keys `decks`, `mezz`, `stair`, `paths` and their drawing; read with
  `get()` so older callers' dicts still work.

**Where 0624b puts the row:** call `ops_maker_mezz.draw_row(layout)` once in its step **Mezzanines**, directly above the
list (under the step's how-to): Draw mezzanine · Add stair · Draw marking ▾ (the marking kind is the drop-down on the
button, so the Floor markings step needs no kind field for drawing – its kind row edits the picked marking). The tools
set `maker.pick` to `"mezzanine <id>"` / `"marking <id>"`: 0624b's lists can show the picked item from that (the
kinds are not in `PICK_KINDS` yet – 0624b adds them if its page reads the pick).

**Tested**
- `tests/test_workshop_mezz_view.py` (23) and `tests/test_ops_maker_mezz.py` (14): each tool's dict compared with
  0624a's call on a second scene, undo / redo after each tool, Ctrl+Z swallowed while half done, a drag = one step,
  refusals in words (outside a room, under 1 m, no stair fits).
- Real app `tools/ui_test_maker_mezz.py` (META `maker_mezz`, 26 checks, ~1 min): two clicks on the DXF hall, Ctrl+Z /
  redo, drag + Ctrl+Z, a stair with Tab, a walkway (Enter), a hatched area closed on its first point, a line ended by
  its last point clicked again – 26/26 on the web machine.
- Measured on the web machine (4 cores): `from_corners` ~7 ms, `stair_at` ~2 ms a mouse move on the example workshop.

**Open points**
- Blender's simulated events cannot send a double click, so the real-app test ends a line by clicking its last point
  again (the same as a double click to the tool); the double click itself is tested in pytest only.
- A turned deck's stair outline is drawn but `along_wall` decks are never turned; turned decks only come from drawing.

---

## 0624d – Workshop W4: tour, PC check, functions, guide, pictures for the owner

**Who:** worker · **Status:** done · **Branch:** `claude/beautiful-babbage-115u3m`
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
- [x] Precheck clean (every stop, line, anchor named); tour clash test 0
- [x] Guide built; questions in the top 3
- [x] Pictures handed to the owner; report filled in

### Report (0624d)
**Model:** started on the session's model (brief: Sonnet · Medium) – right level for tour, PC check and guide; the
black-floor fault took the extra digging. **Subagents:** none.

**Made**
- Four Learning hub stops in the set "maker" (saw-tooth roof, roof steel, mezzanine with stair, floor markings).
- PC-check lines `maker.roofs` (four roofs, outside and inside; change timed) and `maker.mezzanine` (add and deck change
  timed, markings). Function entries, four guide sections with five pictures, search words, four questions (top 3).
- The "maker" compatibility project holds the new parts (about 1.5 MB, the owner's limit 2.5 MB).
- **Fault found and fixed (it was on main too):** with the model's lowest point exactly on the workshop floor, the
  app's shadow floor lay on the workshop floor and the floor rendered black (mean 0.006 against 0.57). Floor parts
  are now drawn 1 mm higher; a test holds it.

**Measured** (web machine, 4 cores, no graphics card): mezzanine added in 0.02 s, deck height changed in 0.01 s, a
roof change at most 0.16 s; PC check lines 22 s and 9 s; a 1600 x 900 picture inside the hall about 6.5 min, outside
1.5 min.

**Runs:** full runs: the first cancelled for a merge with main (conflicts); the second red on a guide test (two
sections in files of their own; fixed) and a Windows timing line (`scene.ocean_types`, passed next run); the third red
only on the real-app lessons test `lessoni` ("side panel closed: Show me still does the step"), 40/40 on the web
machine – green after re-running that job. The owner approved the pictures (22 Dec); main was
merged once more (conflicts in the compatibility test's size limits, the tour dump and TASKS.md) and the full run of that
merge was green (51063504409).

**Left open:** `lessoni`'s side-panel step looks like a race (Show me can do the step before the test closes the panel).
After Surroundings maker stands the test mill on the floor, the background's own shadow floor stays at its old height
(0.9 m below, hidden under the workshop floor).

