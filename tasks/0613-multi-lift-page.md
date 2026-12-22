# 0613 – Multi-crane lift M5: the 3D page and the clip (0613a – 0613d)

## Lead's review (14 Dec 2026 23:4x) – this file is the brief of 0613a, 0613b, 0613c, 0613d

- **The owner's answers to DESIGN §6:** asked one by one 14 Dec 23:3x – 23:5x – Q1 share bars always under the lift's slider · Q2 a panel
  with each crane's share bar bottom-left, on by default in a video with a lift · Q3 the hoist ropes on the page in
  this task (0613c).
- **Lead's answers:** (1) tour stop: a small set "multi-lift page" on 0610's beam in 0613a (don't wait for 0611, not
  briefed); (2) followers fix every library-crane page – one line in the CHANGELOG / What's new, no separate P0 ship;
  (3) **0678 is done** (findings, `tasks/0678-web-3d-page-round-2.md` B1): read it. The reeved rope on the page is
  **0613c's**; row **0735** (3D page: lifting) then does only the gear, slings, box loads and crane mats, on 0613a's
  `objects()` hook.
- **Order:** **0613a waits for 0695 and 0718 merged** (0695 edits `core/web3d_lead.py` and `fr_page.js`, 0718
  `web3d.py`) → 0613b ∥ 0613c ∥ 0613d (one owner per file: b `fr_player.js`, c the rope files + `fr_page.js`'s rope part,
  d the video files). 0613a = with a version (the followers fix shows).
- **0584c's rules apply** (they may post-date the draft): never a version number on the branch – `since="next"`,
  `changes/<task>.md`, the claim by `python3 tools/ci_status.py --claim --when-free` in the background, then
  `tools/stamps.py --land`. Where a piece below says "merged with a version" / "no version", that is the land step's
  job (`--claim --no-version` for an API piece that ships nothing visible).
- **Take files from the prep branch with `git show origin/<prep branch>:<file>`; never merge the prep branch.**
- **Running beside it (14 Dec 23:xx – re-check `git for-each-ref` at your start):** 0623b (`ui_maker_workshop.py`,
  `maker_simple.py`, `props.py` FRMaker, `ops_maker_cranes.py`) · 0623c (`maker_cranes.py`, `maker_workshop_draw.py`,
  `ops_maker_workshop.py`) · 0699 (`maker_doors.py`, `core/workshop_doors.py`, `joints.py`) · 0690 (gear window:
  `gear_nodes.py`, `gear_window.py`, `ops_gear.py`, `ui_gear.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_pictures.py`) · 0691 (`lifting_plan.py`, `lifting_path.py`, `core/lifting_sheet.py`) · 0693 / 0715
  (`paths*.py`) · 0695 (`core/web3d_lead.py`, `web/fr_page.js`) · 0702 (sea) · 0703 (`queue.py`) · 0704 (asset picker
  files) · 0706 (backups) · 0708 (`models_listing.py`, `copy.py`) · 0711 (`travel_check.py`, `pick.py`) · 0713
  (lessons) · 0714 (decals) · 0718 (`web3d.py`, `ui_web3d.py` – merging) · waiting: 0700 (`maker_workshop.py`,
  `ops_maker_workshop.py`, `maker_simple.py`, `props.py` `_ws_*`), 0705 (units), 0623d. In a shared file: your
  functions only; whoever merges second merges `main`.


**Was the draft of prep P0613 (`tasks/0613_prep/`, prototype on `prep/0613-multi-crane-page`); now the brief.**

Split proposed in `DESIGN.md` §4: **0613a** (P0 API + fixes) first, then **0613b** (bars on the page) ∥ **0613c** (rope
on the page) ∥ **0613d** (the clip), the worker of 0613a doing P4 (PC check, function entry, guide) – or one task with
subagents if the lead prefers (pieces b–d have one owner per file).

---

# 0613a – Multi-crane lift M5a: the lift on the 3D page – followers, the load, the reeving, the share data

**Who:** worker · **Status:** can start (lead, 15 Dec: what it waited for has merged; who runs beside you: TASKS.md, "Wave 15 Dec") · **Branch:** `task/0613a-multi-lift-page`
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

---

## Report – 0613a (15 Dec 2026, Claude Code on the web, 4 cores; nothing measured on the owner's PC)

**What changed** (prototype of prep 0613 taken with `git show`, then):
- `blender/web3d_lead.py`: followers on the page – **only where needed** (DESIGN §5 measured): a follower is a page
  joint of its own (`of` + `k`/`c` or `xs`/`ys`) when it rides on a page joint its top does not ride on (a crane's hook
  swing: follows Luff, rides on Telescope); every other follower stays baked into its top's clip, as before; a
  follower of a top that moves no part itself (a cable's speed) is always baked (with the prototype's rule it would
  have stood still on the page: `of` −1). A turning joint – or a turning follower baked into it (the hoist drums) – is
  read every 5°. `ST.lead.lifts` from `lifting_multi_table` (remade when not ready).
