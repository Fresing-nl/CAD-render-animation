# 0476a – Show a row's parts: one drawing piece for every list, its looks chosen per kind of list in Settings

**Who:** worker · **Status:** running (6 Dec 2026, branch `ccr-babb36bf-y4yq3b`) · **Branch:** `ccr-babb36bf-y4yq3b`
**Started by:** lead, 4 Dec 2026 17:2x (study 0476; the owner's picks 17:13–17:20 in the lead chat) · **Model:** Opus ·
effort High
**Area:** new `core/part_show.py` (no Blender), new `blender/part_show.py`, new `tests/test_part_show.py`, new
`tools/ui_test_part_show.py`; `blender/joint_show.py` (its tint onto `part_show`), `blender/prefs.py` (additive),
`blender/ui_settings.py` (a part "Show a row's parts" in the Colours tab), `blender/settings_store.py` only if new keys
need it; appends to `pccheck/checks.py`, `pccheck/heavy.py`, `blender/tour.py`, `core/functions.py`,
`tools/ci_real_app.py`, `tools/ci_check_pccheck.py`, `docs/USER-GUIDE.md`.
**Not:** the lists' index lines in `props.py`, `welds.py`, `tree.py` and the group index (task **0476b** wires every list
to this piece), the lists' `ui_*.py` and the zoom (task **0476c**), `blender/highlight.py` (the lesson's looks – only
listen: a lesson pointing at parts clears a show), `hover.py` (the picker's magenta draws on top while it runs),
`clash.py` (clash rows keep their red), the joint **arrow** and its label (0502's), Blender's selection outline.

## Owner's picks (4 Dec 2026 17:20 – study 0476's page plus his own changes)

`0476 pick: click picture · look per kind (Settings > Colours, standards as the table) · appear pulse · big simpler ·
zoom button · rows one · away next-action · note: edges fainter behind (as 0502) · above the edge limit tint + boxes, not
tint alone · Structure tree keeps selecting`

A click on a list row shows that row's parts as **a picture over the 3D view, never a selection**, in the **look the
user chose for that kind of list** (Settings > Colours > "Show a row's parts"). His standards:

| Kind (one setting each) | Its lists (wired by 0476b) | Standard |
| --- | --- | --- |
| Structure | 2 Structure tree | **Selection** (today's; this choice exists only here) – the picture (Tint + edges) where a selection cannot show: the Client view (and a member row of a merged object, should the tree ever list members – today it lists the merged object as one part) |
| Paint & look groups | 3 Looks: groups, sorting rules, Find & sort results | **Edges only** |
| Welds & decals | 3 Looks: welds, decals | **Edges only** |
| Joints & mechanisms | 4 Motion: joints, mechanisms, cylinders | **Tint + edges** (riders in the lighter shade, as today) |
| Lead motions & steps | lead motions (+ their rows), 6 Animation steps | **Tint + edges** |
| Cables, hoses & chains | hoses / drag chains, cables (+ contacts, riders), drums (+ followers), tracks (+ wheels), way covers (+ sections) | **Tint + edges** |
| Cuts | 5 Scene: cuts | **Tint + edges** |
| Lifting | cranes, loads, lift points | **Tint + edges** |
| Visibility | visibility sets, vessel "stays still" + thrusters | **Tint + edges** |
| Single parts | labels + picture cards, trails, milling bits, CNC tools + pockets, nozzles, person actions | **Tint + edges** |

Not a kind: clash rows (their red is a meaning colour), measurements, and lists that stand for the whole model (poses,
saved scenes, paint schemes, render queue, animations) – nothing to show.

**The looks** (every kind offers all five; ★ standards above):

- **Tint + edges** – the parts tinted (highlight colour at 45 %, through 0477a's `tint_draw`: no stripes) and their
  sharp CAD edges (> 30°, plus open borders) as a 2 px line in the highlight colour on a 4 px dark halo (Deep Charcoal
  #1A2027 at 55 % – stays dark whatever colour the user picks), drawn through covers, **fainter behind**: full strength
  where nothing is in front, about a third where a part is in front (two passes, as 0502's arrows: depth test GREATER
  faint, LESS_EQUAL full – mind `depth_mask`).
- **Edges only** (new – the owner 17:13: a tint over a paint group changes the colour you are judging) – the same edges
  and halo, fainter behind, **no tint: the paint's own pixels stay exactly as they render**; the pulse brightens the
  edges. It may stay on while the user changes that group's colour (a colour change is no selection change).
- **Tint only** – the tint, no edges (today's joint look).
- **See-through** – the tint, plus the hidden share of the row in the lighter shade through covers.
- **Rest faded** – everything else under a grey sheet, the row's parts drawn on top (as the prototype: **never a pass
  over the other parts**). It looks like a lesson pointing at a part: the Settings part says so in one grey line.

**Size rules (★ "simpler looks as the row grows", with his change):**

| Look chosen | Up to the edge limit | Above it, up to the triangle limit | Above the triangle limit |
| --- | --- | --- | --- |
| Tint + edges | tint + edges | **tint + boxes** (never tint alone: on 21,568 bolts a tint alone shows nothing from afar) | boxes |
| Edges only | edges | boxes (never a tint) | boxes |
| Tint only / See-through / Rest faded | as chosen | as chosen | boxes |

Start values: edge limit ~300,000 line pieces, triangle limit 6 M (study: software drawing, no graphics card); keep
them as named constants in `core/part_show.py` – the lead sets them from the owner's Heavy line on his RTX 3090.
When a look was simplified, the label says so ("… · shown as boxes – too many to draw quickly").

**The rest (all ★):** a **0.6 s pulse, then steady** – skipped when one redraw of this show is slow (measure the first
draw; pick the threshold, ~100 ms, and say why), else it stutters; a **label** at the top of the view "<row name> ·
n parts · m hidden" (hidden parts counted, not drawn); **one row at a time**; it **ends** at another row, Esc over the 3D
view, a click in the 3D view (any selection change), folding the panel, playing, a render starting, another project, a
lesson pointing at parts – turning or zooming the view keeps it; **never in outputs** (F12, the queue, videos, the web
3D page); the zoom is a separate icon (0476c), never on a click.

## Why

Today only 3 of ~35 lists show their parts on a click, each its own way (study 0476: the Structure tree selects, clash
rows select + red, joints / mechanisms tint). The owner (3 Dec): "when a user presses something in the menu like a
paint group or joint … the selected group or parts are highlighted" – one way, the same everywhere, on a 300-part
machine and on the 100k ship. This task builds the one piece every list will use, and moves the joint display onto it.

## Read first

`tasks/0476-study-show-in-model.md` (the report: "The options, measured", "Recommendation", "One shared module", "Open
points"), `tasks/0476/inventory.md` (every list, file:line as of 0.2.333 – grep again), the prototype on branch
**`ccr-488c55f8-9mgm2n`** `tasks/0476/proto_show.py` (`_shader` ~57, `merged` ~132, `_sharp_edges` ~162, `edges` ~203,
`boxes` ~218, `show` ~238, `_moved` ~336, `_draw` ~396, `_edges` ~478, `_faded` ~502, `_draw_text` ~525 – ideas and
numbers, not code to copy as is), `blender/joint_show.py` (whole, as 0477a and 0502 left it: `_hold`, `_held`, `_fill`,
`_draw_main`, `still_wanted`, `NAME_SCANS` – 0469's speed rules), `blender/tint_draw.py` + `core/colours.py` (0477a: the
highlight colour and its `rider` shade), `blender/merged.py` (the docstring: a merged object's members, `fr_set`,
`fr_face_sets`), `tasks/0477a-app-highlight-colours.md` and `tasks/0502-joint-arrows.md` (what changed just before you).

## Do

1. **`core/part_show.py`** (no Blender, pytest): the `KINDS` table (key, name, the lists' words for the tooltip,
   standard look), `LOOKS`, the size rules (look chosen + edge / triangle counts → what is drawn, simplified or not),
   sharp edges from vertex / face arrays (NumPy), the label text (`words.plural`), the pulse curve, `EDGE_LIMIT` /
   `TRI_LIMIT`.
2. **`blender/part_show.py`:** `show(scene, objs, *, kind, label, riders=(), source=(kind, name), members=None)`,
   `clear()`, `active()`; the look read from the user's setting for `kind` at show time. Objects held (no lookups by
   name at a redraw), one merged batch per look, mesh and edge caches per mesh (copies share a mesh), **a merged
   object's member: only its faces** (the member's face set – planned in the study, not prototyped: do it and test it);
   a `depsgraph_update_post` that marks the batch stale when a held part moved; `load_pre` and render start clear; Esc
   in the "Frames" keymap with `head=True`; the label in a POST_PIXEL handler added and removed with the show. **Draws
   nothing and costs nothing when no row is shown.** The "when it ends" rules of `joint_show.still_wanted` move here as
   the general rule (+ Esc, render start, a lesson pointing: `highlight.point` with parts → clear – listen, don't edit
   `highlight.py`; if no hook exists, say in the report what you used).
3. **`joint_show.py`:** the moved parts' tint and the riders draw through `part_show` with kind "joints" (so the
   owner's Joints setting applies to them); 0502's arrow, its label and the limits note stay in `joint_show`. Joints
   and mechanisms keep their own click callbacks (`props._joint_clicked`, `_mechanism_clicked`).
4. **Settings > Colours > "Show a row's parts"** (next to 0502's "Joint arrows"): one drop-down per kind, each with a
   tooltip naming its lists; Selection only in Structure's; the grey line beside Rest faded; **Reset to standard**.
   `prefs.py` additive; stored per user, never in a project; a set-up file's `settings` may carry them like the colours
   (0477a step 5). The Structure setting is read by 0476b's `tree.py` change – give it a function, e.g.
   `part_show.look_for("structure")`.
5. **Speed (owner 1 Dec: an action touches only the parts it affects):** no pass over every part or object on a show or
   a redraw (a counter guard as `NAME_SCANS`); measure per look on the test crane, Stress (`tools/make_test_stress.py`)
   and 0465's ship at 100k (generator on branch `claude/study-whole-ship-cad-hwl39x`): show time, our draw per redraw,
   memory – one table in the report, next to the study's.
6. **Tests:** pure Python (kinds and standards, size rules incl. "tint + boxes, never tint alone", edges, label,
   pulse); real app (a test hook shows a group's parts – the list wiring is 0476b's): each look on the test crane's
   "Welded frames & structures" group differs from no-show only on the row's parts; **Edges only keeps the paint true**
   (inside the parts' faces, more than 4 px from an edge, the pixels within ΔE 2 of no-show); on the green crane (RAL
   6018) the edges' pixels read; the mill's guides under the way covers show, fainter where covered; Esc, a selection
   change, a render start and opening a project clear it; **a Cycles F12 picture and a video frame without it** (the
   study's open point 4); the Client view; a merged member shows only its faces; the fallbacks and their label text; the
   joint display still passes 0477a's "whole part tinted" pixel test.
7. **Pictures for the owner's OK before you claim** (2560 px wide + 100 % crops, one contact sheet in `tasks/0476a/`,
   named in the report): each of the five looks on the orange crane group, Tint + edges and Edges only on the green
   crane, the mill's guides (fainter behind), a joint (tint + edges + 0502's arrow), the 100k ship's fasteners (tint +
   boxes) and the accommodation block (boxes), the Settings part. Push them and say **"WAITING FOR YOU: pictures"**.
8. PC-check Full line `view.part_show` (each look draws on the crane, the label text, Esc clears) and a Heavy line
   `heavy.part_show` (Stress's biggest group: show time and one redraw per look – the owner's run sets the limits); raise
   `MIN_LINES_FULL` (one more if another task raised it meanwhile); the joint display's tour stop `changed=` +
   `tour_versions.py --record`; functions `view.part_show` + `settings.part_show`; guide: a section "A list row shows
   its parts" (what each look is, the size rules, the Settings part) with pictures.

## Done when

- [ ] the five looks and the size rules work; the owner's standards per kind; Reset to standard; the joint display
      draws through `part_show`
- [ ] the owner's OK on the pictures (his reply in the report)
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (4 Motion > Joints: click the boom joint –
      tint + edges, the edges fainter behind the column, the label at the top; Esc clears it; Settings > Colours > Show
      a row's parts: Joints → Rest faded, click again; Reset to standard)
- [ ] TASKS.md: this row done; 0476b's row "can start" if 0498 has merged

**Running beside it:** the lead writes this block when the task can start (after 0502).

## Report (filled in by the chat that did the task)

**State:** done – released in **0.2.404** (7 Dec 2026). The owner's OK on the pictures: "Pictures OK" (7 Dec 14:xx, through the lead).

**What changed**
- `core/part_show.py` (no Blender): `KINDS` (10 kinds, their lists' words, the owner's standards: Structure =
  Selection, groups and welds = Edges only, the rest = Tint + edges), `LOOKS`, `plan()` = the size rules (more than
  `EDGE_LIMIT` 300,000 edge pieces → tint + boxes, Edges only → boxes; more than `TRI_LIMIT` 6 M triangles → boxes in
  every look; never tint alone instead of edges), sharp edges from the mesh arrays (NumPy), the label text, the 0.6 s
  pulse.
- `blender/part_show.py`: `show(scene, objs, kind=, label=, riders=, source=, frame=, members=)`, `clear()`,
  `active()`, `look_for(kind)` (for 0476b's Structure). Objects held, one merged batch per look, mesh / edge caches per
  mesh, a merged object's member draws only its own faces. Arrays in the joint's frame (a joint's own motion moves
  nothing to rebuild) or in world space. The `depsgraph_update_post` handler only sets a flag; the next draw compares
  a signature (visibility + places relative to the frame) and makes the arrays again only when it changed. The hidden
  count is kept from that signature: the label costs no pass over the parts.
  Ends on Esc ("Frames" keymap, `head=True`, poll False with nothing shown), a selection change, the list's panel
  folded, playing, a render start (`render_init`), another project (`load_pre`), a lesson that points at parts (read
  from `highlight._S` at the draw – `highlight.py` not changed). Nothing is drawn or run with no row shown.
- `joint_show.py`: the moved parts and riders draw through `part_show` with kind "joints"; the arrow, its label and the
  limits note stay. One name map for both (`part_show.name_map`).
- Settings > Colours > **Show a row's parts** (`ui_settings.draw_part_show`, `prefs.py` additive, in the set-up file's
  settings like the colours), Reset to standard. Lock: `fresing.part_show_clear` allowed in the Client view.
- PC check: Full `view.part_show`, Heavy `heavy.part_show`, Stress `stress.part_show`; `MIN_LINES_FULL` 215,
  `MIN_LINES_HEAVY` 25. Functions `view.part_show`, `settings.part_show`. Guide: "A list row shows its parts" with
  `view_part_show_looks.png` and `settings_part_show.png`; the Colours picture now ends at a section line (the page is
  longer than the window: `ui_test_settings.py` scrolls for the second picture).
- Tests: `tests/test_part_show.py` (pure Python); real app `tools/ui_test_part_show.py` (38 checks: each look only on
  the row's parts, Edges only keeps the paint within ΔE 2, the green crane's edges read (median ΔE ≥ 10), the mill's
  guides fainter under the covers (median change 139 vs 179 free), Esc / selection / render / opening a project end it,
  Cycles and EEVEE pictures identical with and without it, the Client view, the fallbacks' labels, the joint).
  `ui_test_colours.py`: the joint's tint-only checks set Joints to Tint (Tint + edges shows the edges through the column
  on purpose).

**Measured** (real app, `tasks/0476a/measure_big.py`, 4-core web machine, **software drawing – no graphics card**: a
whole window draw with nothing shown takes 0.6 s / 1.4 s / 4.8 s on these three models here; on the owner's RTX 3090
both columns will be far smaller). Show = the click until the arrays are made; our draw = the time inside
`part_show`'s draw per redraw; arrays = their memory.

| Model · row | Look | Show | Our draw | Arrays | Note |
| --- | --- | --- | --- | --- | --- |
| Crane (26 objects) · Fasteners black, 4 parts | all five | 1–5 ms | 1.3–9.1 ms | < 1 MB | |
| Stress (11,542) · Fasteners galvanized, 3,408 parts, 0.52 M tris | Tint | 163 ms | 100 ms | 19 MB | |
| | Tint + edges | 453 ms | 255 ms | 20 MB | edges as boxes (555 k edge pieces) |
| | Edges only | 203 ms | 182 ms | 1 MB | boxes |
| | See-through | 209 ms | 137 ms | 19 MB | |
| | Rest faded | 391 ms | 83 ms | 56 MB | |
| 100k ship (99,101) · Fasteners default, 21,568 parts, 2.2 M tris | Tint | 1.46 s | 349 ms | 80 MB | |
| | Tint + edges | 2.23 s | 1,221 ms | 86 MB | edges as boxes (2.4 M edge pieces) |
| | Edges only | 2.11 s | 995 ms | 6 MB | boxes |
| | See-through | 1.02 s | 572 ms | 80 MB | |
| | Rest faded | 1.59 s | 419 ms | 239 MB | |
| 100k ship · ACCOMMODATION BLOCK, 36,505 parts, 10.8 M tris | each look | 1.8–2.1 s | 1.59–1.69 s | 11 MB | boxes (> 6 M tris), filling the 2560 px view |

A part of the row moved (not by its joint): the arrays are made again – 1 ms crane, 314 ms Stress, 1.9–2.4 s ship.
Without a graphics card (bpy module, PC-check line `stress.part_show`, Stress): click 138–361 ms per look, per redraw
0.44–0.55 ms (the label and the check; no drawing there), peak 1,081 MB. PC check Full `view.part_show`: slowest show
4 ms. The ship: 0465's generator, run here **without the spread** (the private equipment left out, the generator
patched only in a scratch copy, nothing of it committed) – 96,520 placed parts, 31,154 fasteners.

**Pictures** (`tasks/0476a/`, contact sheet `contact_sheet.png`): `view_*.png` (2560 px window) and `crop_*.png`
(100 %): crane nothing / Tint + edges / Edges only / Tint / See-through / Rest faded; green crane (RAL 6018) Tint +
edges and Edges only; the mill's Y guides under the covers; the boom joint with its arrow; the 100k ship's fasteners
(tint + boxes) and accommodation block (boxes); `settings_part_show.png`. The two thin dark lines at the top of the
window pictures are in the "nothing shown" picture too: the empty view's own, not the show.

**Runs (6):** lane 1 red (4 fixes: a `since=` ahead of the version, the Esc operator on the Client-view allow
list, a GPU interface name read as a saved field, the guide picture over 250 kB); lane 2 and lane 3 red only on
`ui_test_xviews.py`'s "one click on a wheel picks its sub-assembly" (current ''): only in the lane job that ran it right
after the colours test, only on this branch; it passed locally alone and in that order, and after the merge of main
(0480d / f / i) 3 of 3 times after the colours test and in both full runs – not changed here. `[full run]` after merging
main (130 commits) red on two things: `test_idprops` (`out["nor"] = np.…` on a plain dict in `part_show.arrays`, read as
an ID property – my lane runs never picked that test; now `out.update(...)`) and the PC check's `web3d.export` (the
headless browser gave no answer in 90 s; 3 of 3 OK here in real Blender right after `view.part_show`, the known browser
clock flake of CLAUDE.md section 8). After the claim (0.2.404) + merge of main + that fix: a full run (code changed)
green, run 47838255322. Then two more merges of main that brought only task files; `main` fast-forwarded to it
(6de8f32d), its docs run published the release (run 47846882910: publish, the Windows update check, offered).
Settled at the merges: `MIN_LINES_FULL` 224 (main's 223 + this task's), `MIN_LINES_HEAVY` 26, `partshow` in the
motion group beside `customer`, `anim_bars`, `layline`.

**Open points:** Rest faded keeps world-space corners with normals and colours (3 x Tint's memory: 239 MB on 21,568
fasteners); a part moved by hand rebuilds the whole row's arrays; `lifting_rig_out.picture` uses
`screen.screenshot_area` and would show a row's picture if one is up (not this task's file). Subagents: none.

**Owner's check:** 4 Motion > Joints: click the boom joint – the boom tinted with its edges, the edges fainter behind
the column, the label "Boom · …" at the top of the view; Esc clears it. Fresing > Settings… > Colours > Show a row's
parts: Joints → Rest faded, click the joint again (the rest under a grey veil); Reset to standard.
