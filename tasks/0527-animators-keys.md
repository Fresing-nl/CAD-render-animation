# 0527 – Animators: I keys that Build keeps, and "Show its keys"

**Who:** worker · **Status:** done – 0.2.385 (6 Dec) · **Branch:** `claude/blissful-dijkstra-8hiizb`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort High
**Area:** `blender/animation.py` (Build keeps hand keys), `blender/joints.py` only after **0488a**, `blender/ops_motion.py` ("Show its keys"), `blender/ui_motion.py` (4 Motion > Joints, one button); `props.py` additions; tests.
**Not:** the Graph Editor itself; the app's own key editor (not picked).

## Owner's picks (4 Dec 2026 21:52)

M1 key ★ · M4 button ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

After Build, I on a joint's field turns it yellow, then shows 0 at the next frame – Build owns the animation; the animator also asked "tell me before a rebuild throws away my curve edits" (B4 P4). Clicking the arm shows nothing in the Graph Editor – the keys sit on hidden joint objects (B5 P7).

## Do

1. **I keys** (M1): I on a joint's value field adds a key to the built animation at the playhead; **Build keeps hand keys** (stored as the user's own keys per joint, new name; Build lays its keys and then the hand keys on top – find the cleanest way, a separate action layer / NLA strip or a marked key set; measure on the 100k ship); a rebuild that would move a hand key says so first. 0387's Graph-Editor edits kept – check they still are.
2. **Show its keys** (M4): in 4 Motion > Joints, a button that opens the Graph Editor on that joint's curves (the hidden joint object made visible to the editor only, the part selected for orientation).
3. Old projects: no hand keys → nothing changes.
4. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [x] a hand key on the crane's boom survives Build; Show its keys opens its curve
- [x] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
      version claim; merged; released; report with an **"Owner's check"** line (what he does on his PC, ≤ 5 steps)
- [x] TASKS.md: this row done; the Status lines of the tasks that waited for this one

**Running beside it now (lead 4 Dec 22:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.362): **0498** `__init__.py`, `blender/animation.py`, `fade.py`, `props.py`, `tree.py`,
  `pccheck/stress.py`
- running: **0480a** `ops_gcode.py`, `ui_gcode.py`, `product_video.py`, `props.py` · **0477a** `prefs.py`,
  `ui_settings.py`, `settings_store.py`, `app_colour.py`, `joint_show.py`, `place_popups.py`, `make_icons.py`, new
  `tint_draw.py`, `core/colours.py`, `core/settings_file.py` · **0501** `spool.py`, `ui_spool.py`, `core/spool.py`,
  `props.py` · **0360** `assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py`,
  `lifting_rig_out.py` · **0506** new `libraries.py` / `ops_libraries.py`, `ui_assets.py` · green: **0385**
  `.github/workflows/assets-release.yml`
- briefed, waiting: **0502 → 0476a → 0481a** (`prefs.py`, `ui_settings.py`; 0481a also `panels.py`, `ui.py` `fold`,
  `ui_left.py`, `ui_top.py`, `highlight.py`) · **0476b** (list indexes in `props.py`, `welds.py`, `tree.py`) · **0480b**
  (`animation.py`, `ops_motion.py`, `ui_motion.py`, `lessons/crane.py`) → **0480c** (new `xviews` files,
  `form_window.WINDOWS`, `ui_topbar.py`, `ui_motion.py`) · **0507** (`locations.py`, `libraries.py`, `ui.py` 360° row) →
  **0508** (material picker files, `world.py`, `ui.py` strips, `lock.ALLOWED` if needed) → 0509–0512
- this wave (user-test picks, 0513–0533) – each task's Area line names its files; the order between them is in each
  Status line
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 5–6 Dec 2026 (one session, continued once after its context filled).

**What changed:**
- **I keys (M1).** While an animation is built, **I** over a joint's value field in 4 Motion > Joints – or the new
  **Key at N** button under it – sets a key of your own at the playhead (`animation.set_hand_key`); it plays at once.
  **Alt+I** or the **×** next to Key takes it away. The value field can now be dragged while built (it was greyed).
  Your keys are stored per animation and joint in the scene's `fr_anim_hand` (JSON, keyed on the joint's stable id
  `fr_joint_id`, so a renamed joint keeps them; `core/hand_keys.py`, no Blender). **Build lays the steps' keys first
  and your keys on top** (`hand_keys.lay`, one rule for setting and for Build): a key of yours replaces a step's key on
  its frame, and a hold before it runs smoothly into it. Chosen over an NLA strip / second layer: one curve per joint,
  so the Graph Editor, the web 3D film and every reader of the built curve see one answer, and nothing new to clean up.
