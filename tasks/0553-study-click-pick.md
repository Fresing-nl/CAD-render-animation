# 0553 – Study: what one click in the 3D view picks – levels of sub-assemblies, never the part behind (findings + pick page)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0553-study-click-pick`
**Started by:** lead, 6 Dec 2026 23:5x (owner 4 Dec 20:35: "not currently happy with how it works now" – the 0480 X1
pick kept for now, an app-wide improvement later, a study first after 0480c; 0480c merged 0.2.380) · **Model:** Opus ·
effort High
**Area:** none in the app – findings, prototypes and a pick page. Pushes touch only `tasks/0553-study-click-pick.md`,
`tasks/0553/` (prototype scripts, measurements, pictures), `tasks/0553_page/` and `TASKS.md`, each `[skip ci]`.
**Not:** changing the app (the build tasks come after the owner's picks); the private repositories.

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
