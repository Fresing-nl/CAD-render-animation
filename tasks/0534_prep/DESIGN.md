# Prep 0534 – Assembly instructions: a picture per step + a PDF with each step's part list

Prep session 10 Dec 2026 (CLAUDE.md section 2, "Prep sessions"). Source: user tests B3 (task 0441, helper E4: "Assembly
works but I still need my step sheets"; "I only found a video and one exploded pose"), the owner's pick M7 (4 Dec, ★:
"after 0480's exploded-view builds"). Prototype on branch `prep/0534-assembly-instructions` (never merged).

## 1. What the prototype proves (measured on the web machine, 4 cores, Blender 5.2.3 as a module, Draft import)

`tasks/0534_prep/proto_spindle.py` on the spindle unit (`tests/data/test_sequence.step`, 12 pieces):

| Part | Time |
| --- | --- |
| Realistic take-apart (0480i, `xv_explode`) | 0.08 s |
| Steps from it (`core/instructions.plan`) | 0.002 s |
| 8 pictures (cover + 7 steps), Cycles CPU, 800 x 560, 16 samples, trail lines on | 14.7 s (~1.8 s each) |
| PDF, 8 pages, pictures inside (`core/instructions_sheet`) | 0.5 s, 1.6 MB |

The steps it gives (`steps.json`) – the take-apart backwards, a piece with the fasteners that hold it:

1. Start with: HOUSING
2. Fit BEARING 6205 · 3. Fit SPACER · 4. Fit BEARING 6205 · 5. Fit SHAFT
6. Fit COVER and fasten (1 x COVER, 4 x ISO 4762 M8x30)
7. Fit PULLEY and fasten (1 x PULLEY, 1 x SKF KM 5 Locknut M25x1.5)

Pictures: `img/steps_6_7.jpg` (steps 6 and 7: what is fitted stands in place, the step's pieces at their exploded place
with 0480h's trail lines down to where they go, later pieces not there yet), `img/pdf_pages_1_7.jpg` (page 1: the
whole unit + the parts list with item numbers and the step each part comes in; page 7: step 6).

