# 0594 – Study: an automated cell end to end – a robot loads a CNC mill, conveyors bring and take the parts, a PLC holds it together (findings only)

**Who:** worker · **Status:** waits – after **0592**'s report is on `main` (then can start) · **Branch:** the session's
**Started by:** lead, 10 Dec 2026 (owner 10 Dec: "with the research tasks done to robot arm and PLC code … we will soon
be able to do factory simulation, custom systems and machines and fully automatic CNC milling system simulation";
box 18:4x: start after 0592's report) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0594-study-automated-cell.md`, `tasks/0594/`,
`tasks/0594_page/` and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim,
no app code on `main`.
**Not:** building it into the app; **the Fresing 400 or any mill of its size class** (owner 12 / 20 Nov – an invented
mill only, e.g. from `tools/make_test_atc.py`); any customer or company model, name or program; copying code from any
project; real virtual commissioning (sensors / signals back to a PLC – 0589 pick 5's ★ says read-only).
**Running beside it (10 Dec 18:4x):** **0583d** (`claude/tender-newton-i1m65m` – `tests.yml`, `tools/ci_status.py`,
`ci_real_app.py`, `ci_check_pccheck.py`, `ci_layout*`, `ci_pccheck_lines.py`, `pccheck/checks.py`, `core/functions.py`,
some `tools/ui_test_*.py`) · **0548** (gear files, `core/functions.py`, `pccheck/checks.py`, `ci_check_pccheck.py`,
`ci_real_app.py`, `ui_test_gear_nodes.py` – waits for the owner's OK on pictures) · **0578** (`surroundings.py`,
`fields.json` – waits for the owner's OK on pictures) · **0525** (Settings: `prefs.py`, `ui_settings.py`) · studies 0592 /
0594 and the prep branches (`tasks/` only on `main`). Whoever merges second merges `main` first.

## Goal

Studies 0589 (PLC), 0590 (automatic joints), 0591 (robot arms) and 0592 (conveyors) each move **one** kind of machine.
The owner's aim is a whole cell: a raw block arrives on a conveyor, a robot loads it into a mill, the vise closes, the
G-code cuts it (with the app's real material removal), the robot takes it out and puts it on the outfeed – and the next
block is already waiting. This study finds **the glue** those four studies leave open and says what it costs, so the
owner can pick the order of the whole "Automation" line in one go.

## What exists (read only what you need)

- The four reports: `tasks/0589-…`, `0590-…`, `0591-…`, `0592-…` – each one's "Proposed tasks" and "For the lead".
- **Machining:** `core/machining.py` (task 0027: exact booleans per straight segment, tiles, checkpoints – scrubbing back
  works), `core/gcode.py`, `core/cnc_run.py`, `blender/machining.py`, `blender/toolpath.py`, tool changes (G43 after M6,
  0461), `tools/make_test_atc.py`; the 3D page's stock (`core/web3d_stock.py`, 0575).
- **Several machines on one timeline:** `core/lead_motions.py` – `Sequence` (one master slider over several machines'
  lead motions) and `Event` / `state_at` / `crossed` (task 0573, for multi-crane lifts); the animation steps
  (`animation.py`, `BLOCK_KINDS`); parts carried by a tool (the tool-copy pattern, task 0040).

## Do

1. **The glue, one design:**
   - **Hand-offs:** machines that wait for each other (the robot waits for "door open", the mill for "vise closed", the
     infeed stops until the robot has the part). Events vs. signals vs. a small cell program; how it sits on
     `Sequence` / `Event`; what a step in the timeline looks like for the user.
   - **The workpiece's identity:** one part that is raw stock on the infeed, cut in the mill, carried by the gripper,
     set down on the outfeed – one object or a chain of keyed copies; how 0591's gripper, 0592's products and 0027's
     cut mesh hand it to each other; several parts in the cell at once (part n is cut while n+1 waits).
   - **One cell clock** with several programs at once (KRL, G-code, a PLC trace from 0589 C1, conveyor flow): who
     drives time, how an estimated robot time and a G-code time line up, the "real cycle time" stretch (0591 pick 3).
2. **Prototype (branch only):** an invented cell – infeed belt, a 6-axis robot (0591's invented test robot), an invented
   3-axis mill with a vise and a door, outfeed belt – **two parts** through it, the second waiting while the first is
   cut; real material removal; baked keys; numbers (bake time, frames per second while playing, memory) and a short
   clip + 2560 px stills (+ a 100 % crop of the cut part on the outfeed).
3. **Which of 0589–0592's proposed tasks the cell needs, in what order,** plus the new glue tasks – cut as study 0585
   says (an API piece first, then pieces with their own files; Wave 0 rules). One table: task · files · model · size ·
   after. Mark what can start now and what waits for the automation company's answers.
4. **Where it stops, honestly:** "looks right" for sales, manuals and sign-off – not virtual commissioning; what a user
   would wrongly expect (cycle times, collisions between machines, sensors) and how the app says so.
5. **Report:** In short (plain words for the owner), what exists, the glue designs compared on one table, the prototype
   with numbers and pictures, proposed tasks, **Choices for the owner** (≤ 5, a ★ each) as a pick page
   `tasks/0594_page/index.html` (one offline file, like 0589's, with a Copy bar), "For the lead" (shared files: what
   touches `props.py` / `animation.py` / `lead_motions.py` / `machining.py`; saved fields → `fields.json` kinds, all
   additive after the baseline).

## Done when

- [ ] report + pick page as above; prototype numbers measured (machine named); pictures at 2560 px
- [ ] TASKS.md: this row "done – findings" (or "waits for the owner's picks"); pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
