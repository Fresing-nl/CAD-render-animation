# 0378 – Clash small points (0204, 0229)

**Who:** worker · **Status:** done · **Branch:** `task/0378-clash-small-points`
**Started by:** lead, 29 Nov 2026 (0204's and 0229's open points; 0349 done and left the clash files unchanged) ·
**Model:** Opus · effort Medium
**Area:** Clash lane – `core/clash.py`, `blender/clash.py`, `ops_clash.py`, `ui_clash.py` and their tests. Keep 0327's
memory gains (measure peak memory and time on the stress model before / after).

## Rows

- **A (0204):** a rod's end deep in a long thin bore (a 31 m pendant bar) is read as inside the bar – the own-motion
  test leaves a cylinder's own barrel × rod pair to `measure`. Make the inside test right in long cavities.
- **B (0204):** with coarse frames (0.25 s per pose) nested telescope sections show 4 mm into each other between frames
  (each interpolated as its own screw motion). Check between frames along the joints' own motion (or sub-sample where
  parts slide in each other), so 0.25 s gives the same answer as 0.6 s. Test with the made crane at both.
- **C (0229):** static overlaps inside one rigid body are not reported. Report them once per pair as "touch / overlap
  in the model itself" (not a motion clash), with a way to hide the list; welded or bolted contact (touching faces,
  fasteners in holes) is not an overlap.

## Done when

- [x] Every row fixed or, if a row turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [x] A test per row that fails before the fix and passes after; full suite passes (also on GitHub)
- [x] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow the change (`since=` / `changed=`)
- [x] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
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

**Chat / date:** Claude Code on the web (worker), 29 Nov 2026. Released as **0.2.285**.

**What changed:**
- **A – rod deep in a long thin bore** (`blender/clash.py` `Mesh._inside`, `_contradicted`): the cause was a bar wall
  thinner than its facets' sag (CC-1600's pendant bar: 1.5 mm wall, 89 m long, meshed coarse): its outer facets cut
  through the bore, so a point in the bore found an outer facet nearest and read as inside. Now a point "straight below"
  its nearest face is asked by rays when a face nearly as near (+25 % + 1 mm) has it clearly above, and then always
  with all ten rays (8 must agree): on CC-750's 22 m jib pendant the two rays running most along the bar counted 3.
- **B – nested sections at coarse frames** (`_movers`, `_carriers`, `_place_between`, `_path_between`): the check now
  also reads the moving empties above the parts (a joint's motion empty, a cylinder's barrel / rod: anything with keys,
  drivers or constraints). Between two frames each body moves on its carrier – its place on the mover above it, that
  mover on the next … – each link a screw: a section slides straight out of the one around it while the boom luffs, a
  rod slides along its barrel. The bound "how far can it travel between the frames" is worked out link by link (proved
  against the sampled path in a test). Stale (hidden, unevaluated) empties fall back to the old world screw.
- **C – overlaps in the model itself** (`_model_rows`, `Check.model_rows`, kind `MODEL`): parts that stand still
  against each other are compared once at the first frame; deeper than the clash depth = one row in a fold
  **In the model itself** (count on its right; fold = hide). **Always** for a part held still while it turns (a roller
  drawn into the deck, a post through a roller – 0229's two examples); **all** standing pairs only with the new tick
  **Overlaps in the model itself** (default **off**: on CC-100 every pair gave 200+ rows – lattice lacing drawn into its
  chords, 1 mm fused joints – and 11 s on a 50 s check). Never: touching faces, fasteners (`fasteners.parse` names),
  tools, workpieces. At most 4,000 pairs, deepest boxes first; meshes made only for this pass are let go after their
  last pair (`_Meshes.drop`). `run.rows` keep their meaning (tour, PC check, crane set-up unchanged); the project keeps
  the rows after the clashes and a count `in_model`.
- UI (`ui_clash.py`): the tick under "Closer than", two lists (clashes / near misses; in the model itself) as a mixin,
  a row's detail text. Guide section `#clash-model` + picture; function `animation.clash_model`; PC-check line
  `animation.clash_model` (MIN_LINES_FULL 170); tour stop `clash` checks no overlap is listed (set re-recorded).
- Tests: the crane helper `lifting_rig.clash_rows` no longer leaves a cylinder's own barrel × rod out (the 12
  built-in cranes and the made ones now check them); `test_clash.py`'s old-rule control switches the new look off too.

**Tested and measured** (4-core web machine, Linux, Blender 5.2.3 as a module unless named):
- `tests/test_clash_small_points.py` (10 tests, 70 s): A synthetic coarse thin bar – old 45 mm false depth, new 0,
  control 20 mm through the wall found; B a luffing boom with two nested slides keyed over 2 / 3 / 30 frames – old rows,
  new none, a real 3 mm rise still found, the chain and the half-way place exact, the bound ≥ the walked path; the made
  AT crane (0204's maker) at 0.25 s and 0.6 s a pose – no row; C held roller 5 mm in the deck and post through a
  roller listed (roller 5.0 mm), block 4 mm only when ticked, plate on the deck and an ISO 4017 bolt never, counts kept.
  The new tests failed on the old code (A, B ×3, C ×2).
- Before / after on the built-in cranes' own poses: AT-100 at 0.25 s 16 telescope rows (2–6 mm) + 4 luff barrel × rod
  rows → 0; CC-1600 rebuilt with the old full-length pendant bore: 20+ rows up to 83 mm → 0; CC-750 / CC-1600 jib
  pendants 4.2 mm at a few frames → 0. All 12 built-ins clean with barrel × rod included (12.5 min).
- **Stress model** (11,228 parts, 10 s animation, saved project, peak RSS sampled every 50 ms; the old code from
  `main` in a worktree, run one after the other): old 59.4 s, peak +644 MB; new 67.3 s, peak +631 MB; the same 42
  rows word for word, 251 frames + 594 moments between (540 before: the chain's bound is looser), model pass 1.3 s,
  1 overlap in the model itself (a held part). 0327's memory gains hold; ~13 % slower (the crane tests ran alongside).
- Clash tests (core, clash, turning, rim, faster, tag, windows) pass; PC-check lines `animation.clash`,
  `animation.clash_model` OK; tour stop clash, functions, guide, places tests; real app `--only clash` 21/21;
  tooltip report clean; precheck clean.
- GitHub: 3 runs with code. [full run] 1 red (a PC-check line stamped with a later version than the branch – test_pccheck refuses that), [full run] 2 green (46211655648, 51 min); after the claim, merge of main + 0.2.285 green (full mode, 39 min). Release from main.

**Open points / follow-up tasks:**
- `blender/setup_crane.py` `clash_problems` (Lifting lane) still leaves a cylinder's own pairs out (`cylinder_pairs`):
  it can drop that now.
- The test mill draws its spindle 32 mm into the spindle housing (and the servo motors 4 mm into table / column): with
  the always-on check of turning parts the mill tour project lists SPINDLE × SPINDLE HOUSING in "In the model itself".
  A test-model fix for the CNC lane if the owner wants that list empty.
- Between frames is ~10 % slower on cranes and the stress model (a looser bound through long chains); a tighter bound
  per chain is possible.

**Owner's check:** after the update, open a crane project (or the test tour's mill set), 6 Animation > Clash check >
Check for clashes: the result is as before; the fold **In the model itself** lists parts drawn into each other that
turn in place. Tick **Overlaps in the model itself** and check again to see all standing overlaps too.

**Subagents:** none (one area, sequential).
