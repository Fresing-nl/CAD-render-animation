# 0534 – Assembly instructions: a picture per step + a PDF with each step's part list

**Started by:** lead, 11 Dec 2026 (user tests M7, picked 4 Dec ★; prep P0534 `tasks/0534_prep/` – DESIGN, `img/`, `steps.json`; prototype on `prep/0534-assembly-instructions`)

## Lead's review (11 Dec 2026) – read first

**The owner's answers (11 Dec 22:5x, DESIGN.md §7 – all ★):**
- **Q1 where the steps come from:** a **Realistic take-apart** exploded view, played backwards (its order is edited in
  the Exploded views window). Other kinds are offered only once turned into a Realistic view. An Assembly-sequence
  animation step as a second source: later, if asked.
- **Q2 a whole machine:** **one PDF per sub-assembly view; refuse above ~300 pieces** with a plain line.
- **Q3 what a step shows:** earlier parts in their own look, the step's new parts at a short distance with trail lines.
- **Q4 the pictures' look:** the project's own look and light.
- **Q5 item numbers:** **yes** – balloons with leader lines on the pictures, the same numbers in the list.
- **Q6 Client view:** a locked Client view may make the PDF (it only reads the project), like the parts list.
- **Q7 step texts:** later (stored text per step = saved data after the baseline).

**The stale waits are lifted:** 0480e (.444), 0480h (.448) and 0480j (.449) have merged; no running task is in
`queue.py` / `queue_runner.py`. **Can start now.**

**Running beside it (11 Dec 22:4x):** `blender/lock.py` – **0647** (queued); `blender/props.py` – **0604a, 0627b,
0637**. Different functions; whoever merges second merges `main`. With 0585c a new operator declares
`fr_client_view` on its class instead of a `lock.ALLOWED` line.

**For every piece (lead, 11 Dec):**
- **Wave 0 is in** (0585c .451, 0585d3 .452, 0585e .454, 0585d1 .468; 0585d2 queued 11 Dec 22:04): a tour stop goes
  in its own `blender/tour_sets/<set>.py`; a PC-check line in `pccheck/lines/<area>.py`; function entries in
  `core/functions/<family>.py` once 0585d2 has merged (before that in `core/functions.py`); classes by a `CLASSES` tuple
  (`blender/registry.py` finds the module); a new operator declares `fr_client_view` / `fr_form` on its class (0585c)
  instead of a line in `lock.ALLOWED` / `form_window.WINDOWS`. Where the draft below names `tour.py`,
  `pccheck/checks.py`, `core/functions.py`, `__init__.py`'s module chain or `lock.ALLOWED`, read it as these.
