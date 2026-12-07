# 0553 – Study: what one click in the 3D view picks – levels of sub-assemblies, never the part behind (findings + pick page)

**Who:** worker · **Status:** done – findings, 7 Dec (pick page `tasks/0553_page/index.html`; **picked 7 Dec 15:37 – all ★** → 0553a–d) · **Branch:** `claude/cad-render-task-0553-un1ni5`
**Started by:** lead, 6 Dec 2026 23:5x (owner 4 Dec 20:35: "not currently happy with how it works now" – the 0480 X1
pick kept for now, an app-wide improvement later, a study first after 0480c; 0480c merged 0.2.380) · **Model:** Opus ·
effort High
**Area:** none in the app – findings, prototypes and a pick page. Pushes touch only `tasks/0553-study-click-pick.md`,
`tasks/0553/` (prototype scripts, measurements, pictures), `tasks/0553_page/` and `TASKS.md`, each `[skip ci]`.
**Not:** changing the app (the build tasks come after the owner's picks); the private repositories.

## Owner's picks on the study page (7 Dec 2026 15:37) – read this first

Pasted line: `0553 pick: q1=row, q2=deeper, q3=pgupdn, q4=yes, q5=altlist, q6=under, q7=user, q8=goes` – **every pick ★**. Page:
https://claude.ai/artifact/2EersCaXLeShiKEndNKAR1 (private to the owner – this table is what you read).

| # | Asked | Pick | In words | Task |
| --- | --- | --- | --- | --- |
| q1 | What a plain click picks | row ★ | the level chosen in a row in the 3D view's header – Part · Sub · 1 · 2 · 3 · Top (A); starts at 1 = today's sub-assembly | 0553b (row), 0553a (rule) |
| q2 | A click again on the same spot | deeper ★ | one level deeper each time, down to the part, then back to the start level (B) – never a part behind | 0553a |
| q3 | Keys for up / down | pgupdn ★ | Page Up / Page Down: one level up / down from what is selected (the row follows) – see the keys note below | 0553b |
| q4 | The breadcrumb in the header | yes ★ | Model › Deck › Room › Cabinet › Door, each name a button | 0553b |
| q5 | A part behind, on purpose | altlist ★ | Alt+click opens a small list: the levels and the parts behind, with their names (C) | 0553c |
| q6 | Which part a click lands on | under ★ | the part under the pointer – the app's own ray, the same as the hover highlight | 0553a |
| q7 | Where the level choice is kept | user ★ | with the user: every project, also after a restart (a project on a client's PC uses the client's) | 0553b |
| q8 | 2 Structure's "Click selects" row | goes ★ | the header row takes over; 2 Structure follows what is picked | 0553b |

**Keys note (lead chat, 7 Dec 15:3x):** the owner was on a small keyboard without Page Up / Page Down. Offered `[` /
`]` (Blender's own select parent / child) or both pairs, he **kept Page Up / Page Down**. So: the two keys are Fresing's
own keys in Settings > Keys (`core/keys.OWN`, task 0295) – a user can give them other keys there; the tooltip and the
guide say "Fn + ↑ / ↓ on many compact and laptop keyboards". Do not swap them for `[` / `]` without asking him.

**Lead's notes for the briefs:** the 0553a–d rows (T1–T4) are in TASKS.md; brief them after 0556 merges (same files).
T3's list leaves out the per-row "N below" counts or counts once per tree. The 100k ship misses the 50 ms aim (ray
129–190 ms) – 0553a profiles `hover.pick`, 0553d makes big selections cheap.

## The owner's words (6 Dec 2026 23:5x, in the lead chat – read them as the brief's centre)

> "Selecting a part selects the single part or a whole assembly, and not the subassemblies in between and such. And when
> trying to select a specific part, first it picks the entire assembly and the second click is the part, but often it
> selects a part behind the one I'm trying to click. Maybe have something to easily select the level of parts to select
> next to the normal select option or so?"

So: (1) **no levels in between** – only the part or the top-level sub-assembly; (2) **the second click often lands on a
part behind** the one under the mouse (likely Blender's own click cycling: a click at the same spot selects the next
object in depth – check); (3) his idea: **an easy level choice beside the normal select**.

## Today (lead's check on `main` 0.2.389 – re-check)

- `props.py` ~l. 5523 `pick_mode` "Click selects": **Subassembly** (default) / Part; shown in `ui.py` ~l. 522.
- `blender/handlers.py`: the message bus expands the selection **after** Blender's own click; the clicked part stays
  the active object; operators that set the active object call `ignore_next(ob)`.
- `blender/logic.py` ~l. 373 `subassembly_for_pick(ob, tree)`: walks the CAD chain and returns **the child of the top
  level** on it ("Inventor-like component priority") – so a deep part always gives its top-level sub-assembly.
- `blender/context_menu.py` (right-click: makes the part under the mouse the selected one; a short Fresing menu; a
  Blender user who chose right-click select keeps Blender's), `ops_flex.py` ("what was clicked"), `hover.py` (the axis
  pickers' magenta), 0480c's window keeps "the pick rule in one call" (find it in `blender/xviews.py` / `ops_xviews.py`),
  0341's import option "One object per sub-assembly" (level 1 = 9 objects, level 2 = 181 on the stress model), the
  Structure tree (2 Structure) selects by row.
- 0468's open point 1: a click selects its top-level sub-assembly (usability) – part of this study.

## Do

1. **Inventory every place a click picks** (3D view left click, Shift / Ctrl click, double click, right-click, the
   Structure tree, the Exploded views window, the pickers 0088 / 0089, lifting points, cable route clicks, measure,
   Client view) – what it picks today, in a table, with the file and function.
2. **Reproduce the owner's three points** on the crane, the stress model and a 100k-ship module, in the real app under
   xvfb: is "the part behind" Blender's click cycling (`view3d.select` with the same mouse position), the message-bus
   expansion, or the pick after an expansion? Pictures of each case (2560 px + 100 % crops).
3. **How others do it** (sources at the end, quoted with dates): Inventor (selection priority Component / Part /
   Feature, Select Other), SolidWorks (Select Other, assembly levels), Fusion (selection priority, select through),
   Navisworks (Selection Resolution: First Object / Last Object / Geometry …), Solid Edge or Creo if useful, Blender's own
   (click cycling, Alt+click menu).
4. **Prototypes in the real app (scripts in `tasks/0553/`, never in `fresing_render/`)**, at least:
   - **A – a level choice beside the select** (the owner's idea): Part · Sub-assembly · Level 1 / 2 / 3 … · Top, in the
     header or the 3D view's corner, + keys (e.g. a scroll or a key to go one level up / down from the current pick);
   - **B – drill down at the same spot:** each click at the same place goes one level deeper (top → … → part), never to
     the part behind; a click elsewhere starts again;
   - **C – "Select other" under the mouse:** a small list of the chain (part → parent → … → top) and, separately, the
     parts behind, to pick from;
   - **D – a key + click for "parent of what is selected"** (Inventor-like), with a breadcrumb of the chain in the
     header showing where you are.
   Measure each on the 100k ship (a click's time; ≤ 50 ms after Blender's own select is the aim).
5. **Recommendation** + build tasks by file set (`handlers.py`, `logic.py`, `context_menu.py`, `ui.py` / header,
   `props.py` (a stored per-user choice? or per project? – say which and why), the tree, the Exploded views window) with
   model · effort and the running tasks that hold those files.
6. **A pick page** `tasks/0553_page/index.html`: the choices with pictures (click-to-zoom), a clickable mock-up of A–D,
   an explanation per choice, **radios with ★ on your recommendation and a Copy bar** (`0553 pick: …`), fixed light
   colours (`:root{color-scheme:light}`), checked at 1280 and 390 px.

## Done when

- [ ] inventory, the three points reproduced and explained, other tools' ways, prototypes A–D measured
- [ ] recommendation + build tasks by file set; the pick page with radios + Copy bar
- [ ] TASKS.md: this row "done – findings (pick page …)"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**7 Dec 2026 · worker (Claude Code on the web, 4 cores, no graphics card, real Blender 5.2.3 under xvfb, app `main`
0.2.389).** Pick page: `tasks/0553_page/index.html` (pictures, a clickable sketch of A–D, the questions, Copy bar).
Scripts, numbers and notes: `tasks/0553/` (`inventory.md`, `others.md`, `probe_clicks.py` + `run_probe.sh` = the
click measurements, `proto_pick.py` + `run_proto.sh` = the prototypes, `show_rows.py`, `results/` = every measured row as JSON). Models: the test crane
(`test_crane_a.step`, 20 parts), the stress topside (11,228 parts, 6 levels) and 0465's invented 100k ship (98,940
parts, 101,782 objects) – all invented.

### 1. Inventory (`tasks/0553/inventory.md`, 28 rows)
- The left click in the view is **Blender's own `view3d.select`** (the app adds no key to it); the app then widens it
  in `handlers._on_active_changed` (message bus on the active object + a depsgraph trigger that compares
  `(active, selected)`).
- **One rule, five callers:** `logic.subassembly_for_pick` → always the child of the (effective) top on the chain =
  level 1, whatever the depth. Asked by `handlers.py:148`, `context_menu.target_of` (right-click, Client view H, and
  through it Exploded views, Measure's size, the tour), `ops_motion.py:77`, `panel_cache.py:85`. A level choice changes
  them all in one place.
- No level helper exists (`logic.Tree` = parent → children by name); `ui_xviews.levels` is the only chain list. Rays
  differ: the right-click ray (`ops_motion._raycast`) does not look through welds and has no box index; `hover.cast`
  does both.
- The ~20 pickers (axes, pins, lift points, cables, measure, labels, decals …) use `hover.pick` and are not touched by
  the level question.

### 2. The owner's three points – reproduced and explained
| Model | Parts | "Subassembly" click selects | App's widening | Repeat click, mouse still | First click = part under the pointer |
|---|---:|---|---:|---|---|
| Crane | 20 | trolley's sub-assembly, 4 | 0.1–0.5 ms | 12 of 12 another part (6 behind, 2 beside, 4 back to front) | 12 of 12 |
| Stress topside | 11,228 | a whole deck: 3,699 / 556 | 43–156 ms (median 52) | 8 of 8 another part (2 behind, 6 beside) | 2 of 8 |
| 100k ship | 98,940 | the accommodation block, 38,119 | 504–1,764 ms (median 571) | 8 of 8 another part (all beside) | 2 of 8 |

1. **No levels in between** = the rule above (level 1 always). A cabinet 5 levels deep → the Mezzanine deck (3,699
   objects); a ceiling panel in a ship's cabin → the whole accommodation block (38,119 objects, 0.5–1.8 s).
2. **"The part behind"** = **Blender's click cycling** (`view3d_select.cc` `mouse_select_eval_buffer`: mouse not moved
   + X-ray off → the next object by depth after the active one). 28 of 28 repeat clicks took another part. On dense
   models Blender's pick is also **not the part under the pixel**: it takes the nearest object inside a box of a few
   pixels round the pointer – 6 of 8 first clicks on the topside and the ship took a part beside it (a wall panel, a
   panel clip, a hanger bolt).
3. **"First the assembly, then the part"** = an accident of point 2 + the app's trigger: when Blender's next click
   lands on the part that is already active (the mouse moved a little, cycling came round), the key `(active,
   selected)` does not change, the handler does not run, and the part stays alone (crane: 1 of 1 such click; the
   handler ran 0 times).
- Pictures (2560 px + 100 % crops, red ring = the pointer) on the page, section 1. Under xvfb the app's widening
  waits for the next scene update; the probe forces one before reading (on a PC the window's redraw does that).

### 3. Other tools (`tasks/0553/others.md`, quotes + addresses)
Four common patterns: a **level switch** (Inventor Component / Part priority, Fusion Body / Component, Navisworks
Selection Resolution); **click again = one level deeper** (Navisworks Shift+click, wraps to the top); a **"select
other" list** under the pointer, front to back (Inventor Ctrl+A, SolidWorks, Fusion press-and-hold with Depth +
Parents tabs, Solid Edge QuickPick, Creo, Blender Alt+click); **up the tree** (SolidWorks breadcrumbs + Select
Subassembly, Fusion's Parents tab). Blender's "again = the object behind" is the odd one out. Vendor help sites were
outside the session's network: their quotes are the search engine's excerpts (marked so).

### 4. Prototypes (`tasks/0553/proto_pick.py`, registered at run time – nothing in `fresing_render/`)
All four take the **front part under the pixel with the app's own ray** (`hover.pick`) instead of Blender's pick, and
select a level of its chain with the clicked part active (`handlers.ignore_next`).
- **A** – a row *Pick: Part · Sub · 1 · 2 · 3 · Top* in the 3D view's header + Page Up / Page Down one level up / down,
  a breadcrumb of the chain at the header's right (the picked level green, each crumb clickable).
- **B** – a click on the same part (within 4 px) goes one level deeper, past the part back to level 1.
- **C** – Alt+click: a list of the chain (with "N below") and the parts behind, front to back.
- **D** – Ctrl+click: the parent of what is picked, with the same breadcrumb.

| Measured (ms, after the click) | Crane | Stress topside | 100k ship |
|---|---:|---:|---:|
| The app's ray: the front part under the pointer | 0.6–1.1 | 15–33 | 129–190 |
| A · click, Part … level 4 (1–86 / 6–97 objects) | 1.4–1.6 | 22–79 | 159–346 |
| A · click, level 1 (4 / 3,699 / 38,119 objects) | 1.3–1.4 | 32 | 330 |
| A · click, Top (whole model) | 2.4 | 52 | 551 |
| A · Page Up / Page Down (no ray) | 1.3–1.6 | 13–16 | 59–68 |
| B · click again = one level deeper | 1.3–2.5 | 21–78 | 172–792 * |
| C · Alt+click, the list opens | 3.9 | 134 | 1,109 |
| C · a row picked | 0.6–0.7 | 7–15 | 30–95 |
| D · Ctrl+click = the parent | 1.1–2.3 | 23–95 * | 177–520 |
| Today: the app's widening after Blender's click (level 1) | 0.1–0.5 | 43–156 | 504–1,764 |

\* the first click of a run includes making the part tree once (0.4–0.5 s on the ship, 70 ms on the topside).

- **Selecting many objects one by one is fast; Blender's own "select children" is not:** on the topside the same
  level 1 / 2 / top selection took 7.6 / 17.6 / 53 ms object by object, and 2.0 / 4.6 / 14.6 s with
  `object.select_grouped(CHILDREN_RECURSIVE)` (same objects); on the ship one level-2 node (4,758 objects): 21 ms
  against 104 s. Build with the loop.
- **The 50 ms aim:** met on the crane and the topside (13–79 ms; Top 52), **not on the 100k ship**: there the app's ray
  alone is 129–190 ms and a level-1 / Top selection adds 100–300 ms. Still faster than today's widening (0.5–1.8 s), but
  T1 has to profile `hover.pick` on the ship (not done here) and T4 has to make big selections cheap. The C list's
  "N below" counts cost 1.1 s on the ship: count once per tree, or leave the counts out.
- Blender's own redraw of the selection comes on top of these numbers (not measurable here: software drawing).

### 5. Recommendation (★ on the page)
**A's level row + B's "again = deeper" + Page Up / Down + D's breadcrumb, C on Alt+click; the click takes the part
under the pixel (the app's ray), never Blender's cycling.** Default level 1 (= today), so nothing changes until the
owner picks another level. 2 Structure's "Click selects: Subassembly / Part" goes (the row replaces it).
**Stored per user** (one small file in Blender's config folder, as `fresing_layout.json`): a way of working with the
mouse, the same in every project, and it must survive a restart – an extension's own preferences do not with the app
template (CLAUDE.md section 8, task 0278). Not per project: a project stores the user's work, not how they like to
click; a customer opening the project keeps their own.

### 6. Build tasks (after the owner's picks)
| Task | Files | Model · effort | Running tasks on those files (7 Dec) |
|---|---|---|---|
| **T1 – the pick rule and the app's own click**: `logic.chain_of(ob)` / `node_at(ob, level)` (one tree walk, cached with `logic.cached_tree`), `subassembly_for_pick(ob, tree, level=)` for all five callers; a click operator on LEFTMOUSE in the app's keymap (the front part by `hover.pick`, same spot = one deeper), `handlers.py` widening from the level, Client view keys (`lock.APP_KEYS`), `context_menu.target_of`, Exploded views' `current` | `logic.py`, `handlers.py`, new `blender/pick.py` + `ops_pick.py`, `context_menu.py`, `lock.py` (keys), `xviews.py` / `ops_xviews.py` (one call), `panel_cache.py`, `ops_motion.py`; tests + a real-app click test | Opus · High | 0350c (`handlers.py`, one call – tiny), 0476a + 0551e (`lock.py`), 0480f / 0480i (`xviews.py`, `ui_xviews.py`) – start T1 after 0480f / 0480i merge or touch xviews last |
| **T2 – the level row, the breadcrumb, Page Up / Down, the per-user store**: header row in the 3D view (also the Client view), breadcrumb, keys, a `fresing_pick.json` (or a key in `fresing_layout.json`), 2 Structure's row out (`props.pick_mode` kept as a dead field until the baseline rules say otherwise), function entry, guide, tour stop, PC-check line, lesson step if a lesson uses the click | `quiet.py` / `ui_header`-area (the 3D header draw), `ui.py` (2 Structure row), `props.py` (only if a field stays), `core/functions.py`, `tour.py`, `pccheck/checks.py`, guide | Sonnet · Medium (Opus if the header is crowded) | 0545 (`quiet.py`, `lock.py`), 0508 (`ui.py`) |
| **T3 – Alt+click "Pick from list"** (chain + behind, hover highlights the row's parts with 0476a's drawing piece) | new `ops_pick.py` part, `hover.py` (the "behind" walk) | Sonnet · Medium | 0476a (`hover.py`, the drawing piece – after it) |
| **T4 – big levels fast** (38,119 objects = 0.5–1.8 s today): select by a kept member list per node, the redraw of a big selection on the owner's PC measured | `handlers.py`, `logic.py` / `tree_maps.py` | Opus · Medium | as T1; 0552 measures clicks on the big models (findings only) – read its numbers first |

T1 → T2 → T3 in that order (T2 needs T1's helpers; T3 needs both). T4 can go with T1.

### Deviations, open points
- Software drawing under xvfb: Blender's own pick and the redraw are slower here than on a graphics card; the app's
  Python (widening, ray, selection) is about the same on the owner's PC. The first-click misses (6 of 8) come from
  Blender's pick box, not from the speed.
- The probe forces a scene update before it reads (the app's widening waits for one under xvfb).
- Vendor pages read as search excerpts (no network to their sites); Onshape not verified.
- Not prototyped: a hover preview of the level that a click would pick (a natural part of T2/T3 with 0476a's drawing).

### Subagents
- **Explore** (read-only): mapped every click path in `fresing_render/blender/` → the inventory; I checked the rows against
  the code on `main` 0.2.389 before writing `inventory.md`.
- **general-purpose** (web): searched the other tools' help → `others.md` (its quotes are search excerpts, marked
  so); Blender's cycling I read in the source myself.
- No subagent wrote code; probes, prototypes, page and report are mine.

### Runs
No GitHub run (findings only, every push `[skip ci]`).
