# 0758 – The owner's practice project, version 2 (private)

**Who:** worker · **Private vessel: yes** · **Status:** done · **Branch:** in the private repository
**Started by:** lead, 16 Dec 2026 (owner 11:36) · **Model:** Opus · effort Medium

**The brief is in the private repository:** `Fresing-nl/fresing-render-vessel`, `tasks/0758-tables-with-a-lift-out-fence.md`. The same rules as 0757: here only the report
in numbers and the TASKS.md row, each push `[skip ci]`.

## Report (filled in by the chat that did the task)


**Done 21 Dec 2026** (worker, Claude Code on the web). Brief, kit, guide and full report in the private repository
(`REPORT.md`, task 0758); here numbers only.

- **Practice kit 2** made and checked on public **0.2.601 and 0.2.603** (newest; `app_min` 0.2.602): 122 parts, 16
  joints made by hand (34 in the panel with the app-made ones; 8 of them two slide joints per table fence), 2 cylinders, 3 drums, 4 cables, 6 lead motions, 2 films
  (31.5 s / 789 frames and 15.0 s / 376 frames), both handed to the PC's render queue (0.2.602). Build 24–33 s on the
  4-core web machine; the kit's tests 11 passed.
- **Checks over every frame of both films:** clash check 0 rows (175 s and 170 s), no wire or cable through steel, all
  four cables OK at every frame; each fence down 2.8–8.4 s before the moving part reaches it.
- **The lead-motion window** (real app under xvfb, the window's own buttons): twelve rows with one joint used twice per
  fence, Overlap 0 + One after another gave exactly the kit's rows. Two slide joints per fence are enough.
- **Guide:** 12 chapters, 16 pictures retaken in the real app, 390 px wide on a phone. An agent that did not write it
  followed the fence chapter and the lead-motion chapter in the real app: the same 8 joints and the same 12 + 4 bars as
  the made project; its 4 text faults (the first lead motion is made with Make one…, a count, a button the window does
  not have, a row of buttons below the fold) are fixed.
- **Runs (private, Linux, one job each):** 1 red – the push to main on public 0.2.603: kit 2 passed, but two of the
  private cable-lay kit's tests still expected its queued films to render "this project" (empty); since 0.2.602 (0769)
  they carry the saved project's own file – the test takes either now; then green (10 min) and the by-hand release run
  `quadrant-kit-2` with zip and guide.

**App gaps seen (general words, for the lead):**
1. "Only when the cable reaches it" (0762 item 6) works: a pulley reached only after a tilt is now right through the
   whole motion. But the tick keeps the side the row has, and a contact added by a click on a wheel's top is drawn
   under it: the user must press Flip side first. Without it the wire runs through the frame for about 1 s.
2. After Add drum on a wire read from CAD, "From CAD cable again" is still needed: without it a short wire lost its path
   (0.2.599) or its drum shows a fleet angle of 90° (0.2.601).
3. Draw cable route cannot start on a part whose curve the route then follows ("The cable's start lies inside the
   circle of contact 1"); drawing through a closed tensioner is refused (open it first, then draw).
4. A drawn cable's note says "the CAD cable does not lie exactly on …" although there is no CAD cable (wording).
5. A cable carried by a moving part into the sea piles up on the seabed when the ship stands still; a hint to sail
   (Vessel at work Ahead) would help.
6. Rollers under a cable carried by a moving part do not turn (0768, not merged when this was checked).
