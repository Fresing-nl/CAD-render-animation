# 0970 – 0971 – What landed on 29 December: a large review, and what the film stamp still misses

**Started by:** lead, 29 Dec 2026.

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 0970a | Large review: lifting a cable over, mixed lifting sets | second AI · GPT-6.3 Astra · High | now (0930b when it is on `main`) |
| 0970b | Large review: the update, the scale model for printing | second AI · GPT-6.3 Astra · Medium | now |
| 0970c | Large review: the first two trains | second AI · GPT-6.3 Astra · Medium | now |
| 0971 | A film that goes on sees what is left | **second AI builds** · GPT-6.3 Astra · Medium, the lead checks | now, from 0964's finished branch |

# 0970 – Large review of 29 December (findings only)

**Area:** `tasks/0970/<part>/REVIEW-2nd.md` only, `[skip ci]`; no code. **How:** `tasks/SECOND-AI.md`, "Large reviews". On `main` 0.2.716 or later. Push early, add as you go. What the second AI built itself (0930a, 0939, 0946, 0951) is not in it.

| Part | Tasks | Look hardest at |
| --- | --- | --- |
| a | **0870d** Lift a cable over · **0930b** mixed sets, when it is on `main` | a green number that should be red: slings, grip, hook, the crane's chart with the cable's weight as it leaves the rack; a second and an eighth cable over a machine that was moved, scaled or changed after the first; steps moved, copied and deleted; saved, opened, built again; the clash check's silence; undo in the middle |
| b | **0944** the update · **0953** the scale model leaves out what it says | an update stopped at every moment, by reading and with stand-ins; a question to the network that `docs/COMPANY-USE.md` does not name; a print with sub-assemblies inside sub-assemblies, copies, hidden parts and joints: what the window says against what the files hold |
| c | **0905b** goods locomotive, container wagon | every choice at every level; a typed number, name and logo at both ends; many wagons at once; on a curve and over a change of slope; made, saved as mine, taken into another project |

Not again: what stands in `tasks/0933`, `0942`, `0950`, `0954`, `0959`. **Done when**, for each part: in short, at most 10 lines · findings with proof, worst first · fix rows · what was not looked at.

# 0971 – A film that goes on sees what is left (the second AI builds)

**Branch:** `task/0971-film-stamp-the-rest`. **Starts from** `task/0964-film-stamp-sees-more` (0964, green, on its way to `main`): when it is not on `main` yet, merge that branch into yours first. **Files:** `blender/film_stamp.py`, `core/file_marks.py`; their tests; `changes/0971.md`. Not `queue.py` (0952).
The three lines "Other gaps found by reading the data types" in 0964's report (`tasks/0960-what-the-night-review-found.md`). **A render test first for each:** change it on a stopped film, compare the pictures with a fresh render. What changes no picture goes in the report and stays as it is. What does is seen by the stamp.
**Most wanted, as our films have them:** driver targets, camera switches on markers, easing, points that move while their mean and spread stay the same, a parent changed with the place kept.
**Done when** also: 100 random changes of these kinds: each seen, or the same picture to the last pixel; the comparison on the big film of 0964 at most 1.2 × its time.

---

## Reports
