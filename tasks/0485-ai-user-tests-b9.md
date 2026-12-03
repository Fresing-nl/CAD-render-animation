# 0485 – AI user tests, wave 3, block B9: tour + share + owner's screen (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0485-ai-user-tests-b9`
**Started by:** lead, 3 Dec 2026 23:4x (owner 23:4x: "B7–B9 now"; 0436's first-wave blocks after B1–B6) · **Model:** Opus · effort High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0485-ai-user-tests-b9.md`, `tasks/0485/` and `TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.
**Not:** any file outside `tasks/` – no code changes, also not to the driver in `tasks/0436/`.

## Do

Run **block B9 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules that keep
findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper brief
`tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`; the tour passes = `TOUR_PASSES`) and the
driver `tasks/0436/drive.py` + `fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | Test-tour runner | **tour pass 4** | Sonnet · Medium |
| 2 | IT / company admin | **I2** – two settings folders, one project | Opus · Medium |
| 3 | Sales (S persona) | **S1 again on a 2560 × 1440 screen**, UI scale 100 % (the owner's screen) | Sonnet · Medium |
| 4 (later, alone) | Animator (A persona) | **A6** alone (B4's open point), then **A7b** – a drawn flex job (hose / cable drawn by clicking) on an arm **without** hoses (B5's open point; write the job in the persona's words in your report, outside `coverage.py`) | Opus · Medium |

**What waves 1 and 2 taught (read section 7 of `tasks/0455-ai-user-tests-b4.md`, `0456-…-b5.md`, `0457-…-b6.md`
before you start):**
- **Driver:** `drive.py start --home` – each helper its own `HOME` (Documents / Pictures / Videos / Desktop made);
  `browser.js` (Playwright, SwiftShader, 1366 × 768 / `--phone` 390 × 844) for the 3D page. **Real X clicks
  (`xdotool`) do not reach the app's UI while Blender runs with `--enable-event-simulate`** (B5) – use them only for
  what Blender reads outside its event queue (a render's break check). Keep these additions outside the repository and
  say in the report what you added (a later task moves the driver to `tools/`).
- **Brief lines to add:** `app.log` is off-limits to helpers; file names without brackets; "spend at least 20 minutes
  and 30 shots on each job before you call it done"; "before your answer, check the rules: no keys you did not read on
  the screen"; **the render lock: run `mkdir render_lock` alone, read its answer, then render** (B4: two chained
  `mkdir … &&` slipped).
- **Renders on 4 cores:** projects on **Draft**, the Time test; a video job gets a **2–3 s sample or a frame range**
  (B5: every Draft video estimate was 4.5–25.8 h). Final only small. A stuck render is known (0439 row 1 → 0444).
- **First click only focuses** – a driver limit, not a row.
- **Known rows:** waves 1–2's rows went to fix tasks 0444–0454 and 0459–0463 (most merged). A helper that meets one
  writes "known (04xx row N)" with its count – no new row. New rows only for what waves 1–2 did not report; a known row
  that is **still there after its fix merged** is a new row ("0444 row 1 still happens on v0.2.3NN").
- **Version:** the newest `v0.2.*` tag when you start (`git ls-remote --tags origin 'v0.2.*'`; 0.2.339 at the time of
  writing) – name it in the report.
- **Helpers' files:** only invented / openly licensed models from the repository and the Learn window's sets, under
  plain names. Never the owner's STEPs, never the private vessel's equipment (CLAUDE.md section 6), never the Fresing
  400 or a test model of its size class.
- At most 3 helpers at once, never two Final renders at once; the budget per helper as 0436 section 6.
- Missing features go to an **Owner's picks** box at the top of the report (choices written out); they are not fix
  tasks.

**Block notes:**
- **Helper 3** runs the virtual screen at 2560 × 1440 (`drive.py start` with that size) – the owner's own screen.
  Rows here are what is too small, cut off or badly placed at that size; compare with B2's S1 rows (0440).
- **Helper 4** starts after helpers 1–3 are done (4 cores); A6 has its own HOME, no other helper's projects.
- The Share part: the 3D page (`browser.js`, laptop and `--phone`) and the picture / video outputs a salesman would send.

## Done when

- [ ] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold – check `git branch -r` and TASKS.md)
- [ ] Owner's picks box at the top; known rows counted, not repeated
- [ ] Pictures for the worst rows in `tasks/0485/` (small crops); report copied to `main` (`tasks/`-only push,
      `[skip ci]`); TASKS.md row "done – findings"
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it:** **0483** (B7) and **0484** (B8) – each its own session and machine, no shared files. Code tasks run beside; nothing
here touches their files.


---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Open points / follow-up tasks:**

**Owner's check:**
