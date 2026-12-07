# 0576 – Pitch renders of the cable-lay ship in its wind park (private demo kit): ready for one night on the owner's PC

**Who:** worker · **Private vessel: yes** · **Status:** running (from 7 Dec 2026) · **Branch:** in the private repository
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

- [ ] findings (REPORT.md; a numbers-only summary here)
- [ ] kit-3 builds on 0.2.403 and `main`; released
- [ ] the pitch set in the demo's queue; every shot checked; the time estimate
- [ ] the owner's steps in README.md – **all by Tue 8 Dec 18:00**
- [ ] report here: what was made, times, open points (no pictures, no spread numbers), an **"Owner's check"** line

## Running beside it (7 Dec 23:5x)

- **0574** (public site render kit) runs the same night on his PC – agree the order in your README (the lead writes the
  final order Tuesday). **0575** (CNC web page), **0577** (study: new examples – public / invented models only, never
  this demo) – nothing shared.

## Report (filled in by the chat that did the task – numbers only, nothing private)
