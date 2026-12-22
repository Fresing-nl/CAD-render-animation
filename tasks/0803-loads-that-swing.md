# 0803 – Loads that swing on the hook (prep session first)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** prep can start; the build waits for the prep and the owner's OK on its clips
**Started by:** lead, 22 Dec 2026 (owner, 11 Dec, at the workshop crane: the rope is "a solid cable straight down"; the load should "move around a little", and it must be possible to switch it off)
**Area of the prep:** `tasks/0803_prep/` on `main`; prototype on `prep/0803-loads-that-swing` only.

## Goal

When a crane starts, stops or slews, the load follows a little late, swings and comes to rest. One switch per crane, off for a plain technical film.

## Background

- Today every hook hangs straight down: workshop crane, mobile and crawler cranes, the ship's crane, a lift with two cranes.
- 0617's report has a sketch (open points). 0680 tried a swinging load: `swing.py`, 4.500 s against 4.486 s in theory on a 5 m rope, 4 µs a frame. The file is in `tasks/0680/proto/` on branch `claude/zen-darwin-0qwlqr`.
- Worked out **at Build** from the joints' keys, stored as keys: the same result at every Build, nothing runs while playing. The rope's length changes while hoisting, and that changes the swing.

## The prep works out

1. Which parts must follow: hook block, falls, gear, slings, the load, a camera that rides along. How that hangs together with `lifting_rope.py`, `lifting_rig.py` and slings round a part.
2. One simple setting in words (none, calm, lively) and what it means. Default for a new crane.
3. A load on two hooks, a load that touches the ground or is guided, a ship that rolls under her crane: do it, or leave the load straight and say so.
4. The checks: clash check with a swinging load; the lifting plan's numbers stay those of the still load, in plain words.
5. **Clips for the owner** (small, invented models): workshop crane stopping, mobile crane slewing, ship's crane in a sea; each still beside swinging.
6. `DESIGN.md`, `BRIEF-DRAFT.md` with pieces, model and effort, at most 5 questions.

## Done when

- [ ] period and damping checked against theory; twice the same result; frames per second of the film (24, 30, 60) do not change the swing
- [ ] the clips, the design and the draft are on `main`, `[skip ci]`; the prep's row says done

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
