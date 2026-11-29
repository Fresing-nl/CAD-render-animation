# 0376 – Hoses and cables follow-ups (0243's open points)

**Who:** worker · **Status:** done (0.2.288) · **Branch:** `ccr-4d00665e-ncnjeu`
**Started by:** lead, 29 Nov 2026 (0243's open points; 0374 done) · **Model:** Opus · effort Medium
**Area:** Flex lane – `core/flex.py`, `core/flex_kinds.py`, `blender/flex.py`, `ops_flex.py`, `ui_flex.py`,
`cable_looks.py` (this wave yours; 0363 wires cable looks after you merged). **Not:** `core/workspaces.py` (0391),
`lock.py` (0388), the Paths files (`paths.py`, `ops_paths*.py` – 0374's catenary points stay for a later task).

## Why

0243 (report `tasks/0243-flex-kinds-colours-sizes.md`, Open points) left five small points on hoses, cables and drag
chains. 0374 is merged, so the lane is free.

## Rows

- **A – Client view:** the Hoses and Cables panels are not in its workspace. The Client view is look-only, so no edit
  panel is needed – check that hoses / cables still play, render and export right there, and that queue render and web
  export of 0243's new looks work (not tested in 0243): tests for both.
- **B – fill open chains:** cables / hoses drawn inside open and half-open drag chains (optional in 0243) – on by
  default, a tick to leave them out; look right at Normal and in the web export.
- **C – hose ID band:** a hydraulic hose's printed ID band near each end (0243 drew the sleeve as one tube's pattern) –
  as a look on the same tube, no second object.
- **D – CAD rope Ø vs MBR:** a CAD rope set to Wire rope takes the nearest standard Ø and may warn "bends tighter than
  its MBR" on small sheaves. Use the CAD rope's measured Ø when it is within the standard table's range; say in the
  warning which Ø and which sheave (D/d) it checked; no warning where the CAD sheave is the model's own design.
- **E – CAD chain links:** a chain of real CAD links has no type or size – read pitch and wire Ø from the links and show
  them (as for drawn chains); the links keep their shape.

## Done when

- [ ] Every row fixed or, if a row turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [ ] A test per row that fails before the fix and passes after; full suite passes (also on GitHub)
- [ ] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow the change (`since=` / `changed=`)
- [ ] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
      merged with the version claim, released (CLAUDE.md section 7)

**Running beside it (wave 29 Nov):** 0386 CI (tools only) · 0377 Start & windows (`welcome.py`, `editors.py`,
`ops_settings.py`, `__init__.py`) · **0387** Motion (`animation.py`, `ops_motion.py`, `states.py`, `ui_motion.py`,
`ui_video.py`, `ops_product_video.py`) · **0388** Client view (`quiet.py`, `lock.py`, `keys.py`, `core/keys.py`,
`context_menu.py`, `ui_settings.py` Keys tab only, `queue.py` only if row 14 needs it) · **0389** Left panel (`ui.py`
message rows, `ui_left.py`, `lead_motions.py`) · **0390** Import (`reimport.py`) · **0391** Workspaces
(`core/workspaces.py`, `workspaces.py`, `ops_workspace.py`, `ui_top.py`, `compat.py`, `core/compat.py`, `updates.py`,
one line of `tour.py`) · **0392** CNC (`ops_liquid.py`, `liquid.py`) · **0393** 3D page window (`ui_web3d.py`,
`ops_make.py`) · **0394** Projects (`project_lock.py`) · **0395** Size + Export mesh (`measure.py`, `core/measure.py`,
`ui_measure.py`, new `ops_export_mesh.py`, one File-menu line in `ui_topbar.py`) · **0376** Flex (`flex.py`,
`core/flex.py`, `core/flex_kinds.py`, `ops_flex.py`, `ui_flex.py`, `cable_looks.py`) · **0378** Clash (`core/clash.py`,
`blender/clash.py`) · **0382** 3D page light (`web3d_env.py`, `web3d.py`, `core/web3d.py`, `web/fr_page.js`) · **0357**
Settings (`ui_settings.py` except the Keys tab, `prefs.py`; `ops_settings.py` only after 0377 merged) · **0361** Assets
light (`world.py`, `surroundings.py` backgrounds; `web3d_env.py` only after 0382 merged) · **0363** Assets learning +
looks (`learning.py`, `ops_learning.py`, `marine_looks.py`, `toolmarks.py`, `weld_looks.py`, `chips.py`, `decals.py`;
`cable_looks.py` only after 0376 merged) · **0381a** after 0387 (`logic.py`, `pccheck/heavy.py`).
Shared files only additively, each in its own spot: `props.py`, `ui.py` (own panels / rows), `core/functions.py`,
`tour.py`, `pccheck/checks.py`, the guide. **`lock.py` belongs to 0388 this wave:** a task that needs a `lock.ALLOWED`
entry names it in its report and adds it after 0388 has merged (merge `main` first). Whoever merges second updates its
branch to `main`; one merge at a time via `tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 29 Nov 2026 (branch `ccr-4d00665e-ncnjeu`; the session's own branch name
instead of `task/0376-…` – its push rights cover only that branch and `main`)

**What changed** (row by row):
- **A – Client view, queue, web export.** Checked by tests: in the Client view hoses with 0243's looks follow a built
  animation frame by frame and render; a queue still job started in the Client view renders the hydraulic look with its
  ID band (the band's pixels red, the rubber beside it not). **Found and fixed:** the web export took every hose
  pattern (0243's printed line, braid, spiral sleeve) for the *power cable* look – the page would have drawn yellow
  rings on a hydraulic hose (`web3d_drawn.look_of` → `hose_pattern`). The page now shows these kinds in their look's
  plain colour; drawing the patterns on the page needs `web/fr_page.js` (0382's file this wave) – open point. The web
  3D model is not part of the Client view by design (its family is not in that workspace, `fresing.web3d_export` is
  not in `lock.ALLOWED`); no `lock.py` change was needed.
- **B – cables inside open chains.** `core/flex_chain.fill_layout` (one row of round cables ~70 % of the opening's
  height, two rows above 30 mm, up to 8 side by side, inside the link's opening – `opening()` uses `link_mesh`'s own
  numbers), drawn by the chain's node tree (`flex._fill`: a path through the pins plus the last link's far pin, normals
  along each link's pin axis, a grid of circles swept along it, marked and put in material slot 1 after the join);
  open, half-open and steel chains, not closed. New setting **Cables inside** (`fill_cables`, on for every new chain
  the app draws; older projects' chains keep their look until ticked). One material, group "Cables in drag chains".
  Flex node trees VERSION 3 → 4 (made again on load; same shapes when nothing is ticked).
- **C – hydraulic hose ID band.** New setting **ID band** (None / red / yellow / blue / green / white) for the
  hydraulic kind: `fr_hose_band` = [r, g, b, width] on the hose part, the hose tube stores its whole length
  (`fr_hose_len`), the HOSE look draws the band [w, 2 w) from each end (w = 1.2 × Ø, at least 20 mm,
  `core/flex_kinds.in_band`). Still one shared material per kind and colour. A look made by 0.2.182 … 0.2.286 gets
  the band's nodes when a band is picked.
- **D – CAD rope Ø vs MBR.** A wire rope read from CAD whose Ø lies in the table (6 … 64 mm) keeps it: size
  **As measured in the CAD file**, smallest bend 10 × Ø. The bend warning skips the sheaves the CAD model itself wraps
  the rope round while the MBR is the kind's rule (a size, not a typed number); a typed MBR, a drawn cable and sheaves
  reached only in the motion are checked, and the warning names the rope Ø and the sheave's D/d (`kinds.mbr_checked`,
  `mbr_words`; a 6-line hook in `paths._note` – the only change in `paths.py`).
- **E – CAD chain links.** The panel says what was read from the links – link length, width × height (the links'
  meshes put in their pin frames, `core/flex_chain.link_size`), bend radius – and the nearest standard size; the links
  keep their own shape. ("Wire Ø" in the brief: a drag chain's link has no wire; width × height is what was read.)
- Guide (ID band, Cables inside, CAD links, CAD rope), panel pictures `panel_4_flex.png`, `panel_4_flex_chain.png`;
  functions `flex.id_band`, `flex.chain_fill` (since), `flex.chain_types`, `paths.cable_kinds` (changed); tour set
  `flex_drawn` changed (the hydraulic hose has a red band; stop checks band and cables inside); PC-check line
  `motion.flex_kinds` checks both.

**Tested and measured** (4-core web machine, test models only):
- New `tests/test_flex_followups_0376.py`, 17 tests, one or more per row (A: Client view play, queue render with the
  band ~15 s, web export without power stripes; B: cables inside each type at both ends of X, within the opening, off
  by the tick, older chain unchanged; C: numbers, attribute, nodes, older look upgraded on pick; D: measured Ø, no
  warning on the model's own sheaves with a table size, warning with Ø and D/d for a typed MBR; E: 60 × 20 mm read
  from the test chain's links, nearest "Chain 25 x 50").
- Changed 0243 tests: `test_flex_kinds.py` (the rope now starts "as measured"), `test_cable_looks.py` (the hose look's
  band node and two more Attribute nodes), `test_flex.py` (a solid chain now has cables inside: counted both ways).
- Flex, paths, web-moving, model-update tests: 582 + the changed ones passed. Tour `flex_drawn`: builds, stops
  `flex_kinds` and `chain_types` pass; its clash test 0 rows. PC check `motion.flex_kinds` OK in 6 s. Tooltips: 0
  missing.

**Open points / follow-up tasks:**
- The web page draws no hose print, braid, sleeve wrap or ID band yet (plain colour of the look): `fr_page.js`
  (Web 3D lane, after 0382).
- The fill is one dark-grey material and one cable size per chain; mixed cable colours / sizes and hoses in the fill
  are not drawn.
- 0363 can now wire the cable looks (cable_looks.py is free).

**Owner's check:** Draw a drag chain and set its Type to Open: a row of dark cables shows inside and rolls with the
chain; untick "Cables inside" and it is empty. Give a hose Kind "Hydraulic hose" and ID band "Red": a red ring near
each fitting in a render.

**Runs:** 2 full runs – the `[full run]` (46270287043, green, 45.7 min) and the merge with version 0.2.288
(46280268197, green, 50.9 min; it ran full, not catch-up, because `main` brought shared files). The claim waited
~1.5 h behind task 0389.
