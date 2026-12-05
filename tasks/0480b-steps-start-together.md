# 0480b – Animation steps that start together and last the whole animation

**Who:** worker · **Status:** waits – after **0498** has merged (it holds `blender/animation.py`) · **Branch:**
`task/0480b-steps-start-together`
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