- `core/web3d_lead.py`: `follower_value`, `with_followers`, `lift_entry` / `_thin`, `lift_at` (the page's twins).
- `blender/web3d.py` `objects()`: load boxes and the reeving's plain meshes go on the page. `web/fr_page.js`
  `jointValues`: followers after the sliders.
- PC-check line `web3d.multi_lift` (order 1365); tour set `multi_lift` + stop `multi_lift_page` (order 607 / 813);
  0610's set-up is now ONE function, `tour_sets/multi_lift.set_up_beam`, used by the tour and by `pccheck.checks.
  _tandem_beam` (moved there from `lines/lifting.py`: `lifting.multi_slider` / `multi_sheet` use it unchanged). Function
  entry `web.multi_lift`, guide `#web3d-multi-lift`, a search line + guide question, `changes/0613a.md`.

**Tests:** `tests/test_web3d_lead_followers.py` (8: AT-40 with luff + telescope + hook swing by a **table** (freed), Slew
as a baked ratio follower, Hoist following an empty "Speed" joint; page = Blender ≤ 0.5 mm at 10/30/50/75/100 %; page =
twin in Chromium to 1e-9; with followers baked as before 5 of 8 fail) · `tests/test_web3d_multi_lift.py` (10: the
prototype's – 0610's beam, every part ≤ 0.5 mm, drums ≤ 10 mm, Chromium; shares within 0.05 t / 0.5 %-points / 0.06° of
the drop-down's at 201 positions). Existing lead-motion page tests, player, Film, guide: 114 passed. PC check
`web3d.multi_lift`, `lifting.multi_slider`, `lifting.multi_sheet`: 3/3 OK. Tour stop Go + check, its clash test: pass.

**Measured (web machine, 4 cores, export with live light; `main` edf1a4d → this branch):**

| Model | Export | Page (html) | Page joints |
| --- | --- | --- | --- |
| Test crane, 2 lead motions (no followers) | 2.0 → 2.1 s | 1.515 → 1.516 MB | 2 → 2 |
| 0610's tandem beam (two AT-100s) | 3.6 → 4.1 s | 1.74 → 1.81 MB | 8 → 11 |
| Stress model, 11,228 parts, Draft, + 5 followers (davit, 4 doors) and a "Crane" lead motion | 61.3 → 58.7 s | 3.44 → 3.44 MB | 3 → 3 |

With every follower freed (the prototype) the stress model took 94 s (+54 %, measured while other tests ran) and the
beam 6.8 s with 23 page joints – hence the rule above.

**Runs:** 4. Full run 1 red: two of my faults (a temp folder name read as a saved `fr_` field; one search-word line over the limit of 100) + the known 5 ms Lead motions drop-down clock check. Full run 2 green (108.7 min – GitHub short of runners). After the claim (0.2.575) the land step's merge stopped on `tests/data/tour_dump_0585d3.json` (written again) → full run 3 red: two browser skips in one piece (my two tests skipped with "no browser" instead of the reason the summary expects – fixed). Full run 4: one real-app piece (settings, lessonlay, units, importagain – all 31/31 passed) cancelled at its 15-min time-out on a slow runner; that job re-run alone → green. Main fast-forwarded to 873b87b8. **Open:** the share bars on the page (0613b), the rope (0613c), the clip (0613d). The beam's load
box and sheaves are plain meshes; a gear-window set's gear (0735) not tried. Mechanisms / cylinders still follow inside
their leader's clip (≤ 0.1 mm here, not proved in general).

## Report – 0613b (21 Dec 2026, Claude Code on the web, 4 cores; nothing measured on the owner's PC)

**What changed:** `web/fr_player.js`: under a lift's master slider one line per crane – name · bar · "6.0 t · 50 %" ·
"use 49 %" · "0.3°" –, rows by the rule of `core.web3d_lead.lift_at`; amber / red from the lift's table, with ⓘ / ⚠
beside the name; numbers in the page's units, following the Measure panel's unit button; `page.liftState(i)`. Also: the
guide paragraph + picture, one sentence of the tour stop `multi_lift_page`, `changed` on `web.multi_lift`,
`tests/test_web3d_lift_bars.py` (4). No new PC-check line (`web3d.multi_lift` checks the page's share data).

**Checked:** the real export of 0610's beam in Chromium: rows = `lift_at` at 0 / 1.75 / 50 / 100 %; wide and 390 px
pictures looked at; no sideways scroll at 390 x 740 and 740 x 390. The page is dark-panelled in every theme, so there is
one look. **Found, not changed:** on a phone held sideways the first-visit hint sits under the Motions panel, with or
without bars.

**Runs:** 3 (full 11.3 min, catch-up 9.5 min, docs run on `main` with the release). **Released:** 0.2.610.
**Model:** brief Sonnet · Medium – fits.

## Report – 0613c (21 Dec 2026, Claude Code on the web, 4 cores; nothing measured on the owner's PC)

**What changed**
- New `blender/web3d_rope.py` + `core/web3d_rope.py`: "FR rope <crane>"'s line is split by its vertex groups (drum /
  head / block) and each point stored in the coordinates of a page node that rides on the same joint -> `ST.ropes`
  (radius, sides, colour, nodes, points). Any crane with a reeved rope, single or in a multi-crane lift.
- `web/fr_page.js`: `setupRopes` / `updateRope` draw the tube again after every pose (sliders, animation, Film), only
  when a node moved; `drawTube` taken out of `setupTubes` (hoses and cables draw through it as before).
- `blender/web3d.py`: a small hook; the result line says when a rope could not go along.
- PC-check line `web3d.multi_lift` and tour stop `multi_lift_page` now check the two ropes; function `web.hoist_rope`;
  guide section "web3d-hoist-rope" and a search question.

**Tested and measured** (`tests/test_web3d_rope.py`, 12 tests)
- Within 1 mm of Blender's evaluated rope at 10 / 30 / 50 / 75 / 100 % of the slider for both cranes, at two slider
  positions of a single crane and at three Film frames – in the Python twin and in a real browser (Chromium).
- 2,972 and 3,302 bytes for the two cranes (limit 5 KB). The two-crane page: 1.84 MB, export 5–7 s.

**Open points**
- The rope wound **on** the drum keeps the thickness it had at the export; only the falls and the run to the drum move.
- A rope is left out when the crane's superstructure or sheaves are hidden (the export's result says so).
- Exploded views of a crane with its rope were not tried. The rope is drawn by our page only: other viewers of the
  `.glb` do not show it.
- For the lead: 0735 waited for this – the rope is on the page now.

**Model / effort:** Opus · Medium was right. **GitHub runs:** 2 full runs, both green (11.5 and 11.2 min): the `[full run]`, and the landing, which ran full because 0613b had edited the same tour text (a conflict settled by hand). Landed by the claim path: the task was already queued when 0584e switched to the merge train.

## Report – 0613d (22 Dec 2026, Claude Code on the web, 4 cores; nothing measured on the owner's PC)

**What changed**
- A video of a multi-crane lift gets a panel at the bottom left: per crane its share ("West 6.0 t · 50 %"), how much of
  its limit is used, its rope's off-plumb angle, and a bar. On by itself; off with 6 Animation > Finishing > "Each
  crane's share (multi-crane lift)". Also in the camera view ("Show in the camera view") and the Time test's picture.
- New `core/lift_overlay.py` (the panel, no Blender) and `blender/video_lift.py` (the slider's % per frame from the keys
  Build wrote, the rows from the lift's table, the strips); small hooks in the video, queue, quick look, e-mail clip
  and product video code. New saved choice `FRAnimation.fin_lift` (default on).
- PC-check line `video.multi_lift` (skipped on GitHub's Windows: a long render), tour stop `multi_lift_film`, function
  `animation.lift_shares`, guide section "lift-shares" with a search question.

**Tested and measured** (`tests/test_video_lift.py`, 23 tests)
- 0610's 12 t beam as a 10 s clip through the render queue (251 frames, 960 x 540): **41 strips over 226 frames**; no
  panel before the lift; just after lift-off and half way both cranes read 6.0 t · 50 %. Only 4 frames were really
  rendered (37–45 s each on the processor, the whole film would take ~3 h); the others were copies of a rendered frame
  that the queue took over. The panel and the encoding were the real path.
- Tick off: no panel, the clip as before. Tour clash check of the set: 0 clashes. PC-check line: OK in 73 s.

**Open points**
- A bar turns amber by the app's own status; on the test cranes that includes "limit not entered".
- Frames saved as PNG pictures do not get the panel, only the video.
- For the lead: `tests/test_client_pin.py::test_the_stored_value_is_a_salted_hash_never_the_digits` fails by pure chance
  (the random salt can contain "4821"); it cost this task a re-run and 0657b one before.
- For the lead: `docs/SEARCH-WORDS.md` is at its limit of 110 rows; no row was added (the question is found without).

**Model / effort:** Opus · Medium was right; no subagents. **GitHub runs:** 3 full runs. The first `[full run]` was red
for a real gap (the tick missing in the Animator workspace), the second green after one re-run (the PIN test), the
landing ran full (a conflict in two test data files settled by hand) and was green after one re-run (Edge's debugging
connection timed out in `heavy.web3d_turn` on Windows). Landed by the claim path as 0.2.616; ~2 h 20 min in the queue.
