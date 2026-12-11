# 0572e – Lead motions L5: the 3D page – a lead motion made of lead motions on the page (child rows, the menu tick, named stops as chips)

**Who:** worker · **Status:** open – can start (0572b done 0.2.427, 0480g done 0.2.420) · **Branch:** your own
(`task/0572e-lead-motions-page` or the session's)
**Started by:** lead, 10 Dec 2026 (study 0572 picked 7 Dec 21:46, all ★; report §5 and §7 B5) · **Model:** Sonnet ·
effort Medium
**Area:** `fresing_render/core/web3d_lead.py` (`motion_entry` and the page twins), `fresing_render/blender/web3d_lead.py`
(which lead motions go in, `at`), `fresing_render/web/fr_page.js` (`prepareLead`, `motionValues`, `jointValues`),
`fresing_render/web/fr_player.js` (the Motions panel: rows, stop chips, "moved by …"), `tests/test_web3d_lead.py`,
`tests/test_web3d_lead_blender.py`, the PC-check line `web3d.lead_motions`, the function entry `web.lead_motions`, the
guide section `#web3d-motions`.
**Not:** `core/lead_motions.py` – **0609 (multi-crane M1) is changing it right now** (`to_data` / `from_data`, a
`Sequence` with events, `stops_at_events`): call it, don't change it; a real bug there goes in your report, not in a
fix. The edit window with bars = 0572c; ◆ in the app's drop-down, stop chips in the app, Show in the menu's UI, the
Client view = 0572d; a `Sequence`'s **events** on the page (lift plans, 0573 / 0609 / 0610) = later, not here; the
clash check along the slider = later (pick 11).

## Read first

- `tasks/0572-study-lead-motions-of-lead-motions.md`: **the owner's picks table at the top** (picks 1, 6, 8, 9 are
  yours on the page), report §1 (the data and the rules), **§5 "3D page"** (your design), §7 (you are B5).
- `tasks/0572a-lead-motions-core.md` **Report**: "The API" (`values`, `position_of`, the lookup `lib`, `is_child`,
  `Stop`), the table that says `page_motion*` was **not moved** – it is yours.
