# 0767 – Fewer clicks: camera names, new animation steps, names of mechanisms

**Who:** worker · **Status:** open – can start · **Branch:** `task/0767-fewer-clicks` or the session's
**Started by:** lead, 16 Dec 2026 (gaps found by 0757; the owner builds a film with about 20 cameras from 17 Dec) · **Model:** Opus · effort Medium
**Area:** camera and animation panels and their operators, `mechanisms.py`, tests, guide. **Not:** cables (`paths.py`, 0762), lessons (0766). **Waits for:** nothing

## What is in the way (0757's report, points 1, 6, 7, 8, 9; check each on today's `main` first, some may be gone)

1. **Cameras** made with "Where I look now" are called "My view.NNN" and cannot be renamed in the panel; "To camera" lists only those names. → rename in the list (double-click, like joints); every place that names the
   camera follows; a new camera gets a useful name at once ("Camera 3 – Crane", from the part it looks at).
2. **A new animation step** starts "After above" with the time greyed, a lead-motion step with "From where it is", a camera step on Move: one click more each time. → find out with ten typical steps what people want most, and make that
   the start; keep every old project as it is.
3. **Renaming a mechanism** leaves its joint "Scissor lift drive"; four mechanisms give four joints with that name. → the joint follows the name.
4. **A scissor lift with open slots:** Lowest / Highest do nothing. → find the ends from the arms' reach, or say in words that the limits must be typed, with a button to that field.
5. **Add drum** puts the joint on the sub-assembly above the barrel, so a drum that is not its own sub-assembly turns the whole winch. → warn before, and offer "only the drum's parts".

1 and 2 first: merge them on their own tonight if 3 – 5 take longer.

## Done when

- [ ] clicks before and after for each point, from the real app; old projects open and play the same
- [ ] tests, guide pictures of the changed panels, CHANGELOG; merged after a green run

---

## Report (filled in by the chat that did the task)
