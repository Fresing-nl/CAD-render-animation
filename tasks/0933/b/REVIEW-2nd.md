# Review of 0933b – Lifting and cranes (second AI, GPT-6, 28 Dec 2026)

**Verdict** — Faults. A follow-up task is needed.

## In short

- Turning two shackle pins can leave **54% green** where the same lift checked from scratch gives **108% red**.
- Changing wave height leaves **58%** on a share bar even above the last wave column. A crane sheet prints **97%** when its own warning says **103%**.
- A slew step misses a no-go area. A load rises 1 m with zero wire payout and an OK status.
- The two hooks move much more than the winch rows say. Turning vessel motion on after Build can leave a leg **269 mm short** without asking for another Build.
- A model update can introduce a **6 mm clash** and the pre-render check still accepts the earlier zero.

## Findings, worst first

Reviewed `main` from `a20266d8c` with Blender 5.2.3 on Linux. `core/` and `blender/` are under `fresing_render/`.

1. **Turning a pin by 90° leaves the old rating.** (0833b) Use `tests/test_side_pull_0833b.py:69` (3.6 t, two 4.75 t shackles). Put points at (−0.707107, −0.707107) and (+0.707107, +0.707107) m on top. Set both pin axes along (1, −1, 0). Put on, hang and check a 1 s slew of 0.1 rad. In the fixture change both axes to (1, 1, 0). Hang and path stay current. Check again gives **C4 green 54%**. Clear keys, hang again and check → **46° sideways, 50% capacity, red 108%**. `blender/lifting_rig.py:910–917` takes the absolute value of each axis component. It treats the two perpendicular axes as identical.

2. **The load at sea has two chart percentages on one page.** (0858f) Use `tests/test_lifting_multi_sea_app.py` → `scene(True, "OFF")` (ship and quay, Rough). Set Beam to 5.6 t and run Check and Plan sheet. In the ship crane’s PDF at 74% of the slider the red row says **2.98 t** and “Use of chart” **97%**. Check and the sentence below say **103%**, correct with the hook, (2.98 + 0.10) / 3.00. `core/lifting_multi_sheet.py:146–154,268–273` prints use for the still 2.80 t share even though `core/lifting_multi_sea.py:454` supplies the use at sea.

3. **Changing the wave height leaves still-water use beside the slider.** (0858b/f) Start case 2 with the original 2.4 t. Change only the ship crane’s Hs from 0 to 1.2 m and press Check. At 50% the bar still says **use 58%** of the tandem limit. `lifting_multi_table.stale` and `refresh_if_stale` return false. Call `forget(it.uid)` and refresh → **108% red**. The share plus hook takes 1.30 / (1.60 × 0.75) of the limit. Set Hs to 2.1 m from 0 → still 58% where there is **no chart**. `blender/lifting_multi_table.py:353–377` misses the new Hs setting. Add this case to 0865b’s bar fix.

4. **The slew step misses a no-go area.** (0858b) In `tests/sea_winch_scenes.py` → `on_deck()` put a Mast sector at 115–125°. In a 6 s film at 25 fps, slew the pedestal crane from 0° to 60° over 4 s starting at 1 s. Untick **From where it is**. The step gives no warning. At frame 75 the deck bearing is 119.06° and the joint says “in no-go area Mast”. Tick **From where it is** at the same starting angle → “passes no-go area Mast”. `blender/steps/joint.py:18,40–43,79–84` reads the switch backwards for the warning. With no earlier step, `blender/lifting_deck.py:287–291` checks only the end.

5. **Both winch lines understate motion in the film.** (0803b, 0858d/f) In `scene(False, "ACTIVE")` (both cranes on one ship), set both swings to Lively. Build the example’s 12 s move at 25 fps. Both lines say **±0.05 m in this film**. Record hook z with `multi_sea_example.ropes`, then clear, switch both winches and vessel motion off and build the same move. Subtract the still run frame by frame to remove the intended lift. Half the range while fully hanging (frames 33–319) is **0.391 m and 0.474 m**. The legs still fit. `blender/winch_sea.py:478,928–960` reports the fully compensated midpoint. The film phases compensation in and out.

6. **Wire status ignores a change of axis.** (0851e) Repeat `tests/test_draw_wire_0851e.py:212` with the end on PORTAL. Set Load up along X, Keep tight on and read the status. Change the axis to Z with `joints.set_axis`, then lift PUMP UNIT 1 m. It rises 1 m, payout **0.00 m**, status **OK**. Call `route_help.forget()` and read again → **WARN**, naming both parts. `blender/route_help.py:214–233,269–274` remembers the joint name and member count but omits the axis it tests.

7. **A new model can bypass the clash check.** (0852h) Write two revisions with `tools/make_test_clash.py`, setting `LEN_A` to 450 then 700 mm. Import the first at Draft, build Arms meet (`tests/test_clash.py`), run `clash.check` and `film_check.note_check(fresh=True)` → 0. Update the model to the second STEP (7 parts kept), then Build. With `FRESING_FILM_CHECK_TEST=1`, `record_of` still gives 0 and `before` returns True to go straight on. A fresh check finds **ARM.A in ARM.B by 6.0 mm**. `blender/film_check.py:196,305–308,445–450` sees the same mesh name and 130 vertices. The arm is 250 mm longer.

