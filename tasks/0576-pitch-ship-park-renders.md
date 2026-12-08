# 0576 – Pitch renders of the cable-lay ship in its wind park (private demo kit): ready for one night on the owner's PC

**Who:** worker · **Private vessel: yes** · **Status:** done (8 Dec 2026) · **Branch:** in the private repository
`Fresing-nl/fresing-render-vessel` (`task/0576-pitch-renders`); in this public repository only this file's report
(numbers only) and the TASKS.md row
**Started by:** lead, 7 Dec 2026 23:5x (owner 23:34: "prepare the different render projects to be rendered tomorrow.
Like the cable laying ship and the windpark …"; box 23:4x: **pitch only – private, never on the website**; render on his
RTX 3090 **Tuesday night 8 Dec**, ready **Tuesday 8 Dec 18:00**; "yes, push") · **Model:** Opus · effort High
**Area:** the private repository only (`kit/`, `tools/`, `tests/`, `README.md`, `REPORT.md`, a kit release). In this
repository: nothing but `tasks/0576-…md` and the TASKS.md row. **Not:** the public app's code.

## Read first

The private repository's `CLAUDE.md` + `README.md` (its rules win for everything inside it: nothing from it goes into
the public repository – no code, shapes, spread numbers, pictures; GitHub minutes are the owner's: one job, push once).
Attach it with the push permission the owner gives in your start sentence.

## Why

The owner pitches at **Dockwize on Wednesday 9 Dec** and has a table stand with **Fresing Showcase** on a laptop
(renders, clips, photos). His main goal for the app is the cable-lay line; the private demo (the invented ship with
its equipment in its wind park, quay and seabed cable – **kit 2, 21 Nov, built on the public app 0.2.188**) is the most
convincing thing he can show. It has not been rendered with today's app. **He renders on Tuesday night; the kit and
the render list must be ready by Tuesday 18:00.**

## The work

1. **Findings first (≤ 1 h, in REPORT.md + a numbers-only line here):** does kit 2 still build on the app he has
   installed (**0.2.403 / 0.2.404**, tag `v0.2.403`) and on today's `main`? (`tests/kit_made.py`, `test_kit_builds.py`,
   the cable test.) What fails, why. The app changed a lot since 0.2.188 (the sea: ocean types, fine sea, Hs / Tp; the
   assets pack's materials; colours; Build / Stop; camera paths as curves; the product video; the night queue 0515).
2. **Fix the kit so it builds on 0.2.403 and newer** (raise `kit_version`, `app_min` = what you tested; `app_max` empty);
   **a kit release `kit-3`** by hand (Actions → Kit → Run workflow, "release") – **once**, when it is right.
3. **The pitch render set**, made inside the demo project the kit builds, so the owner only presses one button: the
   kit's shots (`shot_fly`, `shot_deck`, `shot_turbine_a`, `shot_carousel`, `shot_rollers`, `shot_tensioner`,
   `shot_drum`, `shot_sea`, the park's cameras) – pick **~8 stills + 3–4 short clips (10–20 s)** that tell the story:
   the ship in the park, the cable from the carousel through the tensioners over the chute, into the sea, on the seabed
   to turbine A; one at dusk / night with the park's lights if it looks good. Today's sea (a calm–moderate North Sea
   type, the fine sea near the camera if it helps and fits the time), **no sea cut-away** in any shot unless the shot is
   about what is under water (then say so). Stills **2560 × 1440** (his laptop / screen), clips 1920 × 1080 H.264.
   Put them in **the app's night queue** (0515 – Make's queue; read how it stores jobs) inside the project, or as a
   queue file the project loads – the owner's step is "Open the demo → Make > Queue → Start at …".
4. **Look at every shot yourself** (draft, CPU, this machine): framing, the cable where it should be, nothing clipping,
   no empty sea, no floating parts, the colours. Pictures stay in the private repository (`img/`, LIST.md).
5. **Time:** aim **≤ 4 h on the RTX 3090** for the whole set (0574's public kit aims ≤ 6 h the same night; one GPU –
   say which should run first and at what start time). Use the measured numbers you have (the owner's PC: Cycles 4K
   Final still 57 s on a simple scene; a queued 4K video 16.3 s per frame with OptiX on 6 Nov; the demo is far heavier –
   estimate from your CPU draft times with a stated factor and say it is an estimate).
6. **The owner's steps** (README.md, plain words, click by click): download kit-3 → Help > Make demo project… > Add a
   demo kit… → Make it → open the demo → start the queue (time) → where the files land → copy that folder to the laptop
   for Fresing Showcase. What he should see when it worked.

## Rules

