# 0552 – Big models after the wave: measure every everyday action on the stress model and the 25k / 100k ships (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0552-big-model-numbers`
**Started by:** lead, 6 Dec 2026 23:5x (owner: research tasks; the big-model work T1–T6 + 0488a + 0532a is merged, and
twelve features landed on top of it in one night – nobody has measured them together) · **Model:** Opus · effort High
**Area:** none in the app – findings only. Pushes touch only `tasks/0552-big-model-numbers.md`, `tasks/0552/` (scripts,
results JSON, profiles) and `TASKS.md`, each `[skip ci]`. No version, no claim.
**Not:** fixing anything (a fix goes into a proposed task); the owner's own models; the private demo vessel.

## Owner's rule (1 Dec 2026)

**On big models an action touches only the parts it affects or that are near – never all parts;** heavy pure maths may
go to helper processes, Blender's own work stays on its main thread (0468).

## Earlier numbers to compare with (web machine, 4 cores – lead's progress note)

| model | action | before | source |
| --- | --- | --- | --- |
| stress 11,228 parts | Normal import / model update | 100 s / ~57 s | 0315, 0345 |
| stress | drag one part | 16–21 ms a step (8.3–8.8 ms fasteners hidden) | 0315 |
| stress | clash check | 59 s → helpers (0474) | 0474 |
| stress | moving sea | 25.5–26.9 ms a frame | 0397 |
| stress + lay line | Build 251 frames | 25.7 s → 12 s (0532a) | 0532, 0532a |
| 25k ship + lay line | Build | 100.5 s → 36 s (0532a) | 0532a |
| 100k ship | Build of a step / slider / row click / a cad_pose | 12.1 s / 0.62 s / 0.53 s / ~12 s → T1–T6 | 0468 → 0498, 0488a |
| 100k ship | any change (Blender's floor) | 0.33 s | 0480 |
| 100k ship | Explode whole | 3.5 s | 0480c |

## Do

1. Models: `tools/make_test_stress.py` (11,228 parts); 0465's ship at **25k and 100k** (`tasks/0465/ship_scene.py
   --size …` from branch `claude/study-whole-ship-cad-hwl39x`, not committed); the lay line beside the stress model
   (`tasks/0532/run_big.py`). Read 0468's driver and prototypes (`task/0468-study-big-model-actions`) and reuse them.
2. Measure on the newest `v0.2.*` (name it), bpy module **and** the real app under xvfb where drawing counts: import
   (Draft / Normal), model update, open / save, a click in the 3D view and in 2 Structure, drag one part, a joint
   (turn / slide) and its chain, Build of one step and of a 30-step animation, playing (ms a frame), the Exploded views
   window (open, Explode whole, a drag step, the slider – 0480c), **Add model from project** of a ship module (0523),
   hand keys kept through a Build (0527), the camera path curve (0528), the one-night queue's start with 3 items
   (0515), a joint-arrow show on a row click (0502), the sea with Hs / Tp (0531), Settings open, Undo after a drag.
   Each 3 times, the median; memory peak.
3. For every action over ~1 s on the ship or over ~100 ms where it should feel instant: a profile
   (`cProfile` / `RUN_BIG_PROFILE=1` style) and **where the time goes** (Blender's own floor vs. a loop over all objects
   vs. a whole-scene update) – does it break the owner's rule?
4. Compare with the table above: what got faster, what got slower (a regression = a row with the merge that caused it,
   found by `git bisect` on the tags if it is clear and cheap – say if you did not).
5. Proposed fix tasks, one per file set, with model · effort, the expected gain and the running task that holds the
   files today (`git branch -r`, TASKS.md).
6. A short owner's PC checklist (5 lines) for his RTX 3090: what to time by hand to confirm the worst two rows.

## Done when

- [ ] the report: In short (worst first), the table now vs. before, profiles of the slow rows, regressions,
      proposed fix tasks, the owner's 5-line checklist; scripts + results in `tasks/0552/`
- [ ] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
