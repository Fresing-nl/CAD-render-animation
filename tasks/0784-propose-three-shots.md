# 0784 – "Propose three shots" without AI (0596's H0)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0784-propose-three-shots`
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
