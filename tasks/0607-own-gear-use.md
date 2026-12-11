# 0607 – Own lifting gear O3: use it in a plan

**Who:** worker · **Status:** running · **Branch:** `claude/beautiful-meitner-ipqw4z` (web session)
**Started by:** lead, 11 Dec 2026 (study 0505 picks 10 Dec 21:46; O1 = 0605 (0.2.455), O2 = 0606 (0.2.466) merged)
**Model:** Opus · effort Medium
**Area:** `blender/lifting_rig.py`, `core/lifting_set.py` (the lookup only), `core/lifting_gear.py` (additive: a lifting
tool offered as rigging), `blender/ui_lifting.py` (the own-gear card block `_draw_own_gear` and the Spreader row only),
`blender/ops_own_gear.py` (one new operator), `blender/gear_window.py` (the card's "newer" line only), new
`tests/test_own_gear_use.py`; the visible bits (below).

## Goal

Lifting gear made with **Make lifting gear** (a spreader beam, lifting frame, yoke or special tool) is used like the
built-in gear: picked for a load or as a node in a gear set, hung on the hook **with its own model** (not boxes), checked
with its own WLL per position, per point and its top sling angle limit – and its card says when a newer one is in the
library, with one button to use it. A project never changes by itself.

## Background

- **The owner's picks (0505, 10 Dec 21:46):** `1 both · 2 proposed · 3 use-once · 4 four · 5 model-or-plate` + his note
  (WLL per hole position, a top sling angle limit for adjustable spreaders, the real hole size for the shackle fit –
  0608). Table in `tasks/0505-study-own-lifting-gear.md`; O3's row: "`blender/lifting_rig.py` + `core/lifting_set.py`
  lookup (project → library → built-ins), draw the item's own mesh on the hook instead of boxes; 'newer in your
  library – Use the new one' on its card".
- **The core's calls:** `tasks/0605/OWN-GEAR-API.md` (on `main`) – read sections 3–5 first:
  `LO.use_checks(item, position=None, top_angles=None, load=None, shares=None)` (red `no_position`, `no_wll`,
  `over_wll`, `over_point_wll`, `sling_angle`), `LG.gear_of(item)` with `g.tool`, `g.positions`, `g.top_wll` /
  `g.bottom_wll`, `g.top_bore` …, `LG.own_limits(g, position)`, `LO.read_copy`, `LO.project_ref` / `LO.is_project_ref`
  ("project:<name>"), `LO.newer_in_library(copy, library_data)`, `LO.origin(item)`, `item.up`.
- **What the app does today (grepped 11 Dec, `main` at 0.2.467):**
  - `lifting_rig._draw` (~line 905–940) draws a spreader / frame as **boxes** from its padeyes (`_box`), never its model.
  - `core/lifting_set.default_lookup(ref)` knows only the built-ins and 0479's catalogue: a node `ref` to a saved item
    or a `project:<name>` copy gives "'…' is not in the library: pick the item again." (found in 0505).
  - `lifting_rig.gear(path)` = `GR.find(path, lifting.library())` – the user's library, no project copies.
  - `LG.KINDS` is unchanged, so `LG.is_rigging` does not offer a `lifting_tool` (yoke / special) – 0605 left that to
    this task on purpose.
  - The project copies: `scene.fresing.lifting.own_gear` (`FROwnGear`: `data` = `LO.project_copy` JSON, `mesh` = the
    model in the item's own frame, `revision`) – 0606. A library item's model is the `.glb` beside it
    (`core/lifting_own_model`).
  - The card: `ui_lifting._draw_own_gear` lists the kept gear with Edit… and ✕.
- **No new saved field** (0505: `props.py` additions only in O2). The position in use is a key `position` on the
  spreader node of a gear set (the set's text); a load that uses the plain Spreader field uses the item's own
  `rigging.position`, and its row says which (change it with Edit…).

## Do

1. **One lookup, three sources:** `core/lifting_set` gets `chain_lookup(*lookups)` (first answer wins); the app builds
   **project copies → the user's library → built-ins** (`blender/lifting_rig.lookup(scene)`; a `project:<name>` ref
   reads `LO.read_copy(g.data)`), and every place that works out a set's numbers in a plan passes it (grep
   `numbers(` / `GN.graph` callers – 21 call sites on 11 Dec; the ones outside a plan may keep the default). A ref
   that is in none: today's words.
2. **Offered as rigging:** `LG.is_rigging` / `gear_choices("spreader")` include `lifting_tool` items with
   `rigging.tool`; the Spreader row and the gear strip list **"In this project"** first (the project copies), then the
   library, then the built-ins. An older app's file stays readable (0605 section 4).
3. **Drawn with its own model:** `_draw` puts the item's mesh (the project copy's `mesh`, or the library item's `.glb`
   loaded once and cached per file + revision) at `spreader_rest` × the item's frame (`LO.origin`, `item.up`), with the
   rigging's look; an item without a model keeps today's boxes. It rides with the hook as the boxes do. Look at it on
   the hframe, the yoke and the beam (`tests/data/test_gear_*.step`) – the padeyes under the hook's legs within 1 cm.
