# 0659a–e – The test box: builds after study 0659

**Lead's brief, 12 Dec 2026 (17:0x).** Study: `tasks/0659-study-own-test-machine.md` (report, "Choices for the
owner", "Proposed build tasks") and its drafts in `tasks/0659/`. **Owner 12 Dec 16:5x:** "yes, push" for B3, B4, B5 now;
the card choice is still open (he checks whether the server (a NAS) needs its RTX 2070 Super or whether it moves into
the box). Nothing in 0659a–c depends on that choice.

| Study's name | Task | Who | Waits for |
| --- | --- | --- | --- |
| B1 box hardware + Windows | – (owner's to-do) | owner | his parts; then `tasks/0659/SETUP.md` A–E |
| B3 "built-in graphics only" in the PC check | **0659a** | worker · Opus · Medium | nothing – can start |
| B4 the nights archive in the app | **0659b** | worker · Sonnet · Medium | nothing – can start |
| B5 the 100k ship in Stress | **0659c** | worker · Opus · Medium | nothing – can start |
| B2 the box workflow | **0659d** | worker · Opus · Medium | 0659b in a release **and** the owner's box running (B1) – brief later (lead) |
| B6 the lead's view of the nights | **0659e** | worker · Sonnet · Low | 0659d – brief later (lead) |

**One owner per file:** 0659a owns `pccheck/runner.py` and the GPU lines; 0659b owns `pccheck/core.py` and the new
`pccheck/nights.py`; 0659c owns `pccheck/stress.py` and the new `pccheck/stress_ship.py` (plus one term in
`core.Run.key`). If one of them needs a line
in another's file, it says so in its report instead – the second to merge merges `main`.

**Why these first:** they ship inside a release, so the box (which runs **only released code** – the study's lock (c))
has them on its first night. They help users and the owner's own PC checks too.

**Running beside it (12 Dec 17:0x):** 0621b–e (workshop looks), 0579b1–b3 (Screens), 0604f (slings: PC-check line in
`pccheck/lines/lifting.py`), 0622d (doors: line in `pccheck/lines/scene.py`). None of them touches `pccheck/runner.py`,
`core.py`, `stress.py`, `selftest.py` or `blender/gpu_choice.py` (checked on their branches).

---

## 0659a – PC check: "built-in graphics only" instead of "update the NVIDIA driver"

**Who:** worker · **Status:** done (12 Dec, 0.2.497) · **Branch:** `task/0659a-built-in-only`
**Model:** Opus · effort Medium · **Area:** `fresing_render/pccheck/runner.py` (`need_gpu`, `gpu_optional`),
`fresing_render/selftest.py` (its GPU lines), `fresing_render/pccheck/lines/app.py` (`gpu.device`, `pc.gpu` only if
needed), read-only use of `fresing_render/blender/gpu_choice.py` / `core/gpu*` (its `cards()` / `kind()` – change it
only if a helper is missing, and say so), tests, guide (PC check section), CHANGELOG.

### Goal

A PC whose only graphics is the processor's built-in chip (the test box's Intel UHD 750 – Cycles cannot use it; an
office laptop without a card) gets a plain, true PC-check result: the GPU lines are **"skipped: built-in graphics only
– Cycles renders on the processor here"**, not FAILED with "Update the NVIDIA driver (535 or newer)". A PC that **has**
a card Cycles should find but does not still FAILS, with the hint naming that card's maker.

### Background

- Today `runner.Context.need_gpu()` (`pccheck/runner.py` ~line 357) raises "no supported graphics card found …
  Update the NVIDIA driver (535 or newer)" whenever Cycles finds no device, unless `FRESING_SELFTEST_NO_GPU=1` (GitHub's
  machines). Seven lines call it: `gpu.device` (`lines/app.py`), one more in `lines/app.py` (~2323), `render.gpu`
  (`lines/animation.py` ~600), five in `pccheck/heavy.py`. `gpu_optional()` does the same for EEVEE.
- `selftest.py` has its own `NO_GPU_ENV` and 2 GPU lines (the study: "Self-test (2 GPU lines)").
- `blender/gpu_choice.py` already tells built-in graphics from a card: `adapters()`, `core.cards(found)`,
  `core.kind(name)` (`CARD` / `BUILT_IN`), and `check()` returns "skip" on a no-card PC only with the environment
  variable. Task 0296 made it for "built-in + card" PCs.
