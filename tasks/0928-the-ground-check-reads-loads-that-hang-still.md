# 0928 – "Load above the ground" says the same with and without swing

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – after 0852m and 0926 are on `main` (same file `lifting_rig.py`) · **Branch:** the session's
**Started by:** lead, 28 Dec 2026, from `tasks/0803b/REVIEW-2nd.md` (the second AI's review of 0803b; both faults with their steps; the lead read the lines: `still_matrix` takes only the swing off, `surface_at` casts against the film)
**Area:** `blender/lifting_rig.py` (`still_matrix`, `surface_at`, the ground row), `blender/winch_sea.py` (the extra rope), `blender/swing.py`; tests, `changes/0928.md`. **Not:** how loads swing in the film

## Goal

The plan's numbers do not change when *Load swings* does. A red ground warning never goes away or appears because a load swings in the picture.

## What to mend (repeat each first)

1. **Active winch at sea:** the rope paid out in the film is worked out from the drawn, swinging hook. With None → Lively → None the plan read 11.6 → 9.0 → 11.6 mm into a plate: the red row vanished. The row reads the rope of the still load.
2. **Another crane's load:** the ray is cast against the other load where the film shows it. 100 mm clear became 27 mm inside. Every load on a crane counts where it hangs still.
3. Look for every other plan number read at a frame of a built film (clearance, zones, rigging, sheet): the same with None, Calm and Lively. Say in the report which were looked at.

## Done when

- [ ] Both cases of the review as tests that fail before
- [ ] 100 random plans (one or two cranes, on land and at sea, every winch mode): all rows the same to 0.5 mm with None, Calm and Lively
- [ ] The live row still answers within its time on the big model (measured)
- [ ] One green `[full run]`, `changes/0928.md`, report, queued

---

## Report (filled in by the chat that did the task)
