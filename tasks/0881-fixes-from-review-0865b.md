# 0881 – Fixes from the review 0865b (0881a – d)

**Started by:** lead, 25 Dec 2026 · **From:** `tasks/0865-review-of-22-and-23-december.md`, report 0865b (the numbers below are its findings; the proof scripts lie in `tasks/0865/b/`)
**Private vessel:** no

Four small tasks that touch no file of each other. Each starts from `main`. **Every part:** run the proof script first and see the fault · mend it · turn the proof into a test that failed before · `changes/<task>.md` in plain words · guide text only where it says something else now · one green `[full run]`, report, queued. No pictures for the owner. The other rows of the review (A, C, D, G, I) wait for other tasks: leave their files alone.

---

# 0881a – One part again and Split name every copy's work

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – can start · **Branch:** the session's
**Area:** `blender/bodies.py`, `blender/ops_bodies.py`, tests. **Finding:** 4 (`app/b2_back_on_a_copied_model.py`)

1. The window counts the work on every model the button will change (`copy.others`), not only the clicked one, and names the model where something is lost. "Nothing of your work is lost" only when that is true for all.
2. The message after OK names the same things. The same for Split into its bodies.
3. Joints, looks, decals, labels, a hidden part, a pose: each on the copy only, on the clicked one only, on both.

**Done when:** the proof script says what goes, both ways round · one Ctrl+Z brings all models back.

---

# 0881b – Describe the looks: refusals, exact names, steel, "cover", "but also"

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** the session's
**Area:** `core/look_words.py`, its tests, the guide's section. **Findings:** 7, 12, 13, 14, 17 (`app/w1_words.py`, `w2_when.py`, `w3_exact_name.py`, `again_words.py`)

1. **"Don't paint the boom, pedestal and hook red"** paints none of the three. The same in Dutch and German; "verf … niet groen" goes on working.
2. **An exact part or group name wins alone:** "skid yellow" paints the skid only, also for hatch and hood. No exact name there: as today.
3. **"Paint the steel frame"** does not give bare steel: "steel" beside a part's name says which part. "steel frame, red" is a red frame. "Frame in bare steel" still gives bare steel.
4. **"Cover the boom in yellow"** paints the boom; "boom cover yellow" the cover. "Frame and window grey" paints both; "RAL 7040 window grey" stays the colour. "Grey base coat" paints no part called BASE.
5. **"But also", "maar ook", "aber auch"** add; "but not", "except" and their Dutch and German words leave out.
6. What stays unsure is asked in the list, never painted silently.

**Done when:** every sentence of the four proof scripts gives what it says, in EN / NL / DE where it exists · the sentences of 0785, 0835g and 0852k's tests give the same as before, any change named in the report.

---

# 0881c – The new workshop looks on the 3D page

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – can start · **Branch:** the session's
**Area:** `core/web3d_size.py`, tests. **Not:** `core/web3d_env.py` and the page (0852n), the recipes in `maker_looks_more_*.py`. **Finding:** 8 (`places/w1_new_looks_page.py`)

1. A size rule in `workshop_rule` for each of 0820b's 16 looks, read from its recipe: how often it repeats, once or as a tile.
2. A test that goes through every workshop recipe there is: it has a rule, or a line that says why the 20 cm square is right. A recipe added later without one fails.
3. Likeness with the app as the proof script measures it, for all 16: near the old brick (0.86) for looks with a pattern; what cannot get there is said with its number.
4. The page's size in MB for a hall with four of them, before and after.

**Done when:** the table of 16 in the report, before and after · old looks unchanged.

## Report 0881c (25 Dec 2026)

**Done.** The 16 looks of 0820b have a size rule in `core/web3d_size.py`, read from their recipes. A new test
(`test_web3d_size_core.py`) reads every `RECIPES` of `blender/maker_looks*.py` and asks for a rule, or a line in
`NO_SIZE` saying why the 20 cm square is right (paint, galvanised, gutter, glass ×2, lamp glow, laminated timber).

**Likeness with the app** (correlation of the page's colour with Blender's bake at 1,200 spots, 1 = the same; web
machine, export texture 1024; walls measured on one wall). "Shuffle off" = the app's per-wall shade draw and
cloud noise set aside (diagnostic only), for spots inside the page picture's first repeat where marked *.

| Look | Before | After | Why not higher / check |
| --- | --- | --- | --- |
| Flat metal panels | -0.02 | 0.87 | |
| Three-shade panels | -0.06 | 0.13 | app shuffles shades per wall, the page has one picture for all walls; shuffle off 0.95 |
| Perforated panels | -0.04 | 0.78 | holes of 30 mm, a few pixels |
| Standing seam (wall) | -0.01 | 0.55 | very even (spread 0.02); shuffle off * 0.85 |
| Larch | -0.01 | 0.74 | weathering patches from the place in the room; shuffle off * 0.82 |
| Plaster | 0.04 | 0.96 | |
| Painted brick | 0.03 | 0.57 | paint flakes from the place in the room; shuffle off 0.95 |
| Cast concrete | 0.02 | 0.85 | |
| Painted lower half | 0.00 (flat) | 0.99 | |
| Whitewashed brick | -0.04 | 0.67 | as painted brick; shuffle off 0.93 |
| Roof tiles | 0.05 | 0.67 | soot patches from the place; shuffle off * 0.96 |
| Green roof | -0.01 | -0.02 | cushions are pure 3D noise of the place; shuffle off * 0.80; colour and spread match (0.370 / 0.366) |
| Solar panels | 0.04 | 0.26 | **not reached**: lines of 1.5 mm, thinner than a pixel on either side; cell and frame means agree |
| Industrial tiles | 0.04 | 0.98 | |
| Wood blocks | -0.01 | 0.95 | |
| Timber door | -0.02 | 0.87 | |

Yardstick, old looks: brick 0.86, concrete 0.98.

**Page size**, a 16 × 12 m hall with flat panels, painted brick, larch and perforated walls on industrial tiles
(default export settings): 0.92 MB before, 2.62 MB after.

**Old looks** unchanged: their rules were not touched; the byte-for-byte test passes.
**Tests:** `test_web3d_size.py` has a new real-bake test (failed on the old code). Full run 51770771992 green
(15.8 min). No new setting, function or panel: no guide, tour or PC-check lines. Not tried on the owner's PC.
**Left open:** for the noise-drawn looks to fall in the app's own places, the page would need one picture per wall
(more MB) – a lead's call. Model: Sonnet · Medium, right for it.

---

# 0881d – Paste keeps the own materials of every paint scheme

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – can start · **Branch:** the session's
**Area:** `blender/copy.py` (`_looks_of` and what calls it), tests. Other finished tasks add lines elsewhere in `copy.py`: keep to these functions. **Finding:** 10 (`app/p1_scheme_material.py`)

1. Paste into another project and Add model from project take the own materials of **every** scheme along, not only of the one that shows: colour, wear, rust, pictures.
2. A material of the same name that differs in the target project: as for the showing scheme today. Two pastes make no second copy.
3. A scheme's material that cannot come along is named in the message.

**Done when:** the proof's "Night" comes back with wear 0.8 and rust 0.9 · three schemes, two of them hidden, from a project of two models.
