# 0667 – Independent review: the lifting, motion and cable-lay merges 0.2.390 – 0.2.523 (findings only)

**Who:** worker · **Status:** done – findings (14 Dec) · **Branch:** `task/0667-review-lifting-motion-390-523`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0667-review-lifting-motion-390-523.md`, `tasks/0667/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

Do it the way **0551** did (read `tasks/0551-review-378-389.md` "Do", "How" and its report's grouping): per merge
read its task file's report and its diff (`git log --merges` / the version commits in `CHANGELOG.md`), then hunt for:
wrong results, the big-model rule broken (an action touching all parts – CLAUDE.md, owner 1 Dec), old projects (open
a project saved before the merge – CLAUDE.md section 6), Client view leaks, undo (Ctrl+Z after each new operator – the
0565 crash), errors in words / tooltips / guide, missing PC-check / tour / function-list entries, saved fields not in
`fields.json`, Windows-only paths. **Prove each finding** with a pytest, a real-app script or a minimal repro on the web
machine; unproven ones are listed as "suspected". Independent helper agents (CLAUDE.md "Subagents"), at most 3 at once,
one area each. Group the findings into **fix rows by file set** (the 0551 lesson: one row per file set, each naming what
it waits for), and check first whether a later merge already fixed a finding.

**This review's merges:** every version 0.2.390 – 0.2.523 in the lifting, motion, cable-lay and animation lanes (e.g.
0544–0548, 0602–0608, 0609–0612, 0572a–e, 0532a–c, 0535, 0480d–j, 0551b/d, 0558, 0559, 0660, 0661) – list them first.
Extra checks: every number a plan sheet or warning prints (loads, angles, MBR, tension) against a hand calculation on
two invented cases each; a Build of every step kind after a model update.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0667/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0667/`
- [x] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 13–14 Dec 2026 (branch `claude/cad-render-task-0667-kv19ca`). Findings
only: nothing in the app changed. Five reviewer subagents that wrote none of the code, one area each (common brief
`tasks/0667/AGENTS.md`): **gear** (0551f, 0545, 0546, 0547, 0548, 0605, 0606, 0607, 0608, the lifting parts of 0536e / k),
**slings** (0602, 0603, 0604a–f), **lead** (0551d, 0558, 0572a–e + a Build of every step kind after a model update),
**cranes** (0609, 0610, 0612, 0617, 0660, 0661), **anim** (0480d–j, 0551b, 0559, 0566); **cable** (0532b, 0532c, 0535,
0551h), the saved-fields and function-list checks by the worker. Three of them stopped once on the usage limit and went on
after it. The harness refused subagents writing their `FINDINGS.md`; the worker saved their texts as handed back and
re-ran the worst proofs of each area (all still show the fault on `main`). Every finding: `tasks/0667/<area>/FINDINGS.md`,
its proofs and what they printed: `tasks/0667/<area>/proofs/README.md`. Measured on the 4-core web machine, Blender 5.2.3
as a Python module, the real app under xvfb where named; "reading" = not run.

### In short

1. **Lifting numbers that are wrong on the unsafe side:** a box whose corners are rounded in fine facets is read as a
   round pipe, so its edges are never checked – a chain over R 12 mm corners keeps factor 1.0 (EN 818-6: 0.7, 43 % too
   high) and a textile sling on R 5 mm corners asks no edge protection (slings #2). A 4-leg set with its balance point
   off centre is rated as if all four legs share (green, 76 %) while the plan's own C3 row says 104 % red (gear #1).
2. **Lifting numbers that are wrong on the safe side, and block good lifts:** a basket counts the leg angle twice (a 93 %
   lift shows red and Put on is refused, slings #1); a multi-crane lift counts the contingency twice and the whole
   rigging on every crane (+9 % per crane hook load, on the sheets too, cranes #1).
3. **Undo loses work in three running jobs** (the 0565 pattern, no crash): Lead motions' play-to-stop chip, play and Test,
   and the realistic take-apart job – a Ctrl+Z while they run undoes an earlier step and the job's own step then wipes
   the redo (real app, lead #1, anim #5).
4. **The Client view can still change a locked project:** "Use scene" shows another exploded view than the saved one
   (1.30 m off, no warning), and the Time test of the Product video makes a new animation and camera there (anim #1, #9).
5. **Big models:** every row field of a lead motion and of an animation step (From / To %, start / duration – also each
   mouse move of a step bar drag), and the trail width / colour, re-evaluate the whole scene at every change: ~70 ms at
   11k, ~150–250 ms at 25k objects; a crane standing still walks every object at each redraw (380 ms at 11k); the sling
   words page reads the whole part mesh at each redraw (88 ms). 
6. **Cable-lay:** once the tensioners grip, a changed water depth leaves the touch-down off the typed layback for good
   (30 → 29.63 m); the top tension counts the cable above the water at its weight in water (5 % low on the test line).
7. **Hand calculations agree** everywhere else: two-leg / four-leg gear, chokes on a pipe, 2- and 3-crane shares, chart
   use at the next longer radius, rope angles, the overhead crane's sizes, lead-slider values, unscrew pitches and turns,
   the catenary – metric and imperial. Every new saved field is in `fields.json`; every step kind builds after a model
   update; old projects (0.2.389 / 0.2.391 / 0.2.455) open and build; 0551's 0480c findings #1–#6 are fixed.

**Counted: 62 findings** (63 numbered – anim #7 is #1 seen from 0480g) – wrong result 13, Client view 2, undo 2 (+1
suspected), slow 7 (+1 suspected), old project 2 (both before the baseline), missing entries 6, words / cosmetic 23, tests
that test nothing 5. 38 proven, 24 from reading or suspected.

| Area | Findings | Worst |
| --- | --- | --- |
| gear | 17 (8 proven) | gear #1 4-leg rating vs C3; set names cut at a colon; units missing in the gear / own-gear windows |
| slings | 6 (6) | rounded corners read as round (unsafe); basket counted twice; words page redraw 88 ms |
| lead | 11 (6) | play-chip undo; A → B → A loop through the search field; row fields `update=`; hand keys before the window move |
| cranes | 7 (4) | contingency squared + all rigging per crane; "use –" without a tandem limit; still crane walks every object |
| anim | 17 (12) | Client view Use scene / Time test; realistic job undo; bar drag cost; unscrew reads the head's Ø; Duplicate drops trail lines |
| cable | 4 (2) | grip edit → layback off; top tension above water; lesson camera order; MBR 0 meaning (open) |

### Choices for the owner

1. **A 4-leg set whose balance point is off centre** – rate it as two legs carrying (what the plan's C3 row already does)
   also in the gear window and the gear list? ★ **Yes** – the window should never be greener than the sheet next to it.
2. **Top tension of a sea cable** – weigh the cable between the chute and the water at its weight in air? ★ **Yes** – it
   is what the tensioner really holds; today's number is 5 % low on a 3 m chute, ~1 kN low on an 8 m one.
3. **"Min. bend 0"** means "no check" on deck and "10 × Ø" in the sea (open since 0551h). ★ **10 × Ø everywhere**, with
   a quiet "(default)" in its line – one meaning, and before the baseline the extra notes in old projects are allowed.
4. **Order of the fixes.** ★ **The lifting numbers first** (rows A and B below), then undo and the Client view (C, D),
   then speed – the numbers are what a planner signs.

### For the lead

Running now (TASKS.md 14 Dec): **0585g** holds `props.py`, `animation.py`, `ui_motion.py`, `ops_motion.py`; studies **0669**
(big models round 2 – will measure the same `update=` floor), **0670** (crash hunt – rows C's modals are known, give it
this list), **0664 / 0665** (AI user tests on these features – no files). **0611** (multi-crane window, waits) shares
`lifting_multi*.py` with row B and the guide text of cranes #4.

| Row | Title | Files owned | Findings | Waits for | Model · effort |
| --- | --- | --- | --- | --- | --- |
| A | Lifting ratings: rounded corners, basket, 4-leg sets | `core/lifting_wrap.py`, `blender/lifting_wrap.py`, `blender/lifting_rig.py`, `core/lifting_set.py` (+ the C3 warning in `blender/gear_window.py`), tests | slings 1, 2, 3, 4; gear 0546 #1, #2 | – | Opus · High |
| B | Multi-crane hook loads and speed | `blender/lifting_multi.py`, `blender/lifting_multi_table.py`, `tasks/0609/MULTI-LIFT-API.md`, `tests/test_lifting_multi*.py` (a real model update) | cranes 1, 2, 3, 5, 6 | before 0611, or into 0611's brief | Opus · Medium |
| C | Undo in running jobs (the 0565 rule) | `blender/ops_lead_motions.py`, `blender/freeways.py`, `tools/ui_test_lead_dropdown.py` | lead 1, 2; anim 5 | – (tell 0670) | Opus · Medium |
| D | Exploded views × Client view and unscrew | `blender/xviews.py`, `blender/xview_client.py`, `blender/ops_xviews.py`, `core/unscrew.py` | anim 1/7, 14, 16, 18 | – | Opus · Medium |
| E | Time test of the outputs | `blender/ops_scene.py`, `blender/product_video.py`, `tests/test_output_time_test.py` | anim 9, 10, 11 | – | Sonnet · Medium |
| F | `update=` floor on big models | `blender/props.py` (FRLeadRow, FRAnimBlock start / duration / xview_from / xview_to, trail width / colour, `_renamer` fallback), `blender/ops_anim_bars.py`, `blender/animation.py` (`xview_step` counter) | lead 4; anim 2, 3, 4, 13, 17 | **after 0585g** | Opus · Medium |
| G | Still crane redraws | `blender/lifting_zones.py`, `pccheck/heavy.py` (`heavy.crane_drag` times a still crane too), guide 130-lifting | cranes 7 | – | Opus · Medium |
| H | Lead motion loops and words | `core/lead_motions.py`, `blender/lead_motions.py`, `blender/ui_lead_motions.py`, `blender/ops_lead_strip.py`, `core/web3d_lead.py`, `web/fr_page.js` | lead 3, 5, 7, 8 | – | Opus · Medium |
| I | Gear words and units | `blender/gear_window.py`, `gear_nodes.py`, `ui_gear.py`, `ops_gear.py`, `own_gear.py`, `ui_own_gear.py`, `core/gear_layout.py`, `core/lifting_gear_list.py`, `tests/test_lifting_plan_app.py` | gear K findings + 0547 #1–5; slings 5, 6 | after A (`gear_window.py`) | Sonnet · Medium |
| J | Sea end with grips + the cable above water | `blender/grips.py`, `blender/paths_sea.py`, `core/catenary.py`, tests | cable 0532c #1, catenary #2 (choice 2) | – | Opus · Medium |
| K | Small motion fixes | `core/hand_keys.py` (`carry` before the window), `joints.py` `rest_hints`, `pccheck/lines/motion.py` + a tour stop for Sits on, `tests/test_lead_motions_composite.py` | lead 6, 9, 10, 11 | – | Sonnet · Medium |
| L | Missing entries and stamps | `core/functions/*.py` (0559 / 0480h stamps, a trail-lines entry), `pccheck/lines/lifting.py` (gear list on the sheet), tour stops for the Client view slider / trail lines | anim 6, 8, 15; gear 0547 #6 | – | Sonnet · Low |
| M | Words and the lesson | `blender/lessons/lay.py` + `tour_sets/lay.py` (camera before Build), `blender/ops_anim_presets.py` (the hold), guide 090-motion/110 + 130-lifting (multi-crane "comes with 0611") | cable 0535 #1; anim 12; cranes 4 | cranes 4 → or into 0611 | Sonnet · Low |
| N | Gear pictures edge cases + `units_choice` | `blender/gear_pictures.py`, `core/lifting_pictures.py`; `blender/units_choice.py` (lead: keep or drop the load-time step before the baseline) | gear 0551f #1–3, 0536k #2 | – | Sonnet · Low |

Choice 3 (MBR 0) goes with row J once the owner answers. **Runs:** none – findings only, every push `[skip ci]`.
**Open points:** the private kit was not looked at; the 3D page's exploded slider and the Client view popover of lead
motions were checked by reading only; Windows behaviour from reading.
