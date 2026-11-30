# 0458 – Study: a lifting-equipment builder (shackles, chains, master links, hoists) and manual hoists

**Who:** worker · **Status:** open – can start · **Branch:** `task/0458-study-lifting-gear-builder`
**Started by:** lead, 30 Nov 2026 (owner's request 12:20) · **Model:** Opus · effort High
**Area:** none in the app – findings, design, prototypes on the branch, a pick page. Pushes to `main` touch only
`tasks/0458-study-lifting-gear-builder.md`, `tasks/0458/`, `tasks/0458_page/` and `TASKS.md`, each with `[skip ci]`.
Prototypes (scripts, a test `.blend`, renders) stay on the branch.
**Not:** any file under `fresing_render/` on `main`; the Fresing 400 or a test model of its size class; the private
vessel's equipment; any one maker's catalogue copied (sizes are invented, in public catalogue ranges, as 0232 did).

## Why – the owner's words (30 Nov)

"For the lifting workspace I also want manual hoists and all kinds of lifting equipment, like shackles that can be
placed manually and easily by choosing a few points. Have a lifting equipment set-up, a separate window where a user
creates one lifting equipment array and is able to save it for reuse or a single time – say a user needs 4 shackles
going up with four chains merging into one. The user should be able to make this and have it be parametric and have it
snap into place on lifting points. The manual hoist can be placed in an assembly and can lift another assembly to it."

## What exists (read first)

- **0232 Rigging** (`blender/lifting_rig.py`, `blender/ops_lifting_rig.py`, `core/lifting_gear.py`,
  `core/lifting_hang.py`): lift points clicked (hover picker – a click in a padeye's hole puts the point on the hole's
  axis) or found by name; gear = a sling set (chain / wire / round, 1–4 legs, master link mass), a shackle, a spreader
  beam / frame, from built-in samples or the user's files in the library folder "Lifting equipment"
  (`core/lifting_library.py`); **Hang on the hook** solves the rest pose under the active **crane's** hook; checks
  C2–C4 (leg angle and force). Its brief: `tasks/0232-lifting-l5-rigging-falls.md`.
- **0203 "Set up a crane"** (`blender/setup_crane.py`, `ops_setup_crane.py`): the app's pattern for a set-up window with
  steps and a Check step – the new window should feel the same.
- **0180** the Lifting plans study (`tasks/0180-lifting-plans-study.md`): equipment classes incl. hoists and rigging,
  checks with formulas; **0211** demo "Lifting site" (a hoist beside the crane).
- Lift path, clearance and plans: 0348, 0412 (running), 0424 (waits) – the builder must fit into their checks.

## Do

1. **Catalogue (A):** which items and in what order – shackles (bow / D, screw / safety pin), master links and quad
   assemblies, chain grade 8 / 10, wire rope and round / web slings, hooks (self-locking, clevis / eye), eye bolts and
   swivel lift points, beam and plate clamps, beam trolleys, spreader / frame (exist), **manual chain hoist, lever hoist**,
   electric chain hoist. Per item: the parameters a user sets, the size classes (invented, public ranges), what it adds to
   the checks. Propose a first set (★) and a later set.
2. **The builder window (B):** one window where a user builds one arrangement as a tree from the top (hook / master
   link → legs → end fittings → lift points), e.g. 4 shackles → 4 chain legs → one master link; parametric (leg count,
   length, material, size / WLL, shortening clutches, angles); a live 3D preview; checks (leg angle limits and the WLL
   factor by angle as the public standards for chain and wire slings give them; mixed WLLs; the weakest item named);
   **Save to the library** (reuse) or **Use once** (kept in this project only). Extend `core/lifting_gear`'s file
   format rather than a new one; say how an old sling-set file reads. Draw 2–3 layouts as clickable mock-ups.
3. **Placing by a few points (C):** the user picks the load's lift points (or the app finds them), the arrangement
   snaps: shackle pins on the padeye holes' axes and turned with the hole, legs to the master link, unequal leg lengths
   solved or warned (which leg is slack); the hook / master link over the centre of gravity. Edge cases: 2, 3, 4 points;
   points at different heights; a spreader in between; a point the shackle does not fit (pin vs hole, plate thickness).
4. **Manual hoist (D):** a hoist placed **in an assembly** – hung from a lift point / beam clamp / trolley of assembly
   A – whose hook carries rigging down to assembly B and lifts B up to A. How it fits the app: today Hang on the hook
   needs a crane; propose a "hook provider" (crane or hoist) so `lifting_hang` and the lift path work for both; the
   hoist's chain length as a joint (Move joint steps, animations, the 3D page); the slack chain drawn; checks (hoist WLL,
   the support point's WLL, side pull); two hoists in tandem – now or later. Prototype the hoist hanging and lifting on
   the branch (a short render or GIF).
5. **Looks and speed (E):** the app's own objects (no STEP needed); chain links as instances (0381b), detail levels for
   big scenes; finishes (galvanised, grade-8 colours, painted hoists) from the looks the app already has; how it shows
   on the 3D page.
6. **Saved data and old projects (F):** what a project stores (choices only, geometry rebuilt – CLAUDE.md section 6);
   whether the build tasks belong before or after the baseline (0416 (b); the owner allowed lifting work after it).
7. **Build tasks (G):** split into tasks per file set with model · effort, checked against running and waiting tasks
   (0412, 0424, 0425, 0444–0454 – `git branch -r`, TASKS.md); the Lifting lane order after 0412 → 0424.
8. **Pick page:** `tasks/0458_page/index.html` + `img/` – every choice with **Pick if / Leave empty if / Why ★**,
   pictures from the prototypes, clickable mock-ups of the window. The lead publishes it.

## Done when

- [ ] Report below with: In short · catalogue (first / later set) · window design · placing rules · hoist design ·
      looks / speed · saved data · build tasks with files and order · Open points
- [ ] Prototypes on the branch (named in the report), the pick page in `tasks/0458_page/` on `main` with `[skip ci]`
- [ ] TASKS.md row "done – study, page waits for the owner's picks"

**Running beside it:** the Lifting lane's 0412 (running) and 0424 (waits); 0425 (built-in cranes); code tasks 0340,
0444 and the night wave; user tests 0455–0457. This study changes no app files.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:** nothing in the app.

**Tested and measured:**

**Runs:** none – every push touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Open points:**
