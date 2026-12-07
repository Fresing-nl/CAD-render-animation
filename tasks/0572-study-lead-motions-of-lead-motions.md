# 0572 – Study: lead motions made of lead motions – one slider 0–100 % runs several motions, each in its own window (findings + core prototype + mock-up + pick page)

**Who:** worker · **Status:** open – can start (brief 7 Dec 2026, 20:1x) · **Branch:** the web session's own
**Started by:** lead, 7 Dec 2026 (owner's wish 19:46, box 20:0x: study + mock-up first) · **Model:** Opus · effort High
**Area:** findings only: `tasks/0572-study-lead-motions-of-lead-motions.md` (report), `tasks/0572/` (a pure-Python
prototype of the core, tests of it, pictures), a pick page `tasks/0572_page/` (index.html + img/ + the clickable
mock-up). Every push `[skip ci]`, touching only these and this TASKS.md row. **No change to `fresing_render/`.**
**Not:** building it (the build tasks come from your table after the owner's picks); multi-crane lift plans (that is
**0573**, briefed now, starting **after this study's picks** – but design the core so 0573 can use it, see step 6).

## The owner's words (7 Dec 2026, lead chat)

> "and multiposition Lead motions. For example the entire motion is from 0% to 100%. and from 0-75% motion1 is going,
> Motion2 is going between 25%-50% and another is going between 75% and 100%. So a lead motion can simply run all
> motions at once or run them at separate times through the slider. (Feel free to come with other suggestions)."
>
> "And later I want multi crane lift plans, also with the same easy setup."

## What exists (0309, 0.2.236; 0310, 0.2.238; 0460, 0.2.328 – grepped 7 Dec)

- `core/lead_motions.py` (308 lines, no Blender): `Row` (joint · value at 0 % · at 100 % · **starts at % · ends at %**
  · easing), `LeadMotion`, `window`, `share`, `values(lm, pct)`, `stage_windows` (the "Order the joints" stages),
  `start_from` / `step_values_from` (0460: a step eases on from where the joints are), `show_every_function`,
  `to_data` / `from_data`, `moved_by` (two lead motions on one joint: the last one moved wins).
- `blender/props.py`: `FRLeadRow` (`joint`, `v0`, `v1`, `start`, `end`, easing) and `FRLeadMotion` (`name`,
  `description`, `seconds`, `position`, `rows`); the animation step kind **"LEAD"** (`props.py` ~line 1223,
  `animation.py` ~129 / ~2499); `blender/lead_motions.py`, `ops_lead_motions.py`, `ui_lead_motions.py` (the top-bar
  drop-down, the edit window, Test, Keep open); the Client view lets the sliders move; `reimport.py` keeps them.
- `core/web3d_lead.py` (0310): the 3D page gets **one clip per joint** + the rows as data and mixes them like the app –
  a composite that resolves to joint values would reach the page with no new clip kind (check it).
- So a joint already has its own window inside one lead motion. **New is a lead motion whose rows are other lead
  motions**, each running (part of) its own range inside a window of the parent's slider.
- Branches in these files now (7 Dec 20:1x): `claude/zealous-mendel-b1alez` (`ui_lead_motions.py`),
  `claude/beautiful-bardeen-60i6qb` (`blender/lead_motions.py`) – find their tasks in TASKS.md; your build rows wait
  for them.

## Do

1. **The data.** A row may be a **joint** (as today) or **another lead motion** with: from % → to % of the child (a
   child may run only part of its range, e.g. "Boom up" 0 → 60 %, or backwards 100 → 0), its window in the parent,
   easing. Nested more than one level? (a loop check: A in B in A must be refused, with words). How a parent resolves
   to joint values (`values()` recursion); what happens when two rows set the same joint with **overlapping** windows
   (warn in the edit window; a rule that is the same in the app and on the page) and when they don't overlap (the joint
   holds its last value – say exactly which). Saving: new fields under new names only (CLAUDE.md 6 baseline rules –
   e.g. `FRLeadRow.kind` as an enum with **explicit numbers**, JOINT = 0 first, `FRLeadRow.child`, `child_from`,
   `child_to`); a renamed or deleted child; a model update (`reimport.py`).
2. **Prototype the core** in `tasks/0572/lead_compose.py` (pure Python, beside a copy of today's
   `core/lead_motions.py`) with pytest cases: the owner's example (M1 0–75 %, M2 25–50 %, M3 75–100 %), "all at once",
   "one after another", a child run partly / backwards, an overlap, nesting two levels, a loop refused, and the
   **web page's mixing** (`web3d_lead.joint_ranges` / `mixed`) giving the same joint values as the app's recursion.
   Time `values()` for a parent of 10 children × 10 joints (a slider drag must stay smooth: say the ms).
3. **The edit window – a mock-up you can click** (HTML in the pick page): the rows as **bars on a 0–100 % strip**
   (drag a bar's ends / move it; the child's own range written on the bar), buttons **All at once** (every bar 0–100)
   and **One after another** (equal bars end to end, an overlap % like `stage_windows`), add a child from a list of the
   machine's lead motions, a **pause** (a gap where nothing moves). Keep it simple for a sales person: the drop-down
   still shows one slider per lead motion; a composite shows like any other (maybe a small mark).
4. **The lead's suggestions – judge each, prototype the ones you recommend, and put them on the page as choices:**
   - **Named stops on the slider** ("Stowed 0 %", "Transport 40 %", "Working 100 %"): a click jumps there / plays
     there; an animation step "LEAD … to stop Working"; the Client view.
   - **The way back:** the same way reversed (default today), or **its own order back** (outriggers out first and in
     last – the back run gets its own bars).
   - **A warning when two children move one joint at the same time.**
   - **Clash check along the slider** (red ranges on the slider; uses the existing clash check at N positions – cost on
     the Stress model) – likely later.
   - Your own ideas (owner: "feel free"): e.g. a composite made from the **Record** way (0309's Set start / Set end, but
     recording the order you moved things in), "Show every function" playing the composite.
5. **The animation step and the 3D page:** what a LEAD step needs for a composite (nothing? a stop to go to?); the
   page's slider for a composite (0310's data + the children's rows); the Client view.
6. **For 0573 (multi-crane lift plans):** the owner wants "the same easy setup" there – one master slider over several
   cranes' motions, each in its own window. Write down the core API 0573 should reuse (e.g. a "sequence" of children
   with windows that is not tied to one machine, a child that is a whole crane's lead motion, events at a % such as
   "load hands over to crane 2") and what this study's build must therefore not hard-wire.
7. **Build tasks** – a table (core, edit window with bars, drop-down / stops, animation step, 3D page, guide), each with
   model · effort, files and what it waits for (the branches above).
8. **A pick page** `tasks/0572_page/index.html`: the clickable mock-up (inline; if it is a separate HTML, embed it in an
   `<iframe>` inside a `<details>` so his radios are not reset – 0549's lesson), a clip or picture-strip of the owner's
   example moving on an invented machine (the test crane is fine), an explanation per choice, **radios with ★ on your
   recommendation and a Copy bar** (`0572 pick: …`), fixed light colours, checked headless at 1280 and 390 px.

## Done when

- [ ] the data design with nesting, partial / backwards children, overlaps, saving, model update
- [ ] the core prototype with passing pytest cases incl. the page's mixing; the drag cost in ms
- [ ] the clickable mock-up; each suggestion judged; the API note for 0573
- [ ] the build-task table; the pick page with radios + Copy bar; report "In short" + "Open points"
- [ ] TASKS.md: this row "done – findings (pick page `tasks/0572_page/`)"; pushed to `main` (`tasks/`-only,
      `[skip ci]`)

## Report (filled in by the chat that did the task)
