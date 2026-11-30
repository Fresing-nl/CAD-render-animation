# 0441 – AI user tests, wave 1, block B3: CAD engineer (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0441-ai-user-tests-b3`
**Started by:** lead, 30 Nov 2026 (owner 07:4x: "AI user-test wave 1"; method = study 0436) · **Model:** Opus · effort
High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0441-ai-user-tests-b3.md`, `tasks/0441/` and
`TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.

## Do

Run **block B3 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules that keep
findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper brief
`tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`) and the driver `tasks/0436/drive.py` +
`fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | CAD engineer (Inventor every day, new to rendering, knows no Blender) | **E1 + E6** | Opus · Medium |
| 2 | CAD engineer | **E2 + E5** | Opus · Medium |
| 3 | CAD engineer | **E3 + E4** | Opus · Medium |

- **Version:** the newest `v0.2.*` tag when you start (`git tag -l 'v0.2.*' | sort -V | tail -1`) – name it in the
  report.
- **Helpers' files:** only invented / openly licensed models from the repository, under plain names ("my Inventor
  assembly" = an invented test model; revision B = its second revision as the update tests use; the weldments = the
  repository's invented weld test models; E6's OBJ = a repository mesh). **Never the owner's STEPs** (the 0323 / 0340 /
  0370 STEPs are attach-only and not in the repository), never the Fresing 400 or a model of its size class, never the
  private vessel's equipment.
- **Painted / bare / partly painted import is 0340's** (starts today): note what E1 / E3 meet with paint, but leave
  the fix to 0340 (put such rows under lane "Looks / import – 0340").
- At most 3 helpers at once, never two Final renders at once; the budget per helper as 0436 section 6.
- Missing features go to an **Owner's picks** box at the top of the report (as 0411); they are not fix tasks.

## Done when

- [ ] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold)
- [ ] Pictures for the worst rows in `tasks/0441/` (small crops); TASKS.md row "done – findings"

**Running beside it:** **0439** (B1 newcomers) and **0440** (B2 sales) – each its own session and machine, no shared
files. Code tasks of the 30 Nov wave run beside; nothing here touches their files.

## Report (filled in by the chat that did the task)