- **A rebuild that moves your keys says so first.** Build records which steps moved each joint (`fr_step_id` on a step,
  `fr_anim_step_windows`); a step that got another start or length carries the keys inside it along
  (`hand_keys.carry`), and the **Build & play** button asks first ("Build moves your own keys … Undo puts them back").
  Steps that cannot be matched one to one (one added, removed, two swapped): the keys stay on their frames. A key past
  the last step lengthens the animation (with a warning); a joint that is gone drops its keys with a warning.
- **0387 / 0422 kept:** curve edits in the Graph Editor are still kept beside your keys (a key of yours adjusts only its
  own per-key print, so it is never taken for a Graph-Editor change). **Stop** keeps your keys, **Forget** and removing
  the animation let them go, a renamed animation takes them along.
- **Show its keys (M4):** a button beside Key opens the Graph Editor over the window (the timeline strip turned into
  it, maximised; Esc goes back) showing only that joint's curve – the hidden helper made visible to the editor, the
  joint's parts selected for orientation (`fresing.joint_keys`).
- **Key lock:** outside Full access the lock's own "keyframe on a setting" I came first in Blender's merged keymap and
  swallowed the app's I (found by the real-app test); it now steps aside over a joint's value field only, and not in
  the Client view (`lock._joint_field`).
- Tooltips; guide section "Your own keys with I" (`#hand-keys`) + pictures `panel_4_motion.png`,
  `panel_4_coupling.png`; PC-check line `animation.hand_keys`; tour stop `hand_key` in the crane set ("Your own key on
  the boom"); function entries `joints.hand_keys`, `joints.show_keys`; compat fields `fr_anim_hand` (choice),
  `fr_anim_step_windows`, `fr_step_id` (derived).
- Not done: a lesson step – `lessons/crane.py` belongs to 0480c, running beside this task (follow-up below).
- Names in the brief: all found on `main`; `props.py` needed no addition (stored as custom properties, like 0387's).

**Tested and measured** (web machine, 4 cores):
- `tests/test_hand_keys_core.py` (8, pure Python) and `tests/test_hand_keys.py` (11, bpy module, the test crane): I
  plays at once and Build keeps it, a hold runs smoothly into it, Alt+I, a re-timed step carries the key and the Build
  button asks only then, Graph-Editor edits kept beside, a joint no step moves, Show its keys, the panel row, the lock,
  an old project builds exactly as before.
- Real app `tools/ui_test_hand_keys.py` (group motion): the mouse over the boom's value field + I, Key at 30 clicked,
  Show its keys clicked, Esc back – 14/14 (0.4 min). Test tour (all sets) and the crane's tour clash check green;
  tooltip report `--strict` clean; PC-check line OK in 1.7 s.
- **100k ship** (0465's invented ship, 98,933 parts / 101,782 objects, draft import 273 s; bpy module; one rotate
  joint on a 42-part sub-assembly, one 3 s step): Build again (Stop + Build) median **17.2 s** without own keys, **16.1
  s** with 3 (runs 15.4–19.2 s: the difference is noise; 0498 measured 16.3 s). I = **0.27 s** a key (nearly all of it
  Blender's scene update at the new frame). The Build button's question: under 1 ms.
- GitHub: 3 full runs. 1st (`[full run]`, 47574382952) red: the test tour's next stop after the new one got Build's
  "your own change … is kept" note for the I keys (fixed: no note for keys set with I) and the PC-check line's
  placeholder version was newer than the app's. 2nd (47582310305, main merged) green. The claim came after ~5.5 h
  behind 0523 / 0480c / 0531 / 0514 / 0536a / 0514; 3rd = the merge of main + 0.2.385, full because the test lists'
  conflicts were settled by hand (47620262375, green); main fast-forwarded after a task-list-only merge, its run (47622453495, docs) published 0.2.385.

- Subagents: none (no independent review either: no Windows-only code; the real-app test found the lock fault).

**Open points / follow-up tasks:**
- A lesson step for I / Show its keys in the crane lesson once 0480c has merged (`lessons/crane.py`).
- `fresing.anim_value_note` (the old "keys come from the steps" note) is no longer drawn; its tooltip still says "Stop
  animation to move it by hand" – remove it in the next Motion-lane task.
- The whole-ship numbers are Blender's floors (0498): the keys add nothing measurable to Build.

**Owner's check** (on your PC, after the update): 1. Help > Make test tour project, open it, pick the stop **Your own key with I**
and click **Go** (the boom dips to 8° at frame 38 on its way up). 2. In 4 Motion > Joints click **Boom**: you see **Key at …** and **Show its keys** under its
value. 3. Move the playhead to frame 60, drag the Angle to 15°, hover over it and press **I**: the icon on **Key at 60** turns into a filled key.
4. Click **Build & play**: at frame 60 the boom still stands at 15°. 5. Click **Show its keys**: the Graph Editor fills
the window with only the boom's curve; Esc brings the window back.
