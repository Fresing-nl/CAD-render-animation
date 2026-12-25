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

---

# 0881d – Paste keeps the own materials of every paint scheme

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – can start · **Branch:** the session's
**Area:** `blender/copy.py` (`_looks_of` and what calls it), tests. Other finished tasks add lines elsewhere in `copy.py`: keep to these functions. **Finding:** 10 (`app/p1_scheme_material.py`)

1. Paste into another project and Add model from project take the own materials of **every** scheme along, not only of the one that shows: colour, wear, rust, pictures.
2. A material of the same name that differs in the target project: as for the showing scheme today. Two pastes make no second copy.
3. A scheme's material that cannot come along is named in the message.

**Done when:** the proof's "Night" comes back with wear 0.8 and rust 0.9 · three schemes, two of them hidden, from a project of two models.

## Report 0881d (worker, 25 Dec)

**Fixed.** Paste from another project and Add model from project take the own materials of every paint scheme. The
proof's "Night" comes back with wear 0.8 and rust 0.9 (it came back plain: 0 and 0).

**A second fault found and fixed:** a material made in Blender's shader editor was not brought at all, also not for the
scheme on screen. The project keeps it by name only, so the link to the other project and the Copy file left it out. It
now comes with its pictures, once (a second bring makes no second copy).

- `blender/copy.py`: `_looks_of` gathers the entries of every scheme; `_Linked.link_materials` links the shader-editor
  materials; `_say_lost` names what cannot come (material, scheme) in the message.
- `blender/clip_file.py` (outside the brief's area, needed for Paste): the Copy file now holds those materials.
- A material of the same key already here stays as it is, as before.
- A scheme's own material that is brought is added to the project also when this project's scheme of that name
  already had a look for the group (unused, not listed).
- Not looked at: groups that only painted faces use (their scheme looks were not brought before either).
- Guide: one sentence in 2 Structure. No tour stop or PC-check line (a fix, no new function).

**Tests** (web machine): 4 new in `tests/test_from_project.py` (three schemes, two hidden, a project of two models;
Add and Paste; same key here; material lost), 3 of them failed before. That file 27/27; with paste, copy, clips,
saved-field and stamp tests 176/176; guide tests 24/24.

**Runs:** 2 pushes: the first got a lane run only (its head was the merge of main, without `[full run]`), replaced by
the full run of `cd670ef`. In it two test pieces were stopped at
15 minutes, no test failing (piece 29 stuck in the checkout, piece 80 the known overfull one); those two re-run: green. Sonnet 5.6 (session's setting); right for this task. No subagents.