- Blender 5.2 Cycles: NVIDIA (CUDA / OptiX), AMD RDNA1+ (HIP), Intel **Arc** (oneAPI) – not Intel UHD / Iris Xe, not
  AMD's older built-in graphics (study section 5, the manual's wording quoted there).
- The box runs the **released** app without any environment variable of ours (study: the box sets nothing app-specific
  it doesn't have to). `BOX_CYCLES_GPU` in the drafts goes away once this is in.

### Do

1. **Findings first (short, in the report):** on the web machine (no GPU) with `FRESING_SELFTEST_NO_GPU` unset, run
   PC check Quick and the self-test; list every line that fails only because there is no Cycles device, and what
   `gpu_choice.adapters()` sees there. Decide how "built-in graphics only" is recognised: **no adapter of kind CARD and
   no Cycles device** (an Intel Arc or a supported AMD built-in chip that Cycles *does* find is a device → the lines
   run). A PC where an adapter of kind CARD exists but Cycles finds nothing stays **FAILED**, with the driver hint for
   that maker (NVIDIA → 535+; AMD → Radeon Software 24.9.1+; Intel Arc → its driver) – no more NVIDIA text for an AMD
   card. Unknown adapters (Linux, no names): keep today's behaviour.
2. One function decides it (e.g. `runner.gpu_state()` → `"device" | "built_in_only" | "card_not_found" | "none_expected"`),
   used by `need_gpu`, `gpu_optional` and the self-test. The skipped text: "skipped: built-in graphics only – Cycles
   renders on the processor here (a supported graphics card: NVIDIA, AMD Radeon RX 5000 or newer, Intel Arc)". EEVEE on
   built-in graphics is **not** skipped: it runs (that is what the box should measure); only a real start failure on a
   no-card PC becomes "skipped … (EEVEE could not start here)".
3. The report's top (the PC summary) says once, in plain words, that renders use the processor on this PC – an office
   user should see why renders are slow, not a red line.
4. `FRESING_SELFTEST_NO_GPU=1` keeps working exactly as today (GitHub).
5. Tests: pure-Python tests of the decision with faked adapter lists / device lists (NVIDIA card + no device → FAILED
   with the NVIDIA hint; AMD RX card + no device → AMD hint; UHD 750 only → skipped; Arc + device → runs; nothing known
   → today's text); the self-test's two lines likewise.
6. Guide: the PC check section gets two sentences (what "built-in graphics only" means, that it is not an error).

### Done when

- [x] Findings in the report (which lines, how it is recognised); the decision in one function, tested
- [x] No-card PCs: skipped with the plain text; card-but-no-device PCs: FAILED with the right maker's hint
- [x] `FRESING_SELFTEST_NO_GPU` unchanged; guide sentences; CHANGELOG
- [x] (Windows-only detection) reviewed by a helper that did not write it
- [x] `[full run]` green, version claimed, merged, release checked; report with runs

### Not in this task

The box's workflow (0659d), the nights archive (0659b), `pccheck/stress.py` (0659c), any change to how the app *picks*
a GPU (0296's `gpu_choice` logic).

### Report

**Findings (web machine, 4 cores, no graphics card, `FRESING_SELFTEST_NO_GPU` unset, the code of this task):**
PC check Quick: 5 OK, 2 FAILED – `gpu.device` and `render.gpu`, both only because Cycles has no device; `pc.gpu` OK,
`queue.eevee` OK (EEVEE runs without a card). Self-test: "Render HD on graphics card" FAILED (no device); "Graphics
card" OK with "CPU"; "Floor plans" FAILED only because the venv has no pypdfium2 (not a GPU matter). Other lines
calling `need_gpu`: `own.gpu` (own model), five Heavy lines; `gpu_optional`: EEVEE lines in app / animation / heavy /
stress. `gpu_choice.adapters()` there: `[]` (Linux has no list) → "nothing known" → the old text, as the brief asks.

**How it is recognised:** `pccheck/runner.decide_gpu(has_device, adapters, none_expected)` → `GpuState` (`device`,
`none_expected`, `built_in_only`, `card_not_found`, `unknown`); `gpu_state(device_text)` reads Windows' adapter list.
Built-in only = no Cycles device, no adapter of kind CARD, and every real (non-software) adapter of kind BUILT_IN. A
built-in chip that Blender 5.2's Cycles **can** use (Intel Core Ultra "Arc Graphics", AMD Radeon 660M–890M;
`runner.cycles_built_in`) without a device counts as "card not found" (a driver to update – found by the reviewer).
Card not found → FAILED "… Cycles finds no device on <card>. Update the NVIDIA driver (535 or newer) / AMD driver
(Adrenalin 24.9.1 or newer) / Intel Arc graphics driver, then run … again". "CPU (Cycles add-on not loaded)" is never
"built-in only" nor a driver hint. `need_gpu`, `gpu_optional` (EEVEE: skipped only when it could not start on a no-card
PC) and the self-test's two lines (`selftest.gpu_line`, `need_render_gpu`) use it; the report's top says "renders on
the processor (built-in graphics only: …)". `FRESING_SELFTEST_NO_GPU=1` unchanged. `blender/gpu_choice.py` and
`core/gpu_choice.py` not changed. Tests: `tests/test_pccheck_gpu_state.py` (9). Guide: PC check, "What the report shows".

**Review:** an independent subagent (Sonnet, did not write it) read the change against Windows adapter lists. Fixed
from it: the add-on-not-loaded text was skipped on built-in PCs / gave a driver hint in the self-test; supported
built-in chips were skipped silently; `gpu_state` worked out twice per run. Left open, on purpose:
- A PC whose list holds only software / unknown adapters (a VM, Hyper-V video, DXGI failing) keeps the old NVIDIA text
  ("nothing known" per the brief).
- **For 0659d:** `tools/ci_check_pccheck.py` (`ALLOWED_SKIP = "no graphics card"`) and `tools/ci_check_selftest.py`
  accept only the old skip text; on the box (no env variable, UHD 750) the new "built-in graphics only" text would be
  refused by them – 0659d must allow it (or judge the box's report itself).
- `picture_pixels` still forgives a GPU-optional picture's problems only with the env variable (EEVEE on built-in
  graphics must draw right – what the box should measure).


---

**Runs (3):** `[full run]` 48996286940 green (141 jobs, 88 min – GitHub was short of runners). Catch-up after the claim
(0.2.497, merge of main incl. 0659b) 49008821917 ran **full** (main brought core files): two pieces red for reasons
outside this change – `test_lead_bars.py::test_add_and_its_refusals_word_for_word` (passes locally, 16/16) and the
known flaky timing assert `test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan` (0.480 s vs 0.472 s) – both
green on "Re-run failed jobs". `main` fast-forwarded to 6023125 (after a merge of tasks-only queue commits): docs run
49010851591, release v0.2.497 published, the old-version update check green, offered to the apps.
https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.497
**Not measured:** a real Windows PC with only built-in graphics, or with a card Cycles cannot find (no such machine here;
the owner's box with its UHD 750 will be the first). Leftover branch: `task/0659a-built-in-only` (owner may delete).

## 0659b – The nights archive: compare tonight's PC check with earlier nights, shipped in the app

**Who:** worker · **Status:** done 12 Dec (0.2.496) · **Branch:** `task/0659b-nights-archive`
**Model:** Sonnet · effort Medium · **Area:** new `fresing_render/pccheck/nights.py`, `fresing_render/pccheck/core.py`
(`run_record`, `HISTORY_FORMAT`, the history reader), `tests/test_pccheck_nights.py` (new), CHANGELOG.

### Goal

The comparison the box needs every morning – "what failed newly, what got slower two nights in a row" – lives **in the
released app**, so the box runs no unreleased code (study lock (c)). And the PC check's history keeps each metric's
**unit**, so a comparison never has to guess whether a number is seconds or milliseconds.

### Background

- Draft: `tasks/0659/box_compare.py` (306 lines, pure Python 3.10+, `--selftest` passes): archive one record per night
  and kind (`<archive>/<YYYY-MM-DD>_<mode>.json`, copied out of `history.json` with `--take`), reference = median of the
  last 5 OK nights, slower = the PC check's own thresholds (> 1.25 × and ≥ 1 s; Stress 1.15 ×; s metrics 0.2 s, ms
  metrics 2 ms; a rate is slower when it drops), "slowdown worth a task" = slower 2 nights in a row, newly failing /
  fixed / new / gone lines; Markdown table on stdout, `::warning::` with `--github`, `--json`; exit 0 / 1 / 2.
- The gap the study found: `core.run_record()` (`pccheck/core.py` ~line 188) keeps `metrics {name: value}` **without
  units** (`HISTORY_FORMAT = 1`), so the draft guesses units from names.
- `history.json` lives in `<Blender settings>\config\fresing_pccheck\` and **survives updates** – an older app may read
  a newer file and the newer app reads every old one.

### Do

1. `pccheck/nights.py` from the draft (keep its rules and its command-line options; read the draft's docstring as the
   spec). Runnable with **the released app's own Python** without Blender (`python -I -m …` with the extension's folder
   on the path, or a small entry the PC check's launcher can call) – find the simplest way that works on an installed
   Windows app, and write the exact command in the report (0659d's workflow will call it).
2. `run_record` keeps units **beside** the values so old readers keep working: e.g. `"units": {"name": "s"}` per line
   (not `[value, unit]` in `metrics`). `HISTORY_FORMAT = 2`; format-1 files still load and compare (units unknown → the
   draft's name rule as a fallback). Check every reader of `history.json` in `pccheck/` (the report's "compared with the
   last runs") still works with both formats.
3. Tests from the draft's self-test (moved into pytest), plus: format 1 + format 2 history mixed; a metric in ms vs s;
   a rate; one slow night (warning only) vs two (worth a task); newly failing / fixed; an empty archive; exit codes.
4. No UI, no guide section (nothing a user sees); a CHANGELOG line.

### Done when

- [ ] `pccheck/nights.py` with the draft's rules and options; the exact command for an installed app in the report
- [ ] History format 2 with units, format 1 still read; every reader checked
- [ ] Tests as above; `[full run]` green, version claimed, merged, release checked; report

### Not in this task

The box's workflow and its archive folder on the box (0659d), `tools/ci_status.py --box` (0659e), `pccheck/runner.py`
(0659a), `pccheck/stress.py` (0659c). Leave `tasks/0659/box_compare.py` as it is (the study's record).

### Report

**Done 12 Dec 2026 – 0.2.496.** Runs: 1 `[full run]` (green, 86 min – jobs waited for runners), 1 version push (green full run, 20 min), a tasks-only merge of `main` before the fast-forward.
- **What changed:** `pccheck/nights.py` (stand-alone file, standard library only; the draft's rules and options; units decide how a metric is judged – s, ms, rate, not a time – and format-1 records fall back to the draft's name rule). `core.run_record` keeps `units` beside `metrics`; `HISTORY_FORMAT = 2`. Readers in `core.py` (`reference_metric`, `compare`, `load_history`) use only `metrics`, so format 1, 2 and newer files all load. `tests/test_pccheck_nights.py`: 18 tests (rules equal to core's, format 1 + 2 mixed, ms vs s, rate, one slow vs two nights, newly failing / fixed / new / gone, empty archive, exit codes, `--take`, run with `python -I`).
- **Command for 0659d (installed app):** `<Blender folder>\5.2\python\bin\python.exe -I <install folder>\...\fresing_render\pccheck\nights.py --archive <dir> --take <config>\fresing_pccheck\history.json --date <YYYY-MM-DD> --github` (also `--key`, `--nights`, `--confirm`, `--json`); Blender itself works too: `blender.exe -b --python .../nights.py -- <same options>`. Exit 0 / 1 / 2. Not tried on Windows (only `python -I` on Linux); 0659d's first run should confirm the paths.
- **Open:** the draft's `tasks/0659/box_compare.py` is left as it was. A record taken from `history.json` at the end of a night is matched to `--date` by the run's start date (a run that starts before midnight and is archived after it needs `--date` of its start).

---

## 0659c – The 100k ship in PC check Stress (for the box's Sundays)

**Who:** worker · **Status:** done · **Branch:** `task/0659c-stress-ship`
**Model:** Opus · effort Medium · **Area:** new `fresing_render/pccheck/stress_ship.py`, `fresing_render/pccheck/stress.py`
(a size choice read from an environment variable; the model maker), tests, guide (PC check section, two lines),
CHANGELOG; **one term in `core.Run.key`** (`pccheck/core.py` ~line 143 – 0659b's file: only that property, whoever
merges second merges `main`). Not `pccheck/runner.py` and nothing else in `core.py` (0659a / 0659b own them).

### Goal

PC check Stress can run on study 0465's invented 100k-part cable-lay ship instead of the 11,228-part stress model, so the
box (32 GB) measures the whole-ship numbers every Sunday on fixed hardware – and the owner can run it by hand on his
PC when he wants the big-ship numbers.

### Background

- Study 0465's generator: `tasks/0465/ship_scene.py` on branch `claude/study-whole-ship-cad-hwl39x` (1,227 lines;
  `python ship_scene.py <out.step> --size 11k|25k|50k|100k|100k-simple [--revision B] [--json info.json]`, `--count` =
  numbers only; run with Blender's Python and the bundled OpenCascade like `stress_scene.py`; it loads
  `pccheck/stress_scene.py` by path and reuses its makers; writes `<out>.joints.json`). Everything in it is invented
  (no real ship, no company) – keep it that way, and keep every name in it neutral.
- 0465 / 0552 numbers: the 100k STEP ~379 MB, read in 83 s on the owner's 23 cores; import 282 s / 6.1 GB on the
  4-core web machine; **a 16 GB web machine ran out of memory at its model update** (93 min run). The box has 32 GB and
  6 cores.
- `pccheck/stress.py`: `make_model()` runs `stress_scene.py` as its own program (bundled Python + OpenCascade, cancel,
  timeout); `small()` / `FRESING_PCCHECK_STRESS_SMALL=1` makes a few-hundred-part model for tests; 29 Stress lines.

### Do

1. Move the generator into the app as `pccheck/stress_ship.py` (it keeps loading `stress_scene.py`'s makers; no copy
   of them). Sizes as in 0465; `--count` kept.
2. A size choice for Stress: `stress` (today, default) · `ship-100k` · `ship-25k` (a mid size for a quick look). Chosen by an
   environment variable read in `stress.py` (`FRESING_PCCHECK_STRESS_MODEL=ship-100k`, like the existing
   `FRESING_PCCHECK_STRESS_SMALL`) – no new command-line argument (`core.parse_args` / `runner.run_from_argv` belong to
   0659b / 0659a; a later task may add one) and **no new UI** in this task. The run's key says which model (`Run.key`, e.g.
   `stress+ship-100k`), so the history and 0659b's nights never compare the ship with the stress model.
3. Decide per Stress line whether it runs on the ship, and with which limit (the joints come from the ship's joint
   sheet; lines that need a part the ship has not are skipped with a plain reason). Limits from 0465 / 0552's numbers;
   the expected times say "expected on a 6-core / 32 GB PC" until the box measures them. A memory guard: before the
   import, if free memory is below what the size needs (0465's peak + a margin), the run stops with one plain line
   instead of crashing Windows.
4. **The model is made once and kept:** a cache keyed by the generator's version and size in the PC check's work-cache
   folder (the 379 MB STEP takes minutes); a changed generator makes it again.
5. **GitHub never makes the 100k ship:** tests with `--count` for every size, a real model only at the smallest size
   (or `small()`), and one real-app test that a ship-size Stress run starts, reads the joint sheet and runs one line.
6. Guide (PC check section): two lines – how to run Stress on the big ship by hand (set the variable, then the PC
   check Stress shortcut; "about 1–1.5 h, needs 32 GB").

### Done when

- [ ] `stress_ship.py` in the app; the size choice by environment variable; separate history keys
- [ ] Each Stress line decided for the ship (runs / skipped with reason), limits named with their source; memory guard
- [ ] The model cached by version + size; GitHub makes only the small size
- [ ] Tests + one real-app test; guide lines; `[full run]` green, version claimed, merged, release checked; report
      (with the time to make the 100k model and a 25k Stress run on the web machine, if it fits)

### Not in this task

The box's workflow (0659d), `pccheck/runner.py` (0659a), `pccheck/core.py` / `nights.py` (0659b), any change to the 29
lines' behaviour on the normal stress model, a PC-check UI choice for the ship (later, if the owner wants it).

### Report

**Done (12 Dec 2026), version 0.2.504.** Runs: 4 runs of the branch: the first `[full run]` red on two frozen lists (the colour inventory and the PC check dump – both fixed); the second green after re-running only two timing pieces outside this task (`test_lifting_path_app` drag 4 times, `test_drum_side_0409_independent` once); the merge run (full: main brought a shared file) green after re-running one piece that timed out in files this task did not touch; then a merge of the task list only (no run) and main's docs run.

- **What changed.** `pccheck/stress_ship.py` = 0465's generator (loads `stress_scene.py`'s makers by path, sizes
  tiny / 11k / 25k / 50k / 100k / 100k-simple, `--count`, `--revision B`, `--json`, the joint sheet). **Names made
  neutral** (the study's ship carried a cable-lay spread – the reason 0552 left it uncommitted): "WORK VESSEL WV-130",
  deck turntable + ballast ring, track drives with clamps, roller line, stern wheel, stern gantry, a transfer hose; no
  cable-lay word anywhere – `tests/test_stress_ship.py` refuses the private equipment words in the maker's source, its
  part names, the STEP's products and the joint sheet (lead: please glance at it once). New size `tiny` (2,863 placed /
  511 unique) for tests. `pccheck/stress.py`: `FRESING_PCCHECK_STRESS_MODEL` = stress · ship-25k · ship-100k (a wrong
  name stops the run with one line); `core.Run.key` got one term (`stress+ship-100k`, `+-small` in the small form) –
  read from a `stress_model` attribute the Stress wrapper sets on the run, nothing else in `core.py`.
- **The 29 lines on the ship:** all run (no line needs a part the ship lacks; `_animation` adds the ship's turntable,
  gantry, wheel and clamp joints from its joint sheet when they are there). Limits: lines 0465 ran take its 25k / 100k
  web-machine times (expected = 0.8 x, limit 1.5 x – `stress.SHIP_MEASURED`); the newer ones the stress model's numbers
  x the part count (2.5 / 9; graphics-card lines 1.3 / 2). Every expected time says "expected on a 6-core / 32 GB PC –
  the box will measure them". Whole run: ~71 min expected for 100k, ~18 for 25k.
- **Memory guard:** before the model is made, free memory (Windows `GlobalMemoryStatusEx`, Linux `MemAvailable`) below
  20 GB (100k) / 9 GB (25k) stops the run with one plain line. Windows code reviewed by an independent subagent: no
  faults.
- **Kept model:** `<import cache>/pccheck_models/ship-<size>-<rev>-<hash>/` (hash of the maker, `stress_scene.py` and
  `geom.py`); an older folder of the same size is deleted, a half-made one never used.
- **Measured on the web machine** (4 cores, 16 GB, no graphics card): making the 100k ship **96 s** (98,933 placed /
  7,628 unique, 379 MB STEP, 12 joints). **25k Stress: 15.4 min**, 28 OK + 1 skipped (orbit: no window) – make 35.5 s,
  import Draft 60.9 s / Normal 91.3 s, Build 29.4 s (89.5 ms a frame), drag 96 ms a step, clash check 123 s (37
  clashes), model update 129 s (3,216 of 3,239 reused); only Solid view went over its limit (software drawing). The
  tiny ship: 29 lines, 28 OK + 1 skipped, 194 s. The 100k Stress run was not tried (the 16 GB machine is known to run
  out at the update).
- **Tests:** `tests/test_stress_ship.py` (17: counts per size, the word check, a tiny A/B build, the choice, keys and
  history, limits, memory guard, the kept model); real-app `tools/ui_test_stress_ship.py` (9 checks: a ship Stress run
  starts, reads the joint sheet, runs model / import / build, and a second run uses the kept model). GitHub makes only
  the tiny ship. Guide: one paragraph under PC check Stress. CLAUDE.md section 3 names the three Stress files.
- **Open:** the limits are first guesses until the box measures them (0659d). Two timing tests outside this task
  (`test_lifting_path_app` drag, `test_drum_side_0409_independent` wind speed) missed their limits by 1–4 % on busy
  runners on this branch.

---

## 0659d – The box workflow (B2) – brief later (lead)

After **0659b is in a release** and the owner's box is built and running Windows (B1). From the drafts
`tasks/0659/box.yml` and `box-job.yml`; its first job: prove that a caller naming another commit is refused by the
runner group's "Selected workflows" pin (the docs do not say how a called reusable workflow is matched – if it cannot be
proven, fall back to the study's choice 4 second option and say so); the watchdog; `_diag` cleanup; the first run with
the owner (`quick`). The card the owner picks (2070 Super or another) changes only its labels / `render.gpu` expectations.

## 0659e – The lead's view of the nights (B6) – brief later (lead)

After 0659d: `tools/ci_status.py --box` – the last 7 nights in one table (release, result, failed lines, confirmed
slowdowns) from the runs' logs.