- **Re-check every name on `main` at the start:** the prep read 0.2.448 – 0.2.450; .451 – .468 have merged since.
- **The prep branch** is read with `git show origin/<prep branch>:<file>` – take what the draft names; never merge it.
- **CI (11 Dec, task 0653):** GitHub runs about 90–95 jobs at once (not Enterprise's 500); a full run is ~129 jobs and
  waits behind the others. Work with lane runs; push `[full run]` once, when the work is done.
- **The claim:** `git fetch origin && git merge origin/main` first (so you run the newest `tools/ci_status.py`), then
  `python3 tools/ci_status.py --claim --when-free` – never `--claim` alone (0584b's queue; on 11 Dec a branch older than
  0584b claimed past the queue with its old copy of the tool).
- **Saved data:** before the baseline only new fields under new names, enum items at the end with explicit numbers;
  refresh `tests/data/compat/fields.json` after merging `main` (others add fields too).

---

*Below: the prep's brief, checked by the lead. Where it differs from the review above, the review wins.*

**Who:** worker · **Status:** open · **Branch:** `task/0534-assembly-instructions`
**Model:** Opus · effort Medium · **Area:** new `core/instructions.py`, `core/instructions_sheet.py`,
`blender/instructions.py`, `blender/ops_instructions.py`; additions to `queue.py`, `queue_runner.py`, `props.py`,
`ui_top.py`, `lock.py`, `core/compat.py`, `core/functions.py`, `tour.py`, `pccheck/checks.py`, `docs/USER-GUIDE.md`
**Starts after:** 0480j merged (fasteners' motion along their window); the Render-queue lane free (`queue.py`).

## Goal

From an exploded view (Realistic take-apart), one click in Make gives the owner's customer **assembly instructions**:
a PDF with the whole assembly and its parts list on page 1, then one page per step – "Step 6 of 7 · Fit COVER and
fasten", a picture of the step (what is fitted stands in place, the step's new parts just off it with trail lines to
where they go, item balloons) and the step's part list ("1 x COVER, 4 x ISO 4762 M8x30") – plus the pictures as PNGs.
User tests B3 (E4: "I still need my step sheets"), the owner's pick M7.

## Background

- The prep: `tasks/0534_prep/DESIGN.md` (read it first: the step rule, the picture, the camera, the PDF, files, split,
  risks) and the prototype on branch `prep/0534-assembly-instructions`: `core/instructions.py` (steps, 5 tests in
  `tests/test_instructions_core.py`), `core/instructions_sheet.py` (the PDF), `tasks/0534_prep/proto_spindle.py`
  (the whole path on the spindle unit in Blender as a module: 7 steps, 8 pictures in 14.7 s on 4 CPU cores, PDF
  0.5 s). Take these three from the prep branch (`git checkout origin/prep/0534-assembly-instructions -- <files>`),
  then change them as below; never merge the prep branch.
- 0480i (the take-apart: rounds, windows, `freeways.result` / `_C["meta"]`), 0480h (trail lines in renders), 0480c /
  0551b (plans from CAD places: `xviews.plan_of`, `basis_at`), 0568 (parts list: `core/parts_list` – same part =
  same file + name), 0412 / 0533 (the own PDF writer `core/pdf.py`, the lift plan's sheet as an example), 0513
  (`core/estimate`: the time before Make), 0282 (function windows), the render queue (job kinds, `queue_runner.py`).
- Facts from the prep: the take-apart drops its triangles after solving – read boxes from the scene at 0 %;
  `xviews.axis_of` gives a point anywhere on the axis – measure from the piece's middle on it.

## Done when

- [ ] **Steps** (`core/instructions.py`, from the prep): step 1 = the base + pieces that stay; then each piece that is
      not a fastener its own step in reverse leaving order; a fastener in the step of the last-fitted piece it holds;
      the same piece several times in one round = one step "Fit 4 x WHEEL"; more than 60 steps: neighbours of one round
      joined. Lines counted as 0568's parts list counts (`core.parts_list.rows` / `key_of`); a sub-assembly piece = one
      line "(sub-assembly, N parts)". A target of more than 300 pieces is refused in plain words (pick a
      sub-assembly).
- [ ] **A step's picture:** placed pieces at their CAD place, the step's pieces one gap off along their own way (their
      length along it + 30 %, at most the plan's distance), later pieces not drawn, everything outside the view's target
      not drawn; trail lines on; the camera's direction (the active scene's camera or one picked) framed on what the
      step shows (8 % margin); the project's look and light (Q4 ★). Everything changed for it put back after the end,
      Cancel or an error (slider, trail tick, hides, camera, pose).
- [ ] **Item balloons** (Q5 ★): each new piece's middle projected with the camera; circles + leader lines drawn in the
      PDF over the picture, numbers = page 1's items; never off the picture.
- [ ] **The PDF** (`core/instructions_sheet.py`, from the prep): page 1 (title, assembly, project, date, whole picture,
      parts list with items and steps, continued when long), one or two steps a page, A4 / A3 landscape, footer with
      sheet k of n and the app's version. The PNGs beside it (`<project> – assembly instructions/step 01.png …`).
- [ ] **Make > Assembly instructions (PDF)…:** a function window (Exploded view ▾ – Realistic views only, Camera ▾,
      Quality ▾ default Draft, Paper ▾, Steps per page, Item numbers ☑), the line "N steps · N + 1 pictures · about
      N min on this PC" (`core/estimate`), Make = a render-queue job `INSTRUCTIONS` (steps worked out in the app, handed
      to the job as plain data); progress and Stop as the queue's; at the end "Show in folder". A view without an order
      (another kind) says how to get one ("Change its kind to Realistic take-apart in the Exploded views window").
- [ ] **Saved:** only the form's choices (`FRInstructions` on the scene): `tools/compat_fields.py --record`, kinds in
      `fields.json`, a `core/compat.FAMILY_DATA` entry. Client view (Q6 ★): allowed (`lock.ALLOWED`), as the parts list.
- [ ] Tests: the prep's core tests + D's independent tests (below); Blender as a module on the spindle: the steps,
      each picture's state (placed / new / hidden read back from the objects), the camera keeps its direction, the PDF's
      page count and pictures, everything put back; the queue job end to end at ~200 x 140 px (Cycles CPU).
- [ ] Function entry (`make.instructions`, family panel, guide anchor), tour stop (the spindle set or a new small set
      with a Realistic view) + `MIN_LINES_TOUR` / `MIN_CHECKS["tour"]`, PC-check line `make.instructions` (the spindle,
      a picture of step 6, the PDF read back) + `MIN_LINES_FULL`, the guide's section (Make) with a picture of a PDF
      page, `docs/SEARCH-WORDS.md` ("assembly instructions", "step sheets", "bill of materials"), a question in
      `tests/data/guide_questions.json`.
- [ ] Report: steps / pictures / seconds on the spindle and on one bigger sub-assembly (the test mill's tour set, PC
      check Heavy MODULE 01), runs needed.

## Split (subagents – CLAUDE.md section 2; the worker owns every shared file)

1. **Worker first:** take the prep's files, fix the API (`pieces(scene, view)`, `place_step(scene, steps, k)`,
   `frame(scene, cam, objs)`, `balloons(scene, cam, step) -> [(item, x, y)]` 0 … 1 picture coordinates,
   `run(scene, job) -> generator`), write it under "Design" in the task file, commit.
