# 0657 prep – A company's own sling colours and sizes – DESIGN

**Prep session:** Claude Code on the web, 14 Dec 2026, branch `claude/task-0657-prep-z2a5ba` (this folder on `main`),
prototype on **`prep/0657-company-slings`** (`99a2427`, never merged). Draft – lead review.

**What the owner asked (11 Dec, on 0603's pictures):** "is it also possible to have different sizes and colours for
the different strengths and allowing a company to set their own standards for colour and size?" 0603 made the shapes
ready (they draw the width / thickness / colour the path hands over); 0657 is the place a company sets its table,
0602's `sling_of` reading it, and the gear window showing and picking it.

## 1. What is there today (read on `main` at `3d36ce5`)

| Where | What it does with a sling's colour / size |
| --- | --- |
| `core/lifting_gear.py` | `ROUND_COLOURS` (EN 1492-2 name per WLL), `ROUND_LAY` (strand width / thickness), `WEB_SLINGS` (width, name), `WEB_THICKNESS`, `WEB_EYE`; `_round_colour` = **exact** WLL match, else "" |
| `core/lifting_wrap.py` `sling_of(node)` | sizes from the tables by WLL; inline `width` / `thickness` (mm) win; **colour always from the table** |
| `core/lifting_shapes.py` `sling_colour(path)` | EN name → `SLING_COLOURS` (linear, dimmed), or three numbers (0603 added it for the owner); unknown → light grey |
| `core/lifting_pictures.py` `look` / `parts_of` | the node picture's colour = EN step **at or below** the WLL (`sling_colour`), own table `SLING_RGB` (brighter) |
| `blender/lifting_rig.py` `_mat` | a straight round-sling leg's material by name → a RAL number (third table) |
| `core/gear_points.as_gear` | Rigging's `Gear.colour` = `_round_colour` (exact match) |
| `blender/lifting_wrap.py` `_materials` | the wrap's textile = `SH.sling_colour(path)` → "#RRGGBB" |
| Gear window | strip pieces "Round sling" / "Web sling" with `DEFAULTS` 2 t × 2 / 3 m; **no field to change a leg's WLL or length** (0604's open point); "My items" = the user's own sling files |
| Locations (0272) | kind `lifting` = "Lifting equipment", levels Company / Department / Mine, `.frsetup` content `Lifting equipment/…`; `blender/lifting.library()` reads the folders in that order |

**Findings while reading**
- **F1 – two rules for one colour.** Between EN steps (a 2.5 t round sling) the picture says green, the 3D view and
  Rigging say "" (light grey sling, `_round_colour` is an exact match). The prototype makes `sling_standard.en_colour`
  the one rule (the step at or below, the picture's) – `gear_points` uses it already on the prep branch.
- **F2 – three colour tables for one code** (`lifting_shapes.SLING_COLOURS` linear, `lifting_pictures.SLING_RGB`,
  `lifting_rig._mat`'s RAL map) – they already differ in shade. With company colours as "#RRGGBB" all three must read
  the same colour text; the brief folds them into `sling_standard.NAMES` (the EN names as one hex each) – a look change
  of the EN slings is the owner's call (question Q5), the prototype leaves today's EN shades alone.
- **F3 – the window cannot pick a sling's size or length** (0604f's open point). Picking from a company list *is* that
  field, so 0657 closes it (question Q1).
- **F4 – web stripes and the path.** 0603 draws a web sling's tracer stripes by WLL (`sling_stripes(path)`); the
  `WrapPath` carries no `stripes` – a company's own count needs one more path field (0602's dataclass, additive).

## 2. The design

### 2.1 The table – a lifting library item `sling_standard`

One folder `<name>/<name>.json` in a "Lifting equipment" folder, lifting format **1.1** (an addition: a new kind and
three new top-level fields `slings`, `id`, `version`; an older app keeps it as an unknown kind with a note):

```json
{"format": "fresing-lifting-equipment", "format_version": "1.1", "kind": "sling_standard", "class": "",
 "name": "Example Lifting Ltd slings", "id": "8b1c…", "version": 3, "source": "…",
 "slings": {
   "round_sling": {"rows": [{"wll": 1, "colour": "violet", "width": 45, "thickness": 6}, …],
                   "lengths": [1, 1.5, 2, 3, 4, 6]},
   "web_sling":   {"rows": [{"wll": 2, "colour": "#2E7D32", "width": 50, "thickness": 7, "eye": 300,
                             "stripes": 2, "label": "2 t green"}, …],
                   "lengths": [1, 2, 3, 4]}}}
```

