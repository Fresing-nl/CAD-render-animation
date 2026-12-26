# DRAFT – lead review · 0534 – Assembly instructions: a picture per step + a PDF with each step's part list

> **Draft written by the prep session (10 Dec 2026) – the lead reviews it, fills in the owner's picks (Q1–Q7 of
> `tasks/0534_prep/DESIGN.md`; ★ = the prep's recommendation, assumed below) and turns it into `tasks/0534-….md`.**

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
