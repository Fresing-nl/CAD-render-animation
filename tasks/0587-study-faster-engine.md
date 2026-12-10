# 0587 – Study: what would run faster outside Python – Rust, NumPy or a better algorithm (findings + one prototype each)

**Who:** worker · **Status:** done – findings (10 Dec 2026) · **Branch:** `task/0587-study-faster-engine`
**Started by:** lead, 10 Dec 2026 04:1x (owner 04:04: many programs are being rewritten in Rust with AI help – "could
something run more efficient than what we now do?") · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0587-study-faster-engine.md`, `tasks/0587/` and this task's
TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim, no app code on `main`.
**Not:** rewriting the app; Blender's own C code; the test-job layout (0583).
**Running beside it:** 0583, 0584, 0585, 0586 (findings only, no shared files).

## What we know already

- The heavy work already runs outside Python: Blender and Cycles (C / C++), the STEP reader on OpenCascade (C++, in
  helper processes), booleans in Manifold (C++), and most solvers in NumPy (`core/flex.py`, `paths.py`, `catenary.py`,
  `clash*.py`, `liquid.py`, `chips.py`, `heightmap.py`, `toolpath.py`, `sea.py`). `core/` is ~87k lines, 2 files import
  Blender.
- **0552 (7 Dec) measured big models:** most slow rows were loops over every object or Blender's own floor (a relations
  rebuild ~7–8 s at 100k objects, any change ≥ 0.33 s) – not Python arithmetic. CLAUDE.md section 8 has more
  (`update=` properties, `ob.children`, NumPy's ~1–2 µs per call on tiny arrays – `core/catenary.SMALL`).
- A Rust module would ship like `manifold3d`: one compiled wheel per platform in `blender_manifest.toml` (PyO3 /
  maturin), built in CI; GPL-compatible licences only.

## Do

1. **Where Python's own time goes:** profile (cProfile + a sampling profiler if it installs) the everyday actions of
   0552's table on the stress model and the 25k ship (`tasks/0552/` scripts, 0465's generator on
   `claude/study-whole-ship-cad-hwl39x`), and the solvers' own tests at their biggest cases (Build of hoses / cables /
   drums / tracks, clash check, coolant bake, chips, toolpath, height map, sea). Split each into Blender's floor ·
   C / C++ libraries · NumPy · **pure-Python loops**. Rank the top 15 pure-Python hot spots by seconds a user waits.
2. **For the top 5:** what each would gain as (a) better NumPy / a better algorithm, (b) a Rust (PyO3) module, (c)
   moving it to a helper process. Build **one prototype of the best Rust candidate and the same spot in better NumPy**,
   measure both against today (same results to the tolerance the tests use). If no Rust compiler installs in the
   session, build it on a GitHub runner from your own `.github/workflows/trial-0587.yml` on your branch only
   (`branches-ignore: ['task/0587-*']` in `tests.yml` on your branch only; ≤ 3 runs, ≤ 4 jobs each).
3. **What Rust would cost us:** the toolchain in CI (Windows / Linux, later Mac), a wheel per platform, the Blender
   extension rules for wheels, tests, who can read and fix it (the owner is no programmer; workers are AI), crash risk
   inside Blender's process.
4. **Verdict per spot** with numbers: keep, NumPy, Rust, helper. Proposed build tasks (file sets, model · effort,
   expected seconds saved, order) and **"Choices for the owner"** (≤ 4 questions, a ★ each).

## Done when

- [x] the report: In short (seconds first), the time split per action, the top-15 table, the two prototypes measured,
      the cost of Rust, verdicts, proposed build tasks, Choices for the owner, "For the lead"; results in `tasks/0587/`
