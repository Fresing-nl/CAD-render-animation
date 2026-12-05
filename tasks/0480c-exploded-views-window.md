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

- [ ] the window works as picked (X1 W1 K1 E1 R1 M1 O1); views reopen and edit; never cumulative
- [ ] the clicked piece is tinted whole in the highlight colour, also mid-drag (pixel test fails on the prototype's draw)
- [ ] big models: numbers for Heavy, Stress and the 100k ship (0465's generator, branch
      `claude/study-whole-ship-cad-hwl39x`) – Explode whole / one sub-assembly, a drag step, the release, the slider;
      the stand-in above ~20,000 objects; all in the report
- [ ] old projects open unchanged; compat fields recorded
- [ ] pictures for the owner's OK (2560 px + 100 % crops) in the report **before the claim**; the owner's Windows
      checklist from the study page in the report's "Owner's check"
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2)
- [ ] TASKS.md: this row done; 0480f, 0480g, 0480i "brief next (lead)"

**Running beside it:** see 0480a's block (lead 4 Dec 20:4x) and look again when you start – by then 0477a, 0402 and
0480b may have merged. Shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py`
`MIN_LINES_FULL`, `props.py` additions, `core/places.py`): add only.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
