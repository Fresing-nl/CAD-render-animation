# 0769 – One set-up onto identical sub-assemblies, and a demo kit's films in the render queue

**Who:** worker · **Status:** running · **Branch:** `claude/busy-gauss-7tzvd3` (the session's branch)
**Started by:** lead, 21 Dec 2026 (0757's report, app gaps 3 and 5) · **Model:** Opus · effort High
**Area:** part A `blender/copy.py`, `blender/ops_copy.py`, `blender/ui_place.py` (one row), `context_menu.py` (one item) ·
part B `blender/queue.py` (adding jobs from a kit), `queue_store.py`, `core/demo_kit_run.py`, `core/demo_kits.py`; tests;
guide 2 Structure > Place and the render queue page.
**Not:** cable rollers and drums (0768), `paths.py` (0762, 0768). **Waits for:** nothing.

The two parts are independent: merge each on its own when it is green (A first).

## Goal

A: the owner sets up one machine once (joints, mechanisms, cable rollers) and puts that set-up onto the identical
machines already in his CAD model – a ship has several of the same winch, roller or cradle. B: a demo kit (and the
owner's own practice kits) can leave its finished films waiting in the render queue again.

## What happens (0757's words, general)

- **A:** Copy with joints (0293) makes a **separate model** and leaves the cable rollers' joints out. One set-up cannot
  be put onto identical sub-assemblies that are already in the CAD.
- **B:** since 0350d the render queue is the PC's own list. A demo kit cannot leave a film waiting there any more; a
  kit's pitch set opened in the app has the same limit.

## Do – part A: "Use this set-up on…"

1. Reproduce: an invented deck with four identical winches and six identical rollers (STEP, made by a tool in
   `tools/`), one of each set up by hand.
2. **Right-click > Use this set-up on… (and in 2 Structure > Place):** pick the source sub-assembly; the app lists the
   sub-assemblies that match it (same parts by shape and count, any place and turn), all ticked; Make puts every joint,
   mechanism, drum, cable contact and roller joint of the source onto each of them, placed by its own position. One
   undo step. A part that does not match is named, nothing is guessed.
3. Copy with joints keeps the cable rollers' joints too (the part of gap 5 that is a fault).
4. A model update (`reimport`) keeps what was put on, as it keeps a hand set-up.
5. Large models: on the stress ship (`make_test_stress.py`) finding the matches of one winch stays under 2 s; say the
   time in the report.

## Do – part B: a kit's films in the queue

1. Reproduce with the public practice and demo kits on `main`.
2. A kit's last stage can add its films to **this PC's** queue (the same jobs a user would add), once – opening the kit
   again does not add them twice. A kit that has no films adds nothing.
3. The jobs carry the kit's project file; they run from the queue window as any job.

## Done when

- [ ] A: the four winches and six rollers set up from one each in the real app, a picture (`tasks/0769/`); undo, update
- [ ] B: a public kit's films waiting in the queue after Make; opened twice, still once
- [ ] tour stop or PC-check line for A (`since="next"`), tooltips, guide, `changes/0769.md`
- [ ] merged after green runs (A and B may be two merges); report below filled in

---

## Report (filled in by the chat that did the task)
