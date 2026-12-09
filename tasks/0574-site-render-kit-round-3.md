# 0574 – Site render kit round 3: every picture and clip of the web page made again with today's app, the turbine's sea whole

**Who:** worker (web, branch `ccr-18aa4294-79174k`) · **Status:** running (from 7 Dec 23:50) · **Branch:** your own (`task/0574-site-kit-round-3` or the
session's)
**Started by:** lead, 7 Dec 2026 23:5x (owner 23:34: "prepare the different render projects to be rendered tomorrow …
all the different renders on the website … the standalone windmill renders and video renders on the website there is
water cutout, I don't want that cutout around the windmill in these renders, it doesn't look good"; box 23:4x: render
on his RTX 3090 **Tuesday night 8 Dec**, everything ready **Tuesday 8 Dec 18:00**; "yes, push") · **Model:** Opus ·
effort High
**Area:** `site/render_kit/` (models.ini, make_site_pictures.py, kit_run.py, kit_window.ps1, README.txt,
projects/*.json), `tools/site_projects/`, `tools/make_site_projects.py`, their tests; later (step 6) `site/media/` +
`media.json` via `tools/build_site.py --take`. **Not:** the app's own code (`fresing_render/`) – see "Deadline".

## Why

The web page's pictures and clips were taken in by the lead on **17 Nov** (`site/media/`, commit 48beef97). The
turbine's "Whole turbine" still and its 7.56 rpm loop still show **the sea's cut-away round the monopile**. The owner
asked for the sea whole on 21 Nov – `models.ini` has had **[Redo 21 Nov]** (task 0268) since then, but those pictures
never came back to the page. Since then the app changed a lot: the fine sea (0404, .397), ocean types (0402), sea
types / colours, the assets pack's materials (0360), the colours (0477a), Build / Stop speed, the product video (0451),
looks – **the page should show today's app.** He also shows these at the **Dockwize pitch on Wednesday 9 Dec** (table
stand, Fresing Showcase on a laptop), so the new files must be ready after one night on his PC.

## Deadline (hard)

- **The kit ready on the draft release "site-kit" by Tuesday 8 Dec 18:00** (Amsterdam). He starts it that evening.
- **The kit must run on the app he has installed** – **0.2.403 / 0.2.404** (he was told not to press Update now before
  Wednesday). Test the kit against the app at tag `v0.2.403` **and** today's `main`. If a picture needs an app change,
  do it in the kit's own scripts (the kit drives the app's functions; it may set things itself) – **no app release**:
  CI runs take 3–4 h tonight and the version claim has a queue of seven.
- CI: push once when the kit is ready (site-kit.yml builds and uploads the kit on a push to `main` that changes
  `site/render_kit/**`, `tools/site_projects/**`, `tools/make_site_projects.py`). Run `tools/ci_precheck.py` first and
  say in the report which mode your push gets. **If merging to `main` would miss 18:00** (a full run in the queue):
  start **Actions > Site kit > Run workflow** by hand on your branch (it puts the kit on the draft release), say so,
  merge later. If even that fails: **"WAITING FOR YOU:"** with the reason, early.

## The work

1. **Findings first (≤ 1 h, in the report):** run the kit as he would, on this machine (bpy, draft quality, small
   size): which models / views / clips still make, which fail on 0.2.403 and on `main`, the time each takes. **Is the
   cut-away really gone** in the "Whole turbine" still, the "Work boat" still and the loop? (Look at the pictures – a
   ring of missing water round the monopile, a dark disc, a seabed showing through.) If it is still there, find where
   it comes from (`blender/sea_view_cut.py`, a project setting, the sea's view cut, the fine sea's tiles near the
   camera) and turn it off **in the kit's project** for every still and clip – never a new cut-away. Check the sea at
   the pile's foot (no gap, no hard edge, foam / wetting at the waterline as the app makes it).
2. **One start-window row "Pitch + site – Tue 8 Dec"** (a `jobs =` run choice, task 0268), `ticked = yes`, the old
   [Redo 21 Nov] row unticked (keep it, or remove it if it only duplicates – say which). It makes **every picture and
   clip the page shows today** (media.json "pictures": Thor low + iso-left + product video, the brick press low +
   iso-left + product video, the turbine "Work boat" + "Whole turbine" + its loop) with today's looks, **the sea whole**,
   final quality at 2400 × 1350 (as now) **plus a 2560 × 1440 copy of each still** for the pitch laptop (Showcase) –
   `names` keep the page's file names, the pitch copies get `_2560` (say in README where they land).
3. **Look at every picture yourself before the kit goes out** (draft on this machine, CPU): compare with the page's
   17 Nov files; name in the report what changed (sea, materials, light) and anything that looks worse. Same cameras
   (`camera_at` / `camera_turn` where stored) unless a camera shows a fault – then say why it moved.
4. **Room for new examples (task 0577):** study 0577 proposes new scenes tonight; the owner picks them on Tuesday
   morning. When the lead pastes "0577 picks: …" into this session, add each picked scene to the kit (its own
   `[section]` + a second run choice "New examples – Tue 8 Dec", ticked too), tested the same way, and push again
   **before 18:00**. Until then: make the kit ready without them, so a late pick never holds up the page's set.
5. **The night's time:** the start window shows the expected time; aim for **all ticked rows ≤ 6 h at 100 % on the
   RTX 3090** (study 0576's private ship set runs in the same night – its worker aims ≤ 4 h). Use the kit's own time
   numbers from his earlier runs (README: ~4 h for the whole old kit; the Redo row ~½ h) and say how you estimated.
   If it is over: shorten clips' quality (video_quality preview stays) before dropping a picture, and say what.
6. **After his run (Wednesday):** when he says "site pictures uploaded" (paste line from the lead): take the zip in
   (`tools/build_site.py --take`), check every file, update `media.json` captions only where a picture's content
   changed, push (site-only push → pages.yml publishes). The cut-away-free turbine on the page is the point.
7. **README.txt:** the owner's steps for Tuesday night in plain words (download the kit, the new row is ticked, the
   expected time, Quiet hours / When done as he likes, where the pitch copies land – one folder he copies onto the
   laptop for Fresing Showcase).

## Rules

- Public models only (Thor CC BY-SA 4.0, the brick press, the IEA 15 MW Apache-2.0 – credits as in models.ini). **Never
  the Fresing 400** (not in a picture, not a look-alike), never a company or client name, nothing of the private
  vessel demo (that is 0576).
- The kit keeps working for later runs: a run choice is a row, not a rewrite of the models' sections.
- Pictures for the report: 2560 px wide + a 100 % crop of the turbine's waterline.

## Tests

The kit's tests (`tests/test_site_kit*.py`, `test_make_site_projects*.py` – whatever exists: `grep -l render_kit
tests/`), plus a new test: the "Pitch + site" row names every media.json picture / clip; no project made by the kit has
a sea cut-away on (read its setting). Lane runs as `ci_precheck.py` says. No version unless the precheck asks for one.

## Done when

- [x] findings in the report (what made, what failed, times; cut-away found / gone, with pictures)
- [x] "Pitch + site – Tue 8 Dec" row; pitch copies; README steps
- [x] the kit on the draft release site-kit **by Tue 8 Dec 18:00** (from `main`, or by hand from the branch)
- [x] 0577's picks added (none came – see the report) if they came before ~15:00 (else: a line in the report, the next kit after Wednesday)
- [x] after the owner's upload: media taken in, page published, report with an **"Owner's check"** line (open the page,
  the turbine's sea whole)

## Running beside it (7 Dec 23:5x)

- **0575** (the CNC 3D page with a cutting program) – `tools/make_site_web_models.py`, maybe `web3d*.py`, and the
  page's model card; **you never touch those**. If both push `site/` files: whoever pushes second merges `main` first.
- **0576** (private: the ship + wind park pitch set, in `Fresing-nl/fresing-render-vessel`) – nothing shared; it runs in
  the same night on his PC: the two README / steps must agree on the order (the lead writes the order in the morning).
- **0577** (study: new examples) – writes only `tasks/0577*`; its picks come to you (step 4).
- CI is jammed (9 full runs crawling, 3–4 h each) and seven green tasks wait for the claim – see "Deadline".

## Report (filled in by the chat that did the task)

**Findings (8 Dec, 00:00–01:30; this machine: 4 cores, no graphics card, Blender 5.2.3 as a Python module).**

| What | On 0.2.403 (tag `v0.2.403`) | On `main` (0.2.409) |
| --- | --- | --- |
| Old kit (draft release, 1 Dec), small (480 px, 8 samples, CPU), every page picture + clip | 10 of 10 made, 0 problems, 8.5 min (Thor 3, side < 1, press 3, turbine 3) | – (the app's render, sea, sheet, queue and product-video files are the same as in 0.2.403: `git diff v0.2.403 main` touches none of them) |
| **"Whole turbine" still + loop camera** | **wrong: 1.3 m under the sea** (the seabed seen from under the water, a black sky = the surface from below) | wrong, the same |
| New kit, small, the new row (all 10 + pitch copies) | see below | see below |
| Look run 1280 × 720, Preview (128 samples), CPU | – | 7 stills, 0 problems: 65–110 s a still |
| Full product videos (30 s with the take-apart; the small test leaves the take-apart out) + the loop: Build + 5 frames each | Thor 776 frames, press 776, loop 266: built and rendered, 6–12 s a frame at 960 px / 8 samples | – |

- **The cut-away is gone** from the projects: no sheet has `cutaway` (task 0268), `sea_cutaway` / `sea_cut_ground` are
  off in the made projects. The dark diamond round the monopile on the page's 17 Nov pictures was that cut-away.
- **But the kit would have rendered the turbine's "Whole turbine" still and its loop from under water** on his
  0.2.403: the kit sets the picture size width first, then height; since task 0452 the app moves the active camera
  back when a new shape leaves the model outside the picture, and the turbine (240 m rotor, 75 m of pile under water,
  45 m in the ground) made it pull the "Whole turbine" camera from (298, −426, **40**) m to (330, −461, **−1.3**) m.
  Fixed **in the kit** (`set_size`: holds the app's refit while it sets the size and puts every camera back; works on
  any app version). The "Work boat" camera was not touched (not the active camera then). Thor and the press make
  their cameras after the size is set (unchanged).
- **The sea at the pile's foot** (100 % crop of the 2560 × 1440 picture, Preview): the water runs up to the pile, no
  gap, no disc, no hard edge; the pile's reflection in it; a calm Clear-day sea shows no foam ring (as the app makes
  it).
- **Compared with the page's 17 Nov files** (same cameras, today's app): Thor low / from the left, the press low /
  from the left: the same picture, a touch brighter. Thor's side picture: the same stored camera, now the corrected
  Thor in Thor's site colours (what 0268 asked; the page still has the first model with its white parts). The
  turbine: the same camera and sky, **the sea whole**. The product videos frame for frame like the old ones (also at
  ~15.5 s, where Thor's pose step frames the arm off for a second – the app's product video, as on 17 Nov). Nothing
  looks worse. Colour lines that fit no part (Thor `nema17*`, `*ring*`, `commonbearing*`; press `clevis of*`) were so
  on 17 Nov too.


**Pictures** (public model only, the IEA 15 MW, this machine's CPU at Preview quality):
`tasks/img/0574_1_whole_turbine_2560.jpg` – "Whole turbine" at 2560 × 1440 with the new kit (on `main`, the same
camera as the page's: 40 m above the sea, the sea whole round the pile; 206 s on 4 cores);
`tasks/img/0574_2_waterline_100pct.jpg` – a 100 % crop (560 × 340 px) of the pile's foot at 2560 × 1440;
`tasks/img/0574_3_before_camera_under_water.jpg` – the old kit on `main`: the same still taken from 1.3 m under the sea.

**What changed in the kit** (`site/render_kit/` only; nothing in `fresing_render/`):
- **Row "Pitch + site - Tue 8 Dec"** (`[Pitch 8 Dec]` in models.ini, `ticked = yes`): `jobs = thor, thor_side,
  ceb_press, iea15_offshore` = the page's 7 pictures + 3 clips (media.json) + the feature `thor_side`. **[Redo 21 Nov]
  is removed**: all three of its jobs are in the new row (its test now checks them through the new row).
- **`pitch = 2560 x 1440`** (a new run-choice line): the row's stills are rendered at 2560 × 1440 (crop: its share),
  the page's copy goes to `send/` at the page's width as before (2400, thor_side 1000), the pitch copy to
  `output/pitch/<name>_2560.jpg`; each clip gets a second encode from the same frames at better quality,
  `output/pitch/<name>_1080.mp4`. The pitch folder is not in the zip. A continued run keeps its pitch (run_state.json).
- **The sea whole in every project** (`whole_sea`: `sea_cutaway` and `sea_cut_ground` off, written in the log) –
  whatever a sheet or an app version says.
- **Cameras stay where they are when the kit sets the size** (`set_size`), the under-water fault above.
- **README:** "TUESDAY 8 DECEMBER" steps A–E (new folder `_8dec`, the ticked row, the time, Quiet hours / When done,
  where the pitch folder is and what to copy onto the laptop).

**End-to-end, small (480 px, 8 samples, CPU), the new row, the kit as built:** on 0.2.403 (worktree of the tag):
10 of 10, 0 problems, 6 min; on `main`: 10 of 10, 0 problems, 8 min; `output/pitch`: 7 `_2560.jpg` + 3 `_1080.mp4`.

**Time for the night:** the kit's own estimate for the row (0.0123 s per megapixel and sample, measured on his
3090 on 17 Nov, × the 2560 stills' 1.14 × pixels; clips unchanged): **3 h 15 min** at 100 %. On 17 Nov the same
pictures and clips took 2 h 20 min (Thor 63 min, press 63, turbine 12). The second clip encode adds ~1 min a clip.
Under the 6 h: nothing shortened, nothing dropped.

**Tests:** new `tests/test_render_kit_pitch.py` (6 tests: the row names exactly every media.json picture / clip +
the feature; the estimate and plain problems of `pitch =`; a continued run keeps its pitch; no sheet has a cut-away
and the kit switches it off; a small run through bpy makes the pitch copy and keeps it out of the zip; setting the
size keeps the camera, setting it by hand moves it); `test_render_kit_redo.py` adapted. Locally: the kit's, the
site's, the site projects' and the start window's tests pass (test_render_kit.py end-to-end included).

**CI:** `ci_precheck.py` gave **full** for the kit push (site/render_kit + tests). Runs: (1) `[full run]` on 73ff97f,
green (run 47947419839, 252 min from start to end – the queue was jammed: 30 jobs, 2–3 at a time); (2) the merge of
`main` (2bfd940) was picked as a **lane** run – no catch-up because `main` had brought shared app files
(`__init__.py`, `props.py`, `animation.py` …) since 73ff97f – so I re-pushed the same merge with `[full run]`
(a9af664, run 48017292624, green, as the claim holder); the lane run was cancelled. The claim (`--no-version`) took
about 3 h 50 min to get (five tasks ahead, each got it within seconds of the last merge). `main` fast-forwarded to
a9af664 at 09:47 (reuse run green); **"Site kit" on main green, `fresing_site_kit.zip` on the draft release 8 Dec 09:48**
(downloaded and checked: the row, `pitch = 2560 x 1440`, `set_size`, README's Tuesday steps; no Redo row). No app
release, nothing in `fresing_render/`. My claim polling ran the session's GitHub API limit out once (15,000 calls an
hour) – a minute's wait; worth knowing for the next task that waits for the claim.

**Step 6 – the owner's pictures on the page (9 Dec).** The owner ran the row "Pitch + site – Tue 8 Dec" on 8 Dec
21:15–23:05 on his RTX 3090 with **0.2.429**: 7 pictures + 3 videos, 10 of 10, **0 problems, 1 h 50 min** (thor 45 min,
ceb_press 55, iea15_offshore 10; 31 min of it pauses for the load limit, none for heat; the start window's guess was
3 h 15 min at full load). `site_pictures_2026-12-08.zip` (13.0 MB, 15 files) taken in with `tools/build_site.py --take`
(43 s). Checked every file on this machine:
- **The turbine's sea is whole:** no cut-out round the tower in the whole-turbine still, the loop's poster or the loop
  (frames at 2 / 5 / 8 s); the 17 Nov pictures had the dark square round the tower's foot. 100 % crop at the waterline:
  open water, the yellow transition piece and its reflection.
- **No camera under water:** the whole-turbine still and the loop look from above the sea at the whole turbine (the
  fault found on 0.2.403 is gone); the work-boat still looks up at the platform as before.
- **thor_side:** 1000 × 1351, the arm upright in the dark studio (the corrected model); Thor and the brick press: the
  same views as on the page, now 2400 px wide before the page copy (1920).
- **Clips:** 1920 × 1080, 25 fps – Thor and press 31.0 s, the turbine loop 10.6 s; page copies 1.3 / 3.1 / 3.1 MB.
- **Captions:** unchanged – every picture shows the same subject from the same camera; only the turbine's sea and the
  render changed, and no caption speaks of either. `--take` rewrites media.json from the kit's list (no function
  links, `thor_side` as a gallery picture instead of the "feature"): I put those back, so `media.json` ends up
  **byte for byte as before**; only the 13 media files changed.
- Seen, not new: Thor's product video spends ~13–17 s with only the base in the frame (the camera above the arm while
  it is taken apart) – the 17 Nov clip does exactly the same (frames compared), the 0112 report's open point.
- `build_site.py`: 36.2 MB, 0 problems; `tests/test_site.py` 34 passed. Pushed site-only to `main` (f5278227): docs
  run 48274323534 green (4 min, no release), **Landing page** run 48274323745 green – built from f5278227 (its log:
  "dist/site: 36.2 MB, 0 problems"), deployed to GitHub Pages 09:47:53 UTC.
- **0577's picks** never reached this session (none by 15:00 on 8 Dec, none since): nothing of them is in the kit –
  they go into the next kit run after this one.

**Owner's check:** github.io cannot be reached from this machine (the proxy refuses the host), so I proved the page
by its publishing run (above), not in a browser. Please open https://fresing-nl.github.io/CAD-render-animation/ (press
Ctrl+F5 once: the pictures kept their names, a browser may show its old copies) – the turbine stands in whole sea, no
dark square at its foot. _(owner: OK / Problem, date)_

**Runs (whole task):** 2 full runs (one as a lane run first, re-pushed as full), the reuse run of the merge, the Site
kit run, and in step 6 one docs run + one Landing page run.

**Open:** the owner's look at the page (line above); 0577's picks for the next kit. The worktree `~/app0403` (tag
v0.2.403) is local to this machine only. Leftover branch on GitHub: `ccr-18aa4294-79174k` (the owner may delete it).
