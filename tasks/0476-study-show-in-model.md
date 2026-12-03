# 0476 – Study: a click on a list row (a paint group, a joint, a weld, a cable …) shows its parts in the 3D view

**Who:** worker · **Status:** open – can start · **Branch:** the session's own (e.g. `task/0476-study-show-in-model`)
**Started by:** lead, 3 Dec 2026 (owner 17:33) · **Model:** Opus · effort High
**Area:** findings only – `tasks/0476-study-show-in-model.md` (this file's report), `tasks/0476/` (prototype code,
measurements, pictures) and `tasks/0476_page/` (the pick page) on your branch. No change to `fresing_render/`, `tools/`,
`tests/` or workflows on `main`. Every push `[skip ci]`.

## Why

The owner (3 Dec): **"when a user presses something in the menu like a paint group or joint or something else like
that, then in the 3D model the selected group or parts are highlighted."** Research first, no code task yet.

Today only some lists do this, each its own way:

- **4 Motion > Joints / Mechanisms** – a click shows the joint's arrow and tints the parts it moves in Fresing Green
  (`blender/joint_show.py`, task 0290; made fast on big models by 0469: objects held, one merged batch). A picture over
  the view, never a selection.
- **2 Structure** tree – a click **selects** the subassembly or part (`blender/tree.py` ~line 228–249).
- **Lessons** point at a part with their own part looks (`blender/highlight.py`: look 3 "rest faded", look 1 "glow";
  colour `lesson_colour` in `prefs.py`, Settings > Lessons).
- **Pickers** light up the face under the mouse in magenta (`blender/hover.py`, 0088 / 0089; 0475 is making it fast now).
- **3 Looks** groups (paint groups, look groups – `scene.fresing.groups`, `ops_panels.py` `paint_group`), welds,
  cables, paths, cuts, decals, labels, lifting items, clash results … – find out what a click does today.

The aim: **one way, the same everywhere** – a user who clicks "Machine green (RAL 6018)" or "Boom luffing joint" or
"Hose 3" sees at once which parts that is, on a 300-part machine and on the 100k ship.

**Owner's rules that apply:** the app as simple as possible; every function suits sales people, CAD engineers new to
rendering and skilled animators; **on big models an action touches only the parts it affects, never all parts** (owner
1 Dec, 0468); the 3D page / viewer is used a lot on PC.

## Read first

- CLAUDE.md sections 2 (findings-only tasks), 5, 6 (rules for changes), 8 (things learned)
- `blender/joint_show.py` (the model to copy or widen), `blender/highlight.py` (lesson part looks, `set_colour`),
  `blender/hover.py`, `blender/tree.py`, `blender/ops_panels.py`, `blender/ui.py` / `panels.py` (how rows are drawn and
  clicked), `core/functions.py` (the function list)
- `tasks/0468-study-big-model-actions.md` (report: why the joint overlay took minutes; the fix rules) and
  `tasks/0469-*` (what was built); `tasks/0475-hover-by-part-boxes.md` (running: a box index `core/boxes.py`)
- `tasks/0133-highlight-looks.md`, `tasks/0168-highlight-looks-2.md` (looks already compared; owner's picks 17 Nov:
  part 3 + 1, Fresing Green) – page on branch `claude/practical-heisenberg-jm99vr`
- Big test models: `tools/make_test_stress.py` (11k parts) and 0465's ship generator `tasks/0465/ship_scene.py` on
  branch `claude/study-whole-ship-cad-hwl39x` (read with `git show`, copy what you use into `tasks/0476/`)

## Do

1. **Inventory.** Every list, row or button in the side panel, the top bar and the app's windows that stands for parts
   of the model (paint / look groups, joints, mechanisms, cylinders, linkages, lead motions, welds, hoses / cables /
   drag chains, paths, cuts, decals, labels / callouts, lifting items, clash results, saved scenes, CNC set-up, Place
   copies, Structure rows, Import settings rows – and whatever else you find). One table: where (panel, file:line) ·
   what it stands for in parts (how to get the parts: a group's members, a joint's moving set, a weld's two parts …) ·
   what a click does today · how many parts it can be on the demo, the Stress model and the 100k ship.
2. **What "show" means – options to compare** (prototype the main ones on your branch, real Blender with the app):
   - a picture over the view (like `joint_show`) vs a real selection vs both (a "Select these" button beside it);
   - looks: tint, outline, rest faded / greyed, see-through to parts behind covers (a paint group inside the machine),
     a short pulse then steady, plus "n parts hidden"; how each reads on grey, on painted and **on green-painted parts**;
   - frame the view on them: never / a button / a double-click;
   - several rows at once (Ctrl+click), and what Blender's panels allow (can a row react to hover? say plainly if not);
   - when it ends: another click, Esc, a click in the view, folding the panel, playing, another project – and that it
     **never** shows in renders, videos, the web 3D page, pictures for the guide or PC-check timings.
3. **Big models.** Measure each look at the Stress model and at the 100k ship (25k / 50k if 100k does not fit – say which
   ran) for a small row (1 part), a middle one (~500) and a huge one (a paint group of 30–60k parts): time to first
   show, each redraw, memory. Follow 0468 / 0469: hold objects, never look up names per redraw, one merged batch, only
   the row's parts. If the huge case cannot be fast with tinting, say what can (rest faded? boxes only above N parts?).
4. **One shared module?** Can `joint_show.py`'s drawing become one "show these parts" piece every list calls (who owns
   it, which lanes' files the calls land in, what joint_show keeps of its own – the arrow, the riders)? How it lives
   with the lesson highlight, the magenta hover and Blender's own selection outline at the same time.
5. **Colour.** Use one name for it, "the highlight colour" (default Fresing Green #479B29). **Study 0477 runs beside
   you** and works out how the user sets the app's colours and highlight colours in Settings – do not design the
   colour setting, just say which colours your looks need (main, a lighter shade, warning) and how they must contrast.
6. **Client view and Learning:** does it work the same there (sales users click groups too)? Does a lesson that points
   at a part look different from a click-show, so the user can tell them apart?

## Done when

- [ ] Report at the bottom of this file: **In short** (5–8 plain lines for the owner), the inventory table, the options
  compared (with what each costs on big models, measured, machine named), your recommendation, the shared-module plan,
  open points, and **proposed build tasks grouped by file set** (two tasks never share a file; name the lanes and the
  running / briefed tasks each touches)
- [ ] **A pick page** in `tasks/0476_page/` (`index.html` + `img/`): one section per choice with **Pick if / Leave empty
  if / Why ★**, the ★ default first; pictures **2560 px wide plus 100 % crops** (the owner's screen) of each look on the
  demo crane or mill (invented models only – never the Fresing 400) and on the ship; short clips (≤ 5 s, MP4) for looks
  that move. The lead reads and publishes it.
- [ ] Prototypes and raw numbers in `tasks/0476/` on your branch
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 3 Dec 17:xx):** 0475 owns `blender/hover.py` + new `core/boxes.py` (read, don't change –
reuse ideas only); 0345 (Import: model update), 0467 (Render this view settings), 0402 (Sea S2), 0453 (merging),
**0477 (colour settings study – findings only)**. You change no shared file. Build tasks come from your report after
the owner's picks.

---

## Report (filled in by the chat that did the task)
