# 0754 – Find joints, part 3: the "Find joints…" button (0590's AJ3)

**Who:** worker · **Status:** running · **Branch:** `claude/charming-planck-c9adcl`
**Started by:** lead, 21 Dec 2026 (study 0590 picks 1, 3, 4; study 0749 "What changes in the other studies' plans")
· **Model:** Opus · effort Medium (UI and the app's own make functions on 0751's finished finder)
**Area:** new `blender/auto_joints.py`, `ops_auto_joints.py`, `ui_auto_joints.py`; additive: `ui_motion.py` (one
button in 4 Motion > Joints), `core/places.py`, `core/functions.py`, `blender/tour.py`, `pccheck/checks.py`,
`docs/guide/` (4 Motion). **`joints.py`, `cylinders.py`, `linkages.py`: no change.**
**Not:** the finder's rules (0751 done; names are 0753 – may run beside), the review list in the app (0779), a question
after an import (pick 4: only in 4 Motion > Joints for now).
**Waits for:** 0776 merged – the joints it makes are written as records of a run "by the app" in the review folder.
**Independent check:** the second AI's review after merge.

## Goal

One click on "Find joints…" in 4 Motion > Joints shows the proposed joints as arrows on the model and as a tick list;
nothing is made until Make. Make creates the ticked joints, cylinders and mechanisms in walk order as ordinary joints,
in one undo step, and each made joint is recorded so the review can later show it as "not checked yet".

## Background (read only these)

- `tasks/0751/AUTO-JOINTS-API.md` – the input (how to fill `Part` from a Blender part), `find(parts, chosen)`, the
  output, and "Making them (0754)" with the exact `joints.create` / `cylinders.create` / `linkages.create` calls.
- `tasks/0590-study-auto-joints.md` AJ3 and the pictures on its pick page (`tasks/0590_page/`, red / yellow arrows).
- `tasks/0749-study-review-mode.md` "What changes … 0590 AJ3": the tick list is a run "by the app"; Make applies card by
  card in walk order; each found joint can be taken back alone later (RV7); every one arrives "not checked yet".
- 0776's `core/review_store.py` (records, runs) once merged.

## Do

1. **Read the parts** of the whole model or of the selection (`chosen`): one `Shape` per mesh, `fr_uid` as key, CAD
   pose for hidden parts; a job with progress and Stop on big models (the stress model takes ~6 – 7 s).
2. **Show:** arrows on the model (GPU draw handler; slide and turn drawn differently; yellow when `doubts` is not empty,
   red when not ticked); a tick list in a function window: id, kind, the moving side's name, `why`, `doubts`,
   alternatives side by side (one tick between them); a row click shows its parts (`part_show`).
3. **Make:** in the list's order; skip what is not ticked; a joint whose `rides_on` was not made is made on the base
   and says so; cylinders and mechanisms through their own create functions (their member joints not made twice).
   **One undo step** for the whole Make. Joints already in the model are not proposed again (match by axis and parts).
