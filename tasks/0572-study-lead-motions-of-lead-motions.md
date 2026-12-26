# 0572 – Study: lead motions made of lead motions – one slider 0–100 % runs several motions, each in its own window (findings + core prototype + mock-up + pick page)

**Who:** worker · **Status:** done – findings (pick page `tasks/0572_page/`), 7 Dec · **Branch:** `claude/nice-dirac-gmctw4` (pushed to main)
**Started by:** lead, 7 Dec 2026 (owner's wish 19:46, box 20:0x: study + mock-up first) · **Model:** Opus · effort High
**Area:** findings only: `tasks/0572-study-lead-motions-of-lead-motions.md` (report), `tasks/0572/` (a pure-Python
prototype of the core, tests of it, pictures), a pick page `tasks/0572_page/` (index.html + img/ + the clickable
mock-up). Every push `[skip ci]`, touching only these and this TASKS.md row. **No change to `fresing_render/`.**
**Not:** building it (the build tasks come from your table after the owner's picks); multi-crane lift plans (that is
**0573**, briefed now, starting **after this study's picks** – but design the core so 0573 can use it, see step 6).

## The owner's picks (7 Dec 2026 21:46 – all ★, no note)

`0572 pick: 1 part-and-back · 2 bars · 3 own-pace · 4 later-wins-warn · 5 4deep · 6 stops · 7 make-back · 8 follow ·
9 tick · 10 record · 11 later · note: -`

| # | Choice | Pick | Build |
| --- | --- | --- | --- |
| 1 | What a bar can run | the whole motion, part of it, or backwards | 0572a core, 0572b fields |
| 2 | The edit window | bars on a 0–100 % strip (joint rows get bars too) | 0572c |
| 3 | "One after another" | by each motion's own time (equal bars when unticked) | 0572a maths, 0572c button |
| 4 | Two bars on one joint | the bar that started last has it + warning + "Put it after" | 0572a rule / words, 0572c line |
| 5 | Inside each other | up to 4 deep; a loop refused with a sentence | 0572a, 0572c refusals |
| 6 | Named stops | yes – click a stop to play there (drop-down, Client view, 3D page, a step "to stop") | 0572a, 0572b step, 0572d chips, 0572e page |
| 7 | The way back | same way reversed by default + "Make the way back" | 0572a, 0572c button |
| 8 | Children's sliders | they follow, "moved by …" | 0572a positions, 0572b |
| 9 | A long drop-down | a tick "Show in the menu" per lead motion | 0572a field, 0572b saved, 0572d |
| 10 | Record a composite | yes, in the edit window's build | 0572a maths, 0572c |
| 11 | Clash check along the slider | **later**, a task of its own (after the builds, clash lane free) | – |

**Build rows** (lead 7 Dec 21:5x; the report's §7 table, not the page's – guide / tour / PC-check pieces go into
0572c–0572e): **0572a** B1 core (briefed, can start) → **0572b** B2 the app (after 0572a + 0558) → **0572c** B3 edit
window (after 0572b + 0480g) → **0572d** B4 drop-down / stops (after 0572c); **0572e** B5 3D page (after 0572b +
0480g). **0573** (multi-crane lift plans) can start on these picks.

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

- [x] the data design with nesting, partial / backwards children, overlaps, saving, model update
- [x] the core prototype with passing pytest cases incl. the page's mixing; the drag cost in ms
- [x] the clickable mock-up; each suggestion judged; the API note for 0573
- [x] the build-task table; the pick page with radios + Copy bar; report "In short" + "Open points"
- [x] TASKS.md: this row "done – findings (pick page `tasks/0572_page/`)"; pushed to `main` (`tasks/`-only,
      `[skip ci]`)

## Report (filled in by the chat that did the task)

**Done 7 Dec 2026** (web session, Opus). Findings only: nothing in `fresing_render/` changed. Files: `tasks/0572/`
(`lead_compose.py` = the core prototype beside an unchanged copy of `core/lead_motions.py` at 227ab68,
`test_lead_compose.py` 21 cases, `drag_cost.json`, `make_page_data.py`, `page_check.py` + `page_check.js` +
`page_check.json`), the pick page `tasks/0572_page/index.html` (mock-up inline; `img/` = two pictures for this report).
Run: `~/venv/bin/python -m pytest -q tasks/0572` (0.7 s), `~/venv/bin/python tasks/0572/page_check.py`.

### In short

- **A row may be another lead motion** ("child row"): which part of the child's own range it runs (0 → 100, 0 → 60,
  100 → 0), its window on the parent's slider, an easing (LINEAR by default – the child then moves as its own slider
  moves it). The owner's example (M1 0–75 %, M2 25–50 %, M3 75–100 %) gives exactly the expected joint values.
