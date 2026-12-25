# 0882 – Two tests that stop the merge train

**Started by:** lead, 25 Dec 2026 · **Goes first:** no train since 25 Dec 05:46, 43 finished tasks wait
**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – can start · **Branch:** the session's
**Area:** `tests/test_parts_app.py`, `fresing_render/pccheck/heavy.py`, their tests; `tools/ci_times.json` / `ci_layout_times.json` only if the piece must be planned anew
**Private vessel:** no

**This task merges by the claim path** (CLAUDE.md, "The claim path stays the fallback"), not by the train: the train starts again by itself only when `main` has new code. No version when nothing the owner sees changed.

**1. A setting that is a list has no field, and that is right.** `test_every_setting_of_every_kind_has_a_field` (0859b) wants a field for every setting. `ops_parts._field` gives none for a list, by its own words ("no number, choice or tick"). `main` has no kind with a list, so it is green there; 0859d brings three (`more` of the handrail, the cable tray and the fence), 0859e one (`points` of the pipe along a line). Red in trains 51714241142 (0859e alone) and 51722928927 (0859d).
- The test leaves out settings whose start value is a list, and goes on asking for every other one.
- A made-up kind with a list in the test proves it: its other settings have fields, the panel draws, a change of another setting keeps the list as it was.
- Then try it for real: merge `claude/gallant-lamport-jnn63w` (0859d) and `claude/trusting-ride-75jitb` (0859e) into a throw-away branch and run `tests/test_parts_app.py` there. Whatever else is red there is mended here, or named in the report.

**2. The scaled-down Heavy check is too slow for a slow runner.** `heavy.stills_eevee` took 194 – 415 s without a graphics card in four green runs; its piece ended at 260 – 495 s. In four red ones the piece was stopped at 600 s while standing in this line: runs 51673971643, 51689340305, 51705055957, 51718346677. A slow runner, not a task: the sets of tasks differ and the same tasks passed in others.
- Scaled down only: at most a third of today's time (smaller picture, fewer frames, or one start of EEVEE in place of several: measure which one costs). The owner's full check stays as it is.
- Measure where the time goes first; say it if something on `main` made it slower lately.

**Done when:** both proven as above · one green `[full run]`, with the time of the Heavy piece in the report · landed by the claim path, `main`'s run green · **the train has started again** (`python3 tools/merge_train.py --queued`; when it has not after 10 minutes, start a step by hand as CLAUDE.md says) · report.
**For the report:** 0859e was sent back only for point 1: say that its session can queue again.

## Report (25 Dec 2026)

**Both mended, landed by the claim path (no version), the train rides again:** `main`'s run 51800876408 green (docs);
train 0.2.670 started 15:38 with 0859d, 0852g, 0866c, 0856b, 0860b, 0857e. Its own result was not known when this was
written.

- **0859e's session can queue again:** it was sent back only for point 1.
- **List settings:** the test leaves out settings whose start value is a list and asks for every other one; a made-up
  kind with a list proves the fields, the panel and that the list is kept. With 0859d + 0859e merged into a throw-away
  branch: `test_parts_app.py` 43 passed, all `test_parts*.py` 740 passed. Nothing else was red.
- **Heavy check:** the time is EEVEE's samples. Web machine (4 cores), `heavy.stills_eevee`: 64 samples 61 – 74 s,
  quarter-size picture 57 s, 16 samples at half size 22 s, 8 samples 14 – 16 s. Scaled down now renders 8 samples
  (the picture was looked at: whole). GitHub, full run 51797115134: the line 72 s (before 194 – 415 s in green runs),
  its piece (real app r22) 184 s of 600. The owner's full check keeps 64 samples.
- **Did `main` make it slower lately?** No sign of it: the line's render settings are as before. Not measured against
  older versions.
- **Runs:** one `[full run]` (51797115134), one job re-run: `test_local_run.py::test_the_sampler_counts_the_whole_process_tree`
  (on `main` since 24 Dec) read 4 MB written instead of 7 or more – a timing flake, **it can stop a train too**: lead.
- Sonnet · Medium: right.
