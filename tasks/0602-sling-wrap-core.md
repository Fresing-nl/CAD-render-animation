# 0602 – Slings round a part W1: the core (wrap, hitch, ratings, texts)

**Who:** worker · **Status:** done (0.2.460, 11 Dec 2026) · **Branch:** `claude/zealous-johnson-43b9p2`
**Started by:** lead, 10 Dec 2026 (study 0504 picked 21:40 – picks table at the top of
`tasks/0504-study-slings-round-a-part.md`) · **Model:** Opus · effort High
**Area (only these):** new `fresing_render/core/lifting_wrap.py`; `core/lifting_set.py`, `core/lifting_gear.py`
(additive); new `tests/test_lifting_wrap.py`; `tests/test_lifting_set.py`. Pure Python, no Blender.
**Not:** `core/lifting_shapes.py` and every look (0603, runs beside you); anything in `blender/` (0604);
`core/lifting_hang.py` (the solver stays – a wrap end hands it legs as a lift point does).
**Running beside it (10 Dec 21:5x):** 0548 (fold "× 4", merging as 0.2.450 – the gear canvas, not your files); 0585c adds one class attribute line to every operator class – whoever merges second merges `main`; 0583d works in the CI files. **0603** runs beside you on `core/lifting_shapes.py` – no shared file. **0605** (own lifting gear, core) also
**adds** to `core/lifting_gear.py` beside you: keep your additions in their own block, whoever merges second merges `main`.

## Goal

A sling set's leg can end **round a part**: choke, basket or double wrap, with a round sling, a flat web sling (new) or a
chain. The core works out where the sling lies, the angles, the rating and the warnings – nothing is drawn yet.

## Background

- Read the report of `tasks/0504-study-slings-round-a-part.md` in full (sections 1–4, "The build tasks", "Open points")
  and the prototype `tasks/0504/` (`wrap.py`, `rig.py`, its 8 tests, `measure.py`). The prototype's method is the design:
  the slice of **that part only** round the clicked spot, the hull grown by the sling's loaded thickness, the choke
  point from the balance of three pulls (120° without friction), 2–3 rounds with the hang, a choke keeps its first place.
- **Owner's picks (10 Dec 21:40):** 1 end-node · 2 click-square · 3 button · 4 red-only · 5 tick-pads – read what each
  means on the page (`tasks/0504_page/index.html`) and in the report; picks 4 and 5 are yours (which problems are red,
  the ticked edge pads turning the amber line green).
- **Owner's note (same line): "slings must look real – endless round sling as a doubled loop, one end through the other
  at a choke, flattened on the part, web sling as a wide band with sewn eyes, fabric look".** The look is 0603's, but
  the core must carry what it needs (next section) and must reckon with the real shape: an endless round sling lies on
  the part as **two strands side by side, flattened** – its lay width and loaded thickness feed the hull's growth and
  the sharp-edge check (the prototype used one round tube).

## Do

1. `core/lifting_wrap.py` from the prototype, made proper (names, errors as texts, no prints). The end kind "round a
   part" in `lifting_set.py` (part, spot, plane turn, hitch, wraps, choke place, pads – the report's field list; new
   saved fields → `python3 tools/compat_fields.py --record`). Web slings (EN 1492-1) in `lifting_gear.py`, additive.
2. **The hand-over to 0603 and 0604 – fix it first, push it to `main` early** as `tasks/0602/WRAP-PATH.md` (`[skip ci]`)
   so 0603 builds against it: one plain result per wrap – the centre line as points, **the part's outward normal at each
   point on the part** (so a band or a flattened sling can lie flat on it), which stretch lies on the part and which
   runs free, the hitch, the number of wraps, the choke point and **which end passes through which** (an endless sling:
   one bight through the other; a web sling: the band through its own eye; a chain: the hook back on the chain), the
   sling's kind, lay width and loaded thickness, both ends' targets (hook, shackle, spreader hook). 0603 never imports
   your module in its tests – it reads this shape.
3. Sizes read **at the source** before they become numbers (say where each was read; a number not found at its source
   stays a named planning constant with a line in the report): a round sling's flat lay width and loaded thickness per
   WLL (the open point "half its drawn diameter"), the double-wrap rating (the unchecked "1.6 ×" – never quoted until
   read), "parallel" basket legs (5°), friction 0.25 / 0.15. Invented sizes in public ranges, no maker's catalogue copied.
4. Ratings and texts: the hitch's mode factor and the choke-angle share in `numbers` / `rate`; every problem text of the
   report's section 3; pick 4's reds; pick 5's pads. Never the word "safe".
5. Speed: keep the study's numbers (wrap 7–15 ms a sling, hang 15–140 ms a load on the test machine) – measure again
   and say where; only the clicked part is sliced, never the model (owner's rule, 1 Dec).

## Done when

- [ ] `WRAP-PATH.md` on `main` before the rest; 0603's lead line in TASKS.md says so
- [ ] the hand cases of the study's table pass (120° choke, tangents, capstan hold / slide, corners round / sharp /
      chamfer, the section only round the spot, a bend's axis, forces add up, a doubled round sling's lay width in the
      edge check), each check's text tested