WLL straight in t, width / thickness / eye in mm, lengths in m. A colour is an EN 1492 name or "#RRGGBB" (screen
values, as the material library's colour texts). `id` stays the same through versions (a fresh uuid when made);
`version` is raised at each save.

**Why a library item and not a block in `setup.json`** (as 0536c's unit presets): it travels like every other piece of
lifting gear – a company's set-up file brings it with **no new set-up code** (content `Lifting equipment/<name>/…`), a
department or a user may keep their own, it is read by the same listing (`lifting.library()`), and Save to (0272)
already offers Company / Department / Mine.

**Checks** (`sling_standard.problems`, called from `lifting_library.validate` – plain words, refuse the item): no
`slings`; a kind other than round / web sling; no rows; WLL ≤ 0 or twice; a colour that is no EN name or #RRGGBB; width
5–1000 mm, thickness 1–100 mm, eye 0–5000 mm, stripes 0–20 whole; lengths 0.2–100 m; version a whole number ≥ 1; at
most 40 rows / 40 lengths. **Warnings** (shown, never refusing): an EN WLL step in another colour than EN's ("2 t is
yellow: under EN 1492 it would be green – make sure everyone on site knows your code"); two neighbouring rows of
almost the same colour.

### 2.2 Which table is in use – `choose`

Per user, one choice **"Sling colours and sizes"** in Fresing Settings (a page of the Lifting settings, or General):
*Automatic* (default) = the first **Company** table, then Department, then Mine (the newest version of each id), else
the built-in; or a table by name; or "EN 1492 (built-in)". A set-up file can set the choice through its `settings`
(0272 already applies named settings). Kept in the settings file (`fresing_settings.json`), never in the add-on's
preferences (CLAUDE.md §8: they do not survive a restart with the app template).

### 2.3 What a project keeps – the stamp

When a sling is picked (a strip piece dropped, a card, the new Size row), its table row is **written into the node**:
`wll`, `colour`, `width`, `thickness`, `eye`, `stripes`, and `std` = `{"id", "name", "version"}` (the built-in leaves
no `std`). The node lives in the load's set (`fr_gear_set`, JSON) and in a set saved to the library – so:

- a project **keeps its look** on a client's PC without the company folder, and in the Client view;
- a **newer table changes nothing by itself** (CLAUDE.md §6: a project never changes its look by itself). The words
  page says "Example Lifting Ltd slings v4 is newer – 2 t is now #00A000 · Use the new one" (`newer`; 0607's
  `newer_line` pattern) – one button restamps every node from that table (one undo step);
- the rating never reads the look keys (`lifting_set.numbers` passes them through; tested): only WLL and length matter
  to the checks, so a stamp can never change a rating except through the WLL the user picked;
- an old set (nodes without `colour`) draws exactly as today, except F1 (between-step WLLs get EN's step colour).

**Saved fields:** nothing new on a Blender property group – the keys are inside the set's JSON text. `fields.json` does
not change; the set's format note in `core/lifting_set.py` gets the six keys (lifting set format 1.1, only additions).
The settings choice is a settings-file key, not a project field.

### 2.4 Every reader takes the node first – `sling_standard.look(kind, node, std)`

The node's own stamped values → the table's row of its WLL → the built-in row → EN's step colour and the sizes between
rows (today's numbers). Readers changed on the prototype branch (each a few lines):

| File | Change (prototype) |
| --- | --- |
| `core/lifting_wrap.sling_of` | `colour` and a web sling's `eye` from the node (width / thickness already were) |
| `core/lifting_shapes.sling_colour` | also "#RRGGBB" |
| `core/lifting_pictures.look` / `parts_of` | the picture key = the node's colour (`round_sling/colour=#1e88e5`), `_rgb` for a hex; EN keys unchanged → no picture is made again |
| `core/gear_points.as_gear` | Rigging's `Gear.colour` = the node's, else `en_colour` (F1) |
| `blender/lifting_rig._mat` | a "#RRGGBB" round sling gets its own material |
| `core/lifting_library` | kind `sling_standard`, fields `slings` / `id` / `version`, its problems, written as 1.1 |

Not yet on the prototype (for the brief): the web sling's `stripes` through the `WrapPath` (F4); the straight web sling
leg's material; `blender/lifting.by_kind` must list a table under its own heading, not under "Your own equipment";
`gear_layout.item_node` must return None for it (it does – kind not in `ITEM_KIND`).

### 2.5 In the gear window – picking it

- **Size row** (words page, for a selected round / web sling node; F3): `Size  [3.2 t · blue · 62 mm ▾]   Length
  [3 m ▾]` – the choices are the table in use's rows and lengths (`size_choices`); a length off the list stays typed
  (‹ › steps of the list, or a number field – Q3). One undo step per change (`ops_gear` pattern of `gear_end_set`).
  Under it one grey line "From: Example Lifting Ltd slings v3" (or "EN 1492 colour code") – on a row that is always
  there (the panel stays still).
- **A new piece** from the strip or a card is stamped with the table's row nearest the piece's default WLL (2 t), or
  the table's `default` row (Q4).
- **The node** shows it already: its picture is drawn in the stamped colour (key by colour; 0544's cache), its line
  "Sling 3.2 t". The **end node** (0604's "Round a part") keeps its line; its sling's colour shows in the leg node above
  it and in the load's 3D view – the TASKS row's "the end node showing it" is met by the leg node's picture; a colour
  dot on the end node is offered as Q6.
- **The strip** stays as it is (one Round sling, one Web sling piece); a company that wants every size as a piece adds
  them as "My items" (today's sling files) – Q2.

### 2.6 Making the table – a small window

**"Sling colours and sizes…"** (Fresing Settings > Lifting, and the gear window's header ▾): a function window
(`form_window`, 0282) with a list per kind (WLL · colour swatch + name/hex · width · thickness · eye · stripes), Add /
Remove, lengths as one text ("1, 1.5, 2, 3"), the warnings under the list, **Save to** (0272's `save_choices("lifting")`
– Company when writable), **Start from EN 1492**. Saving raises `version`. The window writes only the library file;
it never restamps a project (that is the words page's "Use the new one").

### 2.7 What does not change

Ratings, the hang, the wrap's geometry (only width / thickness feed it – as with inline numbers today), chains and wire
ropes (Q7), the built-in sample files (`builtin_data` keeps its EN rows), Locations' code, the set-up file format.

## 3. Files and owners (pieces)

| Piece | Owns | Reads / adds to |
| --- | --- | --- |
| **0657a API** (no Blender, no version) | NEW `core/sling_standard.py` (from the prototype), `tests/test_sling_standard.py` | `core/lifting_library.py` (kind + fields + problems), `core/lifting_wrap.py` (`sling_of`, `WrapPath.stripes`), `core/lifting_shapes.py` (`sling_colour`, `sling_stripes` read path's stripes), `core/lifting_pictures.py` (`look`, `_rgb`), `core/gear_points.py`, `core/lifting_set.py` (format note only), `core/lifting_gear.py` (`_round_colour` → `en_colour`) |
| **0657b app** | `blender/sling_tables.py` NEW (the listing of tables from `lifting.library()`, `in_use()`, the settings key, `stamp_node`, `newer_line`), `ops_gear.py` (`fresing.gear_leg_set`, `fresing.gear_slings_use_newer`), `ui_gear.py` (the Size row + "From:" line + newer line) | `blender/lifting.py` (`by_kind` heading), `blender/lifting_rig.py` (`_mat` hex, web leg), `blender/gear_nodes.py` (stamp a dropped piece), `blender/ops_gear.py` card stamp |
| **0657c table window** | `blender/ops_sling_tables.py` NEW, `blender/ui_sling_tables.py` NEW (the form window, Settings row) | `ui_settings.py` (one row – after 0585f's sections: its own section), `prefs.py` / settings file key |
| **0657d visible** | tour stop (set `lifting_wrap`: "A company's own sling colours" – a stamped 3.2 t blue sling), PC-check line `lifting.sling_table`, function entry (family lifting), guide section `docs/guide/…lifting…` + pictures, `docs/SEARCH-WORDS.md` (colour code, sling colours), a guide question, real-app test `ui_test_sling_table.py` (META) | shared files: the worker |

Shared files touched: `ops_gear.py` / `ui_gear.py` (also **P0655**'s area – slings from a spreader's hooks: 0657b
must not run beside 0655's window piece), `lifting_rig.py`, `lifting_library.py`. Lane: Lifting; one running task.

## 4. Risks

- **0655 in the same files** (`ui_gear.py`, `ops_gear.py`, `gear_nodes.py`): run 0657b after 0655's window piece, or
  0657a beside it (0657a touches core only – 0655's core piece touches `lifting_wrap.py` / `lifting_hang`: the
  `sling_of` lines are small, a merge, not a clash).
- **A company colour mistaken for EN** – the warning in the table window and the "From:" line; a plan's gear list
  (0604e) should name the table ("Round sling 3.2 t blue – Example Lifting Ltd code") – in 0657b (one line in
  `lifting_plan`'s gear list).
- **Stamped values make a set longer** (6 keys a sling, ~120 bytes) – nothing at 100k objects (one text per load).
- **Before the baseline** (CLAUDE.md §6): no upgrade code; an old set simply has no stamp.
- **Licence:** the EN colour code is a public convention; the sizes stay planning numbers (0602); nothing copied.

## 5. Measured / made on the prep

- Prototype on `prep/0657-company-slings`: `core/sling_standard.py` (~330 lines) + the 6 reader changes above;
  `tests/test_sling_standard.py` **24 tests green**; the lifting tests around it (`test_lifting_*`, `test_gear_*`,
  pictures, library, set, shapes, wrap, wrap app / visible / rigging) **480 green** after one fix (the new kind is not a
  catalogue 1.1 kind – kept out of `KINDS_1_1`). Web machine, 4 cores, bpy module.
- Picture `img/strip_en_vs_company.png` (made by `make_picture.py`, the app's own NumPy picture drawer): rows 1 / 3 =
  today's EN pictures (round 1 · 2 · 3 · 5 t; web 2 · 4 t), rows 2 / 4 = an invented company table (round 3.2 t blue,
  web 2 t dark green, 4 t amber). Their keys differ only for the stamped slings; EN pictures keep their cache keys.
- Cost: `look` / `stamp` are dictionary work (µs); the table listing rides on `lifting.library()`'s cache.

## 6. Questions for the owner

- **Q1** The gear window has no way to change a sling's size or length today (0604's open point). Shall 0657 add the
  **Size and Length row** for a selected sling (picked from your company's list)? *(proposed: yes – it is the same
  field.)*
- **Q2** The strip: one "Round sling" / "Web sling" piece you size afterwards (proposed), **or** one piece per size of
  your company's list (8+ pieces per kind)?
- **Q3** Lengths: only the company's list, or the list plus any typed length? *(proposed: the list, and a typed length
  allowed with a grey "not in your list" next to it.)*
- **Q4** A new sling from the strip: which size first – 2 t (as today), or a "default" row the company marks?
- **Q5** Today the app draws EN colours in three slightly different shades (3D view, pictures, the straight legs).
  Make them one shade each (a small look change on the EN slings), or leave them?
- **Q6** The "Round a part" end node: also a colour dot / "3.2 t blue" in its line, or is the sling's own node above it
  enough?
- **Q7** Chains and wire ropes too (a company's stocked sizes, a tag colour), or textile slings only for now?
  *(proposed: textile only; chains later if asked.)*
- **Q8** Who may change the company table: anyone who can write the Company folder (as with all library items), or
  should the app show it read-only to everyone and let only a set-up file bring it?

## 7. For the lead

- L1: the start order: **0657a** can start beside anything outside `core/lifting_wrap.py`'s `sling_of`; **0657b** after
  P0655 / 0655's window piece (shared `ui_gear.py`, `ops_gear.py`); 0657c after 0657a (and 0585f's settings sections if
  that is merged – its row then goes into a Lifting section); 0657d last.
- L2: F1 changes what a between-step WLL looks like in the 3D view (light grey → EN step colour) – a fix, named in
  the CHANGELOG.
- L3: a sling table must not show under "Your own equipment" in 8 Lifting plan's library list (`by_kind`).
