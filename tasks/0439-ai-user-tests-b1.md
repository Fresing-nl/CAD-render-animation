# 0439 – AI user tests, wave 1, block B1: newcomers (findings only)

**Who:** worker · **Status:** running (30 Nov 06:53) · **Branch:** `task/0439-ai-user-tests-b1`
**Started by:** lead, 30 Nov 2026 (owner 07:4x: "AI user-test wave 1"; method = study 0436) · **Model:** Opus · effort
High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0439-ai-user-tests-b1.md`, `tasks/0439/` and
`TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.

## Do

Run **block B1 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules that keep
findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper brief
`tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`) and the driver `tasks/0436/drive.py` +
`fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | newcomer (as the pilot's Lotte) | **N1 + N2** | **Sonnet · Medium** – compare with the Opus pilot: does it find rows 1–12 too? |
| 2 | newcomer | **N3 + N4** | Opus · Medium |
| 3 | newcomer | **N5 + N6** | Sonnet · Medium |

- **Version:** the newest `v0.2.*` tag when you start (`git tag -l 'v0.2.*' | sort -V | tail -1`; 0.2.295 at the time
  of writing) – name it in the report.
- **Re-check the pilot's 12 rows** (0436 section 7) as "holds / partly / still stands", like 0411 did for 0380.
- **Helpers' files:** only invented / openly licensed models from the repository, under plain names (`Crane A.step`).
  Never the owner's STEPs, never the private vessel's equipment (CLAUDE.md section 6), never the Fresing 400 or a test
  model of its size class. N6's house: the repository's example house.
- At most 3 helpers at once, never two Final renders at once; the budget per helper as 0436 section 6.
- Missing features go to an **Owner's picks** box at the top of the report (as 0411); they are not fix tasks.

## Done when

- [ ] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold)
- [ ] A line on the Sonnet question (helper 1 vs the Opus pilot): keep Sonnet for plain personas or not
- [ ] Pictures for the worst rows in `tasks/0439/` (small crops); TASKS.md row "done – findings"

**Running beside it:** **0440** (B2 sales) and **0441** (B3 engineer) – each its own session and machine, no shared
files. Code tasks of the 30 Nov wave run beside; nothing here touches their files.

## Report (filled in by the chat that did the task)
