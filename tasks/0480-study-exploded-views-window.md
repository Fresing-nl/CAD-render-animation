# 0480 – Study: the exploded views window + 0305's animation panel again on today's app (owner 3 Dec)

**Who:** worker · **Status:** done – findings (3 Dec 2026) · **Branch:** `claude/amazing-curie-7oqfus`
**Started by:** lead, 3 Dec 2026 (owner 22:52 + 23:0x: "a new study for the exploded view that takes all the new changes
of the app into account, and the new idea") · **Model:** Opus · effort High
**Area:** findings only – `tasks/0480-study-exploded-views-window.md` (this file's report), `tasks/0480/` (prototype
code, measurements, pictures) and `tasks/0480_page/` (the pick page) on your branch. No change to `fresing_render/`,
`tools/`, `tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the Fresing 400 or a model of its size class; the private vessel's equipment; the owner's own STEP files.

## Owner's picks (4 Dec 2026 20:35 – all ★)

`0480 pick: A H D B C+ X1 W1 K1 E1 R1 M1 O1 P1 P2 P3 S1 G I J`

- Builds (lead 4 Dec 20:4x): **0480a** H (Sonnet · Medium, can start) · **0480b** A + H's "Start scene" label (Opus ·
  Medium, after 0498) · **0480c** C+ with X1 W1 K1 E1 R1 M1 O1 (Opus · High, after 0477a; `form_window.py` after 0402;
  Poses box after 0480b) · then, briefed by the lead later: **0480d** D (+E) step bars – starts with a short drawing
  test in the real app (no study tried bars on Blender's time line) · **0480e** B ready-made steps (after 0480b; its
  "explode · hold · back" after 0480f) · **0480f** P1 + S1 (after 0480b + 0480c) · **0480g** P2 + P3 (after 0480c) ·
  **0480h** G (after 0480f) · **0480i** I (after 0480c) · **0480j** J (after 0480i). F not picked.
- **X1 for now – owner 20:35:** "keep it as is for now but later the entire app should get improvements on this, I'm
  not currently happy with how it works now" → a later app-wide item (TASKS.md "Problems found"); 0480c keeps the pick
  rule in one call so that change reaches the window by itself.
- The lead's check of the page's pictures: the drag crop shows the trolley almost without its tint mid-drag, plus
  Blender's orange outline → 0480c draws through 0477a's `tint_draw`, whole at every drag step.

## Why

Study **0305** (23 Nov, app 0.2.214) looked at the animation panel and exploded views and proposed build tasks A–L; its
pick page was published but never picked. Since then the app moved on ~125 versions and much of it touches 0305's
ground: lead motions (0309, 0422, 0460), "the animation keeps every edit" (0330, 0387, 0422), workspaces and the Motion
box (0321, 0333), the product video round (0451), Render this view (0308, 0467 – merging now), function windows (0282),
the big-model rule (0468 → 0469, 0474, 0475), one object per sub-assembly (0341), model update keeping objects (0345 –
running), a click on a list row shows its parts (0476 – study done) and app / highlight colours (0477 – study done).
`blender/animation.py` grew from 1,205 to 2,017 lines. 0305's page can no longer be picked as it is.

**The owner's new idea (3 Dec 22:52):** *an exploded view creator in its own window: one click makes the exploded view;
then click any part or sub-assembly and adjust its location **relative to its parent**; the view is named and can
**always be opened again in the same window and edited**.* Nothing in 0305 covers this – its C is an Explode button
with a gap and a direction.

**Lead's starting proposal (the owner has not picked yet – test it, improve it, offer choices on the page):**
- **C+ "Exploded views" window** – a function window (0282's kind, like the Set-up window and 0458's gear window), **not
  a Blender popup** (a popup closes at the first click in the 3D view, so parts could not be clicked). A list of named
  exploded views (New / Duplicate / Rename / Delete); **one click "Explode"** with a kind (along the stack / a part's
  axis, radial, by assembly level; realistic take-apart once I is in) and one distance slider; then **click a part or
  sub-assembly in the 3D view → drag it along its free way (snaps to its round axis / X Y Z from 0305 point E) or type
  the distance**; the offset is **stored relative to its parent sub-assembly** (moving a sub-assembly carries its parts;
  parts explode inside it); **the user's tweaks win when Explode is pressed again** ("Reset this part" per part);
  **reopen = edit** the same view any time (also from a picture, turntable or animation step that uses it).
- Saved: choices only (kind, distance, per-part offsets in the parent's frame, keyed by part identity so a model
  update keeps them – 0345; a removed part drops its tweak); every place rebuilt from them (CLAUDE.md 6).
- One exploded view = **one slider 0–100 %** (like a lead motion): an animation step "Explode to <view>", a still, a
  turntable, the Client view and the 3D page play it; I's order and J's unscrewing run along that slider.
- L (right-click ways out) folds into the window's per-part row; K becomes the kind list in C+.
- Order: A → B → D (panel); C+ → I + J → G; F alongside (Scene & Render lane). Big models: only the view's parts move
  (0468); the free-ways work in helper processes (Heavy took 16.9 s on 1 core in 0305).

**Owner's rules that apply:** the app as simple as possible with the needed functions, Blender's own tools easy to open;
every function suits sales people, CAD engineers new to rendering and skilled animators; looks very good with no set-up;
**on big models an action touches only the parts it affects or that are near, never all parts** (1 Dec); projects keep
choices, never app-made data; build tasks may come after the baseline as **additions** (0416 (b): they must not
re-mean `start` / `duration` / `explode_*`).

## Read first

- CLAUDE.md sections 2 (findings-only tasks), 5, 6 (projects keep choices; the baseline; `tests/data/compat/`), 8
- **0305 on its branch `task/0305-study-animation-exploded`:** `tasks/0305-study-animation-panel-exploded-views.md`
  (report: the walks table, the 11 "must know" points, point E, build tasks A–L, open points), the page
  `tasks/0305_page/index.html`, the scripts `tasks/0305_proto/walk.py`, `mock.py`, `freeways.py` (run lines in their
  docstrings). Use them – don't rewrite what still runs.
- Today's code: `blender/states.py` (`explode`, poses, Back to CAD), `blender/ops_motion.py` (`FRESING_OT_explode`),
  `blender/sequence.py` (Assembly sequence), `blender/animation.py`, `blender/ui_motion.py`, `blender/tour.py`
  (`_check_explode`), `core/places.py`; the function windows: `blender/ops_setup.py` `open_window` and
  `tasks/0282-function-windows.md` (the main 3D view keeps working beside a function window)
- Reports: `tasks/0468-study-big-model-actions.md` (the rules; main thread vs helpers), 0469, 0474, 0475;
  `tasks/0476-study-show-in-model.md` (the shared "show these parts" overlay – use it for the clicked part) and
  `tasks/0477-study-colour-settings.md`; 0341 (`blender/build.py` `_merged_object`, `faces.MERGED_MESH` – a merged
  sub-assembly is one object); 0345's brief + its branch `claude/cad-render-animation-0345-nez2dl` (how a part keeps its
  identity through a model update, `core/part_hash.py`); lead motions 0309 / 0422 / 0460; 0387 / 0422 (keeps edits);
  0333 (workspaces); 0451 (product video); 0467 (Render this view); 0458's picks box + 0478's brief (the gear window –
  the same "window beside the 3D view" pattern; share what you learn)
- `tasks/0416-*` (b) and `tests/data/compat/fields.json` (which saved fields exist and must keep their meaning)

## Do

1. **0305 again on today's app (main, ≥ 0.2.339):** re-run `walk.py` (adapt only where today's UI moved) on the same
   three models and fill a table *23 Nov → today* (actions, typed, section changes, where Render is). Go through the 11
   "must know" points: still true / fixed by NNNN / changed. Then mark **each of A–L: still needed / changed (how) / done
   by NNNN / folded into C+**, one line each with the reason – e.g. H's 20 s product video against 0451, A's "Render on
   top" against 0467 and 0333, D's bars against 0422's kept edits, B's ready-made steps against lead motion steps (0460).
2. **Prototype the exploded views window in the real app** (Blender 5.2.3 with the extension; prototype code in
   `tasks/0480/`): the lead's C+ above, enough to click through and take pictures. Answer, **measured where it costs
   time**:
   - **Window + 3D clicks:** the window opened like the Set-up window stays open while the user clicks, turns and zooms
     in the main 3D view; a click on a part makes it the current row and shows it with 0476's overlay (stub is fine).
     Part or sub-assembly: what does one click pick, and how does the user go one level up / down (a "Parent" button,
     Alt+click, the window's tree)? Compare with 0468's open point 1 (a click selects the top-level sub-assembly).
   - **Drag:** drag along the free way (snap to the round axis, ±X Y Z), typed distance, Ctrl+Z; only that part and its
     children move while dragging (ms per step on Stress).
   - **Relative to the parent:** move a sub-assembly after its parts were tweaked – they follow; Explode again – tweaks
     win; "Reset this part"; a part whose parent is itself exploded.
   - **Storage:** choices only, in the parent's frame, keyed by part identity (0345). What happens at Save / reopen, a
     model update (part moved in CAD, part removed, sub-assembly re-arranged), an old project without the field, and
     how many bytes per 100 / 1,000 tweaks. Propose the field names (new names – never re-mean `explode_*`).
   - **0341 merged objects:** a sub-assembly imported as one object can't come apart – what does the window show and
     offer (a plain line, move it as a whole, "split this one" if 0341 has a way back)?
   - **Today's explode:** `states.explode`, poses / Back to CAD, the Assembly sequence – keep, replace or fold into the
     window (0305 found three homes for an exploded view and a cumulative Explode). Say what an old project's exploded
     pose becomes.
   - **Playing it:** one slider 0–100 %: an animation step "Explode to <view>", a still, a turntable (G), the Client view,
     the 3D page (web export) and a lead motion – what each needs. I's order / J's unscrewing along the slider: sketch
     only.
   - **Big models:** time for Explode and for one drag on Heavy (2,992 parts), Stress (11,228) and the 100k ship (generator
     on branch `claude/study-whole-ship-cad-hwl39x`, `tasks/0465/ship_scene.py`); the free ways in helper processes
     (expected time on 24 cores; Blender's own work stays on its main thread – 0468).
   - Windows can't be tested here: list what the owner checks on his PC (window over the 3D view on a second monitor,
     clicks through to the 3D view).
3. **One new pick page `tasks/0480_page/index.html` that replaces 0305's page** (the owner then never picks the old
   one): section 1 the animation panel (the A–L that are still needed, re-ranked), section 2 the exploded views window
   (C+ and the choices inside it: what a click picks, where the window sits, the kinds, how tweaks and Explode-again
   meet, the merged-object line, G / I / J / K / L). **Every pick: Pick if / Leave empty if / Why ★**, a Copy line
   `0480 pick: …` with the ★ default. **Pictures 2560 px wide + 100 % crops** (the owner's screen): the window with its
   list, right after Explode, a part being dragged with the overlay, a crane boom exploded with parts moved inside their
   sub-assembly, a merged sub-assembly's row, the slider at 0 / 50 / 100 %. Invented models only. Make a contact sheet
   for the lead.
4. **Build tasks after the picks**, grouped by file set (two tasks never share a file), ordered, model · effort each,
   which may come after the baseline (all as additions), and their PC-check / guide / tooltip / function-list /
   test-tour lines.

## Done when

- [x] Report at the bottom of this file: **In short** (5–8 plain lines for the owner), the re-walk table, A–L marked,
  the answers to step 2 with numbers, the proposal, open points, the build tasks
- [x] `tasks/0480_page/` with pictures, choices and a contact sheet (the lead reads it and publishes it); prototypes in
  `tasks/0480/` on your branch
- [x] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [x] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 3 Dec 23:1x):** 0467 (Render this view – merging, claim 0.2.340), 0345 (Import: model update),
0478 (study, gear node editor), 0479 (Lifting G1 – `core/lifting_*.py`), 0402 (Sea S2, waits for the owner's pictures),
0287 (plain steel plate look, waits for pictures), 0385 (clean-up). You change no shared file.

---

## Report (filled in by the chat that did the task)

### In short

- **The owner's window works in the real app** (prototype `tasks/0480/xviews.py`, Blender 5.2.3 with the app).
  - It is a function window beside the 3D view. One click on **Explode** makes a named view.
  - A click in the 3D view picks a sub-assembly; a "Level" row goes down to the part.
  - A drag moves a piece along its round axis (or X / Y / Z), or you type mm. Ctrl+Z undoes the drag.
  - Moves are kept **relative to the parent** and keyed by part identity. **Explode again keeps the moves.**
  - The view opens again in the same window, ready to edit.
- **The new Explode is fast, and never cumulative.** It always starts from the CAD places and moves only the view's pieces.
  - Stress (11,228 parts): a 136-piece sub-assembly takes **0.035 s** (today's `states.explode`: 0.98 s); the whole model 0.47 s.
  - A drag step costs 16–27 ms, which is Blender's own cost for any change there (19.7 ms).
  - On 0465's invented 100k ship, a drag step takes 0.32 s: that is Blender's floor for 101,782 objects (0.33 s). So big models need a drawn stand-in while dragging (task 6).
- **A project keeps only choices:** per view a kind and a spread, plus one row per part moved by hand (uid + offset in the parent's frame).
  - 615 bytes per row in the .blend.
  - An old project opens with no views.
- **0305 on today's app:** the same 25 / 25 / 49 actions and 6 / 2 / 12 typed numbers.
  - Render is now at the top (Make; 0308 / 0333).
  - Start times are still typed, holds are still invisible, Explode is still cumulative, and an exploded view still has three homes.
- **Proposal:**
  - Animation lane: A → H → D (+E) → B, with F in the Scene & Render lane.
  - Exploded views lane: C+ (the window) → play it everywhere (P) → G → I + J. K and L live inside the window.
  - Page `tasks/0480_page/index.html` replaces 0305's page.
  - Default line: `0480 pick: A H D B C+ X1 W1 K1 E1 R1 M1 O1 P1 P2 P3 S1 G I J`.

### 1 · 0305 again on today's app (main 0.2.339)

`tasks/0480/walk.py` is 0305's `walk.py`. Only the Render rows changed (Make at the top, then its window).
It runs in the real app under xvfb on the same three models. The counts include the import.

| Walk | Actions 23 Nov → today | Typed | Section changes | Render | Video |
| --- | --- | --- | --- | --- | --- |
| Crane lift + riding camera (test_crane_a) | 25 → 25 (clicks 18 → 19, scroll 1 → 0) | 6 → 6 | 2 → 2 | scroll ~1,250 px in 6 Animation → Make > Render animation window | 7.0 s → 7.0 s |
| Mill program video (test mill) | 25 → 25 (clicks 22 → 23, scroll 1 → 0) | 2 → 2 | 3 → 3 | scroll ~1,540 px → Make | 19.1 s → 28.7 s (same program; G-code timing changed) |
| Product animation + exploded view (test_sequence) | 49 → 49 | 12 → 12 | 6 → 6 | – | Product video 55 s → 55 s |

Build took 0.1–0.3 s on all three. Ledgers: `tasks/0480/results/ledger_*.json`.

**0305's 11 points today:**
1. A new step starts where the last one ends, so steps that play together need a typed Start – **still true**.
2. The camera length is copied by hand – **still true**.
3. A hold is invisible – **still true**. `fit_timeline` only fits the range.
4. A new Move joint step takes 4 Motion's selected joint – **still true**.
5. Explode is cumulative – **still true**. `states.explode` starts from `matrix_world`.
6. Radial barely spreads a stack – **still true**.
7. Three homes – **still true**. The crane lesson saves a saved scene ("Exploded view") while the panel hint says pose.
8. T1 in 4 Motion – **changed**. The G-code step offers "Add Tn as…" for a missing tool (`cnc_tool_add_missing`). "Tools from the program" and a tool's part are still in 4 Motion > CNC machine.
9. Render at the bottom – **fixed** by 0308 / 0333 (Make).
10. Trail lines only along an animation (`seq_trails`) – **still true**.
11. The product video is at least 30 s – **still true** (30 / 60 / 90).

**A–L:**
- **A** – still needed (starts together / lasts whole). Its "Render on top" part is done by 0308 / 0333.
- **B** – changed.
  - Lead-motion steps (0309 / 0460) cover "move a machine function".
  - Still needed: take apart · hold · back, explode · hold · back (from a C+ view), turn around, fly through the cameras.
- **C** – folded into C+.
- **D** – still needed, and safer now: 0422 remaps the user's own keys on a retime.
  - Lead / G-code / sequence / vessel steps record no windows, so a bar drag needs no new remap.
- **E** – fold into D (scrub one step = a handle on its bar).
- **F** – still needed (Scene & Render lane). It works best on a C+ view.
- **G** – still needed after C+. The lines come from the view's offsets.
- **H** – still needed:
  - 20 s product video – 0451 kept 30 / 60 / 90;
  - Start-scene label and lesson / hint mismatch.
  - T1 is partly done (point 8).
- **I, J** – still needed after C+, along the slider: each piece gets a start–end % window like a lead-motion row, and a fastener turns length / pitch.
- **K** – becomes the Kind list of C+.
- **L** – folds into the window's part row: Keep in place, Reset this part, the way, "Leaves together with…".

### 2 · The prototype and the answers

**Files:**
- `tasks/0480/xviews.py` – the window, the logic and the drag.
  - Run: `register("<app package>")`, then Fresing > F3 "Exploded views…" (`fresing.xv_window`).
- `check_logic.py` – Blender as a module; the checks below.
- `proto_app.py` – real app, simulated clicks and pictures (FLOW = crane / spindle / merged).
- `measure.py` – big models.
- Results: `tasks/0480/results/`.

**Window + 3D clicks.**
- `form_window.open(…, confirm=None)` opened the window in 1.5–3.0 s under xvfb (software drawing). It stays open while the main view is clicked, turned and zoomed.
- One click in the view picks the app's pick level: with Structure's default (sub-assembly), the crane click picked TROLLEY.ASM.
  - The window's **Level** row (`TROLLEY.ASM | WHEEL`) goes down to the part or up again.
  - With pick mode Part, the spindle click picked PULLEY.
- The click is caught like `handlers.py` does it: a msgbus on the active object plus a `depsgraph_update_post` check.
  - The msgbus alone fired only at the next input event.
  - The window needs only the clicked uid, not the selection of every descendant (0468's open point 1).
- Overlay stub: a POST_VIEW draw handler, Fresing Green at 45 %, plus a yellow line along the part's largest round axis (`fr_axes`). 0476's shared overlay replaces it.

**Drag.**
- `fresing.xv_drag` is a modal in the main 3D view:
  - the mouse moves the piece along its round axis projected on the screen;
  - X / Y / Z switch axis, and digits type mm;
  - a click or Return keeps it, Esc or right-click cancels.
- One undo step: Ctrl+Z after a drag put the crane's trolley back (real app).
- Only the piece's matrix moves while dragging. Its children follow through Blender's parenting, nothing else is touched. The row is written once, on release.
- Per drag step (Python + Blender's update, no drawing):

| Model | Part | Sub-assembly | Biggest | Floor (any change) | Release |
| --- | --- | --- | --- | --- | --- |
| crane | 0.1–0.2 ms Python | – | – | – | – |
| Heavy | 5.1 ms | 5.3 ms (272 parts) | – | 4.8 ms | 22 ms |
| Stress | 15.5 ms | 16.6 ms (TRANSFORMER, 262 parts) | 27.1 ms (MEZZANINE DECK, 3,604 parts) | 19.7 ms | 75–97 ms |
| Ship 100k | 317 ms | 318 ms (DECK LINE, 294 parts) | 442 ms (ACCOMMODATION BLOCK, 36,505 parts) | 333 ms | 0.94–1.04 s |

  - Writing the row at every step cost +14 ms per step on Heavy: a scene property makes Blender look at the scene again. So the drag writes it on release only.
  - The release re-plans the view (75–97 ms on Stress), once per drag.

**Relative to the parent** (all checked in `check_logic.py`):
- A wheel was moved inside the trolley, then the trolley was moved. The wheel's place relative to the trolley was unchanged (0 difference).
- Explode again and a Spread change: the moved pulley stayed (< 1e-6 m). Explode twice gives the same places.
- "Reset this part" put it back to Explode's place. "Keep in place" left it at its CAD place.
- A part whose parent is itself exploded: the crane "By assembly level" explodes the sub-assemblies and then their parts inside them (19 pieces). The tweaked wheel follows the trolley.
- Offsets are a translation in the parent's frame:
  `matrix_basis = parent_inverse⁻¹ @ T(offset × shown %) @ parent_inverse @ rest_basis`.
  So 0 % gives exactly the CAD places (checked) and 50 % exactly halfway (checked).

**Storage.**
- Saved = choices only.
- Proposed new names (never re-mean `explode_*`):
  - `scene.fresing.exploded_views` (collection) and `exploded_views_index`;
  - `FRExplodedView`: `name`, `target` (uid of the exploded sub-assembly, '' = whole model), `kind` (enum STACK, RADIAL, LEVELS, X, Y, Z; REALISTIC appended later), `spread`, `parts`;
  - `FRExplodedPart`: `uid` (`fr_uid`), `offset` (m, parent frame), `keep`;
  - `shown` (0–100 %) belongs where it is played (step, still, saved scene), not in the view.
  - The window's own state (current row, clicked uid) lives on the window manager and is not saved.
- Places are derived. They are reset before save, and worked out again when shown.
- Measured:
  - the views come back after Save + reopen;
  - the parts are at CAD until a view is shown, then at the same places as before (< 1e-5 m);
  - **615 bytes per row** in the .blend with 100 or 1,000 rows (610 per row at 1,000; uid of 34 characters), against ~74 bytes as JSON. A 1,000-row view adds 0.6 MB;
  - an old project without the field opens with no views;
  - a row whose part is gone waits and does nothing.
- Model update:
  - a part moved in CAD keeps its offset in its parent's frame, so it moves along with its new place;
  - a removed part's row waits (dropped when the view is next saved from the window, or kept – an open point);
  - a sub-assembly re-arranged in CAD changes today's path-like uid. The row then waits, unless 0345's identity keeps the uid (0345 is merging now: check `reimport.match` there).
- Enum numbers are frozen in `tests/data/compat/fields.json`: new kinds only at the end.

**0341 merged objects.**
- The prototype detects `fr_merged` on the object, and shows: "BOOM.ASM is one object (3 parts merged at import) / It moves as a whole: its parts cannot come apart."
- It moves and explodes as one piece. Crane with merge on: BOOM.ASM (3), TROLLEY.ASM (3) and HYDRAULIC CYLINDER.ASM (2) are merged; 14 pieces placed.
- 0341's merge is one level for the whole import (`import_settings` `merge` / `merge_level`). There is no "split this one". The way back is a model update with a deeper level or merge off, hence M1's "Import settings…" button.

**Today's explode, poses, sequence.**
- Today's explode:
  - `states.explode` is cumulative (it starts from `matrix_world`) and builds a whole `logic.Tree`.
  - On the Stress sub-assembly it took 0.98 s against 0.035 s for the window's plan.
  - Proposal: the Poses box's Explode becomes one button **Exploded views…**. `explode_factor / direction / level` keep their meaning, and are no longer shown.
- Poses: an old exploded pose stays a pose (free moves by uid); nothing changes by itself.
  - Offer **Make an exploded view from this pose**: each moved part's translation, turned into its parent's frame, becomes a row.
  - The crane lesson's "Exploded view" saved scene then becomes a view + 100 %.
- The Assembly sequence keeps its order and times. It can take its end places from a view (S1).

**Playing it (one slider 0–100 %).**
- Animation step: a new step kind `xview` "Explode to <view>", from % → to %, **appended at the end** of the step kinds. Keys per piece like the sequence step; Build only.
- Still / saved scene: `view + %` stored with the shot.
- Turntable: the turntable with a view at a % (G).
- Client view: the view's slider in the top bar's Lead motions popover, beside the lead motions (`lock.ALLOWED` for its operator).
  - A lead motion moves joints; a view has no joint, so views are listed beside lead motions, not inside them.
- Web page (web3d): one translation clip per piece plus the view's name in extras, shown among the page's motion sliders.
- I / J (sketch): each piece gets its own window on the slider (start %, end %, like a lead-motion row). A fastener turns length / pitch inside its window. Realistic = order from the free ways (0305 E).

**Big models.**

| Model | Parts / objects | Explode whole (pieces · plan · Blender) | Explode a sub-assembly | Slider (Blender) |
| --- | --- | --- | --- | --- |
| Heavy (PC check, 2,992) | 2,992 / 3,050 | 43 · 0.12 s · 0.03 s | MODULE 01 (272 parts): 3 pieces · 0.013 s (today's 0.24 s) | 0.024 s |
| Stress (11,228) | 11,228 / 11,542 | 171 · 0.45 s · 0.15 s | TRANSFORMER (262 parts, 136 children): 135 · 0.035 s · 0.08 s (today's 0.98 s) | 0.10 s |
| Ship 100k (0465, invented) | 98,940 / 101,782 | 710 · 4.26 s · 1.19 s | DECK LINE FW-100-01 (294 parts): 293 · 0.29 s · 0.98 s (today's 7.9 s) | 1.1 s |

Ship import at Draft: 313 s, here, as a Python module.

- The maps of one operation (uid → object, parent → children) take 0.006 / 0.023 s / 0.235 s (Ship).
- The whole-model plan scales with the pieces it places, not the parts: 171 pieces on Stress.
- Free ways (I): 0305 measured Heavy at 16.9 s on 1 core with the sequence's rays. That is pure calculation on arrays, so it can run in helper processes like `clash_pool` (0474) with the meshes handed over once. Blender's own work stays on the main thread.
  - On 24 cores I expect 1.5–3 s for Heavy. That is an expectation, not measured.

**Windows checklist for the owner** (also on the page):
1. The window on the second monitor; it comes back there after Close and reopen.
2. With the window open, a click in the 3D view picks the part at once. The first click must not only bring the main window to the front.
3. Turn and zoom with the window open. Esc / Return over the window act on the window.
4. Drag a part on a big model: smooth on the RTX 3090? Ctrl+Z puts it back.
5. Save, reopen: the same views, the same picture at 100 %.

### 3 · Proposal

The page `tasks/0480_page/index.html` replaces 0305's page. It has 12 pictures at 2560 px plus 12 crops at 100 %, and `img/contact_sheet.png` for the lead.
- Section 1 (★ A, H, D, B; F not starred).
- Section 2 (★ C+ X1 W1 K1 E1 R1 M1 O1 P1–P3 S1 G I J).

### 4 · Build tasks (after the picks)

All are **additions**: new fields under new names, new enum items only at the end, `explode_*`, `start` and `duration` unchanged. So any of them may come after the baseline. Each records its fields (`tools/compat_fields.py --record`) and marks them in `tests/data/compat/fields.json`. Two tasks never share a file at the same time; the order says when a file passes on.

| # | Task | Files | Model · effort | Order | PC check / tour / guide / functions / tooltips |
| --- | --- | --- | --- | --- | --- |
| 1 | **A** Steps start together / last the whole animation; first free joint; the explode hint = lesson; "Start scene" label (H's label part) | `blender/animation.py`, `blender/ui_motion.py` (steps box, Poses hint), `blender/props.py` (FRAnimBlock additions), `blender/lessons/crane.py` | Opus · Medium | Animation lane, first | `anim.together` (Full); crane set stop "camera rides the whole lift"; guide 6 Animation; function `anim.starts_with`; tooltips |
| 2 | **H** 20 s product video; G-code step asks for T1 | `blender/product_video.py`, `ops_product_video.py`, `blender/ui_gcode.py`, `ops_gcode.py` | Sonnet · Medium | any time (no shared file with 1) | product video line gets 20 s; mill set stop; guide; tooltips |
| 3 | **D (+E)** Step bars on the time line, scrub a step | new `blender/anim_bars.py`, `ops_anim_bars.py`; reads `animation.py` | Opus · High | after 1 | `anim.bars` (Full); tour stop in crane set; guide; function entry |
| 4 | **B** Ready-made steps in the + | `blender/ui_motion.py` (add menu), new `ops_anim_presets.py` | Opus · Medium | after 1 (ui_motion), "explode · hold · back" after 6 | `anim.presets`; product set stop; guide |
| 5 | **F** Numbered picture + parts list | new `blender/numbered.py`, `core/numbered.py`, `ops_make.py` (one entry) | Opus · High | Scene & Render lane, any time (best after 6) | `render.numbered` (Full) with a picture; tour stop; guide 5; function |
| 6 | **C+** The Exploded views window | new `core/xviews.py` (plan: pure, tested), `blender/xviews.py`, `ops_xviews.py`, `ui_xviews.py`; additions in `props.py`; `form_window.WINDOWS`; `core/places.py`, `core/functions.py`; `ui_motion.py` Poses box → one button (after 1); `fr_axes` overlay through 0476's shared one; above ~20,000 objects the drag and the slider move a drawn stand-in and the parts on release | Opus · High | Exploded lane, first; ui_motion part after 1 | `motion.exploded_views` (Full: explode, move, reopen, same places); Heavy line `heavy.explode` (whole model + a drag step); crane + spindle tour stops; guide 4 Motion > Exploded views; functions; compat fields; lesson step in crane (replaces the saved-scene explode) |
| 7 | **P1 + S1** Play a view: step `xview`, still / saved scene, turntable; the sequence ends in a view | `blender/animation.py` (kind appended), `blender/states.py`, `blender/turntable.py`, `blender/sequence.py` | Opus · Medium | after 6 and after 1 (animation.py) | `anim.xview`; product set stop; guide 6 |
| 8 | **P2 + P3** Client view slider, web page slider | `blender/ui_lead_motions.py`, `blender/lock.py` (ALLOWED), `blender/web3d.py`, `fresing_render/web/fr_page.js`, `fr_player.js` | Opus · Medium | after 6 | `web3d.explode` (Full); Client view check; guide 5 / Client view |
| 9 | **G** Trail lines on a still view, exploded turntable | `blender/xviews.py` (from 6), `blender/turntable.py` (after 7) | Sonnet · Medium | after 7 | picture line; tour stop |
| 10 | **I** Realistic take-apart (free ways, order, helpers) + L's "Leaves together with…" | new `core/freeways.py`, `core/freeways_pool.py`, `blender/freeways.py`; kind REALISTIC appended; the window's row (`ui_xviews.py`, after 6) | Opus · High | after 6 | `motion.realistic` (Full); Heavy line `heavy.freeways` (expected / shown); spindle + mill tour stops |
| 11 | **J** Unscrew along the slider | `core/freeways.py` (after 10), `core/xviews.py` | Opus · Medium | after 10 | part of `motion.realistic`; tour stop "bolts unscrew" |

### Open points

- **Drawing not measured.** All big-model times are Blender as a module, so drawing is extra. The window's 1.5–3 s open time was measured under xvfb with software drawing. The owner's PC tells the real feel (checklist).
- **615 bytes per row in the .blend.** That is Blender's cost of a property-group item. It is fine up to a few thousand rows. A view with 10,000 moved parts would add 6 MB: then store packed rows (one uid list + one float array).
- **The release costs 75–97 ms on Stress**, because the view is re-planned. It could keep the plan and re-place only the dragged piece.
- **Uids are paths.** A sub-assembly re-arranged in CAD orphans its rows unless 0345's identity keeps them. Check this when 0345 is merged. Also open: what a removed part's row does (dropped at the next save, or kept).
- **Whole-model "By assembly level"** on Stress places 171 pieces. Inside a sub-assembly of 136 children, radial puts them on one ring, which is crowded. The kinds need a "by size" spacing on big sub-assemblies: look at pictures in task 6.
- **Lead motions:** a view is not a joint, so it sits beside lead motions in the popover and on the page. Making a lead-motion row able to drive a view would be a later addition.
- **The 100k ship.** A drag step there costs 0.32 s, all of it Blender's update of 101,782 objects (the floor, 0.33 s), so 3 frames a second.
  - Task 6 should draw the dragged piece as a stand-in in the overlay (GPU, like the green tint) and move the real objects only on release, above ~20,000 objects.
  - Explode of the whole ship plans 710 pieces in 4.3 s. That could move to a helper or be kept between Explodes (only the plan's boxes change when Spread changes).
  - The slider costs 1.1 s per setting there, so it should move objects only on release on such models (show the stand-ins while sliding).

**Runs and helpers:** every push is `[skip ci]`, so no GitHub run. One Explore subagent summarised the reports 0468–0477 at the start; all prototype code and measurements were done in this session.