- `tasks/0572/lead_compose.py` l. ~478 **`page_motion_values`** (the Python twin of the recursion you write in JS) and
  `tasks/0572/page_check.*` + `make_page_data.py` (the study's page check – reuse its idea for your test).
- `tasks/0572b-lead-motions-app.md` Report (the saved fields: `FRLeadRow.kind` / `child` / `child_from` / `child_to`,
  `FRLeadMotion.stops` / `in_menu`; what it did in `blender/web3d_lead.py` – leaf joints only).
- CLAUDE.md section 6 (PC-check line, function entry, guide, tour – "a task that changes what the owner sees").

## Facts on `main` (lead, 10 Dec 23:4x – check, don't trust)

- `core/web3d_lead.motion_entry(lm, joint_ids, at, ends)` (l. 138) writes `{"name", "about", "seconds", "rows": [{"j",
  "v0", "v1", "start", "end", "easing"}], "at", "ends"}` and **keeps only rows whose `r.joint` is in `joint_ids`** – a
  child row is dropped today, so a composite reaches the page with no rows. `blender/web3d_lead.py` l. 178 calls it.
- `fr_page.js` (task 0310): `prepareLead` l. ~2231 (rows filtered by `leadJoints[r.j]`), `motionValues(m, pct, out)`
  l. ~2209, `jointValues` l. ~2262 (the motion moved last wins a joint – `used`), `leadPose` l. ~2271; the `?lead=k:%`
  link l. 14. `fr_player.js` l. ~997: the Motions button and its panel (a row per lead motion: name, "moved by …",
  slider between its end labels, ▶, Back to start).
- `core/web3d_lead.joint_values` / `mixed` are the Python twins of `jointValues` / `leadPose` (tests compare them).
- PC-check line `web3d.lead_motions` (`pccheck/checks.py` l. 6354, since 0.2.238): the crane, three joint-only lead
  motions. Function entry `web.lead_motions` (`core/functions.py` l. 991), guide `<a id="web3d-motions">`
  (`docs/USER-GUIDE.md` l. ~6504), tour `("web3d",)`.
- No running branch touches `core/web3d_lead.py`, `blender/web3d_lead.py`, `fr_page.js` or `fr_player.js` (lead,
  10 Dec 23:4x, every branch's diff against `main`).

## The work

1. **Child rows in the data** (study §5): `motion_entry` writes a child row as `{"m": k, "from", "to", "start", "end",
   "easing"}`, `k` = the child's index in `ST.lead.motions`. Every lead motion a composite needs goes into the data,
   also one whose "Show in the menu" is off – that one gets `"menu": false` (written only when false). A lead motion
   of joint rows only, without stops, with the menu tick on: **exactly today's entry** (a test compares the JSON).
2. **Stops:** `"stops": [{"name", "at"}]` on a lead motion that has any (written only then).
3. **`at`** (the export pose's slider position) through `core.lead_motions.position_of(lm, current, lib=…)` with the
   lookup, so a composite gets its position too.
4. **`fr_page.js`:** `motionValues` recurses into child rows (part of the child's range, backwards, the window and
   easing; ~15 lines per the study) with the **same rules** as `core/lead_motions.values` (the later bar wins a joint;
   4 deep at most – the data never holds a loop, but stop at depth 4 anyway). `prepareLead` keeps child rows.
   Move `page_motion_values` from `tasks/0572/lead_compose.py` into `core/web3d_lead.py` as the Python twin.
5. **`fr_player.js`, the Motions panel:** a row only for lead motions with the menu tick on; under a lead motion with
   stops, its stops as small chips – a click plays the slider to that stop over the motion's own pace (as ▶ does) and
   stops there. **Children follow** (pick 8): moving a composite moves its children's sliders on the page and they
   show "moved by <composite>", as in the app. `?lead=k:%` keeps working (k = the index in `ST.lead.motions`, also for
   a motion not in the menu).
6. **The joint clips are unchanged** – a composite's values stay inside its children's ranges (study §5); say in the
   report whether you saw any case where they don't.
7. **Guide, PC check, function entry:** the `#web3d-motions` section gets a paragraph (a lead motion made of lead
   motions moves on the page as in the app; stops as chips; a motion not in the menu still moves inside another), the
   function entry `changed=` your version, the PC-check line `web3d.lead_motions` gets a composite with a stop on the
   crane (or a new line `web3d.lead_composite` – your choice, say why; raise `MIN_LINES_FULL` if new). Tour: if the
   `web3d` set's stop checks the page's motions, make it show a composite too.
8. Measure on the test crane and on the stress model (or the biggest page model the tests use): the page's size and
   one slider drag's time with a composite of 3 children, before / after.

## Tests

- Python twin vs `core/lead_motions.values` on random composites (whole, part, backwards, 2–4 deep, overlapping bars,
  pauses): the same joint values within 1e-9.
- The JS against its twin: run `fr_page.js`'s `motionValues` / `jointValues` in node (as `tasks/0572/page_check.js`
  did) on the same cases – the same values.
- The exported entry: joint-only data byte for byte as before; a composite's child rows, `menu`, `stops`, `at`.
- `test_web3d_lead_blender.py`: the crane with a composite and a stop, exported; the page at a stop gives the app's
  places within 0.5 mm (as the 0310 check does at 50 %).

## Done when

- A composite lead motion moves on the 3D page exactly as in the app (twin tests, node tests, the crane's places).
- Hidden-from-menu motions are in the data, not in the panel; stops show as chips and play to their place.
- Joint-only pages unchanged (byte-for-byte test); `?lead=` links work.
- Guide paragraph, function `changed=`, PC-check line, tour (if needed); page-size and drag numbers in the report.
- The usual: lane runs while building, one `[full run]`, claim, catch-up, merge (CLAUDE.md section 2).

## Report (filled in by the chat that did the task)

**What changed.** `core/web3d_lead.py`: `motion_entry(…, kids)` writes child rows `{"m","from","to","start","end","easing"}`, `"menu": false` (only when off) and `"stops"` (only when any); `motion_values` / `child_positions` = the Python twins of the page's recursion; `joint_values` runs over composites. `blender/web3d_lead.py`: every lead motion that moves a page joint goes in (also one not in the menu), indexes = place in the list, `at` through `position_of(lib=)`. `fr_page.js`: `motionValues` recurses (4 deep, loops left out, later bar wins), `childPositions` makes the children's sliders follow (`fby` = "moved by <composite>", cleared when the child itself moves), `playToStop`, test hooks `page.motionValues` / `page.childPositions`. `fr_player.js`: no row for `menu` false, stop chips, count = rows shown. Guide paragraph in `#web3d-motions`; PC-check line `web3d.lead_motions` got a fourth lead motion "Set up" (hidden child, two stops).

**Tests.** New `tests/test_web3d_lead_composite.py` (twin vs `core/lead_motions` on 80 random libraries incl. loops: within 1e-9; the page's JS vs the twin in Chromium; entry JSON of a joint-only motion byte for byte; the panel: rows, chips, children follow, `lead=` link); `test_web3d_lead_blender.py`: the crane with a composite + hidden child + stops, page vs app within 0.5 mm at 25 / 50 / 75 / 100 % and after a child moved by hand. Existing lead, player, xview, functions and guide tests pass.

**Measured (4-core web machine, the tiny test page – the stress model is not available here).** One slider move: composite of 3 children 22 µs, 3 flat joint rows 11 µs (3,000 moves). Page code +5.5 KB (`fr_page.js` +3.6, `fr_player.js` +1.8). A composite adds no clip, only its rows to the page data. Joint clips unchanged; I saw no case where a composite's values leave its children's ranges.

**Open / decisions.** (1) Tour not changed: the `web3d` stop checks every lead motion of the set reaches the page (a composite is one more); changing the shared lead set would touch the "Every function" animation – the PC-check line covers the composite. (2) A child that follows a composite shows "moved by <composite>" (brief + study mock); the app shows nothing there while its joints match – one line to change if the owner wants the page to match. (3) After Back to start the composite can say "moved by <child>" (the page's old used-order rule, same for flat motions). (4) No change in `core/lead_motions.py`; no bug found there.

**Runs.** One `[full run]`; its 7 Windows pieces failed only because the build job queued over 15 min (GitHub's job cap, memory note), re-run → green.