2. **A – Opus · Medium, worktree:** `blender/instructions.py` (picture distance, framing, balloons, render generator)
   + its Blender tests.
3. **B – Sonnet · Medium, worktree:** `core/instructions_sheet.py` (balloons + leader lines, two a page, long lists,
   A3) + PDF tests.
4. **C – worker:** form, queue kind, props, Make row, lock, compat, functions, tour, PC check, guide.
5. **D – Sonnet · Medium, did not write the code:** independent tests of the step rule from DESIGN.md (a through-bolt
   in a plate stack, nut + washer on a long bolt, a stud in the base, identical pieces in different rounds, a
   sub-assembly piece, stays, 300 pieces) – findings back to the author.

## Not in this task

- Step notes / edited step titles (Q7 ★ later: stored text per step), chapters for a whole machine (Q2 ★ later),
  steps from an Assembly sequence step or from 6 Animation's steps (Q1 ★: later if asked), Word / HTML output, a
  greyed look for earlier parts (Q3 (b)), steps on the 3D web page.
- `xviews.py`, `freeways.py`, `ops_xviews.py`, `ui_xviews.py` (the Exploded views lane): read only; a change there goes
  to that lane.

## Design (worker, 11 Dec – the API the pieces share)

- `core/instructions.py` (no Blender): `Piece` (uid, name, file, fastener, lo/hi box m, axis, window, status, parts),
  `plan(pieces) -> [Step]` (refuses > `MAX_PIECES` 300 with `TooMany`), `lines_of` (counted by `core.parts_list.rows`;
  a sub-assembly piece one line "sub-assembly, N parts"), `line_key`, `bill(steps) -> [(item, Line, [steps])]`,
  `items_of(bill)`, `step_items(step, items, by) -> {uid: item}`, `state_at(steps, k) -> {uid: placed|new|hidden}`,
  `step_distance(length, full)` (length x 1.3, at most the plan's), `frame_distance(pts_cam, tx, ty)` /
  `ortho_scale(pts, aspect)` (8 % margin), `to_data` / `from_data` (the queue job's plain data), `summary`.
- `core/instructions_sheet.py`: `Info` (project, assembly, date, version, cover, pictures {step: (rgb, w, h)},
  balloons {step: [(item, x, y)] 0 … 1 from the picture's bottom left}), `balloon_places(points, box)`,
  `build(steps, bill, info, paper, per_page) -> pdf.Document`, `write(path, …)`.
- `blender/instructions.py`: `views(scene)` (Realistic views), `pieces(scene, view) -> ([Piece], Read)` (boxes and axes
  from the CAD places in the target's frame – nothing is moved), `steps_of(scene, view) -> (steps, pieces, read)`,
  `Picture` (a context: hides outside the target, trail tick, active view, camera – everything put back on exit),
  `place_step(scene, read, steps, k)`, `frame(scene, cam, objs)`, `balloons(scene, cam, read, step, items)`,
  `run(scene, job, progress, should_stop) -> generator` (one picture per call, then the PDF; the queue job and tests).
- `blender/ops_instructions.py`: `fresing.instructions` (a function window: view, camera, quality, paper, per page,
  item numbers; Make = `queue.add_job(scene, "INSTRUCTIONS")` with the steps as data; `fr_client_view`).
- Saved: `props.FRInstructions` at `scene.fresing.instructions` (view, camera, quality, paper, per_page, balloons).

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 11 Dec 2026, branch `claude/affectionate-cannon-x15oqq`.

**What changed:**
- `core/instructions.py` + `core/instructions_sheet.py` taken from the prep branch and finished: steps (base first,
  pieces in reverse leaving order, fasteners in the step of the last piece they hold, "Fit 4 x …", > 60 steps joined
  by round), the parts list by 0568's rows, balloons placed outward and kept inside the picture, a long parts list
  continued, 1 or 2 steps a page, A4 / A3.
- `blender/instructions.py` (new): reads the Realistic take-apart (pieces, plan offsets, ways), a `Picture` context
  that places each step (placed / new at length x 1.3 along its way, at most the plan's distance / hidden), trail
  lines on, a temporary camera with the scene's (or the picked) camera's direction framed with an 8 % margin, the
  project's own look and light; renders, writes the PNGs and the PDF. Everything is put back after the end, Stop or
  an error – including the views' own record, so a view shown before stands exactly as it was (found by the PC-check
  line: re-showing it put a stale view at the new kind's places).
- `ops_instructions.py`: **Make > Assembly instructions (PDF)…** as a function window (Exploded view ▾ Realistic only,
  Camera ▾, Quality, Paper, Steps per page, Item numbers; the line "7 steps · 8 pictures · about N min"); Make adds
  a render-queue job `INSTRUCTIONS` with the steps as plain data and starts it. Allowed in the Client view.
- Saved: `FRInstructions` (scene) only; `fields.json` kinds recorded; `FRQueueJob.kind` + INSTRUCTIONS at the end.
- Function entry `make.instructions`, tour stop `assembly_instructions` (set sequence), PC-check line
  `make.instructions`, guide section + picture, search words, two guide questions.

**Tested and measured** (4-core web machine, Cycles on the processor):
- Spindle unit (test_sequence.step, 12 pieces): 7 steps, 8 pictures; Draft 700 x 600 at 48 samples 166 s
  (~20 s a picture); the PC-check line (scale 0.4, 16 samples) 13 s. Steps read in < 0.1 s.
- Test mill, whole model (44 pieces): 36 steps, 37 pictures, PDF 38 pages (parts list continued) in 88 s at
  560 x 480, 16 samples; steps read in 0.5 s. (The PC check Heavy's MODULE 01 was not measured.)
- Tests: `test_instructions_core.py` (5, prep), `test_instructions_steps_0534.py` (22, independent), new
  `test_instructions_blender.py` (7: steps, form line, each picture's placed / new / hidden read from the objects,
  PDF + PNGs + balloons, everything put back, a view shown before stands the same, the queue job end to end at
  ~140 x 120 px). Tour tests 294 passed locally.
- GitHub: 6 runs. Branch: 2 `[full run]`s – the first red (a hint() without its context in the window, version stamps, dumps, the workspace allow count), the second green (33.6 min). Catch-up at 0.2.476 (run 48925999662, full because of a hand-settled props.py conflict): red only in real app r51 (task 0647's Blender-switch pill test, from main) – that job re-run, green; the fast-forward was then refused (main had moved by task-list files) and the claim given back too early by a chained `--unclaim`, so queued again. Second catch-up at 0.2.482: red in test suite 6 (main's new colour-inventory check wanted rows for the instructions' colours – added) and again r50 (the same 0647 test); the fix push ran green (48957635945, 10.1 min). main: docs run 48959589286 published v0.2.482.

**Subagents:** one (Sonnet) wrote `test_instructions_steps_0534.py` from the brief without seeing the code (D): no
fault found; it noted that a step-1 picture shows base-only fasteners as "new" and that joins stay within one round
(both as designed). A, B, C done by the worker.

**Open points / follow-up tasks:**
- On the test mill every way-cover section is a step of its own (36 steps < 60): a "same kind in a row" join could
  make such pages shorter – owner's call.
- Step texts (Q7) later, as picked.
- The dumps `functions_dump.json`, `tour_dump_0585d3.json`, `pccheck_dump_0585d1.json` were re-written (`--write`).
