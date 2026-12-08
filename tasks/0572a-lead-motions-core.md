# 0572a – Lead motions L1: the core – a row may run another lead motion (the later-wins rule, loops and depth, warnings in words, the buttons' maths, stops, the way back, Record; a machine-free Sequence + events for 0573)

**Who:** worker · **Status:** done – 0.2.418 (8 Dec 2026) · **Branch:** your own (`task/0572a-lead-motions-core` or the
session's)
**Started by:** lead, 7 Dec 2026 21:5x (study 0572 picked 21:46, all ★, no note) · **Model:** Opus · effort High
**Area:** `fresing_render/core/lead_motions.py`, `tests/test_lead_motions_core.py` (add to it, or a new
`tests/test_lead_motions_compose.py` beside it). Nothing else.
**Not:** anything under `blender/` – saved fields, `to_core` with a lookup, the ~20 `r.joint` places, children
following, rename / Delete, the LEAD step "to stop" are **0572b**; the edit window with bars, the buttons, Record's UI,
the warning line, guide / tour / PC check are **0572c**; the drop-down (◆, stop chips, Show in the menu), Client view
are **0572d**; the 3D page (`core/web3d_lead.py`, `fr_page.js`) is **0572e**; the clash check along the slider is
**later** (pick 11). No change to any existing function's signature or answer.

## Read first

- `tasks/0572-study-lead-motions-of-lead-motions.md`: **the owner's picks table at the top**, the report's sections
  1 (the data + rules), 2 (the core prototype), 4 (the suggestions), 6 (the API for 0573), 7 (the build table – you are
  B1).
- **Your starting point: `tasks/0572/lead_compose.py`** (the prototype, written beside an unchanged copy of today's
  `core/lead_motions.py` at 227ab68) and `tasks/0572/test_lead_compose.py` (21 cases, all pass:
  `~/venv/bin/python -m pytest -q tasks/0572`). Move it into the real module – don't re-invent it; where the prototype
  and these words disagree, the owner's picks win, then this brief.

## The owner's words (7 Dec 2026, 19:46)

> "and multiposition Lead motions. For example the entire motion is from 0% to 100%. and from 0-75% motion1 is going,
> Motion2 is going between 25%-50% and another is going between 75% and 100%. So a lead motion can simply run all
> motions at once or run them at separate times through the slider. (Feel free to come with other suggestions)."

His picks (21:46): `0572 pick: 1 part-and-back · 2 bars · 3 own-pace · 4 later-wins-warn · 5 4deep · 6 stops ·
7 make-back · 8 follow · 9 tick · 10 record · 11 later · note: -`

## Facts on `main` (lead, 7 Dec 21:5x – check, don't trust)

- `core/lead_motions.py` 308 lines, no Blender: `ease`, `Row`, `LeadMotion`, `window`, `share`, `value`, `values`,
  `_rows`, `joints_of`, `position_of`, `moved_by`, `rows_between`, `stage_windows`, `play_target`, `play_position`,
  `step_position`, `step_values`, `_spans`, `start_from`, `step_values_from`, `show_every_function`, `samples`,
  `to_data`, `from_data`, `end_labels`.
- **Callers that must keep working unchanged:** `blender/lead_motions.py`, `ops_lead_motions.py`,
  `ui_lead_motions.py`, `web3d_lead.py`, `tour.py`, `pccheck/checks.py` (4 places), `core/web3d_lead.py`,
  `tools/measure_lead_motions.py`, and the tests `test_lead_motions*.py`, `test_web3d_lead*.py`,
  `test_anim_keeps_edits.py`, `test_anim_edits_2.py`, `test_client_view_lock3.py`, `test_user_keys.py`,
  `test_update_keeps_objects.py`. So: every new argument optional, with today's answer when it is left out.
- No open branch touches `core/lead_motions.py` or `tests/test_lead_motions_core.py` (lead, 21:5x). **0480g**
  (`claude/zealous-mendel-b1alez`) is in `core/web3d_lead.py`, which imports this module – keep what it calls as it is.

## The work

1. **Child rows (q1 part-and-back).** A row is a joint row (today's `Row`) or a **child row** (`ChildRow`: the child's
   name, `child_from` / `child_to` % of the child's own range – `to < from` = backwards – plus today's `start`, `end`,
   `easing`; a new child row's easing LINEAR so the child moves as its own slider moves it). `values(lm, pct, lib=None)`
   with `lib` a name → lead motion function or a dict; without `lib` (or with no child rows) **bit for bit today's
   answer** – keep the prototype's 200-random-lead-motions test.
2. **The rule (q4 later-wins-warn)** – the prototype's, in the module docstring in plain words: before its window a
   child stands at its "from", after it at its "to"; per joint, sorted by window start then row order, the row whose
   window started last at or before the slider has the joint (before any has started, the first); a child row counts
   with the **parent row's** window start. `overlaps(lm, lib)` and `jumps(lm, lib)` return what the warning line will
   say, as sentences with the joint, the range and the size of the jump in the joint's own units handed in by the
   caller (`unit_of`, as `end_labels` does) – e.g. "Boom luff jumps at 40 % (by −0.6)". `put_after(lm, i, j)` gives
   the windows for the "Put it after" button.
3. **Loops and depth (q5 4deep).** `MAX_DEPTH = 4` (the top one counted). `can_hold(parent, child_name, lib)` →
   `(ok, sentence)`: the loop sentence names the chain ("“Set up for work” already runs “Outriggers” (Set up for work ›
   Outriggers): a lead motion cannot end up running itself."), too deep has its own. When **playing**, a missing child,
   a loop or a 5th level is skipped, never an error and never a hang (a file may hold a loop anyway). `children_of`,
   `used_in(name, all_lms)` (for 0572b's Delete question), `problems(lm, lib)` (one line per bad row).
4. **The buttons' maths (q2, q3 own-pace).** `all_at_once(lm)`; `one_after_another(lm, lib, by_time=True, overlap=0,
   pauses=…)` – **by each child's own seconds by default** (6 / 5 / 4 s → 40 / 33.3 / 26.7 %), equal bars when
   `by_time=False`; `natural_seconds(lm, lib)` (the composite's time where no child moves faster than its own slider);
   `pauses(lm)` and adding a pause after a row (a gap where nothing moves).
5. **Children follow (q8).** `child_positions(lm, pct, lib)` → `{child name: its own %}` at the parent's slider, so
   0572b sets each child's slider and "moved by" (0309's rule, `moved_by` unchanged) and a child's ▶ starts where it
   really is. Nested children too.
6. **Stops (q6).** `Stop(name, at)`; `LeadMotion.stops` (empty by default); `stops_at_bar_ends(lm)` (names from the
   children: "After Outriggers" …, the user renames them later), `stop_named(lm, name)`, `seconds_to(lm, p_from, p_to)`
   for "play to the stop". A stop's % stays where it is when bars move (it is the user's mark, not a bar's end).
7. **The way back (q7 make-back).** `way_back(lm, name)` → a new `LeadMotion` that starts as the same way reversed
   (windows mirrored 100 − …, `from` / `to` swapped, easings mirrored EASE_IN ↔ EASE_OUT) so its bars can be reordered;
   the slider going down on the original still runs the same way reversed (today's behaviour – no change).
8. **Show in the menu (q9).** `LeadMotion.in_menu = True`; `show_every_function` gets an optional way to leave out
   lead motions not in the menu (its current input and answer unchanged).
9. **Record (q10).** `from_recording(events, seconds)` → child rows in the order and at the times the sliders were
   dragged, pauses where nothing moved (the prototype's, tested).
10. **For 0573 (multi-crane lift plans – starts now beside you, findings only).** `Sequence` (a parent not tied to one
    machine), `machines_lib({machine: {name: lead motion}})` – child keys `(machine, name)`, joints come back as
    `(machine, joint)`, so two cranes with the same joint names never meet; `Event(at, name, data)`, `state_at(events,
    pct)`, `crossed(events, p0, p1)` (in passing order, backwards too). **Do not hard-wire** (report §6): the lookup to
    the scene, joint keys as plain strings, one machine per scene, a composite being an `FRLeadMotion` only.
11. **Saving shape.** `to_data` / `from_data` round-trip child rows, stops and `in_menu` (old data without them reads
    as today). The 3D page's own format (`{"m": index, …}`) is **0572e's** – leave `core/web3d_lead.py` alone; keep the
    prototype's `page_motion_values` twin out of this module (0572e moves it).
12. **Speed.** `values()` of a parent with 10 children × 10 joints and one level deeper: say the ms in the report
    (prototype 0.18 / 0.43 ms) and add a loose test bound (≤ 5 ms, so a busy CI machine passes); `overlaps` + `jumps`
    (only when a bar is let go) ms too.

## Tests

- pytest: the prototype's 21 cases moved over (the owner's example at 0 / 30 / 60 / 87.5 / 100 %, all at once, one after
  another equal / by time / with pauses / with overlap, partly / backwards, overlap + jump words, no overlap = holds,
  a joint row beside children, nesting two levels, loop refused + never hangs, a 5th level skipped, a missing child,
  way back, Record, stops at bar ends, a Sequence over two cranes with events, the drag cost), plus: joint rows only =
  today (200 random), `child_positions` nested, `to_data` / `from_data` old and new, `show_every_function` with hidden
  ones, every existing core test unchanged.
- The existing lead-motion tests listed above stay green without edits.
- lane runs (pytest groups); **one `[full run]`** green; version claim; merged; released. Nothing visible changes, so no
  guide / tour / PC-check line in this task – write the rule's words for the guide into the report ("Words for 0572c").

## Done when

- [ ] child rows, the rule, loops / depth, overlaps / jumps / put-after, the buttons' maths, children's positions,
      stops, the way back, in_menu, Record, Sequence + events in `core/lead_motions.py`; every existing caller unchanged
- [ ] the tests above green; the ms in the report
- [ ] report: "In short", "Words for 0572c" (the rule and every warning sentence), "For 0572b" (the API it calls: the
      lookup, `child_positions`, `used_in`, `problems`), "Open points"
- [ ] TASKS.md: this row done; **0572b**'s Status "brief by the lead (0572a done)"

**Running beside it (lead 7 Dec 21:5x – check `git branch -r` and `tasks/MERGING.md` first):**
- Nobody in `core/lead_motions.py` or its test. **0480g** (`claude/zealous-mendel-b1alez`) in `core/web3d_lead.py`,
  **0558** (`claude/beautiful-bardeen-60i6qb`) in `blender/lead_motions.py` – both call this module: keep its existing
  functions' answers, then nothing of theirs breaks.
- **0573** (study, findings only, `[skip ci]`) starts beside you and reads `tasks/0572/lead_compose.py`; if you rename
  anything of §10 from the prototype, say so in your report.
- **GitHub is very full tonight** (many full runs waiting): build with lane runs, push your `[full run]` once.

## Report (filled in by the chat that did the task)

**Done 8 Dec 2026** (web session, 4 cores, Opus). Files: `fresing_render/core/lead_motions.py` (308 → ~960 lines, all
additions behind optional arguments), `tests/test_lead_motions_compose.py` (new, 25 tests). Nothing under `blender/`.

### In short

- A row may now run another lead motion (`ChildRow`: child, window, `child_from` → `child_to` – part of its range or
  backwards –, easing LINEAR). `values(lm, pct, lib)` works it out; `lib` = a dict, a list of lead motions or a
  function name → lead motion. **Without `lib`, or without child rows, every function gives today's answer** – tested
  bit for bit on 200 random lead motions against a copy of the old `values`; the 81 existing lead-motion / 3D-page
  tests and the lane's other test files pass unchanged.
- The rule ("the bar that started last has the joint"), the loop / 4-deep refusals, the warning sentences, the
  buttons' maths, children's positions, stops, the way back, Show in the menu, Record and the 0573 `Sequence` + events
  are in the module (its docstring has the rule in plain words).
- **Drag cost** (web session, 4 cores, Python 3.13): `values()` of a parent with 10 children × 10 joints **0.15 ms**,
  one level deeper **0.35 ms** (test bound 5 ms); `overlaps` + `jumps` **9.0 ms**, the whole warning line
  (`warnings`) **14.3 ms** – only when a bar is let go (test bound 200 ms).
- Subagents: none. Independent review: skipped – pure Python, no Windows code, every existing answer unchanged and
  tested (CLAUDE.md "Saving usage").

### The API (what changed from the prototype – 0573, please note)

| Prototype (`tasks/0572/lead_compose.py`) | Now in `core/lead_motions.py` |
| --- | --- |
| `can_hold(...)` → '' or a sentence | `can_hold(parent, child, lib)` → `(ok, sentence)` |
| `overlaps` → plain tuples | `Overlap` tuples `(joint, first, later, from, to, row a, row b, text)` with `.joint` … `.text` |
| `jumps` → plain tuples | `jumps(lm, lib, unit_of=None)` → `Jump` `(joint, at, by, row, index, text)`; the first four as before |
| `problems` = bad rows + overlaps + jumps | `problems` = bad rows only (missing / loop / too deep); `warnings(lm, lib, unit_of)` = all three |
| `all_at_once(rows)`, `one_after_another(rows, …, pause=)` changed the rows | they **return windows** `[(start, end)]`; `set_windows(lm, windows)` puts them on; `one_after_another(lm, lib, by_time=True, overlap=0, pauses=…)` – `pauses` one number or `{row index: %}` |
| – | `add_pause(lm, after, size)`, `put_after(lm, i, j)` (windows too) |
| `stops_at_bar_ends` → "Outriggers done" | "After Outriggers" (a second bar of the same: "After Boom up (2)"), plus "Start" / "End" |
| `stop_at(stops, name)` → % | `stop_named(lm, name)` → the `Stop` or None; `LeadMotion.stops` |
| `from_recording(events, gap)` | `from_recording(events, seconds=None, gap=0.25)`: a slider that turns round gives a new bar; `seconds` = how long Record ran (waits before / after count as pauses) |
| – | `child_positions`, `not_in_menu`, `LeadMotion.in_menu`, `show_every_function(…, leave_out=)` |
| `Sequence`, `machines_lib`, `Event`, `state_at`, `crossed` | the same names and answers; `Sequence` also has `description`, `stops`, `in_menu` |
| `page_motion*` | **not moved** (0572e's, still in `tasks/0572/`) |

Existing functions with a new optional last argument `lib`: `values`, `joints_of`, `position_of`, `start_from`,
`step_values`, `step_values_from`, `samples`. `to_data` / `from_data` round-trip child rows (`{"kind": "LEAD", "child",
"from", "to", "start", "end", "easing", "stage"}`; a (machine, name) key as a list), `stops` and `in_menu` – both
written only when they say something, so a plain lead motion's data is exactly today's. `end_labels` of a composite:
"0 %" / "100 %".

### Words for 0572c (the guide and the warning line)

**The rule, for the guide:** "A bar can run another lead motion – all of it, part of it, or backwards. Before its bar
starts, that lead motion stands where its bar begins; after the bar, where it ends. When two bars move the same joint,
the bar that started last has it: the joint stays where the last bar left it until the next bar starts, and then
follows that bar. If the next bar starts somewhere else, the joint jumps there – the warning line says so. Lead
motions can sit inside each other up to 4 deep."

**Sentences** (`_` = names, `n` = numbers):
- overlap: "“_” and “_” both move _ between n % and n %: from n % the later bar (“_”) has it." – two bars of one
  child: "Two “_” bars both move _ …"
- jump: "_ jumps at n % (by −0.6): “_” starts it from another place." – the size through `unit_of` (e.g. "by −34.4°")
- missing: "“_” is no longer there – pick another lead motion or remove the bar."
- itself: "“_” cannot run itself."
- loop: "“Set up for work” already runs “Outriggers” (Set up for work › Outriggers): a lead motion cannot end up
  running itself."
- too deep: "Too deep: “_” would make 5 lead motions inside each other – at most 4."
- none such: "There is no lead motion “_”."
- In a `Sequence` a (machine, name) key is written "Crane 2 › Boom up".

### For 0572b (the app)

- **The lookup:** pass `lib` = a function name → core lead motion (e.g. `lambda n: to_core(scene.fresing.lead_motions.get(n))`
  with None for a missing one – or build a dict once per call). Every function takes it as its last argument.
- `values(lm, pct, lib)`, `joints_of(lm, lib)` (= `leaf_joints` for the ~20 `r.joint` places), `position_of(…, lib=)`,
  `start_from(…, lib=)` / `step_values_from(…, lib=)` for the LEAD step.
- `child_positions(lm, pct, lib)` → `{child name: %}` (nested too) – set each child's slider and its "moved by".
- `used_in(name, all_lms)` → the composites that run it (Delete question), `children_of(lm, lib)` (◆ / Delete),
  `problems(lm, lib)` (one line per bad row), `can_hold(parent, child, lib)` (the Add list).
- `is_child(row)` reads `row.kind == "LEAD"`: an `FRLeadRow.kind` enum item named `LEAD` works directly; a `ChildRow`
  has `child`, `child_from`, `child_to`, `start`, `end`, `easing`, `stage`.
- Stops: `LeadMotion.stops` (`Stop(name, at)`), `stop_named`, `seconds_to(lm, p_from, p_to)`; `in_menu` +
  `not_in_menu(lms)` → `show_every_function(…, leave_out=)`.

### Tests and runs

- `tests/test_lead_motions_compose.py` 25 tests, 0.7 s: the prototype's cases (the owner's example at 0 / 30 / 60 /
  87.5 / 100 %, all at once, one after another equal / by time / pauses / overlap, partly / backwards, overlap + jump
  words incl. units, holds without overlap, a joint row beside children, nesting two levels, loop refused + never
  hangs, too deep + 5th level skipped, missing child, way back, Record, stops at bar ends, a Sequence over two cranes
  with events, drag cost) plus: joint rows only = today (200 random, `==`), child rows without a lib, a lib as dict /
  list / function / failing function, Add pause, Put it after, two bars of one child, `child_positions` nested and
  with two bars, levels above in the depth check, `position_of` / `start_from` / `samples` / `step_values*` with a
  lib, stops staying when bars move, `show_every_function(leave_out=)`, `to_data` / `from_data` old (= today's data)
  and new (+ a Sequence key through JSON).
- Locally: the 81 tests of `test_lead_motions*.py` + `test_web3d_lead*.py`, and the lane's other files
  (`test_anim_edits_2`, `test_anim_keeps_edits`, `test_build_tagged_only`, `test_client_view_lock3`,
  `test_units_texts_cnc_motion`, `test_update_keeps_objects`, `test_user_keys`, `test_workspaces_round3`) and
  `tasks/0572` (the prototype's 21) – all green.
- GitHub: no lane run (the code went up in one push), 1 `[full run]` (47933815986, green – 246 min from start to end because
  GitHub was full: test groups 9 and 10 waited ~3 h for a runner), then after the claim one more full run (47993977240, green, 37 min – main had brought `props.py`, `ui.py`,
  `animation.py`, so no catch-up) and a docs run on main (47998852197: released 0.2.418, the old-version update check
  green). The claim took ~3 h to get: five other tasks claimed first.

### Open points

- `jumps` / `overlaps` sample a child at 41 points of its range to see which joints it really moves: a joint that
  moves and comes back within 1/40 of the child's range could be missed by `overlaps` (`jumps` is exact – it compares
  the values just before and at each bar's start).
- `add_pause` stretches a bar that runs across the pause's place (it starts before and ends after the end of the row
  the pause follows): nothing else moves there, but that bar does. "One after another" with `pauses=` has no such case.
- One after another "by time": a joint row (no own pace) counts as the default 4 s.
- `can_hold`'s depth check needs a dict / list `lib` to see the lead motions above the parent; with a function lookup
  it counts only downwards.
