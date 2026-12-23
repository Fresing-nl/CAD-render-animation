# 0854 – Ready-made camera moves (0854a – e)

**From:** study 0675 (`tasks/0675-camera-operator-round-2.md`, `tasks/0675/`). **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** a move stays a move (a step kind of its own, worked out at every Build) · three places to pick one: the Camera step's box, the **+** menu, a right-click on a part · big things a little slower (+25 % per ten times the size; Quick / Normal / Calm) · an arc made into a curve stays round.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0854/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | The moves, no Blender | Opus · High | **now** |
| **b** | The step "Ready-made move" | Opus · High | a |
| **c** | Three doors and the tile pictures | Sonnet · Medium | b |
| **d** | Round arcs as curves | Opus · Medium | **now** |
| **e** | Fly-over, follow with lag, focus pull, shake on any move | Opus · Medium | b, c |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0854a – The moves, no Blender

**Who:** worker · **Model:** Opus · effort High · **Status:** running · **Branch:** `claude/ecstatic-franklin-6hc7un`
**Area:** new `core/camera_moves.py`, new `tests/test_camera_moves.py`, `tasks/0854/MOVES-API.md`. **Not:** any file in `blender/`

1. From `tasks/0675/moves.py`: Orbit (model or part; eye, middle, high; close, normal, roomy), Loop, Push in and Pull out, Crane up and down, Hero, Slide, Top-down; the ground rule (floor, quay, water); the pace rule; the shake as a small turn.
2. A move is a small set of choices + the size, place and ground of what it looks at → place, aim and lens at any moment. The same choices give the same move, bit for bit.
3. **Keeps the subject in the picture:** for boxes of 0.2 m, 8 m and 130 m, wide, tall and flat, every move, at 16:9, 1:1 and 9:16. A case that cannot is said in words.
4. Never through the ground, never through the subject's box; speed without a jump at both ends.
5. An answer in under 1 ms for one moment; a whole move of 10 s at 50 pictures a second in under 50 ms.
6. "Move to" from the top to the side as an arc (today the model grows 1.4 times half way).

**Done when:** the prototype's numbers (0675, `results/stray.json`) are met or better · a test per move and per rule · the note for 0854b.

---

# 0854d – Round arcs as curves

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `core/camera_path.py` (`Path` ends, `fit_index`), the make-curve call in `blender/camera_path.py`, `tests/test_camera_path_curve.py`

Today "Make it a curve" on a whole turn is 2.4 % out of round: 5.7 m on the 130 m ship. A point every 30° and end directions along the arc; at most 0.5 % out of round for 90°, 180°, 270° and 360°. A curve already made by the user never changes by itself.
