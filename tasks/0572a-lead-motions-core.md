# 0572a – Lead motions L1: the core – a row may run another lead motion (the later-wins rule, loops and depth, warnings in words, the buttons' maths, stops, the way back, Record; a machine-free Sequence + events for 0573)

**Who:** worker · **Status:** can start (7 Dec 2026) · **Branch:** your own (`task/0572a-lead-motions-core` or the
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
