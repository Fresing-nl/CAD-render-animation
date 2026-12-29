# 0930 – Mixed lifting sets: the reason is shown, old hangs are not green, the last limits

**Two tasks (lead, 28 Dec, 23:1x), so that part of it starts now:**
- **0930a = points 3 and 4** · **Who:** second AI builds (`tasks/SECOND-AI.md`), the lead checks · **Status:** open – can start · **Branch:** `task/0930a-spreader-copies-and-km` · **Area:** only `core/gear_layout.py`, `core/lifting_set.py`, `core/lifting_mixed.py`, tests, `changes/0930a.md`
- **0930b = points 1, 2 and 5 – 10** · **Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start (0852m is on `main`, 29 Dec); `lifting_mixed.py` is 0930a's: point 1 by `_key` in `lifting_rig.py` · **Branch:** the session's
**Started by:** lead, 28 Dec 2026, from `tasks/0926/REVIEW-2nd.md` (the second AI's review of 0926: its four faults are mended for new hangs; these are what is left)
**Area:** `core/lifting_mixed.py`, `core/lifting_path.py` (the rigging rows), `core/lifting_set.py`, `core/gear_layout.py`, `blender/lifting_rig.py` (`_key`), `blender/lifting_wrap.py`; tests

## Goal

Check and the sheet say **why** a row is amber or red, and nothing that was worked out by an older rule still reads green.

## What to mend (repeat each first with the review's steps)

1. **Old hangs.** `read_row` sets the row to the new rule after looking only at slack slings, so an end that does not fit the hole stays "Within entered limits". Simplest: a mixed hang from before 0926 counts as out of date ("Hang on the hook again"), as `_key` does for earlier tasks.
2. **The reason in Check and on the sheet.** `leg_reason` answers only for red rows and steep legs, so a slack sling reads "23 % of its WLL – amber, your limit is 90 %" and an eye that does not fit "27 % – red". The row says: it carries nothing; the eye of 21 mm does not go on the hole of 18 mm.
   The real-app test reads the finished sentence, not what goes in.
3. **A spreader kept in the project on the canvas:** `_max_outs` calls `spreader_bottom(n)` without the lookup, so a copy with two padeyes counts as four. The lookup goes through `cap`, `decide` and `_max_outs`; built-in, project and own spreaders alike.
4. **Distances in km without decimals:** the search for a length stops at five decimals (10 mm), one too few. It ends at a millimetre in every unit, not at a number of decimals. The 200 random sets also with inches alone and km, and with sets where no length is found.
5. **A hook between the web sling and the point:** the pictures draw the hook, not the sling's eye through the hole.

6. **(0930b, from `tasks/0933/b/REVIEW-2nd.md`, 1)** A lift point's hole turned by 90°: `_pins` stores each part of the axis without its sign, so (1, −1) and (1, 1) are the same and a red 108 % stays green at 54 %. Read by the lead. Only the whole axis turned round is the same hole. **The worst of all findings: do it first.**
7. **(0930b, the same, 9)** "Hold at end" changed: the check is out of date, and *Go there* never jumps past the film's end.
8. **(0930b, from `tasks/0954/REVIEW-2nd.md`, 3; read by the lead)** C4 passes an overloaded master link: `lifting_rig.py` hands the sling and the lift points to the check, never the other gear of the set, so the gear list says 125 % on the link and Check and sheet say 43 % green on the sling. Every item of the set that has a WLL counts, the worst one is the row. **With point 6 the first to mend.**
9. **(0930b, the same, 4)** The set's own rating counts as well: at 2.26 t on a set of 2.24 t the list says 101 % and C4 98 % amber. The tour and the PC check of this set fail when it is overloaded.
10. **(0930b, the same, 12)** `docs/guide/130-lifting.md`: the beam example names the sling length that works; a set that was changed is not called by its old name on the sheet (`core/lifting_gear_list.py`).

## Report 0930b (points 1, 2 and 5 – 10)

**Chat / date:** Claude Code on the web, 29 Dec 2026, branch `claude/determined-ride-osupkt`. Model: Opus · Medium – right.

**What changed**
- **6 (first):** a hang keeps the hole's axis without its sign but with its direction: turned by 90° it is out of date, turned
  right round it is the same hole. The review's case is red after hanging again (shackle 108 %).
- **8 and 9:** a new C4 row "Lifting gear set": every piece of the set with a WLL (link, hooks, shackles, slings) and the load
  against the set's own rating, from the same numbers as the gear list. The worst is what Check and the sheet show: the
  overloaded link reads 125 % red, 2.26 t on 2.24 t reads 101 % red. The tour stop and the PC check line of this set fail when
  it is overloaded.
- **1:** every hang on a gear set from an earlier version is out of date; what is out of date is never green ("not checked" in
  Check and on the sheet, no green tick in Rigging). A path checked with such a hang is out of date too.
- **2:** the sentence says why: "it is slack and carries nothing", "eye of 21 mm does not go through the hole (18 mm)", the
  sideways pull, the steep leg.
- **5:** the hook between a sling and a lift point is drawn, by Put on the load and by Hang on the hook, in the hole or in the
  shackle's bow. It rides with the load.
- **7:** a changed film end (Hold at end) makes the checked path out of date; *Go there* stops at the film's last frame.
- **10:** the guide's beam example names 4 m for the Ø610 pipe; a set whose pieces were changed is listed by what it is, not by
  the card's name (another size alone keeps the name).

**Tested and measured** (4-core web machine)
- 18 new tests (`tests/test_lifting_mixed_0930b.py`, `…_0930b_app.py`). On the code of `main` before this task 16 of them fail;
  the other two are the control cases.
- About 900 existing tests of lifting, gear, guide and lists green here, those that hold forces, leg lengths and tilts to
  fixed numbers among them: none of their numbers had to change.
- Real app (`lifting_mixed`): 18 of 18; it now reads the finished sentence of Check and of the sheet.
- GitHub: one `[full run]`, 52478883607, green. One of its 178 jobs (test suite 5) hung for 15 minutes while it fetched the
  repository, before any test; only the failed jobs were run again.

**What the owner will notice**
- Loads hung on a gear set with an earlier version ask once for **Hang on the hook**.
- Check can be stricter than before on **every** gear set, not only mixed ones: it now follows the gear list, which rates a set
  by its marked rating. In the 90° case the shackle itself is at 108 %, the whole set at 152 %.

**Open points**
- Whether the drawn hook fits through the hole is not judged; only the sling's eye and the shackle are.
- A hook that sits above a shackle on a lift point is drawn at the shackle, also when the set has the two in another order.
- In a set of one kind only (no sling round the part), Hang on the hook still draws no hook at the lift points.
- A set changed in an older project keeps its card's name until it is started again from a card.
- 0959b point 1 (a saved lift green at 76 % while the list says 104 %) should be mended by point 1 for loads on a gear set; its
  three-bar case was not tried here.

## Done when

- [x] Each point as a test that fails before; no force in any set changes
- [x] One green `[full run]`, `changes/0930a.md` / `changes/0930b.md`, report; a: "READY FOR THE LEAD:", b: queued

---

## Report (filled in by the chat that did the task)

### 0930a · points 3 and 4 · second AI, GPT-6 Codex

- **Canvas.** Before the fix a full SB-10 refused a third chain, but its project and library copies accepted it.
  The canvas and set checks now look up the same bottom padeyes. Tests cover a drop, paste, an overloaded set
  and a spreader with a third padeye free.
- **Lengths.** Whole kilometres gave “no length” on the review's two-point lift. The search now starts at the
  chosen precision and ends at the first step of 1 mm or finer, including fractional inches. Typing 0.002025 km
  and 0.002146 km back into the test brought the tilt from 18.10° to 0.10°.
- **Linux.** 459 tests passed, including Blender 5.2.3 as a Python module. The local precheck passed.
  Of 200 seeded sets, 175 needed advice. Across 13 distance settings, including inches and whole
  kilometres, all 1,217 offers rehung within 1°. Checked 948 “no length” and 110 whole-link refusals too.
  Compared the original hangs before and after the change on all 200 inputs. All 454 leg forces and 406 planned
  support forces matched exactly on the 176 sets that hung. The other 24 gave no hang in either run.
- **Guide.** The SB-10 and typing the checked length as shown are already covered in the lifting guide.
  What's new is in `changes/0930a.md`. One `[full run]` requested on `task/0930a-spreader-copies-and-km`.
  Lead to check and queue. No subagents.