- **One rule, today's, lifted one level:** before its window a child stands at its "from", after it at its "to"; of the
  rows that set one joint, **the row whose window started last at or before the slider has it** (before any has
  started, the first). For joint rows only this is today's `values()` bit for bit (200 random lead motions × 6
  positions, difference 0).
- **Drag cost:** `values()` of 10 children × 10 joints **0.18 ms**, one level deeper 0.43 ms, the edit window's checks
  (overlaps + jumps) 10.5 ms (only when a bar is let go) – web session, 4 cores, Python 3.13. Setting the joints
  stays what it costs today (0326: ~15 ms per scene update on the Stress model).
- **3D page:** no new clip kind. The page gets child rows `{"m": index, from, to, start, end, easing}` and a
  15-line recursion in `motionValues`; the prototype of the page's code gives the app's values to 1e-12 for plain,
  composite and nested lead motions, 0310's `joint_values` exactly for plain ones, a composite's values always lie
  inside the children's clip ranges (`joint_ranges`), and `web3d_lead.mixed` on those values gives the kinematic
  places of a 3-joint crane along the whole slider to 1e-12.
- **Recommended (★):** bars on a strip + All at once / One after another (by each child's own time), up to 4 deep,
  loops refused with a sentence, overlap / jump warnings with the later-wins rule, named stops, "Make the way back" as
  its own lead motion, children's sliders follow, a "Show in the menu" tick, Record a composite by dragging sliders in
  order. Clash check along the slider: later.
- **0573** gets a machine-free `Sequence` (child keys (machine, lead motion), joints come back as (machine, joint)) and
  `Event`s at a % (`state_at`, `crossed`) – tested on two cranes with the same joint names.

### 1 · The data

**Saved fields** (all new names; enum numbers explicit; recorded with `tools/compat_fields.py --record` and marked
"choice" in `tests/data/compat/fields.json` before the claim – the baseline is not set yet, so no chain step):

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `FRLeadRow.kind` | enum `JOINT` = 0, `LEAD` = 1 | JOINT | what the row runs; old rows read JOINT |
| `FRLeadRow.child` | string | "" | the child lead motion's name (kind LEAD) |
| `FRLeadRow.child_from`, `child_to` | float, PERCENTAGE | 0, 100 | the part of the child's range (to < from = backwards) |
| `FRLeadMotion.stops` | collection `FRLeadStop` (`name`, `at` %) | empty | named stops (pick 6) |
| `FRLeadMotion.in_menu` | bool | True | shown in the drop-down (pick 9) |
| `FRAnimBlock.lead_stop` | string | "" | a LEAD step that goes "to stop …" (empty = `lead_to` as today) |

`start`, `end`, `easing`, `stage` keep their meaning for both kinds (a new child row sets easing LINEAR in code; the
enum default stays SMOOTH). `v0` / `v1` are unused for kind LEAD. Nothing is derived data; no bake.

**Rules** (`lead_compose.py` docstring): (1) child position = `from + (to − from) · ease(window share)`, held at
`from` / `to` outside the window; (2) per joint, sorted by window start then row order, a later row takes the joint
once its window has started – a child row contributes one value per joint (its own answer by the same rule), with the
**parent row's** window start; (3) up to `MAX_DEPTH` = 4 lead motions inside each other, the top one counted;
(4) a missing child, a loop or a too-deep child is skipped when playing (never an error), refused when edited.

**Two rows on one joint.** *Overlapping windows:* the later-starting row has the joint from its start (the earlier
row's motion of it is not seen from there); `overlaps()` names the pair and the range. *Not overlapping:* the joint
holds the end value of the row that moved it last until the next row's window starts; if that row starts elsewhere
the joint **jumps** at that %, and `jumps()` says where and by how much ("Boom luff jumps at 40 % (by −0.6)"). Both
warnings sit on the edit window's always-there warning line (CLAUDE.md "the panel stays still"). A "Put it after"
button (move the later bar to start where the other ends) is a small extra for B3.

**A loop** (A in B in A): `can_hold` refuses with "“Set up for work” already runs “Outriggers” (Set up for work ›
Outriggers): a lead motion cannot end up running itself." A file holding a loop anyway plays without hanging (tested).

**Renamed child:** `props._renamer("lead")` already renames Lead motion steps; it also renames `child` of every LEAD
row. **Deleted child:** Delete asks "“Boom up” is used in Set up for work, Rig up – remove its bars there too?"
(`used_in`); its bars go, the gaps stay as pauses; undo brings both back. A child missing anyway: the row's problem
line "“Boom up” is no longer there – pick another lead motion or remove the bar."

**Model update:** `reimport.py` has no lead-motion code (grepped 7 Dec): lead motions live on the scene by name, joint
rows by joint name (`joint_renamed`), so composites need nothing there – only a check in B2 that a child whose joints
vanished resolves to fewer joints (its rows show today's problem).

**In the app** the seam is `blender/lead_motions.to_core(lm)` + about 20 places that read `r.joint` directly (`apply`,
`usable`, `status`, `row_problem`, `_moves`, `set_by`, `bake_step`'s warning, `ui_lead_motions` 131/219/264/293,
`ops_lead_motions` 490, `blender/web3d_lead` 106/171): B2 gives them one `leaf_joints(scene, lm)` and passes a lookup
(`scene.fresing.lead_motions.get`) to the core.

### 2 · The core prototype

`tasks/0572/lead_compose.py`: `ChildRow`, `values(lm, pct, lib)`, `joints_of`, `children_of`, `used_in`,
`can_hold`, `overlaps`, `jumps`, `problems` (words), `all_at_once`, `one_after_another(by_time, overlap, pause)`,
`natural_seconds`, `pauses`, `Stop` / `stops_at_bar_ends` / `seconds_to`, `way_back`, `from_recording`,
`page_motion` / `page_motion_values` / `page_joint_values` (the page's code in Python), and for 0573 `Sequence`,
`machines_lib`, `Event`, `state_at`, `crossed`. `lib` is a dict or any name → lead motion function.

Tests (21, all pass): joint rows only = today's `values` · the owner's example at 0 / 30 / 60 / 87.5 / 100 % · All at
once = every child at the same % · One after another equal (33.3 % bars), by time (6 / 5 / 4 s → 40 / 33.3 / 26.7 %,
15 s), with pauses, with overlap · a child partly (0 → 60) and backwards · overlap warns and the later row has the
joint, with its jump · no overlap: the joint holds 0.9 rad from 40 to 60 %, a second row starting elsewhere = one jump
· a joint row beside children · nesting two levels · a loop refused with words + never hangs · too deep refused, a
5th level skipped · a missing child · the way back = the same way reversed (easings mirrored) · Record → bars and a
pause · stops at bar ends · the page = the app (composite + nested, 81 positions each) · the page = 0310 for plain
ones · composite values inside the clips' ranges · `web3d_lead.mixed` = kinematic places · a Sequence over two cranes
with events · the drag cost.

### 3 · The mock-up

In the pick page (no iframe – nothing in it touches the radios): the drop-down with one slider per lead motion (◆ on
composites, stops as small buttons, children follow with "moved by …"), the edit window with bars on a 0–100 % strip
(drag to move, drag the ends, click for from / to / window / easing / Backwards / Remove), All at once, One after
another (each at its own pace / overlap %), Add pause after, Add (a loop is refused in words), Make the way back,
Stops at the bar ends, the time at its own pace, the warning line, and a drawn crane that moves with the sliders. The
page's JavaScript is checked against the Python prototype at 101 positions on load (shown in the page) and by
`page_check.py` (also nested and the two-bars case). Headless Chromium at 1280 and 390 px: no script errors, no
sideways scroll, every button works, a mouse drag of a bar's end moves it 10 % (`page_check.json`).

![mock-up](0572_page/img/mockup.jpg)

### 4 · The suggestions, judged

| Suggestion | Verdict | Why |
| --- | --- | --- |
| Named stops | ★ build (B4) | cheap (a collection + chips + one operator in `lock.ALLOWED`), a big help for a sales person and the 3D page; "Stops at the bar ends" makes them in one click |
| The way back – own order | ★ as "Make the way back" = a second lead motion, mirrored at first | one slider with its own order back would mean another pose at the same % going down, and a jump when you turn round half way |
| Warning: two children move one joint at once | ★ build (B3) | `overlaps` + `jumps`, words tested; the rule itself is today's |
| Clash check along the slider | later | ~100 positions as an animation; the Stress model took 38 s for 791 moments on the owner's PC (0327) – a button, not live while dragging |
| Record a composite (my idea) | ★ with B3 | `from_recording` tested: bars in the order and at the times the sliders were dragged, pauses where you waited |
| Each child at its own pace (mine) | ★ (pick 3) | "One after another" by each child's seconds, and the composite's time where no child moves faster than its own slider |
| Children's sliders follow (mine) | ★ (pick 8) | the child's ▶ then starts where it really is |
| "Show in the menu" tick (mine) | ★ (pick 9) | the drop-down stays short when parts exist only for composites |
| Show every function | plays a composite like any other; leaves out lead motions not in the menu | no new code beyond the tick |

### 5 · Animation step, 3D page, Client view

- **LEAD step:** works unchanged once `to_core` resolves children (`step_values`, `start_from` / "From where it is",
  `bake_step` all go through `values`). New: optional "to stop" (`lead_stop`, resolved at Build; a stop rename renames
  it).
- **3D page:** `core/web3d_lead.motion_entry` writes child rows as `{"m": k, from, to, start, end, easing}` (k = the
  child's index in `ST.lead.motions`; a child not in the menu still goes in the data with `"menu": false`),
  `fr_page.js motionValues` recurses (~15 lines, `page_motion_values` is its Python twin), stops as chips; the joint
  clips are unchanged (a composite's values stay inside its children's ranges). `at` (the export pose's position)
  goes through `position_of` with the lookup.
- **Client view:** the sliders already move; add the stops' operator to `lock.ALLOWED`; the ◆ mark only.

### 6 · For 0573 (multi-crane lift plans)

Reuse: `values(seq, pct, lib)` with `lib = machines_lib({crane: {name: lead motion}})` – child keys `(crane, lead
motion)`, joints come back as `(crane, joint)`, so two cranes with a "Boom luff" never meet; the same rule, warnings,
buttons, stops and seconds; `Event(at, name, data)` with `state_at(events, pct)` (what holds: "crane 2 carries") and
`crossed(events, p0, p1)` (in passing order, backwards too) for hand-overs; per moment, each crane's joint values feed
`lifting_path.Checks.at(values)`. **The build must not hard-wire:** the lookup to `scene.fresing.lead_motions` (take a
lookup function); joint names as plain strings (keys are opaque); the rule inside Blender code (it lives in the core);
a composite being an `FRLeadMotion` only (a lift plan may own its sequence); one machine per scene; the drop-down's
"moved by" text as the only record of who moved what (keep `used` order per slider, as the page does).

### 7 · Build tasks (after the picks; ★ choices)

| # | Task | Files | Model · effort | Waits for |
| --- | --- | --- | --- | --- |
| B1 | Core: child rows, the rule, loops / depth, overlaps / jumps in words, buttons, natural seconds, pauses, stops, way back, record; `Sequence` + events for 0573 | `core/lead_motions.py` (+ `tests/test_lead_motions_core.py`) | Opus · High | the picks |
| B2 | The app: saved fields (table above, `fields.json`), `to_core` with a lookup, `leaf_joints` for the ~20 `r.joint` places, children follow, rename / Delete question, LEAD step "to stop", model-update check | `props.py`, `blender/lead_motions.py`, `ops_lead_motions.py`, `animation.py` (step), `tests/data/compat/fields.json` | Opus · High | B1; 0558 (`claude/beautiful-bardeen-60i6qb`: `animation.py`, `blender/lead_motions.py`) merged |
| B3 | Edit window with bars: strip (draw handler or rows of bars), drag, All at once / One after another / pause / Add with refusals / Make the way back / Record, warning line, "Put it after"; tour stop + PC-check line + guide section + function entry | `ui_lead_motions.py`, `ops_lead_motions.py`, `tour.py`, `pccheck/checks.py`, `core/functions.py`, `docs/USER-GUIDE.md` | Opus · High | B2; 0480g (`claude/zealous-mendel-b1alez`: `ui_lead_motions.py`, `props.py`) merged |
| B4 | Drop-down: ◆, stops chips + operator (Client view `lock.ALLOWED`), Show in the menu, Show every function skips hidden ones; crane lesson step | `ui_lead_motions.py`, `ui_topbar.py`, `lock.py`, `lessons/crane.py` | Sonnet · Medium | B3 (same file) |
| B5 | 3D page: child rows, `menu`, stops in `fr_page.js`; tests with the Python twin | `core/web3d_lead.py`, `blender/web3d_lead.py`, `web/fr_page.js` | Sonnet · Medium | B2; 0480g merged (`core/web3d_lead.py`) |
| B6 | Clash check along the slider (pick 11 "now" only) | `blender/clash.py`, `ui_lead_motions.py` | Opus · Medium | B4; clash lane free |

B3 or B4 may be split again if the strip needs its own draw code (Blender has no draggable bar widget: a GPU draw
handler + a modal operator, as 0298's "Shape the route" does, or a row of sliders per bar as a first step).

### 8 · The pick page

`tasks/0572_page/index.html` (also a private artifact for the owner: https://claude.ai/artifact/6PuhnY1xv2xbvEobeFbFNK): the owner's example as a 5-picture strip drawn from the prototype's numbers (the page
checks its own rules against them on load), the mock-up, 11 choices with ★ and a Copy bar (`0572 pick: 1 part-and-back
· 2 bars · …`), the build table; fixed light colours; checked headless at 1280 and 390 px.

![the owner's example](0572_page/img/example_strip.png)

### Open points

- The strip in Blender: no ready-made draggable widget – B3 decides between a GPU-drawn strip with a modal drag and
  a simpler first version (number fields + a drawn strip that only shows). Not prototyped in Blender here.
- "Later wins" hides the earlier bar's motion of a shared joint from the later bar's start; the warning says so, but
  a user may still expect mixing. The pick (4) settles it.
- Children following their composite: a child moved by hand afterwards shows "moved by" on the composite (0309's rule)
  – fine, but the drop-down then has two sliders that disagree; B2 should keep 0309's text.
- Measurements are on the 4-core web session only (no graphics card); the drag cost on the owner's PC is expected to
  be lower, not measured.
- Runs: none (every push `[skip ci]`, `tasks/` + `TASKS.md` only). No subagents.
