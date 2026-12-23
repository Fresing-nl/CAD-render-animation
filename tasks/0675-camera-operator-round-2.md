# 0675 – Study: camera operator round 2 – ready-made camera moves on today's camera tools (findings only)

**PICKED by the owner, 23 Dec 2026: all ★ → 0854.**

**Who:** worker · **Status:** done – findings (14 Dec; pick page `tasks/0675_page/`) · **Branch:** `task/0675-camera-operator-round-2`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0675-camera-operator-round-2.md`, `tasks/0675/`, `tasks/0675_page/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

**0313** (`tasks/0313-study-camera-operator.md`, page `tasks/0313_page/` on `task/0313-study-camera-operator`, never
published) designed a camera operator on 0.2.2xx. Since then: the camera as a curve (0528), Ride / Path / Aim modes,
Closed loop (0551d), product video (0451 / 0480a), 0601's study (drag onto the time line – waits for the owner's picks;
read its page, don't pre-empt it). Redo:
1. Which of 0313's moves today's tools already make, and how many clicks each takes now.
2. The missing moves (2–4 options each): what a skilled animator expects, what a sales person needs in one click; how
   each fits the model's size (a 3 m mill vs a 150 m ship); smooth starts / stops; focus pull; a subtle hand-held shake.
3. Where they live (the Camera step's box, a "Camera moves" strip, the right-click on a part "Fly around this").
4. Short clips (Draft, 2560 px stills of key frames) for each proposed move on the crane and the ship test models.
5. **Pick page** (radios ★, Copy line; clips as looping videos or frame strips).

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why) + **the pick page** (radios with ★, an explanation per choice, a Copy line).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0675/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, the pick page, Choices for the owner, For the lead; scripts and results in
      `tasks/0675/`
- [x] TASKS.md row "done – findings (pick page `tasks/0675_page/`)"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

### In short

- Of study 0313's 12 camera moves, **4 already work today in under 10 clicks** (Orbit, Loop, Follow, Fly-through a
  clicked path). **6 need 9–25 clicks plus flying the view by hand** (Push in, Crane up, Hero, Slide, Top-down,
  Fly-over). **2 are missing** (Orbit round a part, Shake).
- A **ready-made move** makes each one **2–3 clicks**. The move places itself from the model's size and its ground
  (the floor, the quay or the water), so the same move frames the 8 m test crane and the invented 130 m ship.
- Clips of every move on both models are on the pick page `tasks/0675_page/index.html`. They are prototypes: the 3D
  view's look at 480 px, plus 2560 px stills of the key frames in `tasks/0675/stills/`.
- **Two faults in today's tools showed up along the way.** (1) "Move to" from the top view to the side flies a
  straight line, so the model grows 1.4× half way. (2) "Make it a curve" on a whole turn gives a loop that is
  **2.4 % out of round**, which is 5.7 m on the ship.
- On a 130 m ship a **focus pull** only shows when the camera stands close to the near part. The move places it
  there itself: 7.5 px of blur at f/1.4 (10.7 px on the crane).
- A **shake** should be a turn of a fraction of a degree. Then it looks the same at 3 m and at 130 m.
- Suggested build: one new step kind **"Ready-made move"** with its maths in a new file with no Blender in it. You
  reach it from three places: the Camera step's box, the + of 6 Animation and a right-click on a part. It waits for
  0585g (the step kinds registry) and does not touch 0601's picks.

**Measured where:** everything on the 4-core web machine (no graphics card), Blender 5.2.3 as a Python module. Clicks
were **counted from the panels' code**, not walked by a person. Clip and still times are Workbench (the 3D view's
look). The focus pull is Cycles at 16 samples. On your PC the GPU would be far quicker; that is an expectation, not a
measurement.

### Findings

Full findings: `tasks/0675/FINDINGS.md`. It holds today's way and clicks per move, the options per move, the size
rules, the stray table and the speed numbers.
- Prototype (no Blender; each move is an exact formula of place, aim and lens): `tasks/0675/moves.py`.
- Clip maker: `tasks/0675/clips.py`. Stray check: `tasks/0675/stray.py`. Page maker: `tasks/0675/make_page.py`.
- Results: `tasks/0675/results/` (`stray.json`, `timings.json`). Stills and 100 % crops: `tasks/0675/stills/`.
- 0313's moves file is kept for comparison: `tasks/0675/old0313_moves.py`.

### The pick page

