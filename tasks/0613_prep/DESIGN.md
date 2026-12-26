# 0613 prep – Multi-crane lift M5: the 3D page and the clip (DESIGN)

**Prep session, 14 Dec 2026** (Claude Code on the web, 4 cores, Blender 5.2.3 as a Python module, headless Chromium for
the page; nothing measured on the owner's PC). Read with: study 0573 (pick 13 "dropdown-and-client" → 0613), 0610's
report (the lift item, `lifting_multi_table`), 0572e's report (child rows, stop chips on the page).
**Prototype:** branch `prep/0613-multi-crane-page` (never merged), test `tests/test_prep0613_multi_page.py` (10 tests,
17 s), the probe's log `probe_run.log` here.

## In short

- **Today a multi-crane lift on the 3D page is broken in three ways** (0610's tandem beam, two AT-100s, exported from
  `main` at 0.2.523): the **load is not on the page** (a load made with *Make a load box* is no "part"), the **hoist
  ropes, sheaves and drums are not on the page** (the reeved rope of 0232), and the **hook blocks drift up to 0.33 m**
  from where the app has them. The master slider itself, its child rows and the events as stop chips already work
  (0572e) – the children are hidden from the menu, as in the app.
- **Why the hooks drift:** "Hook swing" *follows* "Luff" (it keeps the hook plumb). The page bakes a follower into its
  leader's clip, which is only right while nothing else moves; with the telescope out the hook's counter-turn is about
  the wrong point (error = luff angle × extension). The same fault is on every page of a library crane whose luff and
  telescope both move – not only multi-crane lifts.
- **Prototype fixes, measured:** followers become **joints of their own on the page** (the page works out their value
  from the top joint: `k·v + c` or the table) → every part **≤ 0.11 mm** at 10 … 100 % (was 333 mm), the same in the
  Python twin and in Chromium (joint values equal to 1e-16). Load boxes and the reeving's rigid parts go on the page →
  the beam within 0.5 mm. A turning joint gets a read value every 5° (the hoist drums: 130 → ≤ 8 mm; 2° would give
  ~1–2 mm, expected, not measured). **Share bars** as a thinned table `ST.lead.lifts`: **659 bytes** for the lift,
  within **32 kg / 0.12 %-points of use / 0.044°** of the drop-down's bars at 401 positions.
- **Cost:** export 3.4 → 6.7 s (8 → 23 page joints: every follower, the telescope stages too, and the drums' finer
  reads), page 1.74 → 1.86 MB (+7 %). Existing lead-motion page tests (22) and 0610's app test pass on the prototype.
- **Still missing for a good page:** the **rope itself** (design below, not prototyped) and the **bars on the page**
  (player code). The **clip** (share bars over the video) is design only.

## 1. What the page has today (measured on the prototype's base, `main` 8bad26e)

| What | Today | Prototype |
| --- | --- | --- |
| Master slider in the menu, crane phases hidden (`menu: false`), events as stop chips | yes (0572e) – "Start", "Off the ground", "End" | same |
| The load (a *load box*, `fr_load_box`) | **not on the page** | on the page, follows the slider (≤ 0.5 mm) |
| Reeving: head / block sheaves, drum, drum rope (`fr_reeved`, plain meshes on joint motions) | **not on the page** | on the page, ride their joints |
| The reeved rope "FR rope <crane>" (a line of 123 points in 3 vertex groups drum / head / block, moved by Geometry Nodes hooks) | not on the page | not yet – §4 |
| Hook blocks | **up to 333 mm off** (100 %), 71 mm at 50 % | ≤ 0.11 mm |
| Hoist drums (turn ~20 times) | (not on the page) | ≤ 7.7 mm (5° per read value) |
| Each crane's share / use / rope angle | no | `ST.lead.lifts` data (659 B); bars not drawn yet |

Slings / legs of the hang are not drawn as objects by 0610's lift (nothing to export); a lift on a gear-window set has
its gear as parts (not tried here).

## 2. Files and owners

| File | Change | Piece |
| --- | --- | --- |
| `core/web3d_lead.py` | `follower_value`, `with_followers` (used by `page_places`), `lift_entry` + `_thin`, `lift_at` (twins of the page) | P0 |
| `blender/web3d_lead.py` | `followers_of`, `_freed` (couplings muted while reading, followers written by channel), `_put`, 5° steps for ROTATE, the joint entry's `of` / `k` / `c` / `xs` / `ys`, `lift_blocks` | P0 |
| `blender/web3d.py` (**shared – core file, full run**) | `objects()`: + load boxes and `fr_reeved` plain meshes (5 lines) | P0 |
| `web/fr_page.js` (shared with P2) | `jointValues`: followers after the sliders (10 lines) – P0; the rope drawing – P2 | P0, P2 |
| `web/fr_player.js` | the share bars under a lift's master row (§3) | P1 |
| new `core/web3d_rope.py`, new `blender/web3d_rope.py` | the reeved rope as points per group in a node's coordinates (§4) | P2 |
| new `core/lift_overlay.py`, new `blender/video_lift.py`; `blender/video.py`, `blender/queue.py` (one hook each) | the share panel over the clip (§5) | P3 |
| `pccheck/lines/web3d.py`, `core/functions/web.py` (or `lifting.py`), `docs/guide/…web3d…` + the video section, tour | worker | P4 |

## 3. Interfaces

**Page data (P0 → P1, P2):**
- `ST.lead.joints[j]` may carry `"of": <top joint id>` with `"k", "c"` (straight) or `"xs", "ys"` (a table, straight on
  beyond its ends); `"of": -1` = its top moves no part (never set). The page sets a follower after the sliders:
  `out[j] = map(out[of])` when `out[of]` is set. Its clip and `apply` are a joint's like any other.
- `ST.lead.lifts = [{"m": <master's index in motions>, "cranes": [names], "x": [%], "t": [[t per crane]],
  "use": [[‰ or null]], "deg": [[°]], "st": ["0/1/2 per sample"]}]` – thinned (Douglas–Peucker on every column in units
  of its tolerance: 0.05 t, 0.5 %-points, 0.05°; both sides of a status change kept). `lift_at(entry, pct)` →
  `[(crane, t, share 0–1, use or None, rope °, status)]` – the page draws straight lines between samples, the status
  of the nearer sample. The same rows as `ui_lifting_multi.rows` (the drop-down).
- `extras.fr_lead` (Fresing Viewer) gets the same block – followers and lifts are additive keys.

**P1 – bars on the page** (`fr_player.js`): under the row of a motion that a lift names (`lifts[i].m`), one line per
crane: name · a bar (share of the load) with "6.0 t · 50 %" · "use 49 %" · "0.3°", red / amber like the app
(`ICON` statuses); drawn on every `setMotion` of that motion and of its children (the master's position is what
counts – a child moved by hand shows the bars at the master's position, greyed: "moved by hand"). Test hook
`page.liftState(i)` → the rows. Light / dark: the panel's own colours.

**P2 – the rope** (design): the reeved rope is 3 point groups, each moved rigidly by one hook object (`FR hook drum` /
`head` / `block` = the motions of Slew, Hook swing, Hoist). At export: for each group, a page node that rides the
same motion (a part whose parent chain reaches that motion empty without another joint between – the sheaves are
children of exactly those motions; the drum group's one point rides the slew: any part of the superstructure) and the
group's points in that node's coordinates. `ST.ropes = [{"r": radius m, "pts": [[node, x, y, z] …] in order}]`; the
page joins the points into a tube (`fr_tubes.js`'s ring maker) after every `leadPose`, and in the Film. Expected size
~123 points per crane (≈ 3 KB). It also fixes the single-crane lifting page (0232's rope is missing there too).

**P3 – the clip** (design): a Finishing field `lift_track = {frame: [(crane, t, share, use, deg, status)]}` made by
`video_lift.track(scene, anim)`: for each Lead motion step whose lead motion is a lift's master, the slider % per frame
is read back from the slider joint's keyed value (the master's joint row maps % → value), the rows from
`lift_at` / the table (`lifting_multi_table.remake` first: a background Blender after a reopen has no table – 0610's
open point). Drawn like labels: runs where the shown text (0.1 t, 1 %, 0.1°) does not change → one PNG of the bars
(`C.draw_labels`'s way, numpy) + one text strip per crane per run, in a corner box (bottom left, the caption's band
is at the bottom middle). Expected: a 60 s lift ≈ 100–300 runs (not measured). A tick "Show the cranes' shares" in the
video's finishing, on by default for a video with a lift step.

## 4. Pieces (study 0585: an API piece first, then pieces side by side, one owner per file)

1. **P0 – page API + fixes** (worker; the prototype is its start): followers, load boxes / reeving parts, 5° steps,
   `ST.lead.lifts`, twins, tests (`test_web3d_lead_followers.py`: a crane with luff + telescope + hook swing on the
   single test crane AND 0610's lift; a table follower; a follower whose top moves nothing). `web3d.py` → a full run.
2. **P1 – bars on the page** (`fr_player.js` only) ∥ **P2 – rope on the page** (`core/` + `blender/web3d_rope.py`, the
   rope part of `fr_page.js`) ∥ **P3 – the clip** (`core/lift_overlay.py`, `blender/video_lift.py`, one hook in
   `video.py`, one in `queue.py`).
3. **P4 – worker**: PC-check line `web3d.multi_lift` (0610's beam exported: beam ≤ 0.5 mm at 50 %, hooks ≤ 0.5 mm, a
   bar per crane = the drop-down's ±0.05 t, the rope's points at the sheaves), function entry, guide (`#web3d-motions`
   paragraph "A multi-crane lift on the page", the video section), the tour stop (see Q-lead 1), CHANGELOG.

## 5. Risks

- **Export time on big models:** freeing every follower read 12 more clips here (+2.6 s with the drums). On a model
  with hundreds of followers (way covers, chains) this may cost minutes. Option for P0: free only followers that
  **turn**, or slide along an axis not parallel to their leader's (a telescope stage on a telescope commutes – it was
  right before); measure on the stress model (`FRESING_PCCHECK_STRESS_MODEL`) before choosing.
- **Mechanisms and cylinders** still follow inside their leader's clip (`_follow` = the handler): here ≤ 0.1 mm (the
  luff cylinder), not proved in general.
- `_freed` writes a muted follower's channel directly; the value = the channel here (bias handled by the muted
  generator) – P0 tests a rotate follower with a ratio ≠ 1 and an offset, and a table follower.
- **Study 0678 (3D page round 2) is running** and will list the same gaps (ropes, loads, followers) for all features:
  the lead should fold its findings into P0 / P2 rather than brief them twice.
- 0611 (the window, its tour set) is not built: a tour stop for the page waits for its set.
- `fr_page.js` is touched by P0 and P2: P0 merges first.

## 6. Questions

**For the owner (★ = recommendation):**
1. Share bars on the 3D page: **★ always under the lift's slider** (a client sees why the cranes move as they do) ·
   behind a tick.
2. The clip: **★ a panel with each crane's share bar in the bottom-left corner, on by default for a video with a
   lift** · only at the events (Off the ground, Handed over) as captions.
3. Hoist ropes on the page: **★ in this task** (without them the hooks float under the booms – also on today's
   single-crane pages) · later with study 0678's fixes.

**For the lead:**
1. Tour stop: wait for 0611's tour set, or add a small set "multi-lift page" here (0610's beam)?
2. Followers on the page fix all library-crane pages, not only lifts: say so in the CHANGELOG / What's new, or ship
   P0 alone first as a fix?
3. 0678 overlap: hold P2 until its findings, or brief now?
