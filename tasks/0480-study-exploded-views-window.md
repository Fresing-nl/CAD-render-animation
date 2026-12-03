# 0480 – Study: the exploded views window + 0305's animation panel again on today's app (owner 3 Dec)

**Who:** worker · **Status:** running (3 Dec 2026) · **Branch:** `claude/amazing-curie-7oqfus`
**Started by:** lead, 3 Dec 2026 (owner 22:52 + 23:0x: "a new study for the exploded view that takes all the new changes
of the app into account, and the new idea") · **Model:** Opus · effort High
**Area:** findings only – `tasks/0480-study-exploded-views-window.md` (this file's report), `tasks/0480/` (prototype
code, measurements, pictures) and `tasks/0480_page/` (the pick page) on your branch. No change to `fresing_render/`,
`tools/`, `tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the Fresing 400 or a model of its size class; the private vessel's equipment; the owner's own STEP files.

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

- [ ] Report at the bottom of this file: **In short** (5–8 plain lines for the owner), the re-walk table, A–L marked,
  the answers to step 2 with numbers, the proposal, open points, the build tasks
- [ ] `tasks/0480_page/` with pictures, choices and a contact sheet (the lead reads it and publishes it); prototypes in
  `tasks/0480/` on your branch
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 3 Dec 23:1x):** 0467 (Render this view – merging, claim 0.2.340), 0345 (Import: model update),
0478 (study, gear node editor), 0479 (Lifting G1 – `core/lifting_*.py`), 0402 (Sea S2, waits for the owner's pictures),
0287 (plain steel plate look, waits for pictures), 0385 (clean-up). You change no shared file.

---

## Report (filled in by the chat that did the task)
