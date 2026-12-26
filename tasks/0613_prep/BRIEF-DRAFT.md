# BRIEF DRAFT – lead review (prep 0613, 14 Dec 2026). Not a task brief yet: the lead turns this into the real brief(s).

Split proposed in `DESIGN.md` §4: **0613a** (P0 API + fixes) first, then **0613b** (bars on the page) ∥ **0613c** (rope
on the page) ∥ **0613d** (the clip), the worker of 0613a doing P4 (PC check, function entry, guide) – or one task with
subagents if the lead prefers (pieces b–d have one owner per file).

---

# 0613a – Multi-crane lift M5a: the lift on the 3D page – followers, the load, the reeving, the share data

**Who:** worker · **Status:** open · **Branch:** `task/0613a-multi-lift-page`
**Started by:** lead (study 0573 pick 13; prep P0613 `tasks/0613_prep/`) · **Model:** Opus · effort Medium
**Area:** `fresing_render/core/web3d_lead.py`, `fresing_render/blender/web3d_lead.py`, `fresing_render/blender/web3d.py`
(`objects()` only – a core file: your push runs full), `fresing_render/web/fr_page.js` (`jointValues` only), new
`tests/test_web3d_lead_followers.py`, `tests/test_web3d_multi_lift.py`; PC-check line in `pccheck/lines/web3d.py`;
the function entry; a guide paragraph in the 3D-page section.
**Not:** `fr_player.js` (0613b), the rope (0613c), video / queue (0613d), `lifting_multi*.py` (call them), study 0678's
findings (running – read its report if it is done).

## Goal

A multi-crane lift exported to the 3D page plays as in the app: the master slider moves both cranes, the hooks and the
load exactly where the app has them, and the page holds each crane's share for the bars.

## Background

- Prep 0613 (`tasks/0613_prep/DESIGN.md`, prototype `prep/0613-multi-crane-page` – take its four files and its test):
  today the load box and the reeving are not on the page, the hook blocks are up to 0.33 m off (a follower baked into
  its leader's clip), the drums turn too coarsely. Measured with the prototype: ≤ 0.11 mm, the beam ≤ 0.5 mm, the bars'
  table 659 B within 32 kg of the drop-down; export 3.4 → 6.7 s on two AT-100s.
- The master, its children (`menu: false`) and the events as stop chips already reach the page (0572e).

## Do

1. Take the prototype; make followers' freeing **only where needed** if the stress model shows the cost (DESIGN §5:
   measure first – the export with all followers freed and with only turning / non-parallel ones).
2. Followers on the page: `of` + `k` / `c` or `xs` / `ys`; a follower of a follower; a top that moves no part (`of`
   −1); `extras.fr_lead` the same.
3. `ST.lead.lifts` from `lifting_multi_table` (remake when not ready – a reopened project); additive keys only.
4. Tests: the single test crane with luff + telescope + a hook-swing follower (page = Blender ≤ 0.5 mm, twin = page in
   Chromium); a table follower; 0610's beam (the prototype's 10 tests); the old lead-motion page tests unchanged.
5. PC-check line `web3d.multi_lift`, function entry `web.multi_lift` (family web), guide paragraph.

## Done when

- [ ] every plain part within 0.5 mm of Blender at 10 / 30 / 50 / 75 / 100 % on 0610's beam (drums ≤ 10 mm), in Python
      and in Chromium; the load and the sheaves on the page
- [ ] `ST.lead.lifts` within 0.05 t / 0.5 %-points / 0.06° of `ui_lifting_multi.rows` at 201 positions
- [ ] export time and page size before / after on the crane, 0610's beam and the stress model in the report
- [ ] tests, PC-check line, function entry, guide; full run green; report

---

# 0613b – Multi-crane lift M5b: the share bars on the 3D page

**Model:** Sonnet · effort Medium · **Waits for:** 0613a · **Area:** `fresing_render/web/fr_player.js` only, a Chromium
test `tests/test_web3d_lift_bars.py`, guide picture of the page.
Under a lift's master row: per crane name · bar (share of the load) "6.0 t · 50 %" · "use 49 %" · "0.3°", red / amber
as the app; the rows from `ST.lead.lifts` with `lift_at`'s rule (straight lines, the nearer sample's status);
`page.liftState(i)`; 390 px wide still fits (no sideways scroll); light and dark. **Done when** the page's rows =
`core.web3d_lead.lift_at` at 0 / 1.75 / 50 / 100 % in Chromium, and the picture is checked.

# 0613c – Multi-crane lift M5c: the hoist rope on the 3D page

**Model:** Opus · effort Medium · **Waits for:** 0613a · **Area:** new `core/web3d_rope.py`, `blender/web3d_rope.py`,
the rope part of `web/fr_page.js` (with `fr_tubes.js`'s rings), tests.
The reeved rope (0232) as points per vertex group in the coordinates of a page node that rides the same hook object
(DESIGN §3 P2), joined into a tube after every `leadPose` and in the Film; also a single crane's page. **Done when** the
rope's points on the page are within 1 mm of Blender's evaluated rope at 5 slider positions (both cranes) and a Film
frame, ≤ 5 KB per crane.

# 0613d – Multi-crane lift M5d: each crane's share over the clip

**Model:** Opus · effort Medium · **Waits for:** 0613a (the table / `lift_at`) · **Area:** new `core/lift_overlay.py`,
`blender/video_lift.py`; one hook in `blender/video.py` (a Finishing field `lift_track`), one in `blender/queue.py`;
the tick in the video's finishing (`props.py`: one field, `fields.json` marked).
A Lead motion step of a lift's master → the slider % per frame from the slider joint's keys → the bars' rows → runs
where the shown text does not change → a bars PNG + a text strip per crane per run, bottom-left box; the table made in
a background Blender after a reopen. **Done when** a queued 10 s clip of 0610's beam shows the panel (a frame read at
the lift-off and at 50 % shows 6.0 t · 50 % per crane), the strips' count is in the report, the tick off gives the clip
as before; PC-check line `video.multi_lift`; guide.
