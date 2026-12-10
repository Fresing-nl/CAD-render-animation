# 0587 – Study: what would run faster outside Python – Rust, NumPy or a better algorithm (findings + one prototype each)

**Who:** worker · **Status:** running (findings only) – branch `claude/cad-render-animation-0587-kzalgk` · **Branch:** `task/0587-study-faster-engine`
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

- [ ] the report: In short (seconds first), the time split per action, the top-15 table, the two prototypes measured,
      the cost of Rust, verdicts, proposed build tasks, Choices for the owner, "For the lead"; results in `tasks/0587/`
- [ ] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`); prototypes stay on the branch

---

## Report (filled in by the chat that did the task)
