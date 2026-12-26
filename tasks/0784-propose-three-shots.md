# 0784 – "Propose three shots" without AI (0596's H0)

**Who:** worker · **Status:** done (0.2.615) · **Branch:** `claude/ecstatic-fermat-yh47q0`
**Started by:** lead, 21 Dec 2026 (study 0596's H0; owner's picks 11, 12) · **Model:** Opus · effort Medium (rules ready
in the prototype; new files plus one button in an existing list)
**Area:** new `core/shot_rules.py`, `blender/shot_proposals.py`, `tests/test_shot_rules.py`; additive: a button under
`FRESING_UL_cameras` in 5 Scene & Render > Camera (`blender/ui.py`, task 0767's list), `core/functions.py`, the tour,
the PC check, the guide.
**Not:** the Cameras window of study 0580 (not built yet – the button moves there when it is), any AI (the helper's
`propose_shots` comes later on top of these rules), saved scenes beyond cameras.
**Independent check:** the second AI's review after merge.

## Goal

One click makes three good cameras for the open model from the shot rules – three-quarter view, eye height by shape, lens
by place, key light, background against the paint, the machine filling 70–85 % of the picture over its whole motion –
with "Three others" and "More like this / Less" that learn the user's taste in a small per-user file.

## Background (read only these)

- `tasks/0596-study-ai-helper-looks.md` the rules table (S1–S9, A1–A5), the measurements (600 proposals, 0 rule breaks),
  H0 in "Proposed tasks"; the prototype `tasks/0596/proto/shot_rules.py`, `bench_shots.py`.
- The owner's picks 11 (the app's rules make three; an AI may later only pick, explain and nudge) and 12 ("Propose three
  shots" first, no AI). He named the Cameras window; it does not exist yet – the camera list of 5 Scene & Render is the
  place until it does (the lead told him).

## Do

1. `core/shot_rules.py` from the prototype, pure Python, with the check picture that fits S8 over the whole motion (the
   prototype's fault: fitted at rest, cut off at the end pose).
2. "Propose three shots" under the camera list: three cameras named "Shot 1 – three-quarter" etc. in the list (0767's
   naming), each one undo step; "Three others"; "More like this / Less" on a selected shot; the taste in
   `<config>/fresing_taste.json` (never in the project).
3. Key light and background only as a proposal row the user can leave (the camera alone is the default).
4. Tests: the rules on the test models (crane, gantry, press, ship parts); no rule broken; the three differ enough (name
   the measure).
5. Function entry, tour stop, PC-check line, guide; `changes/0784.md`.

## Done when

- [ ] three shots on five test models, pictures in `tasks/0784/`; no rule broken; the end-pose cut-off fixed
- [ ] taste file per user; nothing new saved in the project except the cameras the user keeps
- [ ] merged after a green full run; report filled in (model and effort, right or not)

## Not in this task

AI picks; the Cameras window; animation pacing beyond the rules' numbers (they are for later camera moves).

---

## Report (filled in by the chat that did the task)


**Done 22 Dec 2026, version 0.2.615.** Opus · Medium was right.

**What changed**
- `core/shot_rules.py`: the picture rules S1–S9 as numbers, taste, pacing (no Blender). `blender/shot_proposals.py`: reads the
  project, makes the cameras, the buttons under the camera list of 5 Scene & Render > Camera.
- **Propose three shots** → "Shot 1 – three-quarter", "Shot 2 – other side", "Shot 3 – detail, <unit>". **Three others**
  replaces only proposals nobody kept: a shot renamed, moved, given another lens or used (saved scene, animation, queue)
  stays. **More like this** keeps the shot and makes three new ones; **Less like this** replaces only that shot; a small
  arrow forgets the taste.
- **The end-pose fault is fixed**: the first two shots are fitted to the whole motion (a built animation at up to 13 moments,
  else each lead motion at 25 / 50 / 75 / 100 %; reading stops after 10 s on a heavy project).
- **Light and background** only through "Use its light and background". A machine that already stands in a workshop, house,
  terrain, 360° photo or weather sky has no such button.
- Taste: `<config>/fresing_taste.json`, per user. Nothing new is stored in the project but the cameras; which cameras are
  proposals is remembered for the session only, so after reopening they are ordinary cameras.
- Function entry `scene.shots`, tour set and stop "shots", PC-check line `scene.shots`, guide section with two pictures,
  search words. Not shown in the Client view (it makes cameras).

**Measured (4-core web machine)**
- Eight test models (crane, gantry, mill, ship with thrusters, lay deck, linkage, loads, drum) × 24 rounds of three: no
  rule broken, no two shots alike, the machine fills 71–84 % of the picture. "Different enough" (`shot_rules.differ`) =
  viewing directions at least 45° apart, or one shows at least twice the width of the other.
- Three shots made in 0.02–0.33 s (up to 253 parts, standing still). Not measured on a big model or on the owner's PC.
- Pictures: `tasks/0784/five-models.jpg` (each with its own light and background), `crane-boom-up.jpg` (the first shot at the
  end pose; the trolley stays behind because that line's set-up does not put it on the boom). Script: `tasks/0784/shots.py`.

**Choices to know**
- "Each one undo step" is read as: each click is one step for Ctrl+Z (three cameras together), not one step per camera.
- The brief names a press; the repository has no press model. Used instead: the linkage model (scissor lift) and the mill.
- The taste file is not part of Ctrl+Z.
- The detail shot leaves bolts out and prefers places with a joint or many parts.
- No lesson step: the crane lesson already has its camera step, and this is another way to do the same.

**Runs**: three full runs (two before the claim, one at the landing). The first was red on two faults of this task (the function showed in the Client view without a
working button; the guide's search list was one row over its limit – two rows for the turntable were made one) and on the
flaky real-app test `quiet`. `quiet` gives the same 146 of 148 on plain `main` run alone on the web machine, and failed on
another task's branch the same evening, while other runs passed it. The landing run was full, not a catch-up: `main` had
added to two written-again test lists at the same places. Three of its ~160 pieces were red and green when only those were
re-run: a Windows piece lost its connection to GitHub, the flaky real-app test `switch`, and the tour's build time box
(`test_the_tour_builds_every_project[0]` and `[3]`: 113.8 s against 101.3 s, 104.4 s against 103.3 s; no build errors). That box reads the plain clock:
piece 3 took 55 s in this task's green full run, 104 s on that runner. Subagents: none. The independent check is the second
AI's review after the merge.

**Left open**: `ui_test_quiet.py`'s "the redo panel back" / "the tool header row back" in Full access is unsteady (above).
`test_the_tour_builds_every_project` judges by the clock, so a slow runner turns it red (task 0745's yardstick would steady it;
for 0791, tests that fail at random).
