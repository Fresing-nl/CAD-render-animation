# 0754 – Find joints, part 3: the "Find joints…" button (0590's AJ3)

**Who:** worker · **Status:** open – can start (0776 merged 21 Dec, 0.2.606) · **Branch:** `task/0754-find-joints-button`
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
