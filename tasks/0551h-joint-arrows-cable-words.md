# 0551h – Joint arrows that keep their angle, the arrows' settings next to them, and honest cable words and tests

**Who:** worker · **Status:** can start (7 Dec 2026) – `ui_motion.py` only as in "Running beside it" · **Branch:** your
own (`task/0551h-joint-arrows-cable-words` or the session's)
**Started by:** lead, 7 Dec 2026 19:4x (review 0551 – findings 0502 #1–2, 0531 #1–2, 0532a #1; AI user tests 0550
**F6** = row 17; owner's box 19:3x "yes, push") · **Model:** Sonnet · effort Medium
**Area:** `blender/joint_show.py` (the wedge's reference, both heads on a turn arrow, numbers at the wedge's ends),
`blender/ui_motion.py` (only the lines next to "Show joint arrows in the view", ~l. 252), `blender/props.py` (only the
text of `FRCable.mbr`), `blender/ui_paths.py` (~l. 562, the MBR row), `blender/flex.py` (~l. 2395–2420 `_back` /
`_again`, only if the fix needs it), tests: `tests/test_joint_arrows_blender.py`, `tests/test_offshore_units.py`,
`tests/test_rebake_objects_gone.py`; the guide, the PC-check line of the arrows if its numbers change.
**Not:** `ui_settings.py` (0481a's chain – reuse its `draw_joint_arrows`, don't change it), the arrows' six settings
themselves (they stay in the settings file), cable-lay building (`paths.py` / `spool.py` / `tracks.py` – read only).

## Read first

`tasks/0551-review-378-389.md`: "0502 joint arrow types", "0531 offshore units", "0532a Build's name map" (their
proof scripts are on `main` under `tasks/0551/`), and the fix row "0551h". `tasks/0550-ai-user-tests-b10.md` row 17
(E9, picture `tasks/0550/e9_arrow_settings_in_colours.png`) and F6.

## The work

1. **The limit wedge keeps its angle (0502 #1):** `joint_show._ref` (~l. 389) takes the "now" direction from the moved
   parts' world box centre at the click minus the value then – not a point fixed in the part. On the luffer (−10…60°)
   the wedge turned ~5° when shown again at 30° / 60° / −10°; an L-shaped jib is 23° off; a part centred on its axis (a
   slewing ring) gets a random angle. Use a reference fixed in the part (its centre at value 0, or from the CAD basis)
   so the wedge is the same at every value; the review's `test_wedge_reshow.py` / `refshift.py` become real tests.
2. **The mechanism test tests something (0502 #2):** `test_a_mechanism_shows_its_drive_joints_arrow` (~l. 119) makes
   no mechanism and passes with the mechanism branch of `shown_joint` deleted – make a real mechanism (a cylinder
   driving a luffer) and prove the test fails without that branch.
3. **The arrows' settings next to the arrows (F6, row 17):** under "Show joint arrows in the view" (`ui_motion.py`
   ~l. 252) a closed fold "Arrow look" that draws the same settings as Settings > Colours > Joint arrows by calling
   `ui_settings.draw_joint_arrows` (one source, nothing copied). A **turn arrow gets a head at both ends** when the joint
   turns both ways from its value now (one head when it can only go one way – say which rule you chose), and the
   **limit wedge gets its two numbers** at its ends (in the user's units – 0536's helper `core/units.py`; e.g. "−10°" /
   "60°", "0 mm" / "450 mm" for a slide's bar). Keep the draw cost independent of the model's size (0502 checked it).
4. **One MBR, one meaning (0531 #1):** `FRCable.mbr` (~l. 3568) still says "in mm … 0 = no check" and is still drawn
   (`ui_paths.py` ~l. 562), while for a sea cable 0 now means "10 × Ø" (`paths._note`, `mbr_m`). One field, one
   unit-aware text, the same meaning of 0 everywhere (an old project's value reads the same – a test).
5. **The units test tests the factors (0531 #2):** `test_shown_and_stored_round_trip` passes with any factor (all 1.0) –
   round-trip with real factors (mm ↔ in, t ↔ kip, m ↔ ft).
6. **The name map's claim (0532a #1):** `flex.py` `_back` / `_again` map by name, so an object made again under a hidden
   object's name IS touched; `test_a_still_object_is_left_shown_and_one_made_again_under_its_name_is_left_alone` only
   passes because its remade object is shown. Either key the map by the object itself (no ReferenceError – check) or
   change the claim and the test to what the code does; the review's `test_c_remade.py` decides. Say which.
7. Every visible change: the guide's joint-arrows section (the fold, both heads, the numbers), tooltips, the function
   list's `changed=` for the arrows, the tour stop's text if it names the arrows' settings.

## Tests

The three test files above + the review's proofs as tests; a real-app check only if your arrows' drawing test is
real-app today (then the same group). Lane runs; **one `[full run]`** green; version claim; merged; released.

## Done when

- [ ] the wedge is the same at every joint value (luffer, L-jib, slewing ring – tests)
- [ ] the mechanism, units and name-map tests fail when the code they test is broken
- [ ] "Arrow look" next to the arrows, both heads, the wedge's numbers in the user's units
- [ ] one MBR field with one meaning of 0
- [ ] guide, tooltips, function list; report with an **"Owner's check"** (≤ 4 steps: 4 Motion > Show joint arrows >
      Arrow look; turn a luffer to 30° and back – the wedge stays; the numbers at its ends)
- [ ] TASKS.md: this row done

**Running beside it (lead 7 Dec 19:4x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first):**
- `ui_motion.py`: **0558** (`claude/beautiful-bardeen-60i6qb`) changes `_draw_joints` right below your line ~252,
  0559 / 0551a / 0551d other panels – do steps 1, 2, 4–6 first; **put the fold in after 0558 has merged** (merge
  `main` first).
- `props.py`: many branches – you change one field's text only; whoever merges later merges `main`.
- `joint_show.py`, `flex.py`, `ui_paths.py`, the three test files: no running branch.
- **GitHub is very full tonight** (~13 full runs waiting): build with lane runs, push your `[full run]` once.

## Report

**Chat / date:** worker, Claude Code on the web (Sonnet), 7–8 Dec 2026, branch `task/0551h-joint-arrows-cable-words`. No subagents.

**What changed**
1. **Wedge keeps its angle (0502 #1):** `joint_show._ref` now takes the moved parts' box centre in the joint's own motion empty's
   coordinates (fixed in the part; at value 0 the empty lies on the frame) instead of the world box. New tests: luffer shown at 30 /
   60 / −10° (wedge edges equal within 0.01°), an L-shaped jib and a slewing ring (synthetic parts) – all three fail on the old code.
2. **Mechanism test (0502 #2):** builds a real four-bar; fails with the mechanism branch of `shown_joint` removed (checked by hand).
3. **Arrow look (F6, row 17):** closed fold "Arrow look" under "Show joint arrows in the view" (`ui_motion._arrow_look`), drawn by
   `ui_settings.draw_joint_arrows` (one source). **Head rule:** a turn arrow has a head at its start as well when the joint can
   still go the negative way (no limits, or value > lowest limit) and at its end when it can go the positive way; at a limit it keeps
   the one head for the way it can go (`core/joint_arrows.heads_for`). The wedge's two ends (and the slide's two bars) carry the limit
   numbers in the user's units (`core/units.show`, "−10°" / "60°", "0 mm" / "450 mm"), drawn small on a dark box, also with the label off.
4. **One MBR field (0531 #1):** the second drawing is `mbr_m` ("Min. bend (MBR) (m)", unit-aware) in More; texts of both properties
   updated. **Not done as briefed:** the meaning of 0 stays different (cable on deck: no check; sea cable: 10 × Ø). Making it 10 × Ø
   everywhere failed 27 existing cable tests (every cable with MBR 0 got a default-bend warning) and would add warnings to old
   projects – the lead / owner decides; the field's text says both meanings.
5. **Units test (0531 #2):** round trip with real factors (ft, kip, lb/ft), plus texts and labels following the unit.
6. **Name map (0532a #1):** key by the object itself (`flex.read_steps`: held objects, asked "still there?" – ReferenceError = skipped),
   the name map is gone. The test now covers a remade object that is shown and one that is hidden.
7. Guide (joint arrows, the fold, both heads, numbers, MBR), `fields.json` (the fold's id, a name), the real-app arrow test counts the
   number boxes as part of the arrow.

**Tested:** `test_joint_arrows.py` (71), `test_joint_arrows_blender.py` (12), `test_offshore_units.py`, `test_rebake_objects_gone.py` (5),
cable / flex files (test_paths*, test_flex_*) all green; real app `jointarrows` 25/25, `jointfold`, `move`. GitHub: full run 47894918812 red
(real-app arrow test: the number boxes), 48039750179 red (fields.json), 48046565987 green.

**Runs:** 3 full runs (two red, both real: a test that did not know the new boxes; a compat-field record missing).

**Open:** the MBR meaning of 0 (above). The tour stop "joint" text still names Settings > Colours > Joint arrows (still true).

**Owner's check**
1. 4 Motion > Joints: open **Arrow look** under "Show joint arrows in the view" – the six arrow settings are there.
2. Click the boom's joint; turn it to 30°, click another joint and the boom again: the wedge and the line stay where they were.
3. The wedge ends show their two numbers ("−10°", "60°"); a slide joint's bars show "0 mm" / "450 mm".
4. A boom between its limits has a head at both ends of its curved arrow; at its highest angle only one.

**Merged:** 0.2.436, 9 Dec 2026, fast-forward of `main` to 09e67186 after a green full run (48190905602, merge of main + version; full because main brought shared files). 4 full runs in all (two red for real faults, 3rd green before the claim, 4th the merged one). The claim took about 6 h of waiting behind other tasks.