8. **Switching vessel motion on leaves the wrong film marked current.** (0858f) Use `scene(True, "OFF")` with the original 2.4 t beam. Turn vessel motion off, Build the 12 s move, turn motion back on and update the view. At frame 100 the ship hook is **0.931 m** from the pin on a **1.2 m** leg. `animation.is_stale` stays false and `lifting_multi_sea.up_to_date` true. Rebuild → both legs within **0.86 mm** throughout frames 100–240. `blender/lifting_multi_sea.py:53–56,709–715,744–750` saves nothing for a still sea and accepts a missing record. The test at `tests/test_lifting_multi_sea_independent_b.py:150` switches motion the other way.

9. **“Go there” jumps past the film’s end.** (0833d) In `tests/test_lifting_sea_0833d.py` use the short-film case (Platform x = 0.06 m, Up for 1 s). Check with Hold at end 15 s, change only that to 1 s and Build. The film ends at 51. `lifting_path.stale` is false and Go there on clearance jumps to **401**. Check again → 51. The 3.04 m two-minute minimum stayed red. `blender/lifting_path.py:431–460,488,631–649` uses the film end but saves only steps and fps for the animation.

10. **A reachable A-frame gives “no chart for this set-up”.** (0852o, 0858b) Use `file()` and `F.tables_of(file())` from `tests/test_lifting_frame.py` in `lifting_path.Checks` with 13 t, Tilting on, Tilt 0°, Hoist 3000 mm. Aim at the hook itself (900, 0, 3223) mm, on the tilt line. Check gives **12 t, 108% red**. `lift_place.words(at_point(...))` gives only “Radius 0.9 m” and “no chart for this set-up”. With 4 t and Hs 1 m the same message is green (8 t, 50%). `core/lifting_frame.py:456–465` fills the tilt row, capacity and use. `core/lift_place.py:51–54,77–79` looks for a radius chart first.

## Smaller points

- **Wrong wave column named.** In case 3 at 1.2 m, Check says “86 % of its chart for waves of 1.2 m”. The crane readout says “the next higher Hs column 1.5 m”. Both entries give 86% at sea. `blender/lifting_multi_sea.py:336` passes the entry to `core/lifting_multi_sea.py:454–458` as the chart height.

- The combined sheet gives two motions for the same hooks in case 2. Its opening line says **±1.56 m up, ±0.44 m sideways**, then the warning says **±1.59 m, ±0.42 m**. `blender/lifting_multi_plan.py:168–174` inserts the panel’s current pose. `core/lifting_multi_sea.py:365` uses 50% of the slider. Only the warning names its pose.

## Checks across tasks

Across 41 test files, **860 passed, 8 skipped**. Four skipped tests needed a separate Blender executable. I ran their undo scripts directly with Blender 5.2.3’s Python module. All **252 checks** passed for the deck cranes, winch, two cranes on one ship and ship with quay.

- **0803b, 0858d/f.** Ship and quay, Active, Lively on both, 2.4 t. Both Builds warned the shared load hangs straight. Identical load centres and legs within 0.75 mm on every frame from 100 to 240.
- **0626b, 0803c, 0831b.** All five small cranes together in a 10 × 7 × 4.5 m hall, Lift and move for 4 s at 25 fps. All started Calm. On Lively the swings peaked at 7.14–7.49° and chain ends stayed within 0.002 mm of their attachments throughout.
- **0807e, 0852n.** Checked the demo deck crane’s solids and cylinder travel. Exported the test crane on the quay. `tests/test_web3d_around_blender.py` found both quay and ship in the export and no extra objects left in the scene.
- **0852n, 0858f.** Both cranes on the same ship, Active. Compared the exported 3D page with the app using `tests/ride_page.py`. Beam, first hook and second sheave agreed within 0.05 mm at nine frames from 1 to 315.
- **0857c/g.** Swashplate and all six ready joints. Updating from the same `test_ready_joints.step` kept all 27 joints. Under 0.0004 mm error at frames 1, 113, 50, 175, 89 and 2. Removing the swashplate left the other 15 joints.

## What I did not check or prove

- The other four skips were workshop browser tests. The browser blocked local HTML pages. I checked the export data only.
- Windows, hardware performance, the native mouse interaction, a printed sheet or a rendered movie. I used the placement functions, PDF drawing text and Blender frames.
- Real crane ratings or private projects. I saw no private equipment in the source and sample files I checked.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Distinguish mirrored holes and expire the path with the hang | `blender/lifting_rig.py`, `blender/lifting_path.py` | Small |
| Print sea chart use and label both hook poses | `core/lifting_multi_sheet.py`, `blender/lifting_multi_plan.py` | Small |
| Refresh the tandem limit bars when Hs changes | `blender/lifting_multi_table.py` | Small |
| Check the actual start of each slew | `blender/steps/joint.py`, `blender/lifting_deck.py` | Small |
| Report each hook’s motion after take-up | `blender/winch_sea.py`, `blender/lifting_multi_sea.py` | Medium |
| Refresh wire warnings on joint edits | `blender/route_help.py`, `blender/joints.py` | Small |
| Check a changed mesh again before render | `blender/film_check.py`, `blender/clash.py` | Medium |
| Ask for Build when a shared lift starts moving with the sea | `blender/lifting_multi_sea.py`, `blender/winch_sea.py` | Small |
| Expire path results when Hold at end changes | `blender/lifting_path.py`, `blender/props.py` | Small |
| Show the tilt table’s capacity and use while placing | `core/lift_place.py` | Small |
| Name the wave column actually used | `blender/lifting_multi_sea.py`, `core/lifting_multi_sea.py` | Small |