`tasks/0675_page/index.html` (one file plus `clips/`, offline). It has four questions with ★, one card per move with
its clips on both models, a tick box per move (wave 1 ticked) and a Copy line:
`0675 pick: what A · where A · pace A · edit A · moves: … · note: …`.
The same page with its clips is also on claude.ai (private to the owner): https://claude.ai/artifact/DBCXFxCqh741fEZ8rTJQiP

### Choices for the owner

1. **What is a ready-made move?** ★ **A – a move that stays a move.** A new step kind keeps the move and its 2–4
   options and works it out again at every Build. Why: it fits a changed model by itself, and an arc stays exactly
   round. (B fills in today's Fly a path once; its options are then gone.)
2. **Where do you pick one?** ★ **A – three places.** The Camera step's box gets "Ready-made ▾" with picture tiles; the
   + gets "Camera moves ▸"; a right-click on a part gets "Fly around this", "Push in to this" and "Follow this". Why: a
   sales person starts from the part, an animator from the step. (B: a strip of moving tiles. C: only in the coming
   Cameras window.)
3. **How fast on a big model?** ★ **A – a little slower for big things.** That is +25 % per ten times the size: 6.6 s
   on the crane, 8.6 s on the ship, with a Quick / Normal / Calm choice. Why: at the same seconds the ship looked like
   a toy.
4. **When an arc becomes a curve to edit:** ★ **A – keep it round.** A point every 30° keeps it within 0.5 %, and the
   ends leave the way the arc goes. Why: today's 7 points make a loop breathe by 2.4 %.

### For the lead

Proposed tasks (numbers left blank), split by file set:

| # | Title | Files owned | Waits for | Model · effort |
|---|---|---|---|---|
| – | **Camera moves core**: the moves of `tasks/0675/moves.py` as `core/camera_moves.py` (no Blender) – Orbit (model / part, eye / middle / high, close / normal / roomy), Loop, Push in / Pull out, Crane up / down, Hero, Slide, Top-down, plus the ground rule (floor / quay / `fr_waterline_z`), the pace rule and the shake; tests from the prototype's numbers | `core/camera_moves.py` (new), `tests/test_camera_moves.py` (new) | the owner's picks | Opus · High |
| – | **Ready-made move step**: a new step kind (Choice 1 A) – its settings, worked out at Build, option sliders re-key the camera only (never a Build), the Camera step's "Ready-made ▾" with tiles; guide, tooltip, tour stop, PC-check line, function entry, `fields.json` | `blender/steps/camera_move.py` (new, the 0585g pattern), `props.py` (adds only), `ui_motion.py` (the camera box), `fields.json`, its guide file, tour set, PC-check line | core above + **0585g merged** | Opus · High |
| – | **Three doors**: + › Camera moves ▸ (0480e's menu), the right-click "Fly around this · Push in to this · Follow this" (`context_menu.py`), the tile pictures | `core/anim_presets.py`, `ops_anim_presets.py`, `context_menu.py`, the `ui_motion.py` menu class, tile pictures | the step above | Sonnet · Medium |
| – | **Round arcs as curves**: Make it a curve on an Orbit / move gives a point every 30° and end tangents along the arc (Choice 4 A); "Move to" from top to side as an arc is in the move set instead | `core/camera_path.py` (`Path` ends, `fit_index`), `blender/camera_path.py` make-curve call, `tests/test_camera_path_curve.py` | – (can start once picked; small) | Opus · Medium |
| – | **Second wave**: Fly-over, Follow with lag (chase), Focus pull (near / far part, when), Shake on any move (hand-held · walking · vehicle · on deck) | `core/camera_moves.py` (after the core task), `blender/steps/camera_move.py` | the step and doors tasks | Opus · Medium |

- **Running tasks' files:** the step task touches `props.py`, `ui_motion.py` and `animation.py`, all of 0585g's (the
  step kinds registry). It must start after 0585g is merged and follow its `blender/steps/<kind>.py` pattern.
- **0580** (Cameras window study) has C4 "A move…" and C5 built on 0313. Its picks should take this study's moves
  instead of 0313's. The window can call the same step.
- **0601** (drag onto the time line): a ready-made move is an ordinary step with a start and a length. A drop or Add at
  the playhead gives it those like any other step. None of 0601's picks is decided here.
- Subagents: none. GitHub runs: none (findings only, every push `[skip ci]`). The prototype is in `tasks/0675/` only;
  no app code was changed.
- The work was done on the session branch `claude/task-0675-findings-iho0zy` (it holds only these task files). Pushed to `main` as `tasks/`-only `[skip ci]` commits.
