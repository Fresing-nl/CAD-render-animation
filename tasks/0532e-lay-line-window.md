# 0532e – Cable-lay L5: the "Lay line" window – name the stations in order, the cable follows

**Who:** worker · **Status:** open – can start (0532d merged, 0.2.588) · **Branch:** `task/0532e-lay-line-window` or the session's
**Started by:** lead, 15 Dec 2026 (study 0532 route C; brought forward by the owner 14 Dec, 0665 choice 1 ★ (a); 0715 has merged) · **Model:** Opus · effort High
(TASKS.md's old row said Medium; a new window with picks in the view is High)
**Area (files you own):** new `core/lay_list.py`, `blender/lay_window.py`, `blender/ops_lay_window.py`, `blender/ui_lay_window.py`; one button in `blender/ui_paths.py`; one line each in
`blender/panels.py` / `ops_setup.py` (the window's mark), one function entry, one tour stop; tests
**Not:** the route's maths and its refusals (`paths.py`, `drawn.py` – call them); a curved route, layback / tension steps (0532f); the second end over the quadrant (0532g)
**Waits for:** 0532d (the bend and the pull at every station; it changes `paths.py` and `ui_paths.py` now)

**Running beside it (15 Dec 23:30):** TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its end "Group of 15 Dec 23:30".
In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps both
sides' intent.

## Goal

An offshore engineer builds the lay line without knowing where to click: a window lists the stations from the carousel to the seabed, each
picked from a list or in the view, says at once what is wrong between which two, and makes **the one cable** of 0532b.

## Read first

- `tasks/0532-study-one-continuous-cable.md`: the picks and route C ("a window asking for the stations in order … and building route A; the place for
  lay-plan numbers: length on the reel vs. route length"); its notes n1 – n8
- `tasks/0665-ai-user-tests-b13-animator-offshore.md`: rows 1 – 4 and the users' own words – "Let me draw the cable by naming the parts in order from a list", "One place
  that lists the cable's contacts so I can pick the tensioner rollers"
- 0715's and 0532d's reports. The pieces to call: `drawn.tensioner_rollers`, `paths.check_route`, `paths.cut_words`, the route making of `ops_drawn.py`, 0532d's stations

## Do

1. **Findings first:** what the app can recognise by itself on `tools/make_test_lay.py`'s line (carousel, loading arm's sheave, tensioners, deck rollers, chute, quadrant) and how
   surely. Only what is found surely is proposed; nothing is guessed into the list.
2. **The window** (a function window like the Lifting gear's, resizable, opened by **Lay line…** in 4 Motion > Cables and paths):
   - top: the cable's Ø and name
   - the list, start → sea: number, kind, part name, what 0532d says there (bend, pull). Buttons: **Find stations** (point 1), **+ Station** (pick in the view, or
     from a searched list of parts), up / down, remove, show in the view
   - a tensioner is ONE row and takes its rollers by itself
   - bottom: water depth and layback when the last station is the sea; length of the route beside length on the reel
   - always visible: the check in one sentence. A refusal marks the two rows it lies between and says the fix in the words of 0715
   - **Make the cable** / **Update the cable** – one undo step
3. **Nothing new saved:** opening the window on an existing cable fills the list from that cable's own contacts; a cable clicked by hand opens in it too, and a
   cable made here can be changed by hand.
4. **Pictures before the claim:** the window with the test line whole, with a refusal, and empty, 2560 px wide plus 100 % crops. Push, then one line
   **"WAITING FOR YOU: pictures"** – the lead looks first, then the owner.
5. CLAUDE.md §6: tooltips, guide section in `090-motion/060-cables.md`, guide question, function entry `since="next"`, a tour stop in the sea-cable set, PC-check line
   `motion.lay_window`, search words.

## Done when

- the test line from the empty window to the cable on the seabed in the real app, by the list only; the same length as 0715's nine clicks (25.78 m, ± 10 mm)
- 0715's four refusal cases each mark the right two rows
- a second project, the stress model with the line beside it: opening and one changed row < 0.5 s on the web machine, measured
- `tests/data/compat/fields.json` unchanged; `changes/0532e.md`
- lane runs while building; ONE `[full run]`; queued and claimed as CLAUDE.md §2 on `main` says **at the moment your full run
  is green** (read §2 again then: the merge train of 0584e may be in force by that time); `main` contains your commit; the
  report below filled in (numbers with the machine they were measured on, runs needed, open points) and this row in TASKS.md
  set to done

## Report (filled in by the chat that did the task)

_Not started._
