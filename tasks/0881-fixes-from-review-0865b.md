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

### Report – 0881a

**Status:** done. Sonnet · Medium, right for this. No subagents. One `[full run]` (51764166716):
one job ("real app r63") hung while fetching the repository and stopped at 15 minutes, its re-run was green.

- **Changed:** the window (One part again, Split into its bodies) now looks at the model and all its copies, as the button does.
  With more than one model every loss names it ("Swing 0 (ARM in TEST.BODIES)"). "Nothing of your work is lost" only when true for
  all. The message after OK names the same things, as a warning. Guide: one sentence.
- **Checked** (web machine): both proof scripts now name the joint and the group, pressed on either model. Tests: joint, material
  group, hidden, pose on the original / the copy / both, pressed on either; paint, logos and labels of every copy come back;
  Split names a copy's milling workpiece before and after. These fail without the change. In the real Blender one Ctrl+Z brought
  the split back on both models.
- **Open:** nothing.

---

# 0881b – Describe the looks: refusals, exact names, steel, "cover", "but also"

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** the session's
**Area:** `core/look_words.py`, its tests, the guide's section. **Findings:** 7, 12, 13, 14, 17 (`app/w1_words.py`, `w2_when.py`, `w3_exact_name.py`, `again_words.py`)

1. **"Don't paint the boom, pedestal and hook red"** paints none of the three. The same in Dutch and German; "verf … niet groen" goes on working.
2. **An exact part or group name wins alone:** "skid yellow" paints the skid only, also for hatch and hood. No exact name there: as today.
3. **"Paint the steel frame"** does not give bare steel: "steel" beside a part's name says which part. "steel frame, red" is a red frame. "Frame in bare steel" still gives bare steel.
4. **"Cover the boom in yellow"** paints the boom; "boom cover yellow" the cover. "Frame and window grey" paints both; "RAL 7040 window grey" stays the colour. "Grey base coat" paints no part called BASE.
5. **"But also", "maar ook", "aber auch"** add; "but not", "except" and their Dutch and German words leave out.
6. What stays unsure is asked in the list, never painted silently.

**Done when:** every sentence of the four proof scripts gives what it says, in EN / NL / DE where it exists · the sentences of 0785, 0835g and 0852k's tests give the same as before, any change named in the report.

### Report – 0881b (25 Dec 2026, Opus · Medium)

**Result.** Of the 97 sentences of `w1_words.py` 84 now paint exactly what the review meant (36 before), 1 differs without a word
(11 before), 12 differ and the list says why (50 before). `w2`, `w3` and `again_words`: every sentence as the brief asks, except that
"frame" also takes the boom and pedestal (below). All 97 are now a test (`tests/data/look_sentences_0881b.json`).

**What was wrong and is mended** (`core/look_words.py`): a refusal goes for its whole list, EN / NL / DE · a part's or
sub-assembly's whole name is taken alone, also skid, hatch, hood · "steel" before a part says which part · "cover the …" is a
verb · "window grey" is a window when the model has one and nothing says it is the colour · a base coat is no BASE · "but also" adds.
Beyond the five rows, from the same proof: "frame, boom and covers RAL 5010", "nothing but", "from yellow to blue", "wheel 1 and 2",
"hook of the boom" (no longer the boom too), "covers RAL 5010 and hook black" (the hook was blue).

**The 13 that differ from what the review meant**
- 9 with "frame": BOOM and PEDESTAL go along, because 0785's own tests want that. The list now says "taken for their kind: BOOM,
  PEDESTAL". **Question for the owner:** should "frame" leave a part called BOOM alone? One rule to change, and 0785's test with it.
- "frame 5010, boom 1003": the same; the numbers are read as RAL and the list says so.
- "cab white", "engine black": CAB DOOR and ENGINE HATCH are painted, "no part is called just cab: taken as CAB DOOR".
- "grey-blue boom": RAL 5008, whose name is "Grey blue". Left so; the only one without a remark.

**The older sentences** (0785, 0835g, 0852k): all their tests pass unchanged. Run on models they were not written for, they differ in
two ways: "pin of cylinder" / "cover of the boom" without such a part no longer takes the cylinder / boom too; and "door" and "hook" are
now understood in Dutch and German. "Covers" leaves doors alone when the model has real covers.

**Asked, not painted:** "leave the boom, pedestal and hook red", "don't paint the boom, the covers, hook red". "Don't paint the gratings,
hook red" paints the hook and says "a wish of its own, not left out".

**Found on the way:** 50 unknown words without a comma made the reader search for over 25 s (before this task too); now 0.02 s. The
reader is a little slower on a big model: 25,000 parts, three looks, best of five on the web machine 3.5 s against 2.8 s of processor time.

**Tests:** `tests/test_look_words.py` 335 (188 new), the guide's 24. One `[full run]`, 51765147529: green but for piece 13,
whose download of the repository hung on GitHub until its 15 minutes were over (no test had started); that job alone was run again. No subagent. **Model and effort:** right.
**Open:** the question above; the 0.7 s (the parts of a piece are looked up twice, for `refused` in `plan`; only needed when `doubt` is set); "yellow boom, frame, red covers" and the like stay asked.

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
