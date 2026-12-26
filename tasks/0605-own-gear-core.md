# 0605 – Your own lifting gear O1: the core (finder, checks, item format)

**Who:** worker · **Status:** running (10 Dec) · **Branch:** `claude/nifty-gates-ratmxy` (the web session's branch)
**Started by:** lead, 10 Dec 2026 (study 0505 picked 21:46 – picks table at the top of
`tasks/0505-study-own-lifting-gear.md`) · **Model:** Opus · effort High
**Area (only these):** new `fresing_render/core/lifting_own.py`; `core/lifting_gear.py` and `core/lifting_library.py`
(additive); new `tests/test_lifting_own.py` + an independent test file; new `tools/make_test_gear.py` →
`tests/data/test_gear_*.step` + the `fresing_render/data/` copies. Pure Python, no Blender.
**Not:** any window, button, marker or `props.py` (0606); the rigging's drawing and the set graph's lookup (0607); the
importer (0608 reads the real hole size).
**Running beside it (10 Dec 21:5x):** **0602** (slings round a part, core) also **adds** to `core/lifting_gear.py`
(web slings) – both only add; keep your additions in their own block, whoever merges second merges `main`. 0603 works in
`core/lifting_shapes.py` (not yours). 0585c adds one line per operator class (not your files).

## Goal

The app can take a user's own spreader, lifting frame, yoke or special tool from a model: find where it hangs and where
loads hang from it, check it in plain words and keep it as an item – the core under the "Make lifting gear" window.

## Background

- Read the report of `tasks/0505-study-own-lifting-gear.md` in full (sections 1–4, Open points, Build tasks) and the
  prototype `tasks/0505/` (`proto_gear.py`: `propose`, `guess_kind`, `checks`; `numbers.json`). The prototype is the design.
- **Owner's picks (10 Dec 21:46):** `0505 pick: 1 both · 2 proposed · 3 use-once · 4 four · 5 model-or-plate` – yours: 2 (points proposed and ticked), 4 (four kinds: spreader / lifting
  beam, lifting frame, yoke, special tool), 5 (mass from the model, a typed plate mass wins and is marked "from the plate").
