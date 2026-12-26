# 0765 – The guide to the owner's private demo project, part B

**Who:** worker · **Private vessel: yes** · **Status:** done (21 Dec 2026) · **Branch:** in the private repository
**Started by:** lead, 16 Dec 2026 (owner 22:58) · **Model:** Opus · effort High

**The brief is in the private repository:** `Fresing-nl/fresing-render-vessel`, `tasks/0765-ship-guide-sea-cameras-film.md`. The same rules as 0757: here only the report in numbers and the
TASKS.md row, each push `[skip ci]`; gaps in the app in general words.

## Report (filled in by the chat that did the task)

Done 21 Dec 2026, in the private repository only (numbers here; names, shapes and pictures stay there).

- **Made:** chapters 11 – 16 of the private ship guide (sea and cable, quay, park and a small extra model, cameras, the film in three
  parts, labels / logo / finishing, render) – 8 offline files, 100 real-app pictures of public 0.2.598 with numbered
  marks; each file 2.6 – 5.9 MB, checked at 390 px (nothing wider than the page; wide tables scroll in their box) and in
  print (A4, 9 – 23 pages each). One start project for chapter 14 (88 MB).
- **Followed:** every chapter by an agent that did not write it, in the app; about 90 points found and corrected
  (wrong rows, a missing limit on a search, a click that lands on a see-through part, frame numbers, a few marks).
  Times a careful first-time user needs: 10 – 15 min (11), 60 – 90 (12), 55 – 75 (13), ~30 + 25 – 35 + 3 – 4 h (14),
  25 – 40 (15), 15 – 25 min of own work plus the renders (16).
- **Compared with the kit:** the film made by following the guide has the kit's length (179.2 s, 4,481 frames) and 88 of
  its 99 steps exactly (the rest other stops of the same motions); the park within 12 cm, the extra model within 5 cm, all 26
  of their joints; the 20 saved scenes by name, camera and what they show.
- **Measured (web machine, 4 cores, no graphics card):** Build of the whole film 179 s; quick look 6 – 17 s a frame on the processor
  (26 min for 10 s of film in one run); a Time test frame 397 – 452 s (Preview, HD); the overnight queue 21 jobs; the
  web 3D export at 37 % after 11 min (its light bake), stopped – the owner's PC with its graphics card will say.
- **Runs:** none – every push in the private repository `[skip ci]` (guide only); here one `[skip ci]` push.

**App gaps for the lead (general words; each may become a task):**
1. A camera's background blur does not reach a film when the film cuts to it.
2. A saved camera made while far things are in the scene gets a large near clip.
3. Steps cannot be copied between animations; two animations cannot be joined.
4. The view's label for a selected step names the row, not the step; long joint names are cut in a step's field.
5. The sharp-spot pipette cannot pick a drum covered by its own wound wire.
6. Camera-path points can only be dragged, not typed; a camera cannot be placed by numbers or brought in from another
   project; the view buttons give no view under water or beside a far part.
7. A second wire of the same name gets no row of its own in the tree.
8. Marking a whole imported model "still" marks every part (~790 rows, ~20 s); with the model's own row marked too, a
   slide joint made on it on a moving sea tilted the model (2 of 3 tries).
9. New models come in locked and ride with the ship until marked still; no button to put a model on the seabed or to
   leave it out of the clash check.
10. The quayside background lays a yard under the model – wrong for a ship alongside a quay.
11. The looks search ticks matching names in the whole project unless limited by hand; the tree search lists over a
    hundred rows for a common word and hides rows while text is left in it.
12. A new lead-motion step opens on the last lead motion used, with "from where it is" off.
13. A see-through part still catches the click that places a label; a label on a cable needs a click on a line a few
    pixels wide; labels are placed without seeing the step's caption that may cover them.
14. Flashing lights only come from a kit's script; a kit's logo path does not exist on another PC; one kit value goes
    past its joint's limit (the kit's own fault).
15. 6 Animation has two buttons of the same name "Time test (2 frames)" (the product video's and the video's), far
    apart and not told apart; adding a film to the render queue asks a question whose "Start" only adds the job.
