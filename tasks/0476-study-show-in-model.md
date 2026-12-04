# 0476 – Study: a click on a list row (a paint group, a joint, a weld, a cable …) shows its parts in the 3D view

**Who:** worker · **Status:** done – findings (3 Dec) · **Branch:** `ccr-488c55f8-9mgm2n`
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

**Owner's picks (4 Dec 2026 17:20, in the lead chat – the page's ★ plus his own changes):** `0476 pick: click picture · look per kind (Settings > Colours, standards as the table) · appear pulse · big simpler · zoom button · rows one · away next-action · note: edges fainter behind (as 0502) · above the edge limit tint + boxes, not tint alone · Structure tree keeps selecting` → build tasks **0476a** (the drawing piece + Settings), **0476b** (every list wired), **0476c** (a zoom icon on the clicked row).

- **His changes to the page:** (1) the look is **a Settings choice per kind of list** (owner 17:17), with a new look **Edges only** – owner 17:13: "when selecting a paint group … a different colour over it might not be handy when selecting a colour", so the Looks lists get no tint; (2) the edges are **fainter where a part is in front** (as his 0502 arrow pick); (3) above the edge limit **tint + boxes**, not tint alone – the page's own "Fasteners default – tint alone" picture looks the same as "nothing shown"; (4) **the Structure tree keeps selecting** (the picture only where a selection cannot show: Client view, a member of a merged object).
- **Standards per kind** (Settings > Colours > "Show a row's parts"; choices: Tint + edges · Edges only · Tint only · See-through · Rest faded, + Selection for Structure only): Structure → Selection · paint / look groups, sorting rules, Find & sort results → Edges only · welds, decals → Edges only · joints, mechanisms, cylinders → Tint + edges · lead motions, animation steps → Tint + edges · hoses, drag chains, cables, drums, tracks, way covers → Tint + edges · cuts → Tint + edges · lifting (cranes, loads, lift points) → Tint + edges · visibility sets, vessel "stays still" → Tint + edges · single parts (labels, trails, bits, CNC tools, nozzles, person actions) → Tint + edges. Clash rows keep their red (a meaning colour).


**Done 3 Dec 2026** on branch `ccr-488c55f8-9mgm2n` (findings only; 0 GitHub runs – every push `[skip ci]`). Pick
page: `tasks/0476_page/index.html` (on the branch). Prototype and raw numbers: `tasks/0476/`
(`proto_show.py` = the overlay, `drive.py` = the real-app driver, `results/*.json`, `inventory.md`).

### In short

- **Today a click shows parts in only 3 of ~35 lists:** the Structure tree (it selects), clash rows (select + red +
  zoom) and joints / mechanisms (green overlay). Paint groups, welds, hoses, cables, cuts, cylinders, labels … do
  nothing on a click.
- **Recommended (★):** a click on any such row shows its parts as a **green picture over the view** – a tint plus the
  parts' sharp edges, drawn through covers so parts inside the machine show too – with a small label "<row name> · n
  parts · m hidden". **Not a selection**: the "Select …" buttons stay for that.
- It works the same in the **Client view** and on merged objects (0341); a lesson keeps its own look (rest faded +
  glow), so a user can tell a lesson's pointer from a click.
- **Big models:** on the 100k ship (4-core web machine, no graphics card) a 480-part group shows in 10 ms, the largest
  paint group (21,568 parts, 2.2 M triangles) in 0.4 s. Above ~6 M triangles it draws boxes (the 36,505-part
  accommodation block: 28 ms a redraw instead of 0.5 s and 827 MB).
- The edges cost the most to draw; above ~300k edge lines it shows the tint alone. Real graphics-card times come from a
  PC-check Heavy line on your PC.
- Blender cannot react to the mouse **hovering** over a list row, and Ctrl+click / double-click on a row are Blender's
  **rename**: one row at a time, zoom by a button.