- **Owner's note:** "the default of pick 3 can be changed in Settings; window must fit a 1080p screen (steps fold); WLL per hole position and a top sling angle limit for adjustable spreaders; read the real hole size so the shackle fit is checked, soon after; my check = one of my own gear models on my PC". For this task that means:
  1. **A WLL per hole position and a top sling angle limit** (adjustable spreaders – new, not in the study): an item
     may carry several **positions** (which bottom points are used together, e.g. a beam's hole pairs at 2 / 3 / 4 m,
     each with its own WLL) and **the smallest allowed angle of the top slings to the level** (or the largest to the
     plumb – read at the source how makers' plates state it and use that; say where you read it). One position and no
     limit = today's simple item. Checks in plain words: the position in use decides the WLL; top slings flatter than
     the limit = red. Never a guessed number: empty until typed. Additive 1.1 fields beside `top_spare` /
     `bottom_wll`; an older app reads the item's one WLL (the lowest of its positions – say so in the report).
  2. **The real hole size** comes with 0608 (importer). Carry an optional bore per point now (empty until 0608 fills
     it) and write the check's words ("the Ø… shackle pin does not fit the Ø… hole") behind it, tested with a typed bore.
  3. **Names will not help on real gear** (the lead's remark on the page: the three test models are tidily named).
     `make_test_gear.py` therefore also makes **badly named and awkward** items: a frame welded as one part with CAD
     default names ("Part1", "Body3"), eyes that are holes in a plate with no own part, a beam with six hole positions,
     a hollow section modelled solid, a hook named in none of the listed words. Report found / missed / wrong per
     model – honestly; a miss must end as a grey row or one click, never a wrong ticked point.
- The study's gaps for later tasks (boxes instead of the model, built-ins only in the set graph) are 0607's.

## Do

1. `core/lifting_own.py` from the prototype made proper: the finder, the kind guess, the checks of section 2 (each
   with its words and level), the item data, the project-copy format of section 3 ("Use once") – as plain data, the
   Blender side writes it in 0606.
2. `core/lifting_gear.py`: kind `lifting_tool` with `rigging.tool`; `core/lifting_library.py`: format 1.1 (only
   additions: `top_spare`, `bottom_wll`, positions, the sling-angle limit, `mass_from`, `revision`); a 1.0 item reads
   unchanged, a 1.1 item read by today's code stays usable (test both ways).
3. The hand-over for 0606 / 0607 as `tasks/0605/OWN-GEAR-API.md` on `main` early (`[skip ci]`): the calls and the data
   they return.
4. Speed: the study's numbers again on the stress-sized case (finding points ≤ 0.002 s on the test models) – only the
   item's own parts are read (owner's rule, 1 Dec).

## Done when

- [x] the study's three models + the awkward ones: the table found / missed / wrong in the report; no wrong ticked point
- [x] every check's words tested; red refuses, amber says; positions and the sling-angle limit tested; never "safe"
- [x] library 1.0 ↔ 1.1 both ways; compat fields recorded if a saved project field is new
- [x] `OWN-GEAR-API.md` on `main`; an independent test file by a helper that did not write the code
- [x] tests green on GitHub, merged with a version (CLAUDE.md 7), report filled in; TASKS.md: 0606 "after 0605" lifted

## Not in this task

The window, Settings, the guide, the tour (0606). Upending tools and clamps with seats (later, after tandem lifts).

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker (Claude Code on the web, branch `claude/nifty-gates-ratmxy`), 10–11 Dec 2026. Released as **0.2.455**.

**What changed:**

- **New `core/lifting_own.py`** (plain Python + NumPy; the hand-over is `tasks/0605/OWN-GEAR-API.md`):
  - **The finder** reads only the item's own parts and works **per round face, not per part name** (the importer's
    `fr_axis_faces` give each round face's triangles, so a hole's real Ø, the plate's thickness, whether it is hollow
    and how far round it goes are measured from the mesh). A **hole** = hollow, a whole circle, level axis, Ø 12–300 mm,
    no longer than 3 × its Ø; top quarter of the item = top point, bottom quarter = bottom point, in between a grey row.
    Three or more equal holes of one plate not on one line = a **bolt pattern** (one grey row, never ticked). A **hook /
    bow** = a round bar bent about a level axis (open at the top and low = bottom point; over the top and high = top
    point). Names (English / Dutch / German) only add "and its name". A yoke's other top holes are **spares**; four or
    more equal bottom holes in a level row are **positions** (pairs equally far from the middle). Parts without a
    mesh are read from their axes only, as the study's prototype did.
  - **Never ticked, a grey row with its reason instead** (each was a wrong ticked point the independent tester found):
    a blind hole, a hole another part closes, a hole with a bolt or a hinge pin in it (a part named like a shackle
    leaves it a lift point), the bore of a sleeve or bush, a hole longer than 1.5 × its Ø, a carrying handle beside
    the item's real bow, anything of a part that has neither mesh nor size.
  - **A model drawn Y up** is recognised (`guess_up`: the reading with more ticked points). The item keeps its points
    in the model's own coordinates and remembers which way is up; its checks, its kind, its file and the mesh a
    project keeps all stand z up.
  - **Kind guess** (spreader / frame / yoke / special tool), **mass and centre of gravity** from the model (the plate's
    mass wins), **checks** in plain words with a level each (21 while the item is made, 5 in a plan, 2 for a shackle in
    a hole), the **item as a library file** (`item_data`, `read`) and the **project's copy** for "Use once" as plain
    data (`project_copy`, `read_copy`, `newer_in_library`, `merged_mesh`).