- [ ] sources named for every size and factor, or the constant named as a planning number
- [ ] compat fields recorded; function entry / tour untouched (0604's)
- [ ] tests green on GitHub, merged with a version (CLAUDE.md 7), report filled in; TASKS.md: 0604's and 0505 O1's
      "after 0602" lifted

## Not in this task

Drawing, materials, the gear window, the click, the guide (0603 / 0604). A leaning or snugged-down choke's twist: carry
the lean angle in the result; drawing it is 0603's.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 10–11 Dec 2026 (branch `claude/zealous-johnson-43b9p2`).

**What changed:**
- **`core/lifting_wrap.py`** (new, plain Python + NumPy): the study's `wrap.py` + `rig.py` made proper. The axis at the
  spot (the faces near it, growing reach; a CAD axis given wins), the slice of **that part's mesh only** by the sling's
  plane (turnable), the loop round the spot + loops inside it → convex hull, its corners with radii (a round from a run
  of small turns, a chamfer = two sharp edges), the sling's middle line (hull grown by half the loaded thickness), choke
  (three pulls in balance – 120° without friction; put elsewhere it holds within the capstan bounds e^(±μα) or slides
  to where it does; both ways of passing the eye tried) and basket (tangent points), double wrap (one more full turn,
  a helix one lay width × 1.1 apart). `solve` hands the hang solver (`lifting_hang`, unchanged) one leg per choke /
  two per basket, rounds until the points move < 1 mm (2 rounds on every test load), a choke keeps its first place.
  `rate_wrap` = mode factor × choke-angle share × a chain's edge share, every text of the study's section 3, plus "runs
  over the end of the part" (the band's width checked by cutting the part again across it – an endless round sling is
  two strands side by side, so its band is twice a strand: a 2 t round sling 40 mm from a pipe's end runs 10 mm over,
  a 1 t web sling or one strand alone does not), "carries more than its rating in this hitch" (red) and "slack"
  (amber). Pick 4: `blocks()` = any red only. Pick 5: ticked pads turn the edge lines green ("Edge protection on the
  N edges …"). `spot_words` for a model update. `WrapPath` = the hand-over of `tasks/0602/WRAP-PATH.md`
  (`data()` / `from_data()` round trip through JSON). Never the word "safe" (a test reads the whole module).
- **`core/lifting_set.py`** (additive): kinds `web_sling` and `round_part` known (`KNOWN`, `SLINGS`, `END_KINDS`,
  titles), `round_part`'s refusals in plain words ("pick the spot on the part", no wire rope round a part yet, no chain
  in a basket, hitch / wraps / turn / pads / spot readable, nothing below an end, a sling right above it), web sling
  numbers, `rate(..., hitch={end id: factor})` (the wrap's factors; without them the hitch's own mode factor, choke 0.8 /
  basket 2.0), `hitch_factor`, `round_part_set` (a hook + 1–2 slings round a part, for 0604's tests and template).
  **The two kinds are kept out of `KINDS` and `LEGS` on purpose:** the gear window's canvas, pictures and strip tests
  (`test_gear_pictures`, `test_gear_layout`, `test_gear_nodes`) require a picture / a card for every kind in `KINDS` –
  files of 0603 / 0604, not mine. **0604 folds `LATER` into `KINDS` / `LEGS`** when it draws them.
- **`core/lifting_gear.py`** (additive, own block at the end): web slings (`WEB_SLINGS` 1–10 t, width 30 mm a tonne,
  6 mm thick, eye `max(0.25 m, 4 × width)`, colours as EN 1492 / round slings), `MODES_WEB`, `round_sling_lay(wll)`
  (one strand's flat width + loaded thickness, lay width = 2 strands), `web_sling_sizes`, `web_catalogue_data()`
  (samples for 0604's library; not wired into `catalogue()` yet).
- No new saved field (`tools/compat_fields.py`: OK – the end's choices live in the set's JSON, as a lift point's do).
  Function entry, tour, PC check untouched (0604's).

**Sources** (the standards are sold and were not read; makers' pages were read through web search snippets – their own
sites were blocked from the test machine; one research subagent did the searching):
- mode factors choke 0.8, basket 2.0 / 1.4 / 1.0: EN 1492-1/-2, EN 13414-1, EN 818-4 as LEEA COPSULE 18.5.6 prints them;
- "parallel" basket legs ≤ 5°: OSHA 29 CFR 1910.184(b) ("five degrees or less from the vertical"); one EN round-sling
  sheet starts its 1.4 band at 7° – the stricter 5° kept;
- choke-angle shares 1.0 / 0.87 / 0.74 / 0.62 / 0.49 (ASME B30.9): Amertech, ZIPS, OSHA / WAC 296-155 (Certex prints
  another table for round slings – 0.93 at 105–120° – not used);
- double wrap: **no other factor** – Giorinastri (EN 1492 names none), Unirope ("the same reduction factors as a standard
  choker"); the study's unchecked "1.6 ×" is not used;
- sharp edge for a textile sling = radius < loaded thickness: SpanSet, CMCO, Dolezych BA-103EN; a chamfer is no round:
  Lift-All; chain over an edge 1.0 / 0.7 / 0.5 (EN 818-6 as makers print it);
- round sling contact width × thickness under load: SpanSet's round sling sheet (1 t 45 × 6, 2 t 48 × 7, 3 t 60 × 8,
  5 t 75 × 10, 10 t 99 × 15 mm) – the table uses invented values in that range (`ROUND_LAY`);
- web sling ~30 mm per tonne (Certex, Mennens), 6 mm duplex thickness and eyes 250 mm on a 60 mm band (Arco,
  Dolezych); black stripes are not part of EN 1492 (Mennens);
- friction chain on steel μ 0.15: SpanSet's load-securing chapter (steel on steel 0.1–0.2).

**Planning numbers** (named constants, not found at a source): textile μ 0.25 (`MU`); round-sling thickness at 4 / 6 /
8 t (between the read rows); lean limits 20° choke / 5° basket (`LEAN_CHOKE`, `LEAN_BASKET`, the study's); the double
wrap's second turn 1.1 lay widths beside the first (`DOUBLE_GAP`); "an endless round sling lies as two strands side by
side" is the owner's note – no maker states it; the web eye `max(0.25 m, 4 × width)`.

**Tested and measured** (Claude Code web machine, Intel Xeon @ 2.30 GHz, 4 cores; the study's invented pipe Ø610,
box beam 400 × 300, pipe spool Ø406 with a bend, made in the test file from numbers):
- `tests/test_lifting_wrap.py` (36 tests): 120° choke at μ 0 / 0.15 / 0.3; a choke put at 45° holds with μ 0.25
  (angle 56°, k inside the capstan bounds) and slides 45° with μ 0; on the hung pipe the held choke turns the pipe 45°
  (a round part rolls till the choke lies on top), without friction it slides back and says so; basket tangents
  (wrap angle 180 + 2·asin(R/D), legs square to the radius); corners: pipe one round of 305 mm, box four sharp, a 10 mm
  chamfer eight sharp, a 50 mm rounded corner read as 53 mm; the section only round the spot (a second pipe 0.8 m
  beside it in the same mesh); the spool's axis along the run and along the leg after the bend; the legs' vertical pull =
  m·g within 1 % (choke, basket, two chokes on the spool, two web slings on the beam); the doubled round sling's lay
  width at the pipe's end (10 mm over; a 30 mm web sling and a single strand not); every check text word for word, pads
  green, red only blocks; too short / overloaded / spot off the part in plain words; the WrapPath's fields per
  WRAP-PATH.md (points on the part at hull + t/2, outward normals, sides along the axis, stretches, tops' indices, the
  choke's eye / through indices and `passes` per kind, the double wrap's helix one lay width × 1.1 apart, JSON round trip);
  a set read with `wrap_ends` / `end_of` / `sling_of` and rated with `rate(hitch=Result.factors())`.
- `tests/test_lifting_set.py` (4 new): the kinds known but not in `KINDS` / `LEGS`, `round_part_set` for all three
  slings (JSON round trip, ends, `ends_of`, problems, picked points count lift points only, rate choke 0.8 / basket 2.0
  / given factor, mass), web sling numbers, every refusal text.
- Locally: these two + the gear canvas / pictures / layout / snap / rigging / library / shapes tests – 376 passed.
- **Speed** (same machine): slice + hull + middle line **8–9 ms** a sling (pipe 7.9, beam 2.0, spool 8.6), the wrap
  **3.7–3.9 ms** a sling a round; a whole load hung with its wraps (2 rounds): pipe one choke 22 ms, beam two chokes
  29 ms, spool two chokes 85 ms (most of it the hang solver) – inside the study's 7–15 ms a sling and 15–140 ms a load.
  Only the clicked part's mesh is sliced.

**Runs:** 3 – a lane run (48647002200) superseded by the finished branch's `[full run]` 48649609412: green at the first try (89 min, GitHub's queue was long); after the claim the merge of `main` had one conflict in `core/lifting_gear.py` (0605's own-gear block and 0602's web-sling block both appended at the end – kept both), so the version push 8c29a038 ran full: 48711026960 green (32 min). A last merge of `main` brought only task files (no run).

**Subagents:** one general-purpose research agent read the sources (web search; the makers' and LEEA pages themselves
could not be fetched); the code and the tests are the worker's own.

**Open points / follow-up tasks:**
- **0604:** fold `LS.LATER` into `KINDS` (and `web_sling` into `LEGS`) with its card, picture and node; wire
  `web_catalogue_data()` into the library catalogue; hand the app's CAD round-face axis to `End.axis` where known.
- A round part held in a choke away from its natural place rolls in the hang (the choke comes back on top): right for a
  pipe; the amber choke-angle line only shows when something keeps the part from rolling (a spreader on several slings
  at different places). Worth a look in the app (0604).
- The textile friction 0.25 and the thickness rows between 3 and 10 t are planning numbers (above).
