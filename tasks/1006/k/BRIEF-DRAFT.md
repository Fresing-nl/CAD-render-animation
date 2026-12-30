# Fixed parts in the render copy · draft – lead review

**Status** Hold. No automatic grouping. The lead can start the proof
pieces after the owner answers [the questions](DESIGN.md). A shipping
task needs a new decision. Start every piece from main, never merge
`prep/1006k-one-piece`. Branch names below await task numbers.

**Goal** Shorten a long film while preserving every picture, the
editable project, stopping and resuming, and the next job.

**Background** Read 0997e, 0997f and DESIGN.md. A six-frame test of the
live ground changed the same pixel four times. Repeating each arm gave
the same pixels within that arm. Quicker later frames alone cannot
justify shipping. Weather changed one point by 250 levels at 25k. Both
instance methods kept it, and Geometry Nodes saved time on later
frames. The prototype's fixed grid was made after Build and
has a known origin. Real parts do not have that guarantee.

**First experiment after A** Use the weather case to compare Geometry
Nodes instances with ordinary sharing in D and E. Keep shared meshes
out of the joining path. Carry an instance path forward only if it
passes the same identity, memory and time tests as a block. Stop if
neither approach passes.

## A · Decide what proof a batch needs

**Who** Worker · GPT-6.3 Astra · High · `task/NNNN-static-plan`

**Area** New `fresing_render/core/static_plan.py`, `tests/test_static_plan.py`

**Goal** Give the other pieces one interface and a safe empty result.

**Done when**

- [ ] Freeze immutable Part facts (ID, source, dependencies, flags,
      transform, vertices, corners, triangles, bytes), ReadSet (IDs,
      unresolved reasons), Batch and Plan. Define the provider inputs
      scene, job and baked setup and the worker permit's lifetime.
- [ ] `plan(parts, reads, remaining_frames, budget_bytes)` gives ordered
      groups, memory estimate and counts by refusal reason. Unknown or
      cyclic references, incomplete providers, budget overflow and
      missing facts fail closed. No clock or UI dependency.
- [ ] Empty, one, duplicate ID, groups of 99/100/101, repeated geometry,
      overlapping exclusions and 100k leaves tested. Count passes over
      facts and edges. Keep the work linear apart from stable sorting.

**Leave out** Blender edits, file changes and any switch to enable this.

## B–E · May run together after A

### B · Protect every part another function can read

**Who** Worker · GPT-6.3 Astra · High · `task/NNNN-static-reads`

**Area** New `blender/static_reads.py`, `tests/test_static_reads.py`

**Goal** Prove eligibility for a small, explicit subset of imports.

**Done when**

- [ ] Implement `collect(scene, job, setup) -> (parts, reads)`. Resolve
      Blender users and app names, UIDs, nested groups, whole-subtree
      operations and implicit readers in DESIGN.md. One missing resolver
      or unknown live handler rejects the affected scope or whole job.
- [ ] Table-driven exclusion tests cover every rule. Compare the
      resolvers with `steps.ids()` so a new kind cannot slip through.
      Include a hidden middle frame, moving ancestor, target of a driver
      or camera, shadow-only object and a shared nested shader.
- [ ] Demonstrate a real positive case on a generic imported assembly.
      Count accepted, protected and unknown. Report zero if none qualify.

**Leave out** Editing individual step modules, handlers and the registry.

### C · Make and discard the blocks

**Who** Worker · GPT-6.3 Astra · High · `task/NNNN-static-blocks`

**Area** New `blender/static_blocks.py`, `tests/test_static_blocks.py`

**Goal** Apply a plan exactly once in a disposable worker.

**Done when**

- [ ] Implement `apply(permit, plan, should_stop)` with counts, times
      and bytes. Reject stale, reused or missing permits, changed IDs,
      partial collections, unsupported surfaces and over-budget batches.
