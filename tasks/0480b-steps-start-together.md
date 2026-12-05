# 0480b – Animation steps that start together and last the whole animation

**Who:** worker · **Status:** done 5 Dec 2026 – 0.2.375. Was: running (5 Dec) · **Branch:**
`claude/laughing-hamilton-w2fs3y`
**Started by:** lead, 4 Dec 2026 (study 0480 picked by the owner 20:35, pick A + the label of pick H) · **Model:**
Opus · effort Medium
**Area:** `blender/props.py` (`FRAnimBlock` additions under **new names**), `blender/animation.py` (the times follow),
`blender/ops_motion.py` (`FRESING_OT_block_add` ~925: start + the first free joint), `blender/ui_motion.py` (the steps
box of 6 Animation, "Start from" ~1158, the Poses box's explode hint ~736–797), `blender/lessons/crane.py` (the
exploded-view words); PC-check line, tour stop (after 0499), guide, function entry, tooltips, compat fields.
**Not:** the Poses box's Explode itself (0480c makes it one button – after this task); `blender/sequence.py`,
`states.py`, `turntable.py` (0480f); `product_video.py`, `ui_gcode.py`, `ops_gcode.py` (0480a); step bars on the time line
(0480d); ready-made steps in the + (0480e); `handlers.py` (0488a).

## Owner's pick (4 Dec 2026 20:35 – study 0480's page, all ★)

`0480 pick: A H D B C+ X1 W1 K1 E1 R1 M1 O1 P1 P2 P3 S1 G I J` – this task is **A**, plus H's "Start scene" label
(it sits in `ui_motion.py`).

## Why

0305 (23 Nov) and 0480 (3 Dec, on 0.2.339) walked three videos. Today **every step starts where the last one ends**
(`block_add`: `b.start = prev_end`). So steps that should play together need the same typed Start. A camera step's
length is copied by hand from the step it follows. When the program gets longer, the riding camera stops early.
Counted: crane walk 6 typed numbers, mill 2, product 12. With this task the crane needs ~4 and the mill 0 (0305's count).
It was the biggest snag every walk hit.

## Read first

`tasks/0480-study-exploded-views-window.md` – "In short", section 1 (points 1–4 and 7) and section 4 row 1;
`tasks/0305-…` section on A (the counted walks); `tasks/0422-…` report (a retime keeps the user's own keys –
`animation.timing_changed`, `JOINT_ID`, the kept edits ~404–888). Build on that: a time that follows by itself is a
retime and must keep the user's keys exactly as a typed one does.

## Do

1. **Two new fields per step** (`FRAnimBlock`, new names – never re-mean `start` / `duration`):
   - `start_rule`: **After the one above** (today, the default for new and old steps) · **With the one above** · **At a
     time** (uses the typed `start`).
   - `length_rule`: **Its own time** (today, default) · **The whole animation** · **As long as the one above**.
   - Enum items get explicit numbers; record them in `tests/data/compat/fields.json` (`tools/compat_fields.py
     --record`). **An old project opens exactly as it was:** old steps read as "At a time" + "Its own time" (their typed
     values), so nothing moves by itself. Only steps added after this task default to "After the one above". Say in the
     report how you told old and new steps apart (e.g. a third enum value "as saved", or a version mark).
2. **Times follow by themselves** (`animation.py`): one function works out every step's start and length from the rules,
   top to bottom, **before** Build. The typed `start` / `duration` still show the worked-out numbers (greyed when a rule
   sets them). "The whole animation" = from its start to the end of the last step that does not last the whole animation
   (no loops: a step whose rule would depend on itself is refused, with a red line in words). A G-code step's length
   comes from the program as today; a camera riding "the whole animation" follows a longer program.
   Every change goes through `timing_changed` (0422), so a retime keeps the user's own keys.
3. **The steps box** (`ui_motion.py`): per step two drop-downs "Starts" / "Lasts" beside today's times; tooltips in
   plain words. Keep the box as short as today for a step with the default rules (one row).
4. **`block_add`:** a new **Move joint** step takes **the first joint no step moves yet** (in 4 Motion's order), not
   4 Motion's selected joint; when every joint is used, the selected one as today. The motor's rule stays.
5. **Labels and words:** "Start from" (`ui_motion.py` ~1158) reads **"Start scene"** and lists the saved scene made last
   at the top. The Poses box's hint about the exploded view and the crane lesson (`lessons/crane.py`, `EXPLODED` ~20,
   ~239–260) say the same thing: today the hint says to save a pose while the lesson saves a saved scene. Make the
   hint match the lesson (a saved scene). 0480c later replaces that box with one button – keep this change small.
6. **Tests:** pure Python for the rules (a table of steps → starts / lengths; refused loops; old steps unchanged); a
   real-app test: the crane – a camera "Ride along" step "With the one above" + "The whole animation", the lift made
   longer → the camera's keys follow, a user's own camera key kept (the 0422 rule). Write it so it fails on today's
   `main`. Count the three walks again with 0480's `tasks/0480/walk.py` (branch `claude/amazing-curie-7oqfus`) and put
   the new numbers in the report.
7. PC-check line `anim.together` (Full); tour stop in the crane set "the camera rides the whole lift" – **after 0499
   has merged** (`tour.py`; build it last; `tour_versions.py --record`); function entry `anim.starts_with`; guide
   6 Animation (Starts / Lasts, with one picture at 2560 px + a 100 % crop).

## Done when

- [ ] Starts / Lasts work; times follow by themselves; old projects open with every step where it was (test)
- [ ] A new Move joint step takes the first free joint; "Start scene"; hint and lesson agree
- [ ] the three walks counted again (actions, typed numbers) in the report
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (test crane: add a camera step, Starts
      "With the one above", Lasts "The whole animation", make the lift longer, Build – the camera rides to the end)
- [ ] TASKS.md: this row done; 0480d "brief next (lead)"; 0480c's Poses-box part free

**Running beside it:** see 0480a's block (lead 4 Dec 20:4x). For this task: **0498** holds `animation.py` (wait for its
merge); `props.py` is shared – add only.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 5 Dec 2026, branch `claude/laughing-hamilton-w2fs3y`.

