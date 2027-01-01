# 0928 – "Load above the ground" says the same with and without swing

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** the session's
**Started by:** lead, 28 Dec 2026, from `tasks/0803b/REVIEW-2nd.md` (the second AI's review of 0803b; both faults with their steps; the lead read the lines: `still_matrix` takes only the swing off, `surface_at` casts against the film)
**Area:** `blender/lifting_rig.py` (`still_matrix`, `surface_at`, the ground row), `blender/winch_sea.py` (the extra rope), `blender/swing.py`; tests, `changes/0928.md`. **Not:** how loads swing in the film

## Goal

The plan's numbers do not change when *Load swings* does. A red ground warning never goes away or appears because a load swings in the picture.

## What to mend (repeat each first)

1. **Active winch at sea:** the rope paid out in the film is worked out from the drawn, swinging hook. With None → Lively → None the plan read 11.6 → 9.0 → 11.6 mm into a plate: the red row vanished. The row reads the rope of the still load.
2. **Another crane's load:** the ray is cast against the other load where the film shows it. 100 mm clear became 27 mm inside. Every load on a crane counts where it hangs still.
3. Look for every other plan number read at a frame of a built film (clearance, zones, rigging, sheet): the same with None, Calm and Lively. Say in the report which were looked at.

## Done when

- [x] Both cases of the review as tests that fail before
- [x] 100 random plans (one or two cranes, on land and at sea, every winch mode): all rows the same to 0.5 mm with None, Calm and Lively
- [x] The live row still answers within its time on the big model (measured)
- [x] One green `[full run]`, `changes/0928.md`, report, queued

---

## Report (filled in by the chat that did the task)

**Result (29 Dec 2026).** The plan says the same with None, Calm and Lively, at sea and with a second crane too.

**What was wrong and is mended**
1. **Active winch at sea.** For a swinging load the winch gives another rope than for one that hangs still. Build now keeps the still
   load's rope beside the film's (`fr_sea_still`, derived, gone with Stop) and the plan reads that one. The review's case: 10.6 mm into
   the plate with None, Lively and Calm; the old code read 7.9 mm with Lively and showed no row.
2. **Another crane's load.** The rays look at what hangs on other hooks where it hangs still. The case as a test: 100.0 mm clear with
   all three; the old code said 9 mm inside (Lively) and 58 mm clear (Calm). A load the film shows standing on the ground counts there.
   The live row also looks again when only the other crane's load moved.
3. **Found while looking (point 3):** at sea the clearance row said "Not looked at: … what other machines do in the film" as soon as a
   crane's load swung, though that crane stood still. And the row "Load set down" (0962) looked at another crane's load where it swings:
   changed the same way, found by reading; it has no test of its own.

**Looked at (every one with None, Calm and Lively):** ground gap (Check and live row), its red row and sentence, lowest point of the load,
hook target for the set-down point, CoG line, crane use and all live rows, clearance, exclusion zone and load radius, reach rings,
read-out, data box, the load panel's words, the gear rating with its angles, "out of date", the winch's line. The result along the path
and the plan sheet: only by 0803b's test (one crane on land), not on the random plans.

**Tested (4-core web machine)**
- 100 random plans (`tests/still_scenes.py`; 50 on land, 50 at sea; one or two cranes; Off, Passive, Active, Constant tension), about 14
  frames of each film: **100 the same to 0.5 mm**. The code before: 14 of the first 24 differ. Texts were compared to their last
  shown digit. One toss is left out on purpose: a load that cuts through two boom sections touches both at 0.00 m, and which of the
  two is named can change (plan 38); number and colour do not.
- New `tests/test_lifting_still_0928.py` (8 tests); the two cases and the clearance words fail on the code before.
- 304 tests of lifting, swing and winch at sea green here.

**Speed of the live row** (made model: 25,000 parts, 1,000 of them on the other hook, a new frame each look): 144 ms before, 153 ms now
while loads swing, 143 → 137 ms where nothing swings; a redraw with nothing changed 0.3 → 0.6 ms. The first version took 3.4 s; this
measurement found it. Not measured on the owner's PC.

**Open**
- A film built before this version needs Build & play once more for point 1.
- On the other hooks, things that are no mesh (a curve, copies made by nodes) still count where the film shows them.

**Runs:** one (`[full run]` 52579984398, green at the first try, 27 min).

**Model:** Opus · Medium was asked; right for this task. No subagents.