Seen in the pictures (to fix in the task, not in the prototype): the full exploded distance is too far for a step
picture (the bolts leave the frame, the step's pieces are small) – see 3.4 / 3.5.

## 2. What 0480's exploded views give, and what they don't

- **The order:** a Realistic take-apart (0480i) gives every piece a round and a window on the slider; fasteners leave
  first, then what they held. Backwards, that is an assembly order. The user already edits it in the Exploded views
  window: "Leaves together with…", Keep in place, From – To (a row's own window) – **no new editor is needed**.
- **Not the steps themselves:** rounds are far too coarse (0480i's table: Heavy machine 2,992 pieces in 5 rounds,
  stress model's mezzanine 3,604 in 28; spindle 12 in 6). A step must be "one piece and what holds it".
- **The places:** the plan's offset per piece (`xviews.plan` / `plan_of`), `xviews.basis_at(ob, offset, share)` puts
  a piece anywhere along its way.
- **Trail lines** (0480h) draw in a render by themselves once `view.trail` is on – they read the share from where the
  piece stands, so they work for a step picture with no change (proved).
- **Other kinds** (Levels, Radial, Stack, X/Y/Z) have no order (one window for all pieces): see question Q1.
- **Fasteners unscrewing** (0480j, running): a fastener's window may turn it as it leaves; a step picture shows a
  fastener at its far end, where it is unscrewed – check after 0480j merges (it may need its turn put to 0).
- **Facts found:** the take-apart drops its triangles once the rounds are decided (`freeways` Model) – boxes are read
  from the scene at 0 % (`xviews.show(sc, 0.0)`); `xviews.axis_of` gives a point *anywhere* on the axis (often z = 0),
  so "does this bolt hold that part" measures from the bolt's middle projected on its axis (the prototype got the cover
  bolts on the housing's step until it did).

## 3. The design

### 3.1 Steps (`core/instructions.py`, no Blender – prototype on the prep branch, 5 tests)

`plan(pieces, max_steps=60) -> [Step]`:

1. **Step 1 "Start with":** the base and every piece that stays (no way out, kept in place) + fasteners that hold only
   the base.
2. The other pieces in reverse leaving order: the later a piece's window starts, the earlier it is fitted; ties:
   nearest the base first, then by name. **Each piece that is not a fastener is a step** ("Fit PULLEY").
3. **A fastener joins the step of the last-fitted piece it holds** (`holds`: its axis line, from its middle, ± 1.5 x
   its length, meets the piece's box grown 2 mm; no axis: the boxes touch). None found: a "Fasten" step of its round.
4. **The same piece several times in one round** (name + file + its parts) = one step "Fit 4 x WHEEL".
5. Past `max_steps`: neighbouring steps of one round are joined (smallest pair first).
6. Each step's **lines**: "count x name" (+ file); a sub-assembly that leaves as one piece = one line "(sub-assembly,
   N parts)". `bill(steps)` = the whole list with item numbers and the steps each item comes in. `state_at(steps, k)` =
   per piece "placed" / "new" / "hidden" for step k's picture.

Item numbers and counting follow 0568's parts list (`core/parts_list.key_of`: same file + same name = same part) – the
task should build the lines from `core.parts_list.rows` so the two lists never disagree.

### 3.2 Reading the view (`blender/instructions.py`, new)

`pieces(scene, view) -> [core Piece]`: `freeways.result` + `_C["meta"]` (members, names, fastener flag) for a
Realistic view; boxes and axes from the members' objects at 0 % (world m). Only the view's target is drawn: every
other object `hide_render` for the pictures (the prototype's base plate and the app's floor were in the first frame).

### 3.3 Pictures (`blender/instructions.py`)

Per step k: pieces "placed" at their CAD place, "new" along their way at the picture distance (3.4), "hidden" off
(`hide_render`, the piece and everything below it), trail lines on for the run. Rendered with the Picture's settings
at a quality picked in the form (default Draft), the same lights / look / surroundings as the project (or Soft light
over white – Q4). Everything set for the run is put back (the view's slider, the trail tick, hides, the camera) –
after the end, a Cancel, an error; as Render this view does (`ops_main.RenderStill`'s `_after`).

### 3.4 How far a new piece stands

Not the view's full distance (stacked for the whole take-apart: the prototype's bolts left the frame). A step picture
draws the step's pieces **one gap off along their own way**: about their own length along the way + 30 % of it (at
most the plan's distance). One rule, no setting.

### 3.5 The camera

One direction for every step (the project's camera, or a saved camera picked in the form – the default: the camera
of the active scene), each picture **framed on what it shows** (placed + new pieces, a margin of 8 %) along that
direction, so the step fills the picture and the reader never sees the model turn. Perspective kept as the camera
has it.

### 3.6 The PDF (`core/instructions_sheet.py` – prototype)

A4 or A3, landscape (`core/pdf.PAPERS`, the lift plan's writer, task 0412 – no new library). Page 1: title, assembly,
project, date, the whole assembly's picture, the parts list (item, count x part, the steps it comes in; on to the next
page when long). Then one step per page, or two (form setting): "Step k of n · Fit COVER and fasten", the picture,
item · count x name lines (with the part's file in grey). Footer: project · Assembly instructions · date · sheet k of
n · Made with Fresing Render <version>. **Item balloons on the pictures (Q5):** the new pieces' middles projected with
the camera (`bpy_extras.object_utils.world_to_camera_view`) and drawn as vector circles with leader lines in the PDF –
cheap, no extra render.

Also written: the pictures as PNG (`<project> – assembly instructions/step 01.png …`) beside the PDF, so a user can
put them in his own document.

### 3.7 Where it runs

**Make > Assembly instructions (PDF)…** (a function window, `form_window.open`, like the parts list's place in Make):
Exploded view ▾ (only views with an order; the active one first), Camera ▾, Quality ▾ (Draft / Preview / Final, the
estimate line of 0513 before Make), Paper ▾, Steps per page (1 / 2), Item numbers on the pictures ☑, Make. The line
"7 steps · 8 pictures · about 2 min on this PC" (0513's `core/estimate`) updates as the settings change.

Runs **in the render queue** as a new job kind `INSTRUCTIONS` (background Blender, `queue_runner.py`): many renders,
the app stays free, Cancel = the queue's Stop, the PC check and tests can run it without a window. The job writes the
pictures, then the PDF, then "Show in folder". The queue runs on its own copy of the project (`queue.save_copy`), so
an unsaved project works as for every queue job.

The steps are worked out in the app before the job is queued (the take-apart may need its helpers; `freeways.result`
with `compute=True`) and handed to the job as plain data (uids + titles + lines) – the job does not solve again.

### 3.8 What a project stores

Only the form's choices, as a small group on the scene (`FRInstructions`: view name, camera name, quality, paper,
per_page, balloons) – a new saved family → `core/compat.FAMILY_DATA`, `tools/compat_fields.py --record`,
`fields.json` kinds (choice / name). The steps, pictures and PDF are outputs (derived, never stored).

## 4. Files

| File | New / shared | What |
| --- | --- | --- |
| `core/instructions.py` | new | steps, lines, bill, state per step (prototype here) |
| `core/instructions_sheet.py` | new | the PDF (prototype here) |
| `blender/instructions.py` | new | read the view's pieces, place a step, frame the camera, balloons' 2D points, render loop (a generator: one picture per call, for the queue runner and the tests) |
| `blender/ops_instructions.py` | new | the form (function window), Make = queue the job |
| `queue.py`, `queue_runner.py` | **shared** (worker owns them) | job kind `INSTRUCTIONS` (additions only) |
| `props.py` | **shared** | `FRInstructions` (additions only) |
| `ui_top.py` | **shared** | one row in Make's list (beside Parts list) |
| `lock.py` | shared | `fresing.instructions` in `ALLOWED`? (Q6) |
| `core/functions.py`, `tour.py`, `pccheck/checks.py`, guide, `core/compat.py`, `fields.json` | shared | as every new function |

## 5. Split (study 0585: an API piece first, then pieces side by side, one owner per file)

1. **API (worker, first):** `core/instructions.py` from the prep branch + the lines built from `core/parts_list` +
   tests; `blender/instructions.py`'s `pieces()` and `place_step()` signatures; commit as the Design.
2. Then side by side:
   - **A (subagent, Opus):** `blender/instructions.py` – picture distance (3.4), camera framing (3.5), balloons'
     points, the render generator; tests on the spindle (Blender as a module, Cycles CPU, tiny pictures).
   - **B (subagent, Sonnet):** `core/instructions_sheet.py` – balloons + leader lines, 2 per page, the long parts list,
     A3; tests on the PDF bytes (pages, pictures, text).
   - **C (worker):** the form, the queue job kind, props / Make / lock, function entry, tour stop, PC-check line, guide.
   - **D (subagent, Sonnet, did not write the code):** independent tests from this design – break the step rule
     (a bolt through two plates, a nut on a long bolt, washers, a sub-assembly piece, a view with stays, 300 pieces).

## 6. Risks

- **Big targets:** a whole model's take-apart has thousands of pieces in few rounds; even joined, 60 steps of 50
  pieces each are not instructions. Refuse above ~300 pieces in plain words ("Pick a sub-assembly: instructions of
  2,992 pieces are not readable") – or chapters (Q2).
- **0480j** (running) changes fasteners' motion along their window: check the "new" fastener's turn in a step picture.
- **Fastener → piece** is a box test along the axis: a long bolt through a stack of plates joins the last plate fitted
  (right for a through-bolt); a washer under a nut is a fastener and joins the same piece (right). A stud fitted into
  the base before anything else would land in step 1 (right). Wrong cases go into D's tests.
- **Render time** on a big step list: Draft 800 x 560 on the 3090 is expected well under 1 s a picture (not measured
  here – the web machine has no graphics card; 1.8 s on 4 CPU cores at 16 samples).
- **GitHub**: Cycles CPU renders at ~200 x 140 keep the real-app test short; EEVEE cannot start there.

## 7. Questions for the owner (the lead puts them on a pick page or asks)

- **Q1 – Where the steps come from.** (a) **A Realistic take-apart exploded view, backwards ★** (its order is edited
  in the Exploded views window); (b) also an **Assembly sequence** animation step (one part per step, already ordered)
  as a second source; (c) every animation step of 6 Animation, a picture at its end. Recommended: (a), (b) later if
  asked. Other exploded-view kinds have no order: offered only once turned into a Realistic view.
- **Q2 – A whole machine.** (a) **One PDF per sub-assembly view; refuse above ~300 pieces ★**; (b) chapters: one
  document with a chapter per sub-assembly that has its own Realistic view, then the machine from its sub-assemblies.
- **Q3 – What a step shows.** (a) **Earlier parts in their own look, the step's new parts at a short distance with
  trail lines ★**; (b) as (a) with the earlier parts lighter / greyed so the new ones stand out; (c) the step finished
  (no exploded parts).
- **Q4 – Look of the pictures.** (a) **The project's own look and light ★**; (b) a fixed "instructions" look: Soft
  light on white, no surroundings.
- **Q5 – Item numbers on the pictures** (balloons with leader lines, as in a drawing): (a) **yes ★**; (b) no, only in
  the list.
- **Q6 – Client view:** may a locked Client view make the PDF (it only reads the project)? (a) **yes, as the parts
  list ★**; (b) no.
- **Q7 – Edit the step texts** (a note per step, "Grease the bearing seat"): (a) **later ★** (needs stored text per
  step = saved data after the baseline); (b) in this task.
