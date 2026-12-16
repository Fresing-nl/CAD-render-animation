# 0757 – A practice project with a full guide for the owner (private)

**Who:** worker · **Private vessel: yes** · **Status:** done (16 Dec 2026) · **Branch:** in the private repository
**Started by:** lead, 16 Dec 2026 (owner 08:19) · **Model:** Opus · effort High

**The brief is in the private repository:** `Fresing-nl/fresing-render-vessel`, `tasks/0757-quadrant-over-deck.md`. Everything made by this task stays there.
In this repository only this file's report (what was tested, in numbers; no names, shapes, sizes or pictures of the model) and the
TASKS.md row, each push `[skip ci]`. Gaps found in the app go to the lead in general words; they become tasks of their own.

## Report (filled in by the chat that did the task)

Done 16 Dec 2026, in the private repository only (numbers here; names, shapes and pictures stay there).

- **Made:** a practice demo kit (its own model maker, one STEP of 190 invented parts) with a finished project and a film
  of 27.5 s (689 frames, 4 cameras) waiting for the render queue; an offline guide of 11 chapters with 15 real-app
  pictures (2.1 MB, checked at 390 px and in print: A4, 29 pages); a short first-steps page; the kit's own test
  (9 checks over the whole film) in the private workflow (about 1 min more per run); the private by-hand release of it.
- **Measured (web machine, 4 cores, public 0.2.585 and 0.2.589):** the kit builds in ~30 s; clash check 0 rows over all
  689 frames (210–217 s); the wires and the cable (not in the clash check) checked by rays every 2nd frame: nothing
  through a part, nothing closer than 20 mm; every cylinder within its measured stroke.
- **Follow-the-guide check:** a subagent that built nothing made the project from the STEP with the guide alone: the same
  12 joints and limits, 6 cylinders, 4 mechanisms, 3 drums, 4 cables of the same lengths, 5 lead motions with the same
  rows, the same steps (701 against 689 frames: a default not named – now named). Its 12 guesses are answered in the guide.
- **The private cable-lay demo kit** no longer built on 0.2.585+ (last checked on 0.2.411): the grips of 0532c put the
  first grip out of order along that kit's route (the cable looped back, +42 m) and a new mouth-bend note stopped its
  build. Kit 4 takes the grips off the route as the row's Remove does; the private workflow's 23 tests pass on 0.2.589.
- **Runs (private, Linux, one job each):** see the private REPORT.md; one push run red on the issue above, then green.

**App gaps for the lead (general words; each may become a task):**
1. A scissor lift whose arm rollers run in open slots: Lowest / Highest do nothing (no end found); the drive's limits
   must be typed in Joints.
2. A cable contact the cable does not touch in the CAD pose (a pulley reached only after a frame tilts): no button sets
   its wrap there to 0°. With it, Build warns; without it, the wire passes through the frame for ~1.6 s.
3. A demo kit cannot leave a film waiting in the render queue (the queue is the PC's own list since 0350d); the private
   demo kit's pitch set has the same limit when opened in the app.
4. Rollers under a cable that a moving part carries (the cable's own speed 0) do not turn; "Speed from" a slide joint
   counts its travel twice when the ship also sails (the layback fell from 38 m to 0).
5. Copy with joints makes a separate model and leaves the cable rollers' joints out; one set-up cannot be put onto
   identical sub-assemblies already in the CAD.
6. Renaming a mechanism leaves its joint "Scissor lift drive"; several mechanisms give several joints of that name.
7. Cameras from "Where I look now" are named "My view.NNN" and cannot be renamed in the panel; "To camera" lists only
   those names.
8. A new animation step starts "After above" (time greyed), a lead-motion step with "From where it is", a camera step on
   Move: each needs one click more than a written time suggests.
9. Add drum: the drum's joint sits on the sub-assembly above the barrel – a drum that is not its own sub-assembly turns
   its whole winch.
10. Since 0.2.589 a wire rope's bend on its drum is checked against 10 × Ø unless a Min. bend is typed (wire ropes have
    their own D/d rules).
11. 0532c's grip on a tensioner without inlet rollers can land out of order along a cable's route (seen on one private
    model: the cable looped back over the tensioner).
