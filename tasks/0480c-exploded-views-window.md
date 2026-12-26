# 0480c – The Exploded views window

**Who:** worker · **Status:** running (5 Dec, branch `claude/nifty-lamport-7wcf5f`) – was: waits – after **0477a** has merged (its `blender/tint_draw.py` and the highlight colour);
`blender/form_window.py` after **0402** has merged; the Poses-box part (O1) and the crane lesson step only after
**0480b** has merged (`ui_motion.py`, `lessons/crane.py`) – build them last · **Branch:** `task/0480c-exploded-views-window`
**Started by:** lead, 4 Dec 2026 (study 0480 picked by the owner 20:35 – his own idea, 3 Dec) · **Model:** Opus · effort
High
**Area:** new `core/xviews.py` (the plan: pure Python, tested), new `blender/xviews.py` (apply, the click catch, the
overlay, the stand-in), new `blender/ops_xviews.py` (window, Explode, drag, rows), new `blender/ui_xviews.py` (the
window's draw); `blender/props.py` (additions under new names); `form_window.WINDOWS` (one entry, after 0402);
`blender/ui_topbar.py` or the Fresing menu (one entry "Exploded views…"); `blender/ui_motion.py` Poses box → one
button + "Make an exploded view from this pose" (after 0480b); `blender/lessons/crane.py` (the explode step, after
0480b); `core/places.py`, `core/functions.py`, `pccheck/` (add only); PC-check + Heavy lines, tour stops (crane +
spindle, after 0499), guide, tooltips, compat fields.
**Not:** `blender/states.py` (`states.explode` and the `explode_*` settings keep working for old projects – only no
longer shown); `blender/handlers.py` (0488a – catch the click in your own module); `blender/animation.py`,
`sequence.py`, `turntable.py` (playing a view = 0480f); `blender/lock.py`, `web3d.py` (0480g); `blender/joint_show.py`,
`highlight.py`, `tint_draw.py` itself (0477a's – use it, don't change it; ask in the report if it needs a new argument);
`blender/part_show.py` (0476a – if it has merged when you build, use its shared drawing piece instead of your own call
to `tint_draw`, otherwise leave a one-line note where it will plug in); the realistic kind (0480i), trail lines (0480h).

## Owner's picks (4 Dec 2026 20:35 – study 0480's page, all ★)

`0480 pick: A H D B C+ X1 W1 K1 E1 R1 M1 O1 P1 P2 P3 S1 G I J` – this task is **C+ with X1 W1 K1 E1 R1 M1 O1**.

- **X1 – what one click picks:** the same as everywhere in the app (Structure's pick setting, `context_menu.target_of`
  ~85); a **Level** row in the window goes down to the part and back up. **The owner, 20:35: "keep it as is for now, but
  later the entire app should get improvements on this – I'm not happy with how it works now."** So: keep the pick
  rule in **one call** (`context_menu.target_of` or one function of yours that calls it), never a copy of the rule –
  a later app-wide change must reach this window by itself.
- **W1:** a window of its own (a function window like the Set-up window, 0282); it remembers its size and place, also on
  a second monitor.
- **K1:** the kind is guessed: **By assembly level** for the whole model, **Along the stack** for one sub-assembly whose
  parts share an axis, else **Radial**; the list also has **Along X / Y / Z**.
- **E1:** your moves win – Explode again and a new Spread move only the pieces you did not touch; **Reset this part**
  gives one back to Explode; **Keep in place** keeps it at its CAD place.
- **R1:** a drag moves along the part's own round axis (the yellow line), or along its Explode direction if it has
  none; X / Y / Z switch axis; typed numbers are mm.
- **M1:** a sub-assembly imported as one object (0341) gets the line "… is one object (3 parts merged at import) / It
  moves as a whole" + a button **Import settings…** at its merge level.
- **O1:** the Poses box's Explode becomes one button **Exploded views…**; an old exploded pose stays a pose, with a
  button **Make an exploded view from this pose** (its moves become the view's rows).

## Why

The owner (3 Dec): one click makes an exploded view, then click each part or sub-assembly to adjust where it sits
relative to its parent; the view opens again in the same window and stays editable. Study 0480 built it in the real app
(`tasks/0480/xviews.py`): it works, it is fast (Stress, a 136-piece sub-assembly: 0.035 s against today's 0.98 s), and
it ends two old faults – today's Explode is cumulative (`states.explode` starts from where the parts are now) and an
exploded view has three homes (a pose, a saved scene, the sequence step).

## Read first

`tasks/0480-study-exploded-views-window.md` – the whole report (sections 2–4 and "Open points"); on branch
**`claude/amazing-curie-7oqfus`**: `tasks/0480/xviews.py` (the prototype – the start of your four files),
`check_logic.py` (the checks – they become tests), `proto_app.py`, `measure.py`, `results/`. Then
`tasks/0477a-app-highlight-colours.md` (step 8: `tint_draw`), `tasks/0476-study-show-in-model.md` "How each look
reads", `tasks/0341-import-speed-options.md` (merged objects), `tasks/0345-update-keeps-unchanged.md` (part identity on
a model update), `tasks/0282-function-windows.md` + `blender/form_window.py` (`open`, ~352), `tasks/0468-…` (big
models: an action touches only what it affects).

## Do

1. **`core/xviews.py`** (no Blender): the plan per kind (from the prototype), offsets in the parent's frame,
   `matrix_basis = parent_inverse⁻¹ @ T(offset × shown) @ parent_inverse @ rest_basis`; E1's rules; a pose → rows;
   the guess of K1. pytest from `check_logic.py`'s cases (0 % = CAD exactly, 50 % = halfway, Explode twice the same,
   a moved part keeps its place after Explode again and a Spread change, the wheel follows the trolley).
2. **Storage** (study section 2, "Storage"): `scene.fresing.exploded_views` + `exploded_views_index`; `FRExplodedView`
   (`name`, `target` uid, `kind` – enum with explicit numbers, REALISTIC to be appended later by 0480i –, `spread`,
   `parts`); `FRExplodedPart` (`uid`, `offset` m in the parent's frame, `keep`). **Shown %** is not stored in the view
   (it belongs where a view is played – 0480f); the window's own slider and state live on the window manager. Places are
   derived: reset before save, applied again when shown. Compat fields recorded; an old project opens with no views.
   **Open points 0480 left for you:** a removed part's row waits (keep it; it is dropped only by "Remove rows of parts
   that are gone" in the window – a button that shows only when there are such rows); a sub-assembly re-arranged in CAD
   – check what 0345's identity keeps (`reimport.match`) and test it.
3. **The window** (W1, `form_window.open(…, confirm=None)`): list of named views (+, Duplicate, −); **Explodes:** the
   whole model or the clicked sub-assembly ("Use clicked"); Kind; Spread; **Explode**; **Shown** 0–100 %; a grey line
   "N pieces moved by you · N kept in place"; the clicked piece's box: Level row (X1), its distance, "placed by Explode" /
   "moved by you", **Drag in the view**, X / Y / Z in mm, **Reset this part**, **Keep in place**; the M1 line when it is
   merged. Close and open again: the same view, ready to edit. Fresing menu entry **Exploded views…**; tooltips on
   every button.
4. **The click** (X1): catch it in `blender/xviews.py` the way the prototype does (a msgbus on the active object + a
   `depsgraph_update_post` check – the msgbus alone fired only at the next input event); only the clicked uid, never the
   selection of all its descendants (0468 open point 1). The first click with the window in front must pick, not only
   bring the main window forward – test it as far as xvfb allows and put it on the owner's check list.
5. **The overlay – whole and visible while dragging.** The study's own drag picture (`tasks/0480_page/img/
   crop_04_drag_view.png`) shows the trolley **almost without its tint** during the drag (a small green spot and
   Blender's orange outline), while the still pictures show it fully green. Draw the clicked piece through **0477a's
   `tint_draw`** in the **highlight colour** (`prefs`), the round axis as the yellow line, and keep it whole at every
   step of a drag. Blender's orange selection outline doubles the highlight: show only ours while the window is open,
   if it can be done without changing the user's own overlay settings for good (restore on close; say in the report
   what you chose).
6. **The drag** (R1, `fresing.xv_drag` from the prototype): modal in the main 3D view; along the axis projected on the
   screen; X / Y / Z, typed mm, click / Return keeps, Esc / right-click cancels; **one undo step**; only the piece's
   matrix moves while dragging (children follow by parenting); the row is written **once, on release** (writing it per
   step cost +14 ms on Heavy). **Big models (study "Open points"):** above ~20,000 objects the drag **and** the Shown
   slider move a **drawn stand-in** (the piece's triangles through `tint_draw`, moved by a matrix) and move the real
   objects only on release (100k ship: 0.33 s per change is Blender's own floor). Keep the release cost down: re-place
   only the dragged piece, not the whole plan, when nothing else changed (Stress: 75–97 ms today).
7. **M1** (`merged.MERGED` = `fr_merged`): the line + **Import settings…** opening the import's merge level.
8. **O1 (after 0480b):** the Poses box's Explode settings become one button **Exploded views…** (`explode_*` keep their
   meaning, no longer shown); an exploded pose gets **Make an exploded view from this pose**. The crane lesson's
   exploded step uses a view (after 0480b – it owns `lessons/crane.py` until then).
9. **Tests:** pytest for `core/xviews.py`; real app: Explode, a click, a drag (simulated), Ctrl+Z, Save + reopen = same
   places (< 1e-5 m), an old project with an exploded pose opens unchanged, a merged object moves whole; **the overlay
   whole during a drag** (pixel test like 0477a's: ≥ 99 % of the piece's visible pixels tinted at a mid-drag frame).
   New real-app tests into `TESTS`, `MIN_CHECKS` and the lightest group (`tools/ci_real_app.py`).
10. PC-check line `motion.exploded_views` (Full: explode, move, reopen, same places); Heavy line `heavy.explode` (whole
    model + one drag step, Heavy and Stress numbers); raise `MIN_LINES_FULL`; tour stops in the crane and spindle sets
    (after 0499 has merged; `tour_versions.py --record`); function entries; guide 4 Motion > Exploded views (pictures at
    2560 px + 100 % crops: the window, a drag, the crane with parts moved inside a sub-assembly).

## Done when

- [x] the window works as picked (X1 W1 K1 E1 R1 M1 O1); views reopen and edit; never cumulative
- [x] the clicked piece is tinted whole in the highlight colour, also mid-drag (pixel test fails on the prototype's draw)
- [x] big models: numbers for Heavy, Stress and the 100k ship (0465's generator, branch
      `claude/study-whole-ship-cad-hwl39x`) – Explode whole / one sub-assembly, a drag step, the release, the slider;
      the stand-in above ~20,000 objects; all in the report
- [x] old projects open unchanged; compat fields recorded
- [x] pictures for the owner's OK (2560 px + 100 % crops) in the report **before the claim**; the owner's Windows
      checklist from the study page in the report's "Owner's check"
- [x] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2)
- [x] TASKS.md: this row done; 0480f, 0480g, 0480i "brief next (lead)"

**Running beside it:** see 0480a's block (lead 4 Dec 20:4x) and look again when you start – by then 0477a, 0402 and
0480b may have merged. Shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py`
`MIN_LINES_FULL`, `props.py` additions, `core/places.py`): add only.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, branch `claude/nifty-lamport-7wcf5f`, 5 Dec 2026.

**What changed:**
- **`core/xviews.py`** (no Blender): the plan per kind – Along a shaft (STACK), Out from the middle (RADIAL), By levels
  (LEVELS: sub-assemblies apart and their parts apart inside them, at 0.6 x the spread), Along X / Y / Z; the biggest
  piece stays; pieces at the same place along the line move together; offsets in the parent's frame; the user's rows
  (moved / kept) win over Explode and over a Spread change; a row of a part that is gone waits; the guess of the kind
  (the whole model: By levels; a sub-assembly whose parts share one round axis: Along a shaft; else Out from the
  middle); an old pose's moves as rows. Enum numbers frozen (REALISTIC goes at the end, 0480i).
- **`blender/xviews.py`**: apply (`matrix_basis = parent_inverse⁻¹ @ T(offset × shown) @ parent_inverse @ rest`),
  **places derived**: the file always holds the CAD places (reset before a save, shown again after it, on reopen when
  the window opens, after an undo); a pose, Build or any other move over a shown view wins (the view puts back only
  pieces still where it put them). A model update sets a shown view aside and shows it again after (`reimport.
  update_model`), so exploded places are never read as moves of the new revision. The click (msgbus on the active
  object + a `depsgraph_update_post` check, only the clicked uid), the overlay (the piece through 0477a's `tint_draw` in
  the **highlight colour**, its way as the yellow line, worked out from the piece's matrix at every drawn frame – so it
  stays whole during a drag), the stand-in above `BIG` = 20,000 objects (drag: the tint at the drag's matrix; slider:
  box lines per piece; the real objects move once, on release / when the slider stands still).
  **Blender's orange selection outline** is switched off in the main 3D views while the window is open and put back
  as it was on close (the user's own setting is never changed for good; a test checks it comes back).
- **`blender/ops_xviews.py` + `ui_xviews.py`**: the window (`form_window`, Close only) – the list of named views (+,
  Duplicate, Delete), Explodes (Whole model / Use clicked), Kind, Spread, **Explode**, **Shown** 0–100 %, "N pieces
  moved by you · N kept in place", the clicked piece's box (Level row, its distance, placed by Explode / moved by you,
  **Drag in the view**, X / Y / Z in mm, **Reset this part**, **Keep in place**), the merged line + **Import
  settings…**, **Remove rows of parts that are gone** (only when there are such rows). `fresing.xv_drag`: modal in the
  main 3D view, along the way projected on the screen, X / Y / Z, typed mm, click / Return keeps, Esc / right-click
  cancels, one undo step; only the piece moves while dragging, the row is written once on release. The mm fields push
  their own undo step (the window's state lives on the window manager, which undo does not keep).
- Fresing menu **Exploded views…** (`ui_topbar.py`, one line); `form_window.WINDOWS` one entry; `props.py` additions
  (`FRExplodedView`, `FRExplodedPart`, `exploded_views`, `exploded_views_index`), compat fields recorded and marked.
- PC-check line `motion.exploded_views` (Full), Heavy line `heavy.explode`, tour stops `exploded_views` (crane) and
  `exploded_stack` (spindle / sequence set), function `poses.exploded_views`, guide 4 Motion > Exploded views (two
  pictures), real-app test `ui_test_xviews.py` (25 checks, group motion), pytest `test_xviews_core.py` (16) +
  `test_xviews.py` (9).
- **O1** (after 0480b): the Poses box's Explode settings are gone (`explode_*` keep their meaning, no longer shown); in
  their place one box "Exploded views" – a line (how many views the project has) and the button **Exploded views…**. A
  pose with moved parts gets **Make an exploded view from this pose** (`fresing.xv_from_pose`: a view named after the
  pose, its moves as rows, By levels at Spread 0 – so it looks the same –, shown in the window). The old exploded pose
  stays a pose. Function `poses.explode` now names this button (changed); the tour's `explode` stop shows it.
- **The crane lesson's explode step** uses the window's Explode: a view "Crane taken apart" of the whole crane, then
  together again and Reset pose (as before, so the lead motion after it keeps the Build); Show me shows the view coming
  apart. Its step names `poses.exploded_views` (`lesson="crane:10"`). The PC check's `app.lessons` and the real-app
  lesson test count one exploded view instead of the second saved scene.

**Tested and measured** (name the machine and the model):
- Locally (web session, 4 cores, no graphics card): `test_xviews_core.py`, `test_xviews.py`, `test_model_update.py`,
  `test_update_keeps_objects.py`, the tour tests of the crane and sequence sets, the PC-check line, `ui_test_xviews.py`
  25 / 25 in the real app (Blender 5.2.3 under xvfb).
- **Pictures** (real app under xvfb at 2560 x 1440, Blender 5.2.3; the crane picture Cycles on the processor):
  `tasks/img/0480c_window_mid_drag.jpg` (the whole screen mid-drag: the window, the trolley green, no orange outline),
  `0480c_window_crop_100.png` and `0480c_drag_crop_100.png` (100 % crops), `0480c_crane_inside_subassemblies.jpg` +
  `0480c_crane_inside_crop_100.png` (the crane by levels, the wheels pulled out of the trolley along their axles, the
  pins out of their bores: rows on top of Explode), `0480c_merged.jpg` (a merged sub-assembly picked: the window's line
  and Import settings…). The guide's two pictures are the same crops at 1800 px.
- **Real app, test crane:** Explode 7.3 ms; a drag step 0.20 ms (median of 16); release 0.33 ms; **mid-drag tint
  1.0000** of the trolley's 24,354 visible pixels changed and all of them towards the highlight colour, 0.0000 of the
  other 445,517 pixels changed (the test asks ≥ 0.99 / ≤ 0.003). **Not met: "the pixel test fails on the prototype's
  draw".** With the study prototype's draw put in place of mine (a run with a temporary copy of the test, not committed)
  it also scored 1.0000 here: on this machine the prototype's tint follows the piece in a still frame mid-drag. What the
  study's drag picture showed (the tint almost gone) did not happen under xvfb; the owner's check item 4 looks at it on
  the RTX 3090. Save → the file holds the CAD places (< 1e-5 m);
  reopen + window = the same places; Ctrl+Z / redo of a drag; an old project with an exploded pose opens unchanged; a
  merged sub-assembly moves whole and Ctrl+Z undoes its mm change.
- **Big models** (Blender as a module, the same 4-core web machine, Draft import, `tasks/0480c/measure.py`; drawing not
  measured):

  | | Heavy (2,992 parts, 3,050 objects) | Stress (11,228 parts, 11,542 objects) | 100k ship (98,940 parts, 101,782 objects – above `BIG`: stand-in) |
  | --- | --- | --- | --- |
  | Explode, whole model (By levels) | 43 pieces: 0.22 s (+0.03 s Blender's update) | 171 pieces: 0.55 s (+0.13 s) | 710 pieces: **3.5 s** (+1.1 s) – was 5.2 s before the box pass was made per sub-assembly |
  | Explode, one sub-assembly | MODULE 01 (272 parts): 0.03 s | the transformer (262 parts): 0.08 s | a deck line (294 parts): 0.94 s (+1.3 s) |
  | A drag step: one part | – (By levels moves only sub-assemblies there) | 34.6 ms = Blender's floor (any update 45 ms there) | stand-in: 0.01 ms (the drawn tint moves; Blender is not asked) |
  | A drag step: a sub-assembly | MODULE 01 (272 parts): 8.1 ms (floor 6.3 ms) | the mezzanine deck (3,604 parts): 59 ms | the accommodation block (36,505 parts): 0.01 ms (stand-in) |
  | The release (the row written once) | 8.0 ms | 32 ms (one part) / 63 ms (3,604 parts) – was 75–97 ms in the study | 354 ms / 474 ms = Blender's floor (any update 359 ms) |
  | Shown slider 50 % / 100 % | 0.03 s / 0.001 s | 0.10 s / 0.004 s (the first move after Explode was 0.68 s: fixed, the plan is kept) | stand-in at once; the pieces after the slider stood still: 0.93 s / 0.04 s (+0.7 s Blender's update) |
  | Delete the view (every piece back) | 0.04 s | 0.12 s | 1.1 s |

  Models: `pccheck/heavy_scene.py` (Heavy), 0468's stress model and 0465's 100k ship generator (branch
  `claude/study-whole-ship-cad-hwl39x`, made at run time; nothing of the ship is committed). Test crane: Explode 3 ms,
  a drag step 0.2 ms, release 0.3 ms.

**Runs:** 6 full runs in all. 47541821084 cancelled (my next push a few minutes later – should have waited); 47543596882 red (my version stamps were above the branch's version: set to the placeholder until the claim); 47550127798 red (the crane lesson's `app.lessons` line still asked for a second saved scene – the lead motion took the Build off because my explode step no longer ended with Reset pose –, and `poses.explode`'s favourite label was too long: `short=`); 47560662016 red (after merging 0480b: its new test checked the Poses hint that O1 took out); 47566933828 green. After the claim (0.2.380, 6 Dec 02:55 – I lost the race for the free claim to 0502, 0515 and 0502 again over ~3 h; my loop finally took over 0523's stale claim): merging main had conflicts in code files (`form_window.WINDOWS`, `ci_real_app.py`, `ci_check_pccheck.py`, the tour's stamp, `fields.json`), so the push ran full: 47595725372 green; `main` fast-forwarded, reuse run 47599031741 published 0.2.380 and the Windows update check passed. The claim was freed by 0531's claim right after my fast-forward (nothing left to unclaim).

**Subagents:** none.

**Open points / follow-up tasks:**
1. **Big models, the slider's stand-in is box lines** (one box per piece), not the pieces' triangles: 710 pieces of the
   ship as triangles would be a large batch to build at every slider position. The drag's stand-in is the real tint.
   During a big-model drag the real objects stay at their old place until release (the tint moves); the owner may want
   them hidden meanwhile – one line in `xviews._draw` / the drag, a pick for him.
2. **Explode of the whole 100k ship takes 3.5 s** (one click; the plan 2.6 s of it is Python over every part: the rest
   matrices, axes and boxes). Helper processes or reading the rest matrices in one go would cut it further – only if
   the owner finds it slow.
3. **The first Shown move after the part tree was made again** on the ship costs 0.9 s at the end of the slider (the
   model's maps and the structure check, 0.5 s each); Heavy / Stress 0.1 s.
4. **A shown view's places look like free moves** to the rest of the app, the same as the old Explode's: a pose or a
   scene saved while a view is shown keeps those places (that is how a picture of a view is kept until 0480f plays
   views). Build with a view shown builds from the exploded places.
5. **A part moved to another sub-assembly in CAD** keeps its row by its identity (0345's uid); its offset is then read
   in the new parent's frame – it may point another way. Rare; "Reset this part" fixes it. Not tested on a real
   re-arranged model.
6. **Out from the middle / By levels space pieces by their size only**: in a crowded sub-assembly pieces can still
   overlap a little at Spread 1 (raise Spread, or move one by hand). The realistic kind (0480i) is the real answer.
7. **The tooltip report** does not read the window's page (it found nothing missing, but it does not look there);
   every button and setting of the window has its tooltip by hand.
8. Ask for 0477a: none – `tint_draw` was enough as it is.
9. Found on the way (not changed): making a **lead motion** takes off a standing Build whenever a joint it moves is
   not where the slider puts it – e.g. after Build & play was stopped at a frame with the boom up. The lesson now ends its
   explode step with Reset pose (as its old step did); a user doing the same by hand still loses the Build (Motion lane).

**Owner's check** (Windows, after the update – the study's checklist):
1. Fresing > **Exploded views…**: the window opens; put it on the second monitor, Close, open again: it comes back there
   with the same view, ready to edit.
2. With the window open, **one** click on a wheel of the test crane picks it at once (its name in the window, the wheel
   green, no orange outline). The first click must not only bring the main window to the front.
3. Turn and zoom the 3D view with the window open. Esc / Return with the mouse over the window act on the window.
4. **Drag in the view** on a part, and on a big model: the part stays fully green while it moves; smooth on the RTX 3090?
   Ctrl+Z puts it back. Close the window: the orange outline of a selected part is back.
5. Save, close the project, open it again, open the window: the same views, the same picture at 100 %.
