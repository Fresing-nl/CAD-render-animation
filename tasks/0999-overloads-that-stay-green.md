# 0999 – Overloads that stay green

**Started by:** lead, 29 Dec 2026, from the second AI's reading of what landed (`tasks/0998/a/REVIEW-2nd.md`; its numbers 1 – 6 are used here, each with the way to repeat it)
**Order:** b can start now; a after 0858e is on `main` (same files) · **a and b never take each other's files**

**The rule behind both:** a load the app knows is counted everywhere, or the row says "not checked". A green row next to a red one for the same lift is the worst answer the app can give.
**First step in both:** repeat each fault as the review writes it. One that does not show is no fault: say so in the report. A test for each that fails before the fix.

# 0999a – The lift's checks count the load that hangs

**Who:** second AI (lead, 29 Dec 23:5x), in the chat of 0982, right after it: the same files · **Model:** GPT-6.3 Astra · High · **Status:** open, after 0982 is built · **Branch:** `task/0999a-checks-count-the-cable`, starts from `task/0982-lifting-no-wrong-green` · **Lead review before merge: yes**
**Area:** `blender/lifting_path.py`, `lifting_rig.py`, `lifting.py`, `ui_lifting.py`; tests; guide where a sentence changes

1. **Number 2:** the chart adds the hanging cable, the live checks (C1, C10) and the lift path do not: 60.65 t against 12.80 t stands red while C1 stays at 0.45 t and green. One function gives the load at a frame; chart, live rows, path, sheet and plan all ask it. Search every other reader of the load for the same gap and list them in the report.
2. **Number 4:** a hole made narrower after Hang keeps the old green row (27 % instead of 21 % red). What a check read is what makes it stale: hole, pin, thickness, edge, not the axis alone.
3. The time-point search must find the worst moment of a load that changes along the way (cable laid down, load set down), not only of the path.
4. (lead, 29 Dec evening; `tasks/0996/b/REVIEW-2nd.md`) "The set's own master link does not go round this hook" stands on the panel when one hangs the load, but not in Check afterwards and not on the PDF, where "Shackles, gear" is green. It stays a row of its own, red, in Check and on the sheet, with both sizes; the green row says what it covers. `lifting_plan.py`, `core/lifting_path.py`.

# 0999b – The transporter's weight, and what Shuffle and Remove take with them

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Branch:** `task/0999b-hidden-weights` · **Lead review before merge: yes**
**Area:** `blender/transporter_load.py`, `ui_transporter.py`, `vehicle_loads.py`; tests; guide where a sentence changes. **Not:** `lifting*.py` (a), `ground_drag.py` (0890f runs there), `vehicle_sets.py` (0884m; when a fix needs one line in it, write it in the report)

1. **Number 3:** a weight typed on a transporter that now goes along with another stays hidden and wins: 7.45 t per line instead of 69.0, no warning. What the panel shows is what is counted; a hidden typed weight is shown or dropped, never used silently.
2. **Number 5:** a load made larger by a modifier (Array and others) is weighed as its plain mesh: 14.05 t per line instead of 53.3. Weigh what stands there.
3. **Number 1:** Shuffle takes a trailer away whose shape is animated through shape keys: count shape keys, their drivers and actions as "handled by the user".
4. **Number 6:** Remove says "it stays where it was" and moves a load that also had a parent of its own by 12 m. It really stays, at every frame, also with a parent that moves.

## Not in this task

New functions, other sums. The words of the panel stay but where they are wrong.

## Report

(a and b each their own)