**What changed:**
- Every animation step has two drop-downs in 6 Animation's steps box: **Starts** (After above / With above / At a time) and
  **Lasts** (Own time / To the end / As above); the long words ("After the one above", "the whole animation") are in their
  tooltips – the long names were cut off at the default panel width. When a rule sets a time, the time field beside it is
  grey and shows the worked-out value.
- `core/step_times.py` (no Blender) works the times out: "the one above" = the nearest step above that is on and does not
  last to the end, so the rules can never go round in a circle. Three plain problems instead (no step above, a step
  after one that lasts to the end, "as above" with nothing above) shown red at the bottom of the step's box.
- Times follow by themselves (`animation.resolve_times`): from `timing_changed`, the step operators (add, remove, move,
  duplicate), a step switched off, and twice in Build (around the G-code / Assembly sequence step's own length). A built
  animation is re-timed through 0422's key keeping: a riding camera's own changed key stays ("your own keys … kept").
- **Old and new steps:** the defaults are "At a time / Own time" (Blender does not store a default), so every old step and
  every step made by code keeps its typed times. Only the + sets "After above". No upgrade code (before the baseline).
- The + "Move a joint" takes the first free joint (no follower, no cable joint, not used by another joint / motor step);
  none free → the active one as before.
- "Start from" is now **Start scene**, newest scene first (scenes only for the queue are left out unless picked).
- The Poses hint and the crane lesson's explode step say the same: "Keep it: + in 5 Scene & Render > Saved scenes saves it
  as a scene. Everything back to CAD position puts it together again." The Poses box's Explode is left to 0480c.
- Tour stop `ride_whole` (crane set: the camera rides the whole lift, Lasts: To the end), PC-check line
  `animation.together`, function `animation.starts_with` (the repository's `animation.` prefix, not the brief's `anim.`),
  guide section "Steps that start together" (`steps-together`, 2560 px picture + 100 % crop), compat fields
  `start_rule` / `length_rule` (choice), `start_shot_pick` (derived).

**Tested and measured** (4-core web machine, test crane / mill / product models):
- `tests/test_step_times.py` 19 tests (table of rules, save + reopen of an old project, the +, follow on change / move /
  off / remove, the riding camera 51 → 76 frames with its own key kept, Start scene order, hint = lesson). The related
  files (copy, couplings, fade, lead motions, lessons, phase2, sequence, set-up window, usage, anim edits): 282 passed.
  `test_copy.py` changed on purpose: its + now takes the free trolley joint, the test picks the boom again.
- Real-app test `tools/ui_test_steps.py` (14 checks, group motion): 14/14.
- Tour (crane set build, Go of `ride_whole` and the camera stops), tour clash of the crane sets, lessons, functions,
  compat fields, user guide, PC-check line `animation.together` locally: all OK.
- **Walk of task 0480** again (`tasks/0480b/walk.py`, real app): crane 23 actions / 6 typed → 25 / 4 typed (two ▲ to put
  the camera on top, then Lasts To the end); mill 25 / 2 typed → 27 / 0 typed (G-code step's length followed by the
  camera); product video 49 / 12 unchanged (it has one step, nothing to start together).
- GitHub runs: 3. Full run 1 (47543605496) red on one check only – the new stamps said 0.2.375 while the branch was
  still 0.2.374 (`test_pccheck` "since a later version"); full run 2 (47547411070) green; claim 0.2.375, merge of main,
  catch-up (47556868517) green, 17 jobs, 33 min; main fast-forwarded to 474e1f04.

**Open points / follow-up tasks:**
- 0480c may now use the Poses box and the crane lesson; 0480d (step bars) can be briefed; 0527 / 0528 can start.
- Subagents: none.