- **Private:** nothing of the ship's equipment, spread, numbers or pictures in the public repository, its reports, the
  lead post, the site. **Never a company or client name anywhere** (the demo is invented; keep it so).
- No public app change. If the kit cannot build without one: say so at once with **"WAITING FOR YOU:"** (the lead
  decides; CI is jammed tonight, 3–4 h per full run).
- GitHub minutes: one push to the private `main` when the kit is ready, one release run.

## Done when

- [x] findings (REPORT.md; a numbers-only summary here)
- [x] kit-3 builds on 0.2.403 and `main`; released
- [x] the pitch set in the demo's queue; every shot checked; the time estimate
- [x] the owner's steps in README.md – **all by Tue 8 Dec 18:00**
- [x] report here: what was made, times, open points (no pictures, no spread numbers), an **"Owner's check"** line

## Running beside it (7 Dec 23:5x)

- **0574** (public site render kit) runs the same night on his PC – agree the order in your README (the lead writes the
  final order Tuesday). **0575** (CNC web page), **0577** (study: new examples – public / invented models only, never
  this demo) – nothing shared.

## Report (filled in by the chat that did the task – numbers only, nothing private)

**Done 8 Dec 2026 ~01:30.** Work and pictures in the private repository (branch `claude/task-0576-private-vessel-jdtxuv`,
merged to its `main`; its `REPORT.md` and `README.md` have the details).

- **Findings (step 1):** kit 2 built unchanged on 0.2.403 (scaled-down demo 342 s, 21 kit tests passed) and on `main`
  0.2.409 (312 s, the same numbers). **No public app change needed.**
- **Kit 3:** `kit_version` 3, `app_min` 0.2.403, `app_max` empty; one new stage at the end of the demo. Built on 0.2.403
  (371 s, 23 tests passed), 0.2.409 (full form 407 s) and on GitHub on 0.2.411 (291 s, 23 passed). Release `kit-3`:
  `FresingVesselKit-3.zip` (178 KB) on the private repository's Releases page.
- **The pitch set, waiting in the demo's render queue:** 10 stills 2560 × 1440 at Final + 4 clips of 15 / 17 / 10 / 11 s
  at 1920 × 1080 Preview, H.264 (1,329 frames); all files in one folder "Pitch renders" next to the demo project. The
  film's calm–moderate North Sea; no labels in the stills; the sea cut-away in 1 still and 1 clip only (both about the
  cable under water), a closed sea in the other 12. One still and one clip at night.
- **Looked at (step 4):** all 10 stills and 3 frames of every clip, at draft on the 4-core web machine (CPU). Two faults
  found and fixed on the way (5 stills rendered through another still's camera; one view with a dark block in front).
- **Time (step 5) – an estimate, not measured on the owner's PC:** measured on the 4-core web machine at the queue's own
  quality: stills ~8 CPU hours, clips ~90 CPU hours. With an **assumed 40 ×** for the RTX 3090 (OptiX) against that
  machine (30–60 ×) plus 1–2 s a frame and ~20 s a still for opening and set-up: **~3–3½ h** (30 ×: ~4 h; 60 ×: ~2½ h).
  The queue's log tells after a few minutes (the first clip at ~7 s a frame → ~3 h; ~9 s → ~4 h).
- **Order with 0574 (proposal; the lead decides):** this set first, started by hand ~18:30 while the owner can look at the
  first picture (~2 min in), done ~21:30–22:30; then 0574's kit with its own start-later at ~23:00 (≤ 6 h → before 05:00).
  Not both at once on the one graphics card.
- **Owner's steps (step 6):** in the private `README.md`: download kit-3 → Help > Make demo project… > Add a demo kit… →
  Make it → open the demo → Make > Queue → Start queue (or At … + Start later) → the folder → copy to the laptop.
- **Open point for the lead – an app bug (public):** the sea's foam along a hull is drawn round the convex hull of every
  part within 0.6 m of the water (`surroundings._waterline` → `_build_hull_foam`). With a wind park loaded that "hull"
  is ~2.5 × 3.1 km and shows as a long white band across the sea where a view looks over the park's edge (strongest at
  night). The kit works round it (Foam off in those shots); the fix belongs in the app: hull foam per floating model.
- **Runs:** private repository 2 (the push to its `main`: 8.4 min green; the release run: 7.2 min green, published kit-3). Public: none
  (this report only). No subagents.
- **Owner's check:** Tuesday evening, after step 4 of the README: the queue shows 14 rows "Pitch …" *Waiting*; ~2 min
  after Start the first picture (2560 × 1440, the ship among three turbines, no labels) is in "Pitch renders"; the next
  morning 10 PNG + 4 MP4 there, rows *Done*. Send the log's times (they replace the estimate above).
