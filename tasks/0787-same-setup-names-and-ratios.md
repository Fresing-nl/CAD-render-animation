# 0787 – "Use this set-up on…": copies named by place, each its own ratio

**Who:** worker · **Status:** done (0.2.608) · **Branch:** `task/0787-same-setup-names-and-ratios`
**Started by:** lead, 21 Dec 2026 (0764's app gap 5, after 0769) · **Model:** Opus · effort Medium
**Area:** `blender/same_setup.py`, its tests. **Not:** the drums (0768), lead motions (0786).
**Independent check:** the second AI's review after merge.

## Goal

When one roller's set-up is put on the identical rollers, each copy is named by where it is and gets the ratio its own
radius needs – not the source's.

## What happens (0764's words, general)

"Use this set-up on…" names the copies "… (PART) (2)" (not by place) and gives all of them the source's ratio, also to
those at another radius: on 33 rollers, 10 needed another ratio.

## Do

1. A test model with identical rollers at two radii on one cable (invented); a test that fails today.
2. Names by place as the app names other copies (side, row, number from the base outwards – follow 0767's camera naming
   pattern and say which rule you used); the ratio worked out per copy from what it drives (cable speed over its own
   radius), the source's only where the radius is the same; a copy whose ratio cannot be worked out is listed by name.
3. One undo step stays; `changes/0787.md`.

## Done when

- [ ] the two-radius case right in the real app (picture); 0769's tests still green
- [ ] merged after a green run; report filled in (model and effort, right or not)

---

## Report (filled in by the chat that did the task)

**What changed** (`blender/same_setup.py`, `ops_copy.py`):
- **Names by place** when the labels of the source and its twins repeat (a supplier's "PART"): `places()` reads each
  copy's CAD place in the model top's coordinates; the copies run along X or Y (whichever they spread over more),
  numbered from the model's origin outwards ("no. 1" nearest); copies on both sides of that line are "left" / "right"
  (looking outwards); rows on one side are cut where the distance from the line jumps more than 0.25 m, "row 1"
  nearest the line. Only the words needed. Names follow 0767's camera pattern "<name> – <place>":
  "Support – row 2, no. 1". The window lists "SUPPORT.ASM – row 2, no. 1" and names the source "(this one)". When the
  labels are distinct (WINCH 2 …) the 0769 rule stays ("Drum (WINCH 2)").
- **Ratio per copy** for a joint that follows a TURNING joint outside (`_ratio_on`): the source's ratio × its roller's
  own radius (read from its mesh about its axis) gives where it touches; a twin's touch radius moves by as much as its
  roller's centre does; the sign from the roller axis's parts (out, round, along) about the leader's axis (same → +,
  opposite → −). Same radius (±1 mm) → the source's ratio. A slide leader (cable speed) keeps the 0769 rule (same
  roller, same 1/r). Not worked out (the source's ratio is no roller ratio on that leader – its touch radius further
  than the roller reaches from its centre –, or the twin stands another way to the leader) → the source's ratio kept,
  listed in `r["unsure"]` and the message "Ratio not worked out – the source's kept, check it: <names>".
- One undo step unchanged (the operator's).

**Test model:** `test_same_parts.step` got a carousel (turntable Ø8 m at x 30 m, deck extended to 36 m) with six
identical SUPPORT.ASM (no instance names) at 2 m and 3.5 m, the one at 180° turned round.
`same_setup.set_up_test_model` also makes "Carousel" and the source "Support" (ratio −2000/120).

**Tested:** `tests/test_same_setup.py` 13 passed (3 new: the two radii – each roller's surface moves with the
turntable at its touch point, within 0.1 % –, the unsure case named, numbering of ROLLER 1–6); the 3 new ones fail on
`main`'s code. 0769's 10 tests unchanged and green. Real app `ui_test_same_setup.py` 13/13 (3 new checks: the window
names the five by place – picture below –, Return names the joints by place, ratios 16.67 ×2 / 29.17 ×3). PC check
`place.use_setup_on` OK, extended with the supports (2.4 s). Frozen dumps rewritten (pccheck, functions).

Window (real app, Linux): "SUPPORT.ASM – row 1, no. 1 … row 3, no. 3", all ticked.

**Open:** the place words are generic (left / right, rows) – on a ring of rollers they read as rows across the ring,
right but not "inner / outer"; a "ring" wording could follow if the owner wants it. Rollers that follow a turning
joint with an axis neither along the radius nor parallel to the leader are named "check its ratio" only when the
radius differs.

**Runs:** 2 – the `[full run]` (green) and the catch-up after the claim (green); no re-runs.

**Model and effort:** Opus · Medium – right (one design pass, no circles).
