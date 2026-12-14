# 0657 – A company's own sling colours and sizes – BRIEF DRAFT

**Draft – lead review.** Made by the prep session of 14 Dec 2026 (`tasks/0657_prep/DESIGN.md`). The owner's answers to
DESIGN §6 (Q1–Q8) may change pieces b and c; the proposed answers are written in below.

Split: **0657a** (API, core only) → **0657b** (in the gear window) ∥ **0657c** (the table window) → **0657d** (visible
bits). Lane: Lifting. Prototype: branch `prep/0657-company-slings` (take `core/sling_standard.py`,
`tests/test_sling_standard.py` and the reader lines named below; never merge the branch).

---

# 0657a – Company sling tables: the core

**Who:** worker · **Status:** open · **Branch:** `task/0657a-sling-tables-core`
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
- [ ] Report below.

## Not in this task

Any Blender file; the gear window (0657b); the table window (0657c). Chains / wire ropes (Q7).

---

# 0657b – Company sling tables: in the gear window

**Who:** worker · **Status:** waits for 0657a and 0655's window piece · **Branch:** `task/0657b-sling-tables-window`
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

# 0657d – Company sling tables: visible

**Who:** worker · **Status:** waits for 0657b and 0657c · **Branch:** `task/0657d-sling-tables-visible`
**Model:** Sonnet · effort Medium

## Done when

- [ ] Tour stop "A company's own sling colours" in set `lifting_wrap` (a 3.2 t blue round sling stamped from an
      invented table "Example Lifting Ltd"; `check` = its colour and width), `since=` / `changed=` + `tour_versions.py
      --record`.
- [ ] PC-check line `lifting.sling_table` (lines/lifting.py: make the example table in a temp Mine folder, stamp, draw,
      reopen without it – the same colour), function entry (family lifting, `lesson` none), guide section + picture
      (`tools/guide_screens.py`), `docs/SEARCH-WORDS.md` ("colour code", "sling colours"), a question in
      `tests/data/guide_questions.json`.
- [ ] Real-app test `tools/ui_test_sling_table.py` (META): pick a size in the words page, the node picture's colour,
      Ctrl+Z, the newer-table button.
- [ ] Pictures of the window and the 3D view for the owner.

---

**Start sentences** (the lead's, when startable):

> **Claude Code on the web · Opus · effort Medium**
> Read CLAUDE.md and TASKS.md in github.com/Fresing-nl/CAD-render-animation and do task 0657a. You have my permission
> to push to main: merge after a green GitHub run without asking me, then check that main really contains your commit.
