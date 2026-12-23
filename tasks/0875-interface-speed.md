# 0875 – A quicker interface (0875a, then b …)

**From:** the owner, 23 Dec 2026: "UI performance improvements". The last round (0431, 0469 – 0498, 0553, 0811) is from the first half of December and one day of the 22nd; since then the Outdoor and Workshop tabs, the review, the drive tool, floating things and much more came in.

# 0875a – Measure what the user waits for, mend the worst

**Who:** worker · **Model:** Opus · effort High (performance) · **Status:** open – **can start** · **Branch:** the session's
**Area:** measuring in `tools/` and `pccheck/` (adds); fixes in the files the measurement names, **one commit per fix**. **Not:** files of a running task: look at the lanes in `TASKS.md` and leave such a fix as a row for b

1. **Measure in the real app,** window and all, by clicking as a user does: small model, stress model (~11,500 parts), the 25,000-part ship; each also with an animation built and with an Outdoor scene. At least these:
   - start of the app · opening a project until the first click works
   - drawing the side panel and the left panel, each section open; typing in a search box; scrolling long lists
   - hover and click in the 3D view; hide, show, isolate; undo and redo
   - moving a joint slider; dragging a point of a drive or a road; a brush stroke on the terrain
   - the playhead dragged; playing the film; adding, moving and removing a step
   - opening Fresing Settings, Make, the Workshop and the Outdoor tab; switching workspace
2. **One table:** milliseconds best and worst, what a user feels (under 50 ms at once · under 200 ms fine · over that it is noticed · over 1 s it needs a progress line). Against the numbers of 0.2.350 – 0.2.500 where there are any: **what became slower since?**
3. **Which code is it:** a profile for every row over 200 ms, and which handlers run at every change although nothing of theirs changed. Many new modules hang a handler on every update: count them, with their time per update.
4. **Mend the five that cost a user most,** worst first. The rest becomes rows with a proposed fix, for the lead.
5. **It stays quick:** a count or a steady clock (`tests/steady.py`) for each mended place, and lines in the PC check's Stress run for those that had none. The rule for new handlers in one sentence for `CLAUDE.md`, as a proposal.
6. What only the owner's PC can tell (a real window with a graphics card) goes in one Stress run he starts himself; the report names the lines to look at.

**Speed only:** no panel looks different, no click changes. Results of buttons are compared before and after.
**An independent tester** (a subagent that did not write the fixes) tries to get a stale panel: undo, another project, two windows, a model update, the Client view.
**Done when:** the table before and after · five fixes with their numbers and the machine named · rows for b · one green `[full run]`, report, queued.
