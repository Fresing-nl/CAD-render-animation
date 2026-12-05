# 0476a – Show a row's parts: one drawing piece for every list, its looks chosen per kind of list in Settings

**Who:** worker · **Status:** waits – after **0502** has merged (0502 waits for 0477a; both change `joint_show.py`,
`prefs.py`, `ui_settings.py`); then can start · **Branch:** `task/0476a-part-show`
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
