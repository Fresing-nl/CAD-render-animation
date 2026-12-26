# 0769 – One set-up onto identical sub-assemblies, and a demo kit's films in the render queue

**Who:** worker · **Status:** done (A 0.2.601, B 0.2.602) · **Branch:** `claude/busy-gauss-7tzvd3` (the session's branch)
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

**Part A – Use this set-up on… (0.2.601).** New `blender/same_setup.py`: `find` = the sub-assemblies the same as the
picked one (the same parts by mesh points / faces / size to 0.1 mm, the same places to each other by the CAD matrices,
0.5 mm / 1e-3 turn; any place and turn of the whole), the odd one named with the part that differs; `apply` = the
source's joints, couplings, cylinders, mechanisms, way covers, hoses, cables + drums onto each, placed by T = target @
source⁻¹, all targets' joints in ONE `joints.rebuild_from_specs` batch; a follower of a joint outside (a deck roller on
the cable's slide joint) keeps its leader, its ratio's sign turned when its axis points back. Window
`fresing.use_setup_on` (ops_copy.py, a function window, all ticked, one undo step), a right-click item and a row in
2 Structure > Place. **Copy with joints** now keeps a cable roller's / sheave's own joint when its cable is not read
again (0757 gap 5). Test model `test_same_parts.step` (`tools/make_test_same_parts.py`): a deck with 5 winches (one
different) and 6 rollers, turned 0 / 90 / 180 / 33°. PC-check line `place.use_setup_on`, function entry
`structure.use_setup_on`, guide 2 Structure > `#use-setup-on`. Pictures: `tasks/0769/window_use_setup_on.png`,
`menu_use_setup_on.png`, `view_winches_set_up.png`.
- Tests: `tests/test_same_setup.py` 10 (find + the odd one, turned winches, a turned roller's negative ratio, one row
  unticked, undo, model update keeps the joints, Copy keeps the roller's joint, a paths_a cable joint comes along);
  real app `tools/ui_test_same_setup.py` 10/10 (right-click, the window, Make, Ctrl+Z, the picture).
- **Measured on the 4-core web machine, stress ship 25k** (23,840 placed parts, 24,910 objects after a draft import):
  `find` of the 3 same mooring winches 0.23 s (0.12–0.14 s when the part tree is kept); `apply` of 3 joints onto them
  4.3–4.5 s (7.5 s before the joints' chain pose was batched; the rest is two whole-scene updates of ~1.8 s each,
  Blender's floor at that size). Test model: find 1 ms, the PC-check line 1.7 s.

**Part B – a demo kit's films in the render queue (0.2.602).** A kit's stage `demo.queue_films` puts its animation in
the project's queue; `demo.build_project` stores the waiting jobs in `scene["fr_queue_films"]` (marked derived in
`fields.json`) and hands them to this PC's render queue after Make (`ops_demo.wrap_up`) and when the project is opened
(`queue.on_load`); `queue_store.hand_in` adds each job id once – opened again adds nothing, a film rendered and taken out
never comes back, made again the old waiting film gives way; a kit without films adds nothing. The jobs carry the kit's
project file and run from 7 Render queue like any job. The test kit got a stage "films"; function entry
`help.demo_kit_films`, guide `#kit-films` (render queue page) and a line in the demo page.
- Tests: `tests/test_kit_films.py` 4 (the rules, built → handed once → opened twice still one, the message, no films);
  `test_demo_kits.py` follows the new stage; real app `ui_test_demo_kits.py` 33/33 (3 new checks: one film after Make
  and open, still one opened again, one – the new one – after making it again); PC-check line `demo.kit` checks the
  stage and the one film.

**Also fixed on the way:** `test_ci_tools.py` allows 150 jobs a run (a new test file; the third full run beside two
others with a claim held now runs all but five – open point for the lead, as 0766's). The toolbox tests' date fault
(their jobs dated 18 Nov, the inbox cleans after 30 days by the real clock: red since 18 Dec) was fixed by 0762 at the
same time; the merge took 0762's fix and dropped mine. The search-words line for the new section was left out (the
list's cap of 110; the section's title answers "put the same joints on the other winches").

**Runs:** A – full run red (the toolbox date fault, the 150-job bound, the search-words cap, and a one-off
`ui_test_quiet.py` "redo panel back" miss that passed 148/148 locally and on the next run); full run green; catch-up
green; the fast-forward was refused (the lead pushed to `main`) and I had chained the unclaim onto it, so the claim
went to 0762 and A queued again; merge conflict in CHANGELOG + the toolbox test, landed again, full run green (main
brought core files), merged, release 0.2.601 published and offered. B – full run green, catch-up, merged.

**Open:** a kit that puts jobs in the project's queue now gets them all in this PC's queue at Make – the private
cable-lay kit's pitch set (10 stills, 4 clips) may do so: the lead may ask the owner to run the private kit workflow by
hand. Tracks stay left out of Copy / Use this set-up on (as before).
