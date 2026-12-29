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

## Done when

- [ ] Each point as a test that fails before; no force in any set changes
- [ ] One green `[full run]`, `changes/0930a.md` / `changes/0930b.md`, report; a: "READY FOR THE LEAD:", b: queued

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