4. **Checked with its own numbers:** `check_hang` adds `LO.use_checks` with the position in use, the top legs' angles
   to the plumb and **the real share per bottom point from the hang** (`shares=`); its red rows stop Hang on the hook
   like the other red checks; the plan sheet shows the position, its WLL and the sling-angle limit.
5. **"A newer one is in your library":** on the project copy's card (`_draw_own_gear`) and on its node card in the gear
   window – `LO.newer_in_library`'s sentence + **Use the new one** (`fresing.own_gear_use_newer`: replaces the copy and
   its mesh, `revision` + 1, one undo step, refused in the Client view). Never by itself, never at load.
6. **Visible:** the guide's own-gear section gets "Use it in a plan" (pictures: a yoke on the hook – 2560 px wide +
   a 100 % crop); the function entry `changed=`; a PC-check line `lifting.own_gear_use` (the yoke hung on a test load,
   its checks, the draw time) – in `pccheck/lines/<area>.py` if 0585d1 has merged, else `pccheck/checks.py`; the
   function entry in `core/functions/lifting.py` if 0585d2 has merged, else `core/functions.py`; tooltips.
7. An **Owner's check** in the report (his PC, click by click): his own spreader from 0606's check, Use once, pick it
   for a load, Hang on the hook – does the model hang right, do the checks read right.

## Done when

- [ ] A set node with a `project:` ref and one with a library path give their numbers (tests that failed before)
- [ ] The hframe, yoke and beam hang with their own model; the padeyes under the legs within 1 cm (test)
- [ ] `use_checks` rows in Rigging and on the plan sheet, with real shares (a test where an off-centre load overloads
      one bottom point's own WLL and nothing else)
- [ ] Use the new one: one Ctrl+Z puts the old copy back; an old project without own gear opens unchanged
- [ ] Guide, function entry, PC-check line, tooltips; green on GitHub; merged with a version (CLAUDE.md 7; the claim
      with `python3 tools/ci_status.py --claim --when-free`)

## Not in this task

0608 (the importer's hole radius); a yoke's hole picked over the CoG of load + yoke (G4); tools that turn the load
(after tandem); the company's own sling colours / sizes (row 0657); slings round a part (0604a–f – **0604b, c, e wait for
this task**: `core/lifting_set.py`, `gear_window.py`, `lifting_rig.py` are yours until you merge; keep your changes
there to what this brief names). **Running beside it:** 0604a (new `blender/lifting_wrap.py`, `props.py`, one line in
`blender/lifting.py` – stay out of those), 0637 / 0627b (`props.py`), 0620b–d, 0585d1 / d2, 0647, 0653 – no shared file.

---

## Report (filled in by the chat that did the task)