- **Build:** 3 tasks – the shared "show these parts" piece; wiring every list to it; zoom buttons per panel (or folded
  into each lane's next task).

### Inventory

Full table with file:line for every list: `tasks/0476/inventory.md` (34 rows). The short form:

| Row (panel) | Parts from | A click today | Parts on a row |
| --- | --- | --- | --- |
| Structure tree (2) | `tree.row_objects` | **selects** (`tree.on_index_changed`, `tree.py:248`) | 1 … whole model (ship's accommodation 36,505) |
| Joints, mechanisms (4) | `joint_show.joint_parts` / `mechanism_parts` | **green overlay** + arrow (`joint_show`) | a few – thousands |
| Clash rows (6) | the two parts | **select + red + zoom + time** (`clash.show_row`) | 2 |
| Paint / look groups (3) | `logic.parts_in_group` (a pass over all parts: 45 ms Stress, 300 ms ship) | nothing; "Select its parts" button | crane 2–13 · Stress 1–3,408 · ship 1–21,568 |
| Welds (3) | `part_a`, `part_b` | nothing | 2 |
| Cuts (5) | `section.target_parts` | nothing | 1 … whole model |
| Cylinders, way covers, hoses / chains, cables, drums, tracks (4) | `cylinders.members`, `waycover.parts_of`, `flex.parts_of`, `paths.parts_of`, `tracks.parts_of` | nothing; some have a "Select" button | 1 – hundreds |
| Lead motions, animation steps (4, 6) | their joints' sets, `sequence.movers` | nothing | tens – thousands |
| Labels, trails, bits, CNC tools / pockets, nozzles, person actions (4, 6) | the one part | nothing (labels: "Select part") | 1 |
| Visibility sets, sorting rules, vessel "stays still", lifting loads | the set's / rule's / load's parts | nothing | 1 – thousands |
| Poses, saved scenes, paint schemes, render queue | the whole model | nothing | – (nothing to show) |
| Right-click "Zoom to it" (`context_menu.py`) | the part under the mouse | zooms, no selection; works in the Client view | 1 |

41 of the 42 list indexes are in `blender/props.py` (welds: `welds.py:217`); only tree, joints, mechanisms and clash
rows have an `update=`. There is no shared "row → parts" helper.

### The options, measured

**Machine:** the 4-core web machine, 16 GB, **no graphics card** (Blender draws in software, llvmpipe), real Blender
5.2.3 with the app, 2560 x 1440 window. The whole 3D-view redraw there is ~0.8 s (Stress) and ~2.8 s (ship) before
anything is shown, so "our draw" (the time inside our draw handler) is the useful number; on the owner's RTX 3090 all
GPU times are expected to be many times smaller – **an expectation, not measured**.
Models: Stress (`tools/make_test_stress.py`, 11,228 parts) and 0465's ship at 100k (98,933 parts, 101,782 objects,
imported at Normal). The ship's largest paint group has 21,568 parts (no 30–60k group exists there), so the 30–60k
case is the largest Structure row (accommodation block, 36,505 parts). Prototype rules from 0468 / 0469: objects held,
one merged batch per look, only the row's parts touched, nothing looked up by name at a redraw.

| Model · row | Look | Parts | Triangles / lines | Show | Our draw a redraw | Memory |
| --- | --- | --- | --- | --- | --- | --- |
| Stress · 1 part | any | 1 | 28 | 0–2 ms | 0.1–1.8 ms | 0 |
| Stress · Colour #DBAD1F | tint | 535 | 15,656 | 12 ms | 1.0 ms | 2 MB |
| | tint + edges | | + 25,672 lines | 73 ms | 46 ms | 4 MB |
| | boxes | | – | 11 ms | 0.8 ms | 0 |
| Stress · Fasteners galvanized | tint | 3,408 | 516,752 | 67 ms | 44 ms | 37 MB |
| | see-through | | | 60 ms | 52 ms | 38 MB |
| | tint + edges | | + 554,744 lines | 148 ms | **998 ms** | 32 MB |
| | rest faded | | | 166 ms | 57 ms | 124 MB |
| | boxes | | – | 69 ms | 3 ms | 0 |
| | selection | | – | 11 ms | +68 ms Blender's outline | 0 |
| Ship · Signal towers & lamps | tint | 480 | 66,560 | 10 ms | 3 ms | 3 MB |
| | tint + edges | | + 69,920 lines | 14 ms | 130 ms | 2 MB |
| Ship · Fasteners default | tint | 21,568 | 2,211,968 | 372 ms | 120 ms | 170 MB |
| | see-through | | | 435 ms | 226 ms | 89 MB |
| | tint + edges | | + 2,442,336 lines | 700 ms | **4.6 s** | 160 MB |
| | rest faded | | | 1.39 s | 253 ms | 197 MB |
| | boxes | | – | 446 ms | 21 ms | 7 MB |
| | selection | | – | 84 ms | redraw 2.9 → 3.9 s; deselecting ~4 s | 6 MB |
| Ship · accommodation (Structure) | tint | 36,505 | 10,797,102 | 1.5 s | 489 ms | 827 MB |
| | see-through | | | 1.2 s | 921 ms | 400 MB |
| | tint + edges | | + 6.2 M lines | 2.0 s | 11.2 s | 620 MB |
| | rest faded | | | 3.6 s | 1.04 s | 1.3 GB |
| | boxes (the fallback above 6 M triangles) | | – | 1.1 s | 28 ms | 197 MB |

Also measured: a part of a shown row moved (the batch made again at the next redraw): 891 ms (Stress) / 3.9 s (ship)
for that redraw, **including** the software redraw. Clearing a show: one redraw (0.13 / 0.22 s); clearing a
selection: 0.9 s / 3.8–4.3 s (Blender's outline pass again). Finding a group's parts today (`logic.parts_in_group`, a
pass over every part): 45 ms (Stress) / 300 ms (ship) **per click**; an index of every group made once: 35 / 237 ms –
made once per sorting, a click then costs nothing. The accommodation block's parts from the tree: 0.43 s.

**How each look reads** (pictures on the page, crane / mill / ship, 2560 px + 100 % crops):

- **Tint** (green at 45 %): clear on grey and blue; on orange it turns olive; **on green paint (RAL 6018) it nearly
  vanishes**. A hair of depth bias (2e-5) is needed, or the tint stripes against the part's own faces (z-fighting –
  `joint_show` likely has the same stripes today).
- **Tint + edges** ★: the parts' sharp CAD edges (> 30°, plus open borders) as a 2 px green line on a 4 px dark halo,
  drawn through other parts. Reads on any paint, green included, and shows parts inside the machine through covers.
- **See-through**: the hidden part of the row shown in a lighter green through covers. Good for "where inside", but
  busy on big rows; edges already show that.
- **Rest faded**: the clearest of all, but it is the **lesson's** look 3 – a user could not tell a click from a lesson.
- **Boxes**: thin green boxes per part; cheap at any size, but a box says little about a part's shape.
- **Selection**: Blender's orange outline – poor on orange parts, nothing in the Client view, whole objects only
  (a merged object's member cannot be selected), costly to make and to clear on the ship; and a selection made in code must tell the app's "a click selects a subassembly / group" handler to stay out (`handlers.ignore_next`, as `tree.select_objects` does) – the prototype forgot it once and the next row's picture still showed the last row selected, widened.
- **Pulse**: 0.6 s, the tint and edges brighten and settle, then steady (clips on the page). Catches the eye on a big
  model without blinking for ever.
- A true silhouette outline (the parts drawn into an off-screen mask, its border traced) **did not show** in Blender
  5.2.3: drawing after `GPUOffScreen.bind()` in a draw handler was written (pixel reads showed it) but never reached the
  screen, from POST_VIEW and POST_PIXEL alike. The edge lines replace it.

### Recommendation (★)

1. **A picture over the view, never a selection.** The rows' existing "Select …" buttons stay; a "Select these" in
   the label is not possible (a draw handler cannot hold a button).
2. **Look: tint + sharp edges, through covers, 0.6 s pulse then steady**, and a label at the top of the view:
   "<row name> · n parts · m hidden" (hidden parts are not drawn, only counted).
3. **Size rules:** edges up to ~300k line pieces (set from the owner's PC-check Heavy line; in software 25k lines cost
   46 ms), tint up to 6 M triangles, boxes above (the label then says "shown as boxes – too many to tint").
4. **Framing: never on a click.** A **Zoom** button next to each list (as Structure has); clash rows keep their own zoom.
   Double-click on a row is Blender's rename, so it cannot zoom.
5. **One row at a time.** Ctrl+click on a row is rename too; several rows at once would need a tick / eye per row –
   leave it until a user asks. Rows cannot react to hover (Blender's lists have no hover callback, only tooltips).
6. **When it ends:** another row, Esc over the 3D view, a click in the 3D view (any selection change), folding the
   panel, playing, a render starting, another project – as `joint_show.still_wanted` does today, plus Esc and render
   start. Clicking the **same** row again does nothing (Blender calls an update only when the value changes).
7. **Never in outputs:** a draw handler is drawn only in the 3D view on screen – F12, the queue, videos (Cycles /
   EEVEE final renders) and the web 3D export never see it (expected from Blender's design and joint_show's use since
   0290; **not measured in this study** – the build task adds a test). Pictures taken with `screen.screenshot_area`
   (`lifting_rig_out.py:367`) and the guide pictures would show it: clear the show before such a picture; the PC check
   clears it at its start (no stray draw time in its timings).
8. **Group members from an index made once per sorting**, not `logic.parts_in_group` per click (300 ms on the ship).

### One shared module

- **`blender/part_show.py`** (new, the drawing): `show(scene, objs, *, label, riders=(), source=(kind, name),
  members=None)`, `clear()`, `active()`. Holds the objects; one merged batch (tint), one line batch (edges, with the
  halo), boxes above the limit; mesh and edge caches per mesh; a merged object's member faces only (`fr_set` /
  `fr_face_sets`, 0341); the pulse timer; a `depsgraph_update_post` that marks the batch stale when a held part moved;
  `load_pre` and `render_init` clear; Esc in the "Frames" keymap with `head=True`. Draws nothing and costs nothing when
  no row is shown.
- **`core/part_show.py`** (new, no Blender): sharp edges from vertex / face arrays (NumPy), the size rules (which look
  at which size), the label text (`words.plural`), the pulse curve – pytest-tested.
- **`blender/part_rows.py`** (new): ONE table – list → its index property, how to get its parts (calls the existing
  `parts_of` / `members` helpers), its label – and one `clicked(kind)` that `update=` callbacks call. The group index
  (members of every group, made once per sorting) lives here or in `logic.py`.
- **`joint_show.py`** keeps the arrow, the riders in the lighter shade and the limits note; its drawing moves onto
  `part_show`.
- **Living beside the others:** a lesson pointing at parts wins (part_show clears when a lesson highlights); the
  magenta hover is a picker's and draws on top while it runs; Blender's selection outline stays as it is (the tint is
  drawn after it); clash rows keep their red (later they may use part_show with the warning colour).
- **Who owns it:** the Motion lane today (joint_show, 0290 / 0469); the module is new, so the first build task touches
  no running task's file.

### Colours the looks need (for 0477)

- **Highlight colour** (main; default Fresing Green #479B29): tint at 45 %, edges 2 px.
- **Its lighter shade** (default ~#9ED98C): riders, the hidden share in see-through.
- **Warning** (clash red stays red).
- **A dark halo** under the edges (Deep Charcoal #1A2027 at 55 %): this is what keeps the edges readable when the
  highlight colour is close to the paint (green on RAL 6018) – it must stay dark whatever colour the user picks.
- The **lesson colour** (`prefs.lesson_colour`) is also Fresing Green today: the looks differ (faded + glow vs tint +
  edges + label), so they can share the colour; 0477 may still want them different by default.

### Client view and Learning

- The Client view's lock refuses operators, not list clicks (an index update is no operator), so a click-show works
  there; the Zoom button goes into `lock.ALLOWED`. A selection would show nothing there – another reason for the
  overlay.
- A lesson points with rest faded + glow + its card; a click-show is tint + edges + the label at the top: two different
  looks. When a lesson starts pointing, the click-show clears.

### Open points

1. **No graphics card here:** every draw time above is software; the RTX 3090 numbers come from the build task's
   PC-check Heavy line (the size limits are set from them).
2. **The off-screen silhouette outline** never reached the screen in 5.2.3 from a Python draw handler (above);
   edges replace it.
3. **Merged objects (0341):** drawing only a member's faces is planned, not prototyped.
4. **Outputs:** "never in renders / videos / web 3D" is expected, not measured here – a test in the build task.
5. **`joint_show` z-fighting:** the prototype's tint striped without the depth bias; `joint_show` uses the same drawing
   and likely stripes too (not checked in the app).
6. **`update=` vs `bpy.msgbus`:** wiring through `update=` edits ~25 lines of `props.py` (a core file: a full run); a
   `msgbus` subscription per list would leave `props.py` alone but must be re-made at every load and is not tried.
7. The edge look in software costs ~1 s a redraw at 3,408 parts (Stress) – fine on a graphics card only if the PC check
   says so; else the tint alone above a lower limit.

### Proposed build tasks (by file set – no two share a file)

| Task | Files | Lane · running tasks it meets | After |
| --- | --- | --- | --- |
| **A. "Show these parts" piece** (Opus · High): part_show + core, joint_show on it, Esc, the label, size rules, member faces, the tests, a PC-check Full + Heavy line, a tour stop, guide section | new `blender/part_show.py`, `core/part_show.py`, `tests/test_part_show.py`, `tools/ui_test_part_show.py`; `blender/joint_show.py`; appends to `pccheck/checks.py`, `pccheck/heavy.py`, `tour.py`, `core/functions.py`, `tools/ci_real_app.py`, `tools/ci_check_pccheck.py`, guide | Motion lane; meets none of the running tasks (0475 owns `hover.py` / `core/boxes.py` – not touched) | the owner's picks; colour from `highlight.GREEN` until 0477's build |
| **B. Every list shows its parts on a click** (Opus · Medium): the row table, the group index, `update=` on the list indexes | new `blender/part_rows.py`; `blender/props.py` (index lines only), `blender/welds.py` (its index), `blender/logic.py` (group index) | Looks + Motion lanes; `props.py` is core – start when no running task edits it (check 0345, 0402, 0453, 0467 at brief time) | A |
| **C. Zoom buttons** (Sonnet · Medium): a Zoom next to each list that has none, into `lock.ALLOWED` | the `ui_*.py` of the lists (`ui.py`, `ui_motion.py`, `ui_welds.py`, `ui_section.py`, `ui_flex.py`, `ui_paths.py`, `ui_tracks.py`, `ui_spool.py`, `ui_waycover.py`, `ui_callouts.py` …), `lock.py` | many lanes – or fold one button into each lane's next task (0453 has `ui_welds` / `ui_section`, 0462 `ui_gcode`) | B |

Several rows at once (a tick per row) and clash rows on part_show: only if the owner picks them.

### How the work was done

- Subagents: 2 Explore agents (read-only) mapped the lists and draw handlers for the inventory; I checked their
  file:line claims (tree, clash, joints, groups, props indexes) against the code.
- Prototype in the real app (`tasks/0476/proto_show.py`, driven by `tasks/0476/drive.py` under xvfb at 2560 x 1440):
  six looks, the label, the pulse, the size fallback, the moved-part refresh.
- GitHub runs: 0 (findings only, every push `[skip ci]`). Nothing outside `tasks/` changed.
- **The ship:** 0465's invented 100k generator (`tasks/0476/ship_scene.py`, copied from 0465's branch as the brief
  says) builds its own invented cable-lay spread on the aft deck. The measurements ran on the whole model (numbers
  only); for the **pictures** the driver hides that sub-assembly and renames the root in memory (`drive.py`
  `hide=` / `rename_root=`), so no picture on the page shows it. Lead: say whether 0465's generator should lose the
  spread before it is used again.
- **Picture runs:** on the ship one software redraw takes 3–4 s, longer than a step's wait, so the first ship pictures
  caught the screen before it was drawn (the previous look still showing); `drive.py` now forces a full window draw
  (`wm.redraw_timer` `DRAW_WIN_SWAP`) before each grab and the ship pictures were taken again. The crane and mill draw
  within the wait. A hide done with `hide_set` alone came back at the next case on the ship; the driver uses the app's
  own `logic.set_hidden`.