- **Owner's note a – a WLL per hole position + a top sling angle limit.** `positions` (which bottom points are used
  together, each with its own WLL and, when the plate gives one, its own limit); one position and no limit = today's
  simple item. **Nothing is guessed:** every WLL and the limit are empty until typed, and the item cannot be saved
  without its WLL(s). A point's own WLL is checked in a plan too ("4.5 t hangs from 'LUG 1' …: over that point's own
  WLL (4 t)"). **An older app reads the item's one WLL = the lowest of its positions**, its bottom points = the
  position in use. **The sling angle limit is kept as the largest angle of a top sling to the plumb** ("sling to
  vertical … or less"), with a helper for plates that give it from the level ("base to sling … or more"). **Where I
  read it:** Modulift's spreader-beam user instructions, as quoted in web search results (UK edition: "'Sling to
  Vertical' angle, ß, 45 degrees or less"; US edition: "'Base to Sling' angle, α, 45 degrees or more"). **I could not
  open the PDFs themselves** from this session (their sites are outside the session's network) – please check the
  wording on one real plate before 0606 puts the field on screen. The app's own sling checks already use the angle to
  the plumb (`lifting_set.MAX_BETA`).
- **Owner's note b – a bore per point.** Each point keeps its hole's Ø and plate thickness (mm in the file);
  `shackle_fit` says "The Ø70 mm shackle pin does not fit the Ø64 mm hole of 'ANSCHLAGLASCHE 1'." **The bore is already
  filled today**, measured from the hole's own face – it does not wait for 0608 (see open points).
- **`core/lifting_library.py`** (own block at the end + one line each in `validate` and `version_for`): format 1.1
  additions for spreader / frame / lifting tool – `mass_from`, `revision`; `rigging.tool`, `top_spare`, per-point
  `…_wll` / `…_bore` / `…_plate` / names, `positions`, `position`, `top_sling_angle_max` – each checked with a
  plain-word refusal. A file with none of them stays 1.0.
- **`core/lifting_gear.py`** (own block at the end + two lines in `gear_of`, new optional `Gear` fields): `gear_of`
  reads the additions and takes a `lifting_tool` that says what tool it is; `own_limits`. `KINDS` is unchanged, so
  today's panels and lists show nothing new.
- **`tools/make_test_gear.py`** → 7 models `tests/data/test_gear_<name>.step` (1.2 MB together, byte copies in
  `fresing_render/data/`): the study's three (H-frame, yoke, beam) and four awkward ones – **welded** (one part
  "Part1" + "Body3", eyes are holes in plates), **adjust** (one part, six hole positions), **hollow** (a Ø219 tube
  drawn solid, German names with ü, two bolt flanges), **oddhooks** (a bow "BEUGEL", hooks "LASTAUFNAHME" and
  "Component7", a handle).
- **No saved project field is new** (the project's copy is plain data that 0606 stores): `fields.json` unchanged.
  Nothing the owner can see yet: no PC-check line, tour stop, guide or function-list entry (0606).

**Tested and measured** (4-core web machine; the test models read by the importer, Draft facets as "Pick a STEP" does):

| Model | Real lift points | Found + ticked | Missed | Wrong ticked | Grey rows | Kind | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hframe (tidy) | 1 top, 4 hooks | 5 | 0 | 0 | 0 | frame ✓ | hooks named HOOK / HIJSHAAK / HAKEN; two Ø40 holes through a beam left alone (200 mm long = a bore, no row) |
| yoke (tidy) | 1 top, 2 lugs | 3 | 0 | 0 | 0 (+2 spares) | yoke ✓ | the middle one of three top holes ticked (over the CoG), the other two kept as spares |
| beam (tidy) | 1 top, 2 lugs | 3 | 0 | 0 | 0 | spreader ✓ | bores Ø76 / Ø60 read (the importer's axis says Ø240) |
| welded ("Part1") | 4 top, 4 bottom | 8 | 0 | 0 | 0 | frame ✓ | named "Top 1…4", "A…D"; two Ø30 drain holes left alone |
| adjust (six holes) | 2 top, 6 bottom | 8 | 0 | 0 | 0 | spreader ✓ | positions "4 m" / "3 m" / "2 m" proposed = the truth |
| hollow (tube drawn solid) | 2 top, 2 bottom | 4 | 0 | 0 | 3 | spreader ✓ | 16 flange bolt holes = ONE grey row "a bolted joint"; the two flanges' own Ø219 openings are grey rows at mid height (harmless, could be dropped); mass from the model 1,279 kg, really 314 kg → the plate's mass wins, said in a note |
| oddhooks (odd names) | 1 bow, 2 hooks | 3 | 0 | 0 | 0 | spreader ✓ | found by shape alone ("a hook: a bowl of Ø56 mm bar, open at the top"); the handle not offered |

**31 of 31 real points found, none missed, none wrong**, within 0.05 mm (also at Normal facets, and with the models
turned, moved, mirrored, scaled and drawn Y up).

**The independent tester's own decoy models** (made by a helper that did not write the code; they are built inside
its test file, not shipped):

| Decoy | Before its report | Now |
| --- | --- | --- |
| an upright carrying handle (Ø20 bar) beside the real bow (Ø44) | **ticked** as a 2nd top point | not ticked ("a much thinner bar … a handle?") |
| two Ø14 bolt holes of a cover plate, M12 bolts in them | **ticked** as bottom points | grey rows ("'ISO 4017 M12x30 1' sits in it: a bolt or a hinge pin") |
| two blind M20 holes, 40 deep, in a solid block | **ticked** | grey rows ("a blind hole: it does not go through") |
| the bore of a pipe sleeve Ø60 × 10, 100 long | **ticked** | grey row ("the bore of a sleeve or bush") |
| a solid pin of a part that is mirrored and a little squeezed | **ticked** as a hole | not seen as a hole |
| the H-frame's hooks as parts without mesh and without size | **ticked** 1.2 m off | grey rows |
| the welded frame drawn Y up, read as Z up | **two bottom lugs ticked as top points** | read as Y up, all 8 right |

**Honest limits.** These are seven invented models and seven invented decoys – I expect misses on real gear (a hook
forged with a flat-sided bowl, a slotted hole, an eye that is a bent plate, a model tilted more than 15°, a model whose
up is neither Z nor Y). A miss ends as a grey row or one click (`picked`), and what is unsure is not ticked. A **wrong
ticked point is still possible** where a free, through, plate-like hole that is no lift point sits in the top or
bottom quarter of the item (a tie-down or transport hole, a hole for a hinge pin drawn without its pin), or where a
handle is the item's only bow. The window (0606) must show the ticked points clearly before Use once. A real lifting
eye made of a thick-walled tube, a hole with an unnamed pin in it, or a plate thicker than 1.5 × its hole now needs
one click (grey row) – the price of the rules above.

- **Speed** (best of several runs, Draft facets): finding the points **1.4–3.6 ms** per model (beam 1.4, oddhooks
  1.9, yoke 2.0, adjust 2.4, hframe 2.5, welded 3.2, hollow 3.6); at Normal facets 1.7–6.5 ms. Before the independent
  check it was 0.6–2.2 ms: looking whether each hole goes through and whether something sits in it costs about 1 ms
  per model. The study's ≤ 2 ms was for reading the axes only. Mass + centre of gravity 2–21 ms, everything the
  window shows (`make`) 4–24 ms. **Only the item's own parts are read**, so the size of the project does not matter.
  Stress-sized item: 200 H-frames as ONE item (1,600 parts, 1.35 M triangles) **0.15 s** to find its 1,000 points
  (equal meshes are measured once; 0.65 s when every mesh is its own), mass + CoG 0.035 s; 1,000 H-frames (8,000
  parts) 1.1 s.
- **Tests:** `tests/test_lifting_own.py` – 103 tests, 4–5 s: the table above as tests, bores, names, spares,
  positions, nothing guessed, turned / Y-up / mesh-less / empty input, mass (within 1.5 % of the CAD's), every check
  id's level and words, red refuses (`item_data` raises) and amber allows, positions' WLLs, the angle limit (at the
  limit passes, a position's own limit first), the shackle fit with a measured and a typed bore, **no sentence with
  "safe"**, library 1.0 → unchanged (still written as 1.0, no notes; every built-in unchanged), 1.1 → library → back
  for all seven, 1.1 stripped to what an older app reads (valid, lowest WLL, position in use), 21 broken 1.1 files
  refused in plain words, the project's copy and its damaged forms, the merged mesh, speed; and after the independent
  check: free / blind / closed holes, a bolt against a shackle in a hole, a sleeve against a boss, a long bore, an
  item from a Y-up model, a point's own WLL in a plan, a ticked point in no position.
- **`tests/test_lifting_own_independent.py` – 222 tests, 12 s, written from the brief and the hand-over by a helper
  that did not write the code.** At its first run **41 failed: 23 real faults**, all fixed, none of its tests
  weakened. Beside the seven wrong ticks above: an item from a Y-up model could not be saved (its checks read z as
  up); a position without its own WLL changed its WLL through the file (10 t came back as 8 t); a point's own WLL was
  read in the wrong unit from a file in kg (4,000 kg as 4,000 t); a ticked point in no position was dropped without a
  word; `item_data` could hand out data the library refuses; sling angles as a NumPy array stopped the check, and one
  angle that is not a number hid a sling far too flat; rounded words said the same number for both sides ("stand 45°
  … at most 45°"); eight ways to a traceback instead of plain words (broken point lists, a whole number too large
  for a float, a damaged copy); the "numbers" hash changed at a mere rename; a grey row's name depended on the order
  of the parts; no note said the mass came from the plate when it was close to the model's.
- The 28 existing test files that name the library, the gear module or this one: 1,388 passed locally (4.4 min).
- **An older app, checked by hand by the tester** on the tree before this task: it reads a 1.1 item with one note
  ("Fields this version does not know … mass_from, revision"), a spreader with the lowest WLL of its positions, and a
  yoke as "not rigging gear".

**Runs and helpers:**

- **GitHub runs: 3 that tested** – one `[full run]` (green after re-running ONE piece: the real-app test "Make a
  crane…" failed its time box, a timer step of 1.55 s where 1.5 s is allowed, on a busy machine; nothing of this
  task), one run of the merge with `main` (it ran full, 17 min: `main` had brought shared files; green), and `main`'s
  reuse run that published **0.2.455**. An earlier lane run was still waiting for a machine after 40 minutes and was
  replaced by the full run. The full run itself took 2 h (GitHub handed out machines slowly that evening), and the
  wait for the version claim another 2 h 15 min (0600's claim ran out, then three tasks took the slot seconds before
  this one – the claim tool was then polled every few seconds).
- **Helpers:** (1) a web-fetch helper for the makers' instructions – could not open the PDFs (see above); (2) **the
  independent tester** (its own worktree, never saw the code's author's tests first): wrote
  `tests/test_lifting_own_independent.py` and the fault list. All fixes were made by the worker afterwards; no helper
  wrote app code.

**Open points / follow-up tasks:**

- **For the owner: check the sling-angle wording on one real plate** (the limit is stored as the angle to the plumb;
  I read the makers' wording only as quoted in search results).
- **0606 (the window):** everything it calls is in `tasks/0605/OWN-GEAR-API.md` (on `main`). To note: grey rows that
  already know their side (`where` set) and say why; `item.up` for models drawn Y up; the WLL fields start empty; show
  the ticked points clearly before Use once – a free through hole that is no lift point can still be ticked.
- **0607 (use it):** `use_checks(..., shares=)` takes the real load per bottom point; without it the load is taken as
  hanging evenly. A yoke / special tool is library kind `lifting_tool` with `rigging.tool`; `LG.KINDS` is unchanged,
  so no list shows it until 0607 asks for it. An older app lists such an item but does not offer it as rigging, and
  says one note about the two new fields.
- **0608 (importer radius) is smaller than planned for this lane:** the bore is already measured from the hole's own
  face, so the shackle fit works today. What 0608 still fixes: the hover text and the mesh-less reading ("Hole Ø240").
- **Finder limits, not fixed:** a handle that is the item's ONLY bow is ticked (Ø ≥ 16 mm bar); a model tilted more
  than 15° finds nothing; parts read without a mesh tick all three top holes of a yoke (no centre of gravity); part
  names read with a wrong code page are matched right but shown as they are ("EndstÃ¼ck 1").
- **An old fault outside this task's block:** `lifting_library._num` stops with an OverflowError on a whole number
  too large for a float in the OLD fields `wll` / `mass` (hand-damaged JSON only). The new fields are guarded; a
  one-line fix in `_num` would close it.
- `core/lifting_gear.py`: 0602 also adds to it – this task's additions are one block at the end plus two lines in
  `gear_of`; 0602 merges `main`.
- The progress note `claude/render-app-progress.md` cannot be reached from a web session: the lead adds the entry.
- Nothing left on GitHub to delete (the helper's worktree branch was local only).

