# 0532e – Cable-lay L5: the "Lay line" window – name the stations in order, the cable follows

**Who:** worker · **Status:** done (21 Dec 2026), queued for the merge train · **Branch:** `claude/lucid-euler-thr021`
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

## Findings (point 1) – what the app recognises on the lay line test model

Measured on the web machine (4 cores, no graphics card), `test_lay.step`, draft.

| Station | How the app knows it | Sure? |
| --- | --- | --- |
| Carousel ('CABLE COIL') | a part called a coil inside something called a carousel; its axis, inner / outer radius and height from its round faces | yes – with two carousels it asks for the right one |
| The two tensioners | an assembly called a tensioner with at least two cable rollers square to one line; both on ONE line (the cable's) | yes |
| The two deck rollers | round parts whose surface lies one cable radius under that line | yes |
| Stern chute | a part-round surface that takes the line and is there on the side towards it | yes |
| The sheave after the carousel ('GUIDE SHEAVE') | a grooved wheel before the first tensioner, square to and in line with the line, its rim level with the cable that leaves the coil's top turn | yes – two such sheaves: named, not added |
| Quadrant | a round shape by name, but the line does not run over it | **no** – named under the list, never added (0532g) |
| The sea | proposed only when the project has a sea and the line ends on a chute | one click: Into the sea |

Without a carousel, without tensioners, or with tensioners not on one line, Find stations adds only what it knows and says in one line what to add by hand.

## Design

- `core/lay_list.py` (no Blender): kinds of rows, the order rules, which side the cable passes, the line through the tensioners, which two rows a fault lies between, the length on the reel (wound as the app winds it), the sentences.
- `blender/lay_window.py`: the list while the app runs (never saved), Find stations, the check (0715's `check_route` / `cuts_into` on the list's route), Make / Update (0532b's one cable), a cable that is there -> its list (from its own contacts).
- `blender/ops_lay_window.py`, `ui_lay_window.py`: the window (a function window, `form_window`) and its page. What does not apply is grey and stays in its place.
- `paths.cuts_into` reads all boxes in one go first (`_parts_near`) – the same tests decide after it, so the refusals are the same (`test_the_boxes_read_in_one_go_leave_out_no_part`; 8 random boxes among 11,807 objects: the same parts).

## Pictures (point 4) – waiting for a look

2560 px, the real app: `tasks/img/0532e_empty.png`, `0532e_whole.png`, `0532e_refused.png`; the window alone at 100 %: `0532e_empty_window.png`, `0532e_whole_window.png`, `0532e_refused_window.png`, and after Make the cable `0532e_made_window.png` (0532d's pull at every station that has one).

## Report (filled in by the chat that did the task)

_Done 21 Dec 2026, Opus · High. Everything below was measured on the web machine (4 cores, no graphics card)._

**What the owner gets:** 4 Motion > Cables and paths > **Lay line…**: a window with the line's stations in a list. Find stations, Pick in the view, From the list…, Into the sea, Make / Update the cable (one undo step). A fault marks the two rows it lies between; a missing station is one button.

- **Pictures approved by the owner** (21 Dec) with one change, made: a row that bends tighter than allowed gives a **warning sign** in the sentence, not the green tick; the rows are red under "Bends it to". New pictures in `tasks/img/0532e_*` and the guide.
- **Real app, real clicks** (`tools/ui_test_lay_window.py`): 23 of 23, run again after that change. One cable from the carousel to the seabed, 119.50 m (as the list said before Make; not compared with a cable clicked by hand into the sea). Over the deck: 25.777 m from the list and from the nine clicks.
- **0715's four refusals** each mark the right two rows (`tests/test_lay_window.py`, 34 tests; `tests/test_lay_list.py`, 18).
- **Stress model with the line beside it (11,807 objects):** opening 0.2 ms empty, 0.07 s on a made cable; a row removed 0.34 s, added 0.36 s; Find stations 0.43 s.
- **Nothing new saved** (`fields.json` unchanged).
- **Around it:** guide section "The Lay line window" with two pictures, two search questions, function entry, `changes/0532e.md`, PC-check line `motion.lay_window` (5.2 s), tour stop `lay_window`.

**Differs from the brief**
- The tour stop is in the `lay` set, not the sea cable's: that test model has no carousel and no tensioners.
- Speed-only changes outside the area: `paths._parts_near` reads all boxes in one go, `paths._cable_words` is kept, `tree_maps.operation(reads=True)`.

**Open points**
- Make the cable takes ~10 s on the stress project (1–2 s on the test line alone); not looked into.
- The Pull column shows "–" until the cable is made.
- No lesson step: the lay line's lesson still teaches the clicks.
- No second person tried to break it here; the second AI's review after the merge is the check.
- The plan stands at its ceiling of 152 jobs: the next new test file needs the times recorded again.

**Runs:** two lane runs while building (green) and one `[full run]`, 50926948024: green at the third attempt. Only the real-app test `switch` was red ("the pill is drawn", 21/23), twice. It is not this task: plain `main` fails the same way on the web machine, 1 of 6 runs; `switch` ran first in its piece, so what shares the piece does not matter. For task 0791: the top bar is not redrawn within the 1 s the test waits after the setting goes on. A second `[full run]`, 50961840512, was needed while the task waited on the train: tasks 0754 and 0623d landed first and clashed with it in the tour list and the client-view list (merged by hand, lists written again); green at once.

**For the merge:** the branch conflicts with `main` (after 0.2.615) in one file, the written list `tests/data/tour_dump_0585d3.json`. If the train sends it back: merge `main`, `python tests/test_tour_split.py --write` (also `test_functions_split.py`, `test_pccheck_split.py`), `[full run]`, queue again – or 0792 does it.

**Model and effort:** Opus · High was right (new window, picks in the view, speed on a big model).