- [ ] Compare all ordered world corners, normals, face assignments,
      bounds and triangle counts against the originals. No welding.
      Refuse mirrors, animation, distant translations that lose precision
      and all unproved transforms. Count resulting objects and redraws.
- [ ] Inject a stop and an exception before, during and after replacement.
      The worker can be discarded without a save or a half-built picture.

**Take from prep** The disconnected face loop, collection swap experiment,
instance setup in `alternatives.py` and winding test. The grid-specific eligibility check is insufficient.

**Leave out** Queue entry points and project persistence.

### D · Find a way to keep the picture exact

**Who** Worker · GPT-6.3 Astra · High · `task/NNNN-static-pictures`

**Area** New `tests/static_pictures.py`, `tests/test_static_pictures.py`

**Goal** Make any changed point visible to the test, even in a shadow.

**Done when**

- [ ] Reproduce the live-ground and weather failures first. Compare unchanged repeats,
      shared versus unique data, plain versus blocks and both instance
      methods. Retain positive controls from `optics.py`, use `isolate.py` to separate sharing from joining, and keep the
      one-channel, one-point test from `test_one_piece.py`.
- [ ] Exercise step boundaries and motion subframes, shadows, repeated
      material groups, palettes, bevels, denoising, animated seeds and
      motion blur. Compare linear render passes, alpha and decoded output
      separately. Record the worst frame, point and affected count.
- [ ] Zero differences in every allowed case on repeated runs per device.
      If equality requires excluding every useful case, report no go.

**Leave out** Silently accepting a tolerance, changing samples or looks.

### E · Measure the entire wait

**Who** Worker · GPT-6.3 Astra · High · `task/NNNN-static-cost`

**Area** New `tools/bench_static.py`, `tests/test_static_cost.py`

**Goal** Determine when the cost of grouping is recovered.

**Done when**

- [ ] Reuse the tour selection, frame wrapper and pixel reader from
      `trial.py`, `coverage_check.py` and `report.py`. Also load a public
      STEP assembly before Build, with unique meshes, detail and
      hundreds of repeated placements. Count real eligible geometry.
- [ ] Alternate five independent job pairs at 2k, 10k, 25k and 100k.
      Report medians from Start through PNG, following PNGs, end to exit,
      original copy and Build, grouping, graph evaluation, Cycles sync,
      tracing, denoising, RAM and device peak. Time a short piece too.
- [ ] Separate Linux CPU and Windows RTX 3090 results. Use the same
      project and settings within a pair. Count scans and object visits
      in regression tests. No wall-time threshold on a shared runner.

**Leave out** Applying a CPU multiplier to GPU performance.

## F · Queue integration only after B–E and a fresh go decision

**Who** One integration worker · GPT-6.3 Astra · High · `task/NNNN-static-film`

**Area** Shared `fresing_render/queue_runner.py` and `blender/queue.py`,
new `tests/test_static_queue.py`, guide and What's new for the release

**Goal** Use only the approved subset on profitable, independent local jobs.

**Done when**

- [ ] Only a confirmed separate copy can issue the permit. No original-file
      fallback, interactive session, PC check, distributed job or partial
      cache can enter it. Ordinary fingerprint and frame verification
      still see the real project. No saved field or versioned cache change.
- [ ] Test restart after cancellation, disk full, stale permit, failed
      grouping, undo in the editor and a second job from the same project.
      Compare file bytes, frames, masks, names, final movie and job status.
      Retry only from a freshly opened copy. No mixed pictures.
- [ ] Recheck D and E against the integrated job. Stop if exactness, peak
      memory or the owner's minimum gain fails.

**Leave out** Build, editor picking, exporting, automatic change to an
old project and any unapproved setting.

## Report required per piece

**Chat / date / model and effort** · **What changed** · **Tested and
measured** (machine, project, failures first) · **Open points**.
For numbered builds use the lead's current testing, release-note and
handoff rules. Independent review before integration. No build, queue
or release is authorised by this draft.