- [x] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`); prototypes stay on the branch

---

## Report (filled in by the chat that did the task)

**Where and what:** `main` at 0.2.446 (10 Dec 2026), the web machine (Intel Xeon 2.1 GHz, 4 cores, no graphics card),
Blender 5.2.3 as a Python module (so the profiler can tell Python, Blender, NumPy and OpenCascade apart), the real
Blender 5.2.3 for the wheel checks. Sampling profiler **py-spy 0.4.4 with native stacks** (50 samples a second) –
every sample goes to the innermost code that did the work: **Python** (the interpreter: loops, look-ups, calls),
**Blender** (`bpy`: scene updates, RNA, BVH trees, files), **NumPy**, **C++** (OpenCascade, Manifold). cProfile only for
call counts. Rust 1.97 locally, 1.100 on GitHub. All seconds are "web machine"; nothing here was run on the owner's PC.

### In short (seconds first)

1. **Python itself is a small share of what you wait for.** In the 20 everyday Stress actions on the 11,228-part
   model (import, lists, joints, Build, sea, drag, clash, save, undo, model update): **Blender 136 s (72 %), NumPy
   28 s (15 %), pure Python 21 s (11 %)**. Without the clash check, pure Python is ~13 s of 136 s and spread thin –
   no single app function over 1 s. The big cable-lay Build (0532's line on the stress model, 17.5 s): **17.3 s Blender,
   0.1 s Python**. Rust cannot make Blender's own work faster; the slow everyday rows of 0552 were whole-model loops
   and Blender's floor, and 0554–0556 already fixed the loops by better algorithms.
2. **Where pure Python + small NumPy really cost time** (the only places Rust could help): the **clash check's narrow
   phase** (~6 s of a 30.6 s check on the stress model, about a third of the check on milling sets), the **tube mesher
   in the STEP reader** (4.3 s of a 49.5 s read), and the tube mesher's point loop (Python calling OpenCascade per
   point – Rust can't help there).
3. **Prototype, same spot both ways** (`importer/tube_mesh.rings`, the real inputs of the stress model, same rows
   kept in 23 / 23 real tubes and 600 / 600 made-up ones): **better NumPy 1.3×, Rust (PyO3) 31×**. In a whole read of
   the stress model (3 helpers, twice each): **today 49.5 s, better NumPy 49.0 s, Rust 45.2 s (−4.3 s, −9 %)**.
4. **Free wins in plain NumPy / better algorithms (no Rust):** the studio light pictures **6× faster, identical
   pixels** (0.58 → 0.09 s and 0.71 → 0.12 s, once per new project); every import re-reads the whole tree file of
   every cached model only to read its version (**0.45 s here, grows with the cache**); the clash check's box stage
   rebuilds a fixed 512 × 512 grid per call (~11 s of the stress check – estimate).
5. **Rust itself is cheap to carry and safe if set up right:** a wheel builds in **38 s on Windows, 25 s on Linux**
   (GitHub, `abi3` = one ~200 KB wheel per platform for every Python ≥ 3.11), loads in Blender 5.2.3 with its own
   NumPy 2.3.4, gives today's answers on Windows and Linux, and a bug inside it becomes a normal Python error
   (`PanicException`) – **only with Rust's default `panic = "unwind"`; with `"abort"` the same bug killed Blender
   (exit 134)**. Licences of everything it pulls in: MIT / Apache-2.0 / BSD-2 (GPL-compatible).
6. **Verdict:** keep Python + NumPy for now; do the three free fixes (B1–B3); Rust only when a real model shows the
   tube mesher or the clash narrow phase as the wait (★ in Choices).

### The time split per action

**Stress model, 11,228 parts** (`tasks/0587/run_stress.py`: the PC check's Stress lines in the bpy module; the clash
check with 0 helpers so its work is sampled; window-only lines left out: Solid, orbit, Live). Sampled seconds (the
profiler slows Blender's steps: a drag step 13 → 46 ms):

| action | sampled s | Python | Blender | NumPy | C++ | what the Python is |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| clash check (in one process) | 50.9 | 7.9 | 18.8 | 23.9 | 0 | box stage + narrow phase (below); Blender = reading the motion frame by frame + BVH look-ups |
| sea: playing with a moving sea | 29.1 | 0.7 | 28.0 | 0.3 | 0 | – |
| drag with half hidden | 28.2 | 0.4 | 27.5 | 0 | 0 | – |
| model update (main program only; revision B and the reader run as helpers) | 21.0 | 5.0 | 14.7 | 0.6 | 0.1 | bookkeeping of kept parts, the cache check |
| import Normal (main only; the reader: next table) | 16.4 | 5.0 | 8.6 | 2.1 | 0.1 | `build.prepare` 1.0 s, the cache check, studio picture (NumPy 1.5) |
| joints, Build, playing | 13.0 | 0.2 | 12.7 | 0.1 | 0 | – |
| Build again + Stop | 8.8 | 0.4 | 8.4 | 0 | 0 | – |
| joint on a sub-assembly | 4.3 | 0.2 | 4.1 | 0 | 0 | – |
| sorting, Structure list, search | 3.9 | 0.6 | 3.2 | 0 | 0 | – |
| save + open / undo / drag | 3.0 / 2.6 / 2.6 | 0.1 / 0.2 / 0 | 2.9 / 2.4 / 2.6 | 0 | 0 | – |
| 7 small lines (hover, select, panel …) | 2.6 | 0.2 | 1.9 | 0.5 | 0 | – |
| **all 20 actions** | **187** | **21 (11 %)** | **136 (72 %)** | **28 (15 %)** | 0.2 | |

**The STEP reader** (one process, `FRESING_IMPORT_WORKERS=0`, the stress model's 206 MB STEP): 83.7 s of work –
**OpenCascade 54.2 s (65 %), Python 16.5 s (20 %), NumPy 12.2 s (15 %)**; the tube mesher alone 31 s of it (Python
13.3, NumPy 11.5, OpenCascade 6.1). In a real import (3 helpers): reading 33.8 s (OpenCascade, one thread – no Python),
meshing 14.2 s.

**The solvers** (`tasks/0587/run_solver.py`: 24 test-tour sets built as the tour builds them – hoses, avoiding hoses,
drag chains, cables, drums, sea cable, moving cable, tracks, vessel at work, clash, sequence, toolpath, three tools,
tool marks, air, coolant, coolant liquid (2), welds, lifting, fine sea, vessel motion, people, operator – then every
animation built again and clash-checked; 2 cores, no helpers): 265 s – **Python 66 s (25 %), Blender 73 s (28 %),
NumPy 103 s (39 %), C++ 23 s (8 %: Manifold's cuts while milling)**. Of that the clash check is 111 s (42 %), the studio
pictures 30 s (~1.25 s per new project), the cache check 10 s (0.4–0.9 s per import). The solvers' own maths is small on
the test models: hoses 2.1 s, cables 1.5 s, coolant 5.8 s, toolpath 3.2 s (Python + NumPy, whole runs).

**Big cable-lay line on the stress model** (0532's `run_big.py`, 11,719 objects): Build 17.5 s = Blender 17.3, Python
0.1; drawing + winding + hanging the cable 14.1 s = Blender 12.1, Python 1.0, NumPy 1.1.

### Top 15 pure-Python (and small-NumPy) hot spots, by seconds a user waits

| # | spot (file) | felt in | seconds (CPU = summed work; wall = waited) | kind | verdict |
| --- | --- | --- | --- | --- | --- |
| 1 | clash **box stage** (`core/clash.py` `_in_rects`, `_moved_boxes`, `transform`, `corners`, `box_pairs`, `line_box_distance`) | clash check | stress: 22.4 s CPU of 50.9 (NumPy 20.2) – **≈ 11 s of the 30.6 s wall** (estimate, by share) | large NumPy, partly waste: a fixed 512 × 512 int64 grid with 4 running sums per call | **NumPy / algorithm** (B3) |
| 2 | clash **narrow phase** (`core/clash_pairs.py` `narrow`, `Mesh.depths` – one Python step per point –, `_candidates`, `_check_pairs`; `clash.screw_between`) | clash check, most on milling | stress 12.2 s CPU (≈ 6 s wall); 24 sets 70 s CPU; toolpath set: 20.5 of 65 s; 1.9 M NumPy reductions at ~2.4 µs, 170 k 4×4 inverses, 1.27 M one-point BVH look-ups | Python + tiny NumPy + Blender's BVH | **Rust later** (needs its own BVH) – first batching in NumPy |
| 3 | tube mesher **`rings`** (`importer/tube_mesh.py`) | import, model update (changed parts) | 15.9 s CPU of a 74 s one-process read; **4.3 s wall of 49.5 s** (measured) | tiny NumPy: ~28,000 checks of ~8 rows × 22 points | **Rust** (31×, measured) or keep |
| 4 | tube mesher points (`_surface_point`, `_plan`, `_first_look`) | import | ~10 s CPU (Python 5.2, OpenCascade 5.0) – ≈ 3 s wall | a Python loop calling OpenCascade per point | **keep** (in helpers already; Rust cannot call OpenCascade) |
| 5 | studio light pictures (`core/studio.env_pixels`, `blender/world._studio_pixels`) | the first light look of every new project / import | 0.58 / 0.71 s a picture; 1.2–1.5 s seen per project | large NumPy, waste: a complex exponential on 2 M pixels per light box | **NumPy** (6×, identical – measured) (B1) |
| 6 | cache check (`importer/runner.prune_old_caches`) | every import and model update | 0.43–0.52 s here (29 caches, 308 MB); every cached model's whole `tree.json` is parsed for one number | JSON of whole files | **algorithm**: read the version at the file's start (B2) |
| 7 | import tree preparation (`blender/build.prepare`) | import | 1.0 s on 11k | Python over nodes | keep (~1.5 % of an import) |
| 8 | model-update bookkeeping (`blender/reimport.py` `_Kept`, `_norm`, `_shape`; `build.mat_to_list`; `paths._model_sig`) | model update | ~1.5 s of 58.9 s | Python | keep |
| 9 | STEP pre-scan (`importer/step_meta._worth_reading`) | import | 1.1 s CPU (≈ 0.4 s wall) | Python | keep |
| 10 | coolant liquid (`core/coolant.py` `hash01`, `_frames`, `combine`) | coolant bake (4th axis set) | ~5.8 s CPU of 23 s (2 cores) | mid NumPy | keep |
| 11 | lifting checks (`core/lifting*`) | lifting plan set | Python 3.0 + NumPy 3.6 of 9.8 s | Python + tiny NumPy | keep (not split further) |
| 12 | welds finder (`core/welds.py`) | welds set | 1.9 s | NumPy | keep |
| 13 | hose avoidance field (`core/flex_avoid.Field`) | hose round a block | 1.1 s | tiny NumPy | keep |
| 14 | toolpath drop-cutter (`core/toolpath.DropCutter._edges`) | Make toolpath | 1.1 s | large NumPy | keep |
| 15 | part types / import tree (`core/part_types.analyse`, `import_settings.tree_of`) | import, update | 0.3–0.6 s each | Python | keep |

Not hot spots for Rust although they are slow: playing / dragging / Build / Stop / sea / save / undo (Blender's scene
updates), the reading of the STEP (OpenCascade), Manifold's cuts while milling, the clash's motion reading (Blender
frame steps, 11.5 s of the stress check).

### The top 5: what each way would gain

| spot | (a) better NumPy / algorithm | (b) Rust (PyO3) | (c) a helper process |
| --- | --- | --- | --- |
| 1 clash box stage | grid sized to the work (not 512² every call), int32, keep the boxes of parts that stand still: ~2× on 22 s CPU → **≈ −5 s** on the stress check (estimate) | the same big-array arithmetic: ≤ 2× – no reason | already split over 3 helpers |
| 2 clash narrow phase | batch the per-pair 4×4 maths over moments: ~1.5–2× on the NumPy part (estimate); the per-point BVH loop stays (Blender's BVH takes one point a call) | own BVH + inside test + screw motion in Rust: 5–20× on ~12 s CPU → **≈ −5 s** stress, ~−15 s on the milling set (estimate); a big port of hard-won rules (tasks 0067, 0110, 0378) | already in helpers |
| 3 tube `rings` | **1.3× measured, −0.5 s** a read | **31× measured, −4.3 s** a read (−9 %) | already in helpers |
| 4 tube points | no vector API in OCP for these surfaces | can't call OpenCascade | already in helpers |
| 5 studio pictures | **6× measured, identical** | not needed | – |

### The two prototypes, measured

Spot: `importer/tube_mesh.rings` – which rows of a densely sampled tube the mesh keeps (greedy: from a kept row the
farthest row whose in-between rows stay within the gap). Inputs: every 4th call of a one-process read of the stress
model (`capture_rings.py`): 23 real tubes, 581–3,898 rows × 15–29 points.

| version | time, 23 tubes (best of 3) | × | same rows kept | whole read of the stress model (3 helpers, 2 runs) |
| --- | ---: | ---: | --- | --- |
| today (NumPy, ~45 calls a check) | 3.51 s | 1.0 | – | 49.2 / 49.7 s (mesh 14.1 / 14.3) |
| better NumPy (`rings_numpy.py`: one index array for the 4 neighbours, sums instead of `einsum`, squared distance) | 2.70 s | 1.3 | 23 / 23, fuzz 600 / 600 | 48.7 / 49.3 s (mesh 13.1 / 13.2) |
| Rust (`rust/src/lib.rs`, PyO3 0.25 + rust-numpy 0.25: one pass per check, stop at the first point out, GIL let go) | 0.113 s | **31** | 23 / 23, fuzz 600 / 600, on Windows and Linux too | **44.1 / 46.2 s (mesh 9.3 / 9.9)** |

Why NumPy can't do better here: the spans are short (median 8 rows); each check is ~45 NumPy calls on arrays of a few
thousand numbers, 154 µs a check, ~19,000 checks for the 23 tubes – the time is NumPy's cost per call. A first "better
NumPy" try that judged every span from a kept row in one padded batch was **5× slower** (it computes far more spans
than the search looks at); stopping at the first point out gained nothing in NumPy.

The prototypes stay on branch `claude/cad-render-animation-0587-kzalgk` (`tasks/0587/rust/`, `rings_numpy.py`,
`studio_numpy.py`, `bench_rings.py`, `fuzz_rings.py`; a switch `FRESING_0587_RINGS=rust|numpy` in `tube_mesh.py` on the
branch only).

### What Rust would cost us

- **Toolchain in CI:** Rust is on GitHub's Windows and Linux runners (rustc 1.100.1). Measured (trial runs 48468146364,
  48469569151): build **38 s Windows, 25 s Linux** (whole job 1 min 55 s / 1 min 22 s), `maturin` + PyO3. A build per
  full run is avoidable: cache the wheel by the hash of the Rust folder. **Mac:** the `macos-14` job was cancelled by
  GitHub before its first step in both runs – not tried again (0586 covers Mac runners); a Mac wheel needs arm64 (+
  maybe x86-64).
- **A wheel per platform:** `abi3-py311` = ONE wheel per platform for Blender 5.2's Python 3.13 and every later one;
  ~200 KB. Today `tools/build_release.py` downloads the OpenCascade / Manifold wheels from PyPI; ours would be built by
  our own CI and put in `wheels/` (a new step before the release zip), listed in `blender_manifest.toml` `wheels = […]`
  like the others. The Linux test jobs need the Linux wheel too (built once per run, or taken from the cache).
- **Fallback:** keep the NumPy code and use it whenever the module does not load (as the assets pack keeps code
  looks): the app always runs; tests run both and compare (as `fuzz_rings.py`).
- **Tests:** a Rust unit test is not needed – the Python tests that compare Rust with the NumPy reference on real and
  made-up inputs are the proof (they found nothing here). One more file kind in the precheck's lane rules (`native/` →
  its tests).
- **Who reads and fixes it:** the owner can't (nor Python); AI workers read and write Rust well, but every change needs
  a compile, and a Windows-only build error is only seen on GitHub. Two languages for one formula = two places to keep
  equal: only worth it where the gain is large.
- **Crash risk inside Blender:** safe Rust has no memory errors; a bug (an index past the end) becomes a Python
  `PanicException` – **measured in Blender 5.2.3: caught, Blender kept running** – as long as `panic = "unwind"` (Rust's
  default; `"abort"` killed Blender, exit 134 – a precheck rule should forbid it, and `unsafe`). Code that runs in a
  helper process (the import's meshing) can't take Blender down at all.
- **Licences:** PyO3, pyo3-ffi, ndarray, num-*, libc: MIT OR Apache-2.0; rust-numpy: BSD-2-Clause (read from each
  crate's `Cargo.toml`) – all GPL-3.0-compatible; THIRD-PARTY-NOTICES gets them in the task that ships one.

### Verdict per spot

| spot | verdict | seconds (stress model unless said) |
| --- | --- | --- |
| clash box stage | **NumPy / algorithm** (B3) | ≈ −5 s of 30.6 (estimate) |
| clash narrow phase | **keep now; Rust later** (B5) if a real model's check is a wait | ≈ −5 s stress, ≈ −15 s milling set (estimate) |
| tube `rings` | **Rust, when Rust comes** (B4); NumPy gain too small (−0.5 s) | −4.3 s a read (measured) |
| tube points | keep | – |
| studio pictures | **NumPy** (B1) | −0.5 s per picture (measured) |
| cache check | **algorithm** (B2) | −0.45 s per import here; more with many cached big models |
| 7–15 | keep | each ≤ ~1.5 s, mostly a few % of their action |
| everything Blender does (Build, playing, drag, sea, save, undo, relations rebuilds) | not reachable from Rust | – |

### Proposed build tasks

| # | files | what | model · effort | expected seconds | order |
| --- | --- | --- | --- | --- | --- |
| B1 | `core/studio.py`, `blender/world.py` | light pictures: each box's mask from one row × one column, only its own rectangle (`tasks/0587/studio_numpy.py` on the branch); test: pixels identical | Sonnet · Low | −0.5 s per new project's light picture | first – any time |
| B2 | `importer/runner.py` | the cache check reads only the version at the start of `tree.json` (the writer puts it first) | Sonnet · Low | −0.45 s per import here, grows with the cache | first – any time |
| B3 | `core/clash.py` | box stage: `_in_rects` grid sized to the rectangles / items (int32), boxes of still parts kept between moments; measure on the stress line and the toolpath set; test: the same rows | Opus · Medium | ≈ −5 s on the stress check (estimate) | after B1/B2; not beside another clash task |
| B4 | new `native/` (Rust crate), `importer/tube_mesh.py`, `tools/build_release.py`, `.github/workflows/tests.yml`, `blender_manifest.toml`, `THIRD-PARTY-NOTICES.md` | **only if the owner picks Rust:** the `fr_fast` wheel built in CI (Windows + Linux, cached by hash), shipped as a wheel, NumPy fallback, `rings` first; precheck forbids `panic = "abort"` and `unsafe` | Opus · High | −4.3 s per 11k-part read (measured) | after B3 and the CI studies 0583–0585 |
| B5 | `core/clash_pairs.py` (+ `native/`) | only after B4 has shipped a while: the narrow phase in Rust with its own BVH; the inside-test rules ported one by one, compared on every tour set | Opus · High | ≈ −5 s stress, ≈ −15 s milling set (estimate) | last |

### Choices for the owner

1. **The three free fixes** (light pictures, cache check, clash boxes; no new language): ★ **do them** (B1–B3) / not now.
2. **Rust in the app:** ★ **not now** – most of the waiting is Blender, and Rust buys 4 s per 11k-part import today;
   revisit when one of your own models shows the import's meshing or the clash check as the wait / yes, start small
   (B4: the tube mesher, a 200 KB file per platform, NumPy kept as fallback) / yes, and plan the clash check next (B5).
3. **One number from your own model** (numbers only, in a chat): ★ **yes** – how long the meshing takes in an import
   of your biggest pipe- or hose-rich model; that decides question 2 / no.

### For the lead

- **How it was measured:** `tasks/0587/run_stress.py` (Stress lines in the bpy module), `run_solver.py` (24 tour sets,
  `case_<set>` frames for grouping), `split.py` (py-spy raw → kinds per action and per app function), `leaves.py`
  (what NumPy / Blender really did), `capture_rings.py`, `time_import.sh`, `prof_case.py`; results in
  `tasks/0587/results/` (`*_split.txt/json`, `stress_run.log`, `solver_run.log`, `solver_times.json`,
  `import_rings_timing.txt`, `rings_bench.txt`, `rings_fuzz.txt`, `studio_numpy.txt`, `clash_toolpath_cprofile.txt`,
  `panic_abort.log` / `panic_unwind.log`, `lay_*`, `reader_split.*`, `rings_stats.json`).
- **cProfile misleads on bpy code:** an attribute read (`ob.matrix_world`, `ob.bound_box`) is not a call, so its C time
  lands in the app function's own time: 0552's "`_bake` own 10.3 s" / "`update_bounds` own 4.7 s" are Blender's work.
  py-spy with native stacks shows it as Blender.
- **py-spy `--native --subprocesses` crashed (segfault) twice at full size** (once in the clash check with 3 helpers,
  once in the import): the main program was profiled alone (clash with 0 helpers) and the STEP reader on its own with
  0 helpers. Threads that only measure (heartbeat, memory watch) are listed apart and left out of the sums; GIL waits
  there look like "Python".
- Not measured: the 25k / 100k ships (0465's generator holds the cable-lay spread – not used); 0552's 100k profiles
  were read instead (all Blender floors and whole-model loops, since fixed by 0554–0556); a Mac wheel (job cancelled
  by GitHub, 0586's field); the box-stage and narrow-phase gains (estimates from the split, not prototypes).
- GitHub: 2 trial runs of `trial-0587.yml` (≤ 3 allowed), 3 jobs each; `tests.yml` on the branch skips the branch
  (`!claude/cad-render-animation-0587-*`), so no test run started. No subagents. Branch to delete later:
  `claude/cad-render-animation-0587-kzalgk`.
