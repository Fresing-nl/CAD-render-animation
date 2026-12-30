# 0657 – A company's own sling colours and sizes (0657a – 0657d)

## Lead's review (14 Dec 2026 23:4x) – this file is the brief of 0657a, 0657b, 0657c, 0657d, 0657e

- **The owner's answers to DESIGN §6:** asked one by one 14 Dec 23:3x – 23:5x – Q1 a Size and Length row, yes · Q2 one Round / Web sling piece
  sized afterwards · Q3 the list plus a typed length ("not in your list") · **Q4 a "default" row the company marks** (a Default tick per kind in 0657a's format and 0657c's
  window; without one: 2 t or the nearest row) · **Q5 one shade
  per EN colour everywhere** (a small look change on EN slings – CHANGELOG line) · Q6 no colour dot on the end node ·
  **Q7 chains and wire ropes too, now – piece 0657e** (grade, WLL per size and legs, tag colour,
  drawn size; 0657a's file format leaves room: a `kind` per table – round, web, chain, wire_rope) · Q8 anyone who can write the Company folder.
- **Order:** **0657a waits for 0690 merged** (0690 changes `core/lifting_pictures.py` and `core/lifting_set.py`); in
  `core/lifting_wrap.py` only `sling_of` (0655a works beside you in other functions). → 0657b after 0657a and **0655b**
  (`ui_gear.py`, `ops_gear.py`, `gear_nodes.py`) ∥ 0657c after 0657a (its Settings row through 0585f's sections
  registry – merged 0.2.525; a Lifting section if there is none yet) → 0657d after both → **0657e** chains and wire ropes (after 0657d; findings first: EN 818 / EN 13414 tables, what
  the gear window and the drawn legs need). 0657a with a version (F1 shows).
- L3: a sling table never lists under "Your own equipment" (`by_kind`) – in 0657b.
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


**Was the draft of prep P0657 (`tasks/0657_prep/`, prototype on `prep/0657-company-slings`); now the brief.**

**Draft – lead review.** Made by the prep session of 14 Dec 2026 (`tasks/0657_prep/DESIGN.md`). The owner's answers to
DESIGN §6 (Q1–Q8) may change pieces b and c; the proposed answers are written in below.

Split: **0657a** (API, core only) → **0657b** (in the gear window) ∥ **0657c** (the table window) → **0657d** (visible
bits). Lane: Lifting. Prototype: branch `prep/0657-company-slings` (take `core/sling_standard.py`,
`tests/test_sling_standard.py` and the reader lines named below; never merge the branch).

---

# 0657a – Company sling tables: the core

**Who:** worker · **Status:** done (0.2.573, 16 Dec) · **Branch:** `claude/wonderful-edison-6hz8eu`
**Model:** Opus · effort Medium · **Area:** NEW `core/sling_standard.py`; `core/lifting_library.py`,
`core/lifting_wrap.py`, `core/lifting_shapes.py`, `core/lifting_pictures.py`, `core/gear_points.py`,
`core/lifting_gear.py`, `core/lifting_set.py` (format note)

## Goal

The app can read a company's sling table (colour, width, thickness, eye, stripes per WLL; lengths kept) from the
lifting equipment library, and every place that draws or rates a sling takes the values stamped into its node. Nothing
visible changes yet, except F1 (a sling between EN steps shows EN's step colour everywhere).

## Background

`tasks/0657_prep/DESIGN.md` §1–2.4. The prototype's `core/sling_standard.py` is the starting point: `builtin()`,
`problems`, `read`, `warnings_of`, `choose`, `look`, `stamp`, `newer`, `size_choices`, colours (`screen_hex`, `linear`,
`screen`, `en_colour`). Owner's rule: a project never changes its look by itself → values are stamped into the node.

## Done when

- [ ] `core/sling_standard.py` with the file format of DESIGN §2.1 and its module text; the library's kind
      `sling_standard` (not in `KINDS_1_1` – it is no catalogue piece), fields `slings` / `id` / `version`, written as
      1.1, refused in the module's words.
- [ ] `lifting_wrap.sling_of` takes `colour`, `eye`, **`stripes`** from the node; `WrapPath` carries `stripes`
      (additive, `to_data` / `from_data`), `lifting_shapes.sling_stripes` takes the path's when there (F4).
- [ ] `lifting_shapes.sling_colour` reads "#RRGGBB"; `lifting_pictures` keys by the node's colour (EN keys unchanged:
      `test_lifting_picture_cache.py` stays green), `_rgb` for a hex; `gear_points.as_gear` the node's colour, else
      `en_colour`; `lifting_gear._round_colour` callers use `en_colour` (F1).
- [ ] The prototype's 24 tests + broken-copy tests for every refusal (the library refuses with the same words), the
      stamp surviving JSON and `numbers` (rating unchanged), `newer` only when the row changed, a stamped web sling's
      stripes in the drawn mesh.
- [ ] F1 is visible, so the task **raises the version** (CHANGELOG: "A sling between two colour steps is drawn in its
      step's colour – before, light grey in the 3D view").
- [x] Report below.

## Not in this task

Any Blender file; the gear window (0657b); the table window (0657c). Chains / wire ropes (Q7).

## Report (0657a)

**What changed** (core only, no Blender file):
- NEW `core/sling_standard.py` (the prep's prototype, finished): the table format (DESIGN §2.1) as a lifting library
  item `sling_standard` (written as 1.1, kept out of `KINDS_1_1`); **a `default` row per kind** (owner's Q4 –
  `Standard.default_row`: the marked row, else 2 t, else the row nearest 2 t); refusals in words for every field (a
  second default, `id`, `label`, whole-number `version` / `stripes`, too many rows); `chain` / `wire_rope` blocks
  refused with "comes in a later version" (room for 0657e, Q7); `choose`, `look`, `stamp`, `newer` (now: any changed
  key of the row – colour, sizes, eye, stripes), `size_choices`, `en_colour`.
- **Q5 one shade per EN colour:** `sling_standard.NAMES` is the only EN table – `lifting_shapes.SLING_COLOURS` and
  `lifting_pictures.SLING_RGB` are made from it (the 3D view's wrap was a darker "used" shade). `lifting_pictures`
  `SHAPES_VERSION` 3 → 4 so the cached pictures are drawn again. **Not yet:** `blender/lifting_rig._mat` (a straight
  round-sling leg's RAL map) – a Blender file, for 0657b.
- **F1:** `lifting_gear._round_colour` (round and web sizes), `lifting_pictures.sling_colour`, `gear_points.as_gear`
  all use `en_colour` (the step at or below; a 2.5 t sling was light grey in the 3D view and Rigging).
- **F4:** `lifting_wrap.Sling.stripes` / `WrapPath.stripes` (in `data()` only when given), `sling_of` reads a node's
  `colour`, `eye`, `stripes`; `lifting_shapes.sling_stripes` takes the path's own.
- `core/lifting_set.py`: the format note for the stamped keys.

**Tested:** `tests/test_sling_standard.py` 49 tests (the prototype's 24 widened: 27 broken copies each refused by
`read` and by the library in the same words, the Default row, a table written and read back, one shade everywhere, F1
in every reader, a stamp never changes `numbers`, `newer` per changed key, a stamped web sling solved on a pipe → JSON →
drawn: own 5 / 0 stripes in the mesh, EN 2). Locally (web machine, 4 cores) every lifting / gear / sling / wrap /
shapes / picture test file: 3,713 passed in 16 min.

**Runs (4):** `[full run]` 1 red – `test_colour_inventory` wanted a row for `sling_standard.py`'s colour table (fixed:
`tools/colour_inventory.py`). `[full run]` 2 red only in `test_lead_dropdown`'s draw-time check (clock time; 5.1 – 6.5 ms
vs 5.0 on four attempts of the one job, 0.8 – 1.2 ms on the web machine on branch and main alike, also in its whole piece)
– **written steady** as CLAUDE.md §8 (task 0745) asks: processor time, best of 3, scaled by `tests/steady.py`; still fails
with ~5 ms of extra work in the drawing, passed 8 / 8 beside four busy processes. `[full run]` 3 green (49655166701; 108
min – GitHub gave ~7 runners at a time that evening). Catch-up of 0.2.573 green (49675382059, 13.7 min).

**Open:** 0657b – `lifting_rig._mat` on `NAMES` (finishes Q5 for straight legs), the Size row, stamping on drop;
0657c the window.

# 0657b – Company sling tables: in the gear window

**Who:** worker · **Status:** done (0.2.586, 16 Dec) · **Branch:** `claude/task-0657b-cad-render-kc281y`
**Model:** Opus · effort Medium · **Area:** NEW `blender/sling_tables.py`; `ops_gear.py`, `ui_gear.py`, `gear_nodes.py`
(stamp on drop), `lifting.py` (`by_kind`), `lifting_rig.py` (`_mat`), the plan's gear list line

## Goal

In the Lifting gear window a selected round or web sling has a **Size** and a **Length** row picked from the table in
use (the company's, else EN 1492), the sling is drawn in that colour and size in the canvas, the load's view and the
plan, and a newer version of the table is offered with one button.

## Done when

- [ ] `blender/sling_tables.py`: the tables from `lifting.library()` (badges, reach as the library), `in_use()` by the
      settings key `sling_table` (Automatic / a table id / built-in – in `fresing_settings.json`, a set-up file's
      `settings` may set it), `stamp_node(ld, nid, wll, length)` (one undo step), `newer_line(ld, nid)`.
- [ ] Words page: `Size [3.2 t · blue · 62 mm ▾]  Length [3 m ▾]` + "From: <table> v<n>" on a row that is always there;
      a typed length off the list allowed with "not in your list" (Q3); Client view look-only.
- [ ] A dropped strip piece and a card's slings are stamped from the table in use (2 t row, or the nearest – Q4).
- [ ] "<table> v4 is newer – 2 t is now … · Use the new one" restamps every node of that table in the set (one undo).
- [ ] A straight round / web leg (`lifting_rig._mat`) and the wrap (`lifting_wrap._materials`) in the stamped colour;
      the plan's gear list names the table for a stamped sling.
- [ ] `by_kind` lists tables under "Sling colours and sizes", never under "Your own equipment".
- [ ] Tests: the bpy-module tests of the stamp, undo, reopen without the company folder (same look), a newer table not
      changing the project by itself; the real-app part goes to 0657d.

## Not in this task

The table window (0657c); the end node's own colour dot (Q6, only if the owner says yes).

## Report (0657b)

**What changed:**
- NEW `blender/sling_tables.py`: the tables = the lifting library's `sling_standard` items (refused ones left out),
  each with its folder's level; `in_use()` by the setting **`sling_table`** (a `PREFS` StringProperty, so it is kept in
  `fresing_settings.json` and a set-up file's `settings` can set it; "" = Automatic); `stamp_node`, `new_numbers` /
  `stamp_new` (strip, Shift+A, cards), `newer_line` / `use_newer`, `size_words`, `from_line`.
- **Words page** (`ui_gear.draw_sling`): for a selected round / web sling `Size [3.2 t · blue · 62 mm ▾]  Length
  [3 m ▾] ✎` and one grey line that is always there ("From: Example Lifting Ltd slings v3" / "From: EN 1492 colour
  code (built-in)" / "EN 1492 colour code – pick a size from …", plus "· 2.5 m is not in your list" – Q3); the newer
  line + **Use the new one** at the bottom of the box. Client view: greyed, the operators refused.
- **Operators** (`ops_gear.py`, one undo step each): `fresing.gear_leg_set` (size or a listed length),
  `fresing.gear_leg_length` (a typed length, a props popup – `fr_form = "popup"`, frozen list +1),
  `fresing.gear_slings_use_newer`; menus `FRESING_MT_gear_sling_size` / `_length`.
- **New slings:** a strip piece / Shift+A takes the company table's Default row (Q4: marked, else 2 t or the nearest);
  a card's slings keep their WLL when the table has it, else the nearest row. With the built-in table nothing new is
  stamped (the look is EN's by WLL, as before). A sling from the library (`ref`) is never stamped.
- `lifting_rig._mat`: round **and web** legs in one shade per EN colour (`sling_standard.NAMES`) or the company's hex –
  this finishes Q5 for straight legs; a set whose legs are web slings was drawn as a steel chain, now as textile in its
  colour (`_legs_are_web`; `gear_points.as_gear` gives a web leg its colour too – the rating is unchanged).
- Plan's gear list (`lifting_gear_list.label`): "Round sling, blue – Example Lifting Ltd slings" for a stamped sling.
- `lifting.by_kind`: tables under "Sling colours and sizes", never "Your own equipment" (L3).

**Tested:** `tests/test_sling_tables.py` 17 tests (bpy module, a cube load): the table in use and the setting, a
refused table left out, size and length stamped (rating reads only WLL / length), a typed length off the list, a WLL the
table lacks refused in words, the strip's Default row (unmarked → 2 t, marked → 3.2 t), the built-in stamps nothing new,
the cards, a newer table changes nothing by itself and Use the new one restamps (a WLL that left the table kept), save →
reopen **without the company folder** → the same look and Rigging colour, the straight legs' material, the gear list
line, tooltips / undo flags / Client view refusals, the words page's draw (a stand-in layout). Locally with the
neighbouring files (gear window, nodes, points, words, wrap, rigging, library, gear list, plan, settings, form window,
Client view, registration, colour inventory): 577 passed. Undo with real clicks and the pictures: 0657d's real-app test.

**Runs (2 + 1 re-run):** `[full run]` green first time (49685290886; 105 min – GitHub was short of runners). Queued
~4.5 h for the claim (13 tasks). The land step's merge had one conflict (`tests/test_client_view_frozen.py`: 0733's two
popups beside this task's one – settled, 28 popups), so the land run was full (49741420261): red only in 0733's
`test_client_pin.py::test_the_stored_value_is_a_salted_hash_never_the_digits` – a random 64-digit hex digest
contained "4821" by chance (~1 in 1,000 runs; the test asserts it never does) – one "re-run failed jobs" green.
**For the lead:** that assert is a flake by design; it should compare against a digest made with a known salt.

**Open:** 0657c – the table window and the Settings row for `sling_table` (the key is declared here: 0657c must not
declare it again); 0657d – tour stop, PC check, guide, real-app test (Ctrl+Z of the Size row), pictures. Lengths are
shown in m (the units presets of 0536c are not applied to the Size / Length rows).

---

# 0657c – Company sling tables: the table window

**Who:** worker · **Status:** waits for 0657a · **Branch:** `task/0657c-sling-table-window`
**Model:** Sonnet · effort Medium · **Area:** NEW `blender/ops_sling_tables.py`, `blender/ui_sling_tables.py`; one row
in Fresing Settings (`ui_settings.py` – after 0585f: its section API)

## Goal

"Sling colours and sizes…" – a function window where a company (or a user) makes its table: rows per kind (WLL,
colour swatch / name / hex, width, thickness, eye, stripes), lengths, Add / Remove, Start from EN 1492, the warnings,
Save to Company / Department / Mine; and the Settings choice of which table is in use.

## Done when

- [ ] A form window (`fr_form = "window"`, `form_window.open`), fits 1080p; Save writes the library item
      (`lifting_library.write_item`), raises `version`, keeps `id`; refused rows say why next to the row.
- [ ] Settings row "Sling colours and sizes: [Automatic ▾] Edit…"; the gear window's header ▾ opens the same window.
- [ ] Tests (bpy module): save → reread → the same table; a broken row refused; Save to a read-only Company folder says
      so (0272's `writable`).

---

## Report (0657c)

**What changed:** NEW `core/sling_draft.py` (the table while edited: rows, Default tick, lengths text, refusals in words,
`save` raises the version, read-only folder said so), `blender/ops_sling_tables.py` (the window `fresing.sling_tables`,
its values `get`/`set` onto the draft, small button operators, the "in use" and "open" menus, Settings > General >
Sling colours and sizes + Edit…), `blender/ui_sling_tables.py` (the drawing). The setting `sling_table` is 0657b's.
**Tested:** `tests/test_sling_draft.py` (22), `tests/test_sling_tables_window.py` (10: window values = draft, save →
library reads it, version 2 with the same id, broken row refused, read-only folder, Settings choice); frozen Client-view
lists, colour inventory and settings-sections lists updated. Not seen on screen (no real window in the bpy module): 0657d's real-app test and pictures.
**Runs:** 3 – `[full run]` green; after merging main (0657b declared `sling_table` too → mine removed) the full run's only red piece was real-app `switch` (load-sensitive: fails the same way on main's own code with 4 busy processes), green on the 5th try of that job.
**Open:** the gear window's header ▾ → table window (no such menu in `ui_gear.py` yet – 0657d / 0657b); window never seen by eye.

---

# 0657d – Company sling tables: visible

**Who:** worker · **Status:** done (train) · **Branch:** `claude/funny-fermat-mn0hgy`
**Model:** Sonnet · effort Medium

## Done when

- [x] Tour stop "A company's own sling colours" in set `lifting_wrap` (a 3.2 t blue round sling stamped from an
      invented table "Example Lifting Ltd"; `check` = its colour and width), `since=` / `changed=` + `tour_versions.py
      --record`.
- [x] PC-check line `lifting.sling_table` (lines/lifting.py: make the example table in a temp Mine folder, stamp, draw,
      reopen without it – the same colour), function entry (family lifting, `lesson` none), guide section + picture
      (`tools/guide_screens.py`), `docs/SEARCH-WORDS.md` ("colour code", "sling colours"), a question in
      `tests/data/guide_questions.json`.
- [x] Real-app test `tools/ui_test_sling_table.py` (META): pick a size in the words page, the node picture's colour,
      Ctrl+Z, the newer-table button.
- [x] Pictures of the window and the 3D view for the owner.

## Report (0657d)

**What changed**
- Tour: new stop "Lifting: own sling colours" (set `lifting_wrap`). Its build gives sling A the company table's blue
  3.2 t row and sling B EN 1492's green 2 t, so **the older stop "slings round a part" now shows one blue and one
  green sling** (marked changed; its text says so). Both stops look at the same project.
- PC-check line `lifting.sling_table`; function entry `lifting.sling_table`; guide section "A company's own colour
  code and sizes" with two pictures; a guide question. No search-word row (the list is at its limit of 110).
- Real-app test `tools/ui_test_sling_table.py` (14 checks).
- The gear window's Size list ends with **Sling colours and sizes…** (0657c's open point).
- **Fault found and fixed:** the table window was made from the small area it was opened from – from the gear window it
  came out 180 px high. It now opens from the main view (from the gear window and from Fresing Settings' Edit…).

**Tested** (web machine, 4 cores, no graphics card): the real-app test 14 / 14; PC-check lines `lifting.wrap` and
`lifting.sling_table` OK; the two tour stops, the set's clash check and the related test files. GitHub full run
50930542937 green at the first try (12.3 min, includes the Windows PC check).
**Runs:** 1. **Model:** Sonnet · Medium, about right. No subagents (the work is visible bits of merged code).

**Pictures** (test machine): `tasks/img/0657d_1_gear_window.png`, `0657d_2_table_window.png`, `0657d_3_on_the_pipe.png`.

**Open (for the lead, not changed here)**
- 0657c: **Save** offers the Mine folder first, also for a table opened from the Company folder. The saved version 2
  then lies in Mine, and Automatic keeps using the Company's version 1.
- 0657b: with the set's problems shown above it, the "… is newer · Use the new one" line falls below the words area of
  the gear window at its first size (scroll to see it).

---

**Start sentences** (the lead's, when startable):

> **Claude Code on the web · Opus · effort Medium**
> Read CLAUDE.md and TASKS.md in github.com/Fresing-nl/CAD-render-animation and do task 0657a. You have my permission
> to push to main: merge after a green GitHub run without asking me, then check that main really contains your commit.


---

# 0657e – Company tables P4: chains and wire ropes (lead's brief, 14 Dec)

**Who:** worker · **Status:** done (30 Dec, on the merge train) · **Branch:** `claude/zealous-maxwell-enivmg`
**Model:** Opus · effort High · **Area:** `core/sling_standard.py` (table kinds chain / wire_rope), the gear window's
Size rows for chain and wire-rope legs, `lifting_shapes.py` (drawn sizes), the table window's columns, tests, visible
bits.
**Findings first (≤ 1 h):** what EN 818 (chain slings: grade 8 / 10, WLL per size and leg count, the tag colour by
grade) and EN 13414 (wire-rope slings) give – from free summaries, a named source per number; what the app draws for
a chain / rope leg today and what a size changes (link size, rope Ø).
**Goal:** a company's stocked chain and wire-rope sizes (grade, WLL per size and legs, tag colour, lengths, a Default
row) picked in the gear window like the textile slings. **Done when:** a chain and a rope table round-trip; a stamped
chain leg draws its link size; ratings unchanged for unstamped legs; tour stop / PC-check line / guide; report.

## Findings (0657e)

**What the standards give, with the source of every number**

- **Chain, grade 8 (EN 818-4)** – read whole in two makers' sheets that agree: Brindley Chains, LINX-8 G8 brochure 2020, p. 4, and
  the George Taylor / Weissenfels grade 8/10 sheet, pp. 9–10. WLL in t, up to 45° between a leg and the vertical:

  | Ø mm | 1 leg | 2 legs | 3–4 legs | | Ø mm | 1 leg | 2 legs | 3–4 legs |
  | --- | --- | --- | --- | --- | --- | --- | --- | --- |
  | 6 | 1.12 | 1.6 | 2.36 | | 18 | 10 | 14 | 21.2 |
  | 7 | 1.5 | 2.12 | 3.15 | | 20 | 12.5 | 17 | 26.5 |
  | 8 | 2 | 2.8 | 4.25 | | 22 | 15 | 21.2 | 31.5 |
  | 10 | 3.15 | 4.25 | 6.7 | | 26 | 21.2 | 30 | 45 |
  | 13 | 5.3 | 7.5 | 11.2 | | 32 | 31.5 | 45 | 67 |
  | 16 | 8 | 11.2 | 17 | | | | | |

  45–60°: factor 1 (2 legs), 1.5 (3–4 legs); choked × 0.8. The app's one-leg numbers were already these. The app multiplies by
  1.4 / 2.1, a tag is rounded: 10 mm on 2 legs is 4.41 t against 4.25 t marked.
- **Chain, grade 10** – not in EN 818-4; a maker's rating (the Weissenfels sheet): 6 mm 1.4 · 7 1.9 · 8 2.5 · 10 4 · 13 6.7 · 16 10 ·
  19 14 · 20 16 · 22 19 · 26 26.5 t. The app's built-in ones (1.25 × grade 8) are slightly lower (10 mm: 3.94 t).
- **Link size (EN 818-2)** – the LINX-8 brochure p. 5: pitch 3 d, outside width about 3.7 d. The app draws this already.
- **Wire rope (EN 13414-1)** – **only partly checked.** WLL = breaking force × ferrule factor ÷ (5 × g), leg factors 1 / 1.4 / 2.1, from
  search summaries; a few sizes from H-Lift's page (steel core, one leg: 8 mm 0.75 · 10 1.15 · 12 1.7 · 14 2.25 · 16 3.0 t). No whole
  table was found, and that page names two rope strengths. The makers' sites that have it are blocked for this session (the request
  to allow them was rejected by the environment service). The app's rope sizes are its own planning steps, slightly under these;
  they are named "planning sizes" everywhere and the guide says to check each WLL against the maker's certificate.
- **Tag colour** – no colour prescribed was found (search summaries: red is common for grade 8, blue or purple for grade 10, by maker).
  So it is the company's own choice, and empty is a plain metal tag.

**What the app drew before:** link size and rope Ø came from the leg's diameter already; there was no list to pick a size from, no
company table for them, and the tag was always plain metal.

## Design (0657e)

- Two table kinds, `chain` and `wire_rope`. A row is found by its size (chain: grade + diameter; rope: diameter), not its WLL.
- `wll2` / `wll4` = what the tag says for 2 and for 3–4 legs up to 45°. The rating uses them as a ceiling only.
- The built-in table has the app's own chain and rope sizes. Picking one writes only size and grade, as before this task.
- A new company table brings no chains or ropes; "Fill with usual sizes" does. A kind the company's table does not hold is picked
  from the built-in sizes (now also round and web slings, for a table of chains only).
- A card's chains keep their size when the table has it, else the smallest row that carries as much, else they stay as they were.

## Report (0657e)

**What changed**
- **Sling colours and sizes** has four pages in one row: Round slings, Web slings, **Chains**, **Wire ropes**. The page has the same
  lines on each. New button **Fill with usual sizes**.
- **Lifting gear window:** Size and Length lists for chain and wire rope legs, the "From:" line, a newer table offered. A new chain
  from the strip takes the Default row (else the one nearest 2 t).
- **Drawn:** the links and the rope in the picked size; the tag on the ring in the hook in the company's colour.
- **Rating:** never above what the table says is on the tag.
- **An existing fault fixed:** with four alike legs drawn as one ("× 4"), Size and Length changed only the first leg while the window
  said all four. This was so for round and web slings too.
- Tour stop "Lifting: own chains, ropes" (set `lifting_steel`), PC-check line `lifting.steel_table`, the function entry, the guide section
  with one new and one remade picture, a guide question, notes in `tasks/layout/0657e.md`.

**Tested (4-core Linux machine)**
- A chain and a rope table round-trip, also in kg; 20 broken rows are refused in words.
- Ratings without a table: 4,104 results (every built-in size on 1–4 legs, six cards, all methods and angles) are the same, words
  included, as with the code before.
- A stamped 20 mm chain is drawn 2.0 × as wide as the 10 mm one; a 32 mm rope 2 × the 16 mm one; the tag has the table's colour.
- Real app `slingtable`: 21 of 21 (16 before): one pick changes all four chains, one Ctrl+Z takes them back.
- GitHub: one full run, 52656913430 on 3da862a88, green at the first try (22 min, 167 jobs); no lane runs.
- No subagent tried to break it (the brief asks for none): the second AI's review after the merge is the independent check.

**Left open**
- The **wire rope numbers** need the whole EN 13414-1 table from a maker; until then the built-in rope sizes are planning sizes.
- One row per rope diameter: two ropes of one size with different cores cannot both stand in a table.
- The **plan sheet's** sling rows use one leg's WLL and do not know the tag's number for 2 or 3–4 legs. The gear window can therefore
  show a lower rating than the sheet, never a higher one. For the lead: a small follow-up in the lane.
- A chain's new size does not change the master link or quad set above it; the rating names that piece when it limits the set.
- An app older than this one refuses a table file that holds chains or wire ropes: a company updates first (guide, What's new).
- A tag is drawn only on a set that hangs in a hook, not after Put on alone, nor on slings round a part.

**Model / effort:** Opus · High; right for the rating and the table core, the visible part could have been Medium.

**0657d, sent back by the train (22 Dec 08:29), merged main and queued again:** conflict in the guide chapter `130-lifting.md`
with the "One sling across two padeyes" section (both kept); also the guide questions and the generated lists (both
tasks' rows kept, lists written again with `merge_train.py --settle`); the function entry `lifting.sling_table` moved
to order 1826 (1824 and 1825 were taken). Full run 51008771012 on c942d88 green at the first try (15.4 min).