4. **Records:** a run with `helper` = "app:find joints", one record per made thing (0776's store), so RV3 / RV7 can show
   and take back each later. Nothing else is saved for the proposals (they live in the window).
5. Travel limits are not found: the made joints get the app's default limits, and the list says "limits: type them".
6. Function entry, tour stop, PC-check line (the finder on the crane set), guide section, a lesson step on the crane;
   `changes/0754.md`.

## Done when

- [ ] the crane, the mill and the stress model in the real app: arrows, list and Make (pictures dark and light)
- [ ] Make = one undo step; Ctrl+Z leaves the model as before; joints already there are not proposed again
- [ ] the records of a run "by the app" in the review folder; nothing saved for the proposals
- [ ] tour, PC check, guide, function stamps; merged after a green full run; report filled in (model and effort)

## Not in this task

Finder rules; a question after import; the review UI.

---

## Report (filled in by the chat that did the task)

**Done** (21 Dec 2026). Opus · Medium: right – the work was a panel along existing patterns; the naming of what moves and the
mechanisms' loose pins took the most time.

**What there is now.** 4 Motion > Joints > **Find joints…** opens a function window: the finder of 0751 reads the whole model
(or the selection and what touches it) in a thread with progress and Stop, then shows arrows on the model (ring = turn, double
arrow = slide; green ticked, yellow a doubt, red not ticked; a dark under-line, so they read on dark and light) and a tick list
(id, kind, what moves, why, doubts, alternatives as one choice). A click on a row shows its parts. **Make the ticked** makes joints,
cylinders and mechanisms through their own create functions in walk order. New: `core/find_joints.py`, `blender/auto_joints.py`,
`ops_auto_joints.py`, `ui_auto_joints.py`; `joints.py`, `cylinders.py`, `linkages.py` and the finder are not changed.

- One undo step; Ctrl+Z leaves every part where it was, redo brings all back. Joints already there are not proposed again.
- + turns a boom up. A sub-assembly that moves as a whole is made and named as that sub-assembly (BOOM.ASM, X.ASM).
- Looking never changes the project: a posed model is read in its CAD pose; a built animation stays (places worked out).
  Make takes a built animation off and says so.
- What only a name speaks for (0753: a trolley, one-solid hinges, a slewing bearing) starts **without** a tick (0590 pick 2); a
  name the shapes agree with starts ticked.
- With a selection, the selected parts are the side that moves.
- Records: one run "app:find joints" with one record per made thing; nothing saved for the proposals; an unsaved project
  has no review folder and the window says so.
- Lesson step 3 on the crane (now 14 steps), tour set "Find joints", PC-check line `joints.find`, guide section, search words.

**Measured (web machine, 4 cores, no graphics card), with 0753's finder merged in.** Look + Make + look again on 14 test models:
everything ticked was made and nothing made was proposed again, except `test_tracks` (below); `test_same_parts` finds nothing.
Looking takes 0.02 – 0.2 s there. Real app, pictures dark and light looked at: crane 3 found (trolley by its name, not ticked), 2
made; mill 4 of 4; one Ctrl+Z back to 0 on all. **Stress model (11,228 parts), real app on a software-drawn screen:** 5 found
(4 doors, the crane's slew; all by name, so none ticked until All), the click 0.4 s, reading + looking 16 s in a thread with the window
alive (9.7 s without a screen), all 5 made. Make took 11.2 s without a screen, 2.7 s after one map of names instead of a lookup per part.

**Open.**
- `test_tracks`: the finder reads three mechanisms in the track links and the tilt; Make refuses them in words and makes the 5
  joints. A rule for link chains would belong in the finder. Its rows there also vary a little with rounding (a CABLE turn at the second look).
- A cylinder whose rod already moves with a joint made earlier (Make with only the boom ticked) is refused with the reason: take the rod
  off that joint first. The app never changes a joint that is there.
- Travel limits are not found (as briefed): type each Min and Max.
- Nothing was tried on Windows by hand or on a graphics card. No subagent; the independent check is the second AI's review.
- `tests/test_ci_tools.py`: a full run is now 153 jobs (was 152).

**GitHub runs.** Four full runs, one cancelled, one short docs run at the merge. 1 (46cbf44) red: the crane lesson got two steps, and
the PC check's lesson line, two real-app tests, the tour's dump and the run's job bound still had the old numbers. 2 (1de5b6f) green,
12.7 min. A run of a merge pushed too early was cancelled by me (the next task to land was sure to conflict). 3 (71a8deb) green on 0.2.614.
4 (5f56810) green on 0.2.623 while holding the claim, 12.4 min, 163 jobs: a full run instead of a catch-up, because the tour's dump file
conflicted. That file holds every stop's running number, so any two tasks that each add a tour stop conflict in it: worth a small CI task.
