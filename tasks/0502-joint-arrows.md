# 0502 – Joint arrows: styles to choose in Settings – both ways with the travel limits, a curved arrow with its range, a dark edge, a label

**Who:** worker · **Status:** done (0.2.379, 6 Dec; branch `claude/gifted-ride-u1qxyp`; 0477a merged in 0.2.367 – it made the Settings tab "Colours" and touched
`joint_show.py`, `prefs.py`, `ui_settings.py`); then can start · **Branch:** `task/0502-joint-arrows`
**Started by:** lead, 4 Dec 2026 16:5x (owner 16:38 "more options of different types of arrows to show the joints";
his picks from the lead's mock-up 16:44) · **Model:** Opus · effort Medium
**Area:** new `core/joint_arrows.py` (no Blender: the shapes), `blender/joint_show.py` (the arrow part only:
`axis_lines`, `_arrow`, `_arrow_size`, the arrow in `_draw`, a POST_PIXEL label), `blender/prefs.py` (additive),
`blender/ui_settings.py` (a part "Joint arrows" in the Colours tab), `blender/settings_store.py` if new keys need it;
PC-check line, the joint display's tour stop (`changed=`), function entry, guide, tests.
**Not:** the tint of the moved parts (0477a fixed its stripes; 0476's build moves it into `part_show` – leave
`_draw_main` / `_fill` as 0477a left them), the all-joints "Show joint arrows in the view" (Blender's own empties –
propose in the report whether they should follow the style, don't change them), the arrow's colour (yellow #FFC71A
stays: a meaning colour, study 0477), the clash / hover / measure drawings.

## Owner's picks (4 Dec 2026 16:44 – the lead's inline mock-up, all ★)

`Joint arrows: slide both-ways-limits · rotate curved-limits · edge-on · fainter-behind · label-name-value · size-auto`

The styles are **a Settings choice per user** ("Joint arrows" in Settings > Colours); his picks are the defaults:

| Setting | Choices (★ = default) |
| --- | --- |
| Slide joint | **Both ways + limits ★** – a straight arrow with heads at both ends, a short cross-bar at the lowest and the highest limit, a dot where the joint is now; without limits: the two-way arrow centred on now, no bars · Line arrow (today's) · Solid 3D arrow (a shaded shaft + cone, like a CAD move handle) · Travel bar (a rail from min to max, a filled part up to now, a marker at now, "+" at the positive end; without limits as the two-way arrow) |
| Rotate joint | **Curved + limits ★** – a ¾ curved arrow round the axis in the turning plane, its head the positive way (right-hand rule about the axis), a small cross at the pivot for the axis, a see-through wedge from the lowest to the highest angle and a line at the angle now; without limits: the curved arrow alone · Curved arrow · Axis arrow + ring (today's) · Solid curved arrow (a shaded band + head, like a CAD turn handle) |
| Dark edge round it | **On ★** – a dark rim (~2–3 px) under every line / shape, so the yellow reads on yellow and green paint · Off |
| Where it passes behind parts | **Fainter ★** – full strength where nothing is in front, about a third where a part is in front (two passes: depth test GREATER faint, LESS_EQUAL full – mind `depth_mask`) · Over all (today's) |
| Label beside it | **Name + value ★** – "Boom · 35.0°", "Trolley · 300 mm" (units and rounding as the joint's panel shows them), in a small dark box near the arrow's tip, never over the arrow · None |
| Size | **Auto ★** (today's: 35 % of the moved parts' size, worked out once per show) · Small · Large |

The mock-up's drawings are in the lead chat only; the words above are the spec. Mechanisms show their drive joint's
arrow the same way.

## Why

Today a slide joint gets a thin straight arrow, and a **rotate** joint gets the same straight arrow along its axis plus a
ring – the straight arrow reads as "it slides this way" (the owner's screenshot of 0477's picture, 16:38). On the yellow
crane the yellow arrow nearly vanishes. The owner wants more arrow types to choose from, and picked the ones that show
the range and where the joint is now.

## Read first

`blender/joint_show.py` (whole – 492 lines; 0469 made it fast: nothing per part at a redraw), `tasks/0477a-app-highlight-colours.md`
(what changed just before you: the Colours tab, `tint_draw`), joint fields in `blender/props.py` `FRJoint` ~851
(`kind`, `use_limits`, `rot_min` / `rot_max` (radians, CAD position = 0), `slide_min` / `slide_max` (m)),
`joints.axis_world`, `joints.get_value`; `tasks/0476-study-show-in-model.md` (the edges' dark halo, "through covers").

## Do

1. **`core/joint_arrows.py`** (no Blender, pytest): from (origin, direction, size, kind, value, limits or None, style)
   give plain lists – line pieces, triangles, the label's anchor – in world units; the turning plane's two axes from the
   joint's frame (stable, as `joints.create(frame_world=…)` – not `orthogonal()` alone); the curved arrow's sweep and
   the wedge from the limits; the dot / line at the value. Every style, with and without limits, both signs.
2. **`joint_show.py`:** draw the chosen style each redraw from the joint's **current value** (the dot / line follows
   the slider live); the dark edge = the same shapes drawn first, wider and dark; the two depth passes for "fainter";
   solids shaded flat in two tones (no lighting shader needed – say what you chose); the label in a POST_PIXEL handler
   added and removed with the show (blf, the app's text size). Keep the cost per redraw tiny on the 100k ship – a few
   hundred points; measure it (crane, Stress, the ship).
3. **Settings > Colours > "Joint arrows":** the six settings, each with a tooltip; a small drawn preview is welcome but
   not required. Stored per user (`prefs.py`), never in a project; a set-up file may carry them like the colours.
4. **Tests:** pure Python shapes; real app: each style drawn on the test crane's boom (rotate) and trolley (slide) –
   the picture differs from "no show" only near the arrow, the label text is right, "fainter" really fainter behind the
   column; the setting round trip.
5. **Pictures for the owner's OK before you claim:** each of the 8 styles on the test crane at 2560 px wide + 100 %
   crops, dark edge on / off on the yellow boom, the label – one contact sheet in `tasks/0502/`, named in the report.
   Push them and say **"WAITING FOR YOU: pictures"** – the owner may want a style changed.
6. PC-check line (`motion.joint_arrows`: each style draws, the label's text), raise `MIN_LINES_FULL`; the joint
   display's tour stop `changed=` + `tour_versions.py --record`; function entry `settings.joint_arrows`; guide: the
   joint display section with a new picture and the Settings part.

## Done when

- [x] the six settings work with the owner's picks as defaults; today's two looks still selectable
- [x] the owner's OK on the pictures (his reply in the report)
- [x] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (4 Motion > Joints: click the boom
      joint – curved arrow with its range wedge, the label "Boom · …°", the arrow fainter behind the column; Settings >
      Colours > Joint arrows: switch to the solid arrows)
- [x] TASKS.md: this row done

**Running beside it** (owner's start sentence, 5 Dec): 0480b, 0480c, 0506 – none touches `joint_show.py`, `prefs.py`
or `ui_settings.py`.

## Report (filled in by the chat that did the task)

**State:** built and tested locally; pictures pushed for the owner's OK (**waiting**); then `[full run]`, claim, merge.

**What changed**
- New `core/joint_arrows.py` (no Blender): `shapes(origin, frame axes, size, kind, value, limits, Style, ref)` →
  plain lists (lines 3 px, thick 7 px, thin 1.5 px, two-tone solid triangles wound outwards, the see-through wedge,
  dots, the label's anchor). Turning plane = the frame's own x / y made square (`plane_axes`), never `orthogonal()`.
  `ref` = the moved parts' direction at the CAD position, so the rotate arrow's "now" line lies along the boom.
  The new styles' heads are small solid cones (strokes read as a fork); Line arrow and Axis arrow + ring are 0290's
  drawing unchanged.
- `blender/joint_show.py`: `_arrow()` now returns those shapes from the joint's value **at each redraw** (dot / line /
  label follow the slider); `draw_arrow` draws per pass: dark edge (same shapes 4 px wider, solids by their edges
  under the triangles, **only in the full-strength pass** – behind a part the rim showed through the faint solid as a
  lattice), wedge, lines, the solid's two tones (flat colours, back faces culled – no lighting shader), dots.
  "Fainter" = depth GREATER at 0.33 then LESS_EQUAL full, `depth_mask` off. Label: a POST_PIXEL handler added and
  removed with the show, blf at 12 pt × UI scale, a dark box beside the tip on the side away from the arrow's middle,
  kept inside the view; its box is kept per view region. Mechanisms: their drive joint's arrow, labelled with that
  joint's name. Tint (`_draw_main`, `_fill`) untouched.
- `blender/prefs.py`: six settings `joint_arrow_slide / _rotate / _edge / _behind / _label / _size`, the owner's picks
  as defaults, each with a tooltip; kept in `fresing_settings.json` by `settings_store` (no change needed there) and a
  `.frsetup`'s `settings` may carry them (`locations.apply_settings` takes any setting of the spec).
- `blender/ui_settings.py`: Settings > Colours > **Joint arrows** (the six rows, between Highlight colour and Back to …).
  No drawn preview (not required).
- PC check `motion.joint_arrows` (MIN_LINES_FULL 202 → 203); tour stop "joint" `changed=` + an arrow / label check in
  `_check_boom`; function `settings.joint_arrows` (guide `joint-arrows`); guide: the joint display text, a new section
  "Joint arrows", new picture `docs/img/view_joint_shown.png`.
- `tools/ui_test_colours.py` sets the arrow to the old look while it judges the tint (its "other parts unchanged"
  check would count the wedge and label) and puts the user's back for its guide picture.

**Tests**
- `tests/test_joint_arrows.py` (63, pure Python: every style × with/without limits × both signs; bars at the limits,
  heads past them, centred on now without limits, the bar's fill clamped, the curved arrow the right-hand way, wedge
  and now-line angles with `ref`, a range over a turn drawn as one turn, sizes, the label box away from the arrow and
  inside the view, solids facing outwards).
- `tests/test_joint_arrows_blender.py` (7, bpy: the defaults are the owner's picks; the boom's dot along the arm at
  CAD, 30.0° later exactly 30° on, the positive way; the wedge stays put; the trolley's dot at 250 mm; every style
  from the settings; the label text; Fainter = two passes).
- Real app `jointarrows` (`tools/ui_test_joint_arrows.py`, 25 checks, motion group, ~40 s): each of the 8 styles
  changes the view only at the arrow and its label (rotate 5,200–15,300 px drawn, ≤ 12 px elsewhere; slide
  3,000–4,300, 0 elsewhere), the label reads "Boom · 30.0°" / "Trolley · 600.0 mm" in a dark box, Fainter behind the
  column: 7,588 of 13,598 arrow px drawn at < 60 % of Over all, 5,945 as strong; the settings written to and read back
  from the settings file. Locally also `colours` 14/14 and `jointfold` 12/12.

**Measured** (4-core web machine, real app under xvfb, test crane): the arrow per redraw – shapes 0.25 ms, drawing
0.49 ms (median of 11 redraws, Curved + limits with edge, label, Fainter). Pure Python shapes: 0.01–0.5 ms per style
(Solid curved arrow the most: 888 points). Nothing in it depends on the model's size (the parts' bounds are taken
once per show, as before), so the ship and Stress pay the same; their numbers come from the Stress line
`stress.joint_show` (it times `_arrow()` per redraw) – not run here.

**Pictures for the owner:** `tasks/0502/contact_sheet.png` (12 crops at 100 %: the 4 rotate styles, the 4 slide
styles, dark edge off / on, behind parts Over all / Fainter), `tasks/0502/view_*.png` (each of the 8 styles, 2560 px
wide), `tasks/0502/crop_*.png`. Made with `UITEST_PICTURES=<folder>` of `tools/ui_test_joint_arrows.py` (screen
2900 × 1800).

**Proposal – "Show joint arrows in the view" (all joints, Blender's own empties):** leave them as they are. They are
Blender objects (single arrows), drawn by Blender for every joint at once; drawing every joint in the chosen style
would mean a draw handler over all joints at each redraw (a ship has hundreds), and the range / label make sense only
for the one joint you look at. If wanted later: give those empties the arrow's yellow and length only.

**Owner's check:** 4 Motion > Joints: click the boom joint – a curved yellow arrow round the pin with its range wedge,
the label "Boom · …°", the arrow fainter where the column is in front; drag Angle: the line and the label follow.
Fresing > Settings… > Colours > Joint arrows: switch Rotate joint to Solid curved arrow, Slide joint to Solid 3D arrow.

**Owner's OK on the pictures:** 5 Dec 2026 – "keep the defaults as shown".

**Runs:** lane 47542765991 (red: the new PC-check line named the next version before it was raised – expected);
`[full run]` 47544109247 (green on the 3rd try of one job: `test_drum_side_0409_independent::test_wind_speed_ten_layers_twenty_turns[LEBUS]`
took 1.58 / 1.62 s against its 1.5 s box – 0.9 s on the web machine; nothing of this task in that code); after the claim
a `[full run]` at the owner's word 47575693641 (green after a re-run of the same job, 1.50 s); while that one job
re-ran, task 0515 took the claim over and the number 0.2.378 (open point for the CI lane: a re-run of a failed job
does not count as "a run of its branch going" for the claim's run-out); claimed again 0.2.379, merged `main` once: full run 47584908809 green on the first try; `main` fast-forwarded to 7446c1cf (a merge of task files only on top of it), release run 47589848722. 4 GitHub runs + 2 re-runs of one job.
**Open:** the drum speed check is near its box on GitHub's slower runners (3 of 4 tries over 1.5 s here) – a CI-lane
point, not changed in this task.

**Subagents:** none (one module of shapes and its drawing; an independent tester was not used – no Windows code, the
real-app test judges the pixels).
