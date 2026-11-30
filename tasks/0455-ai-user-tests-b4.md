# 0455 – AI user tests, wave 1, block B4: animator (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0455-ai-user-tests-b4`
**Started by:** lead, 30 Nov 2026 (owner 10:0x: "Wave 2: B4–B6 user tests"; 0436's first-wave blocks after B1–B3) · **Model:** Opus · effort High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0455-ai-user-tests-b4.md`, `tasks/0455/` and `TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.
**Not:** any file outside `tasks/` – no code changes, also not to the driver in `tasks/0436/`.

## Do

Run **block B4 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules
that keep findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper
brief `tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`) and the driver `tasks/0436/drive.py`
+ `fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | Sanne, skilled animator | **A1 + A4** | Opus · Medium |
| 2 | Sanne | **A2 + A3** | Opus · Medium |
| 3 | Sanne | **A5 + A6** | Opus · Medium |

**What wave 1 taught (read the method notes of `tasks/0439-ai-user-tests-b1.md`, `tasks/0440-ai-user-tests-b2.md`, `tasks/0441-ai-user-tests-b3.md` – section 7 – before you start):**
- **Driver:** give each helper its **own `HOME`** in `drive.py start` (wave 1 mixed their Pictures / Documents);
  add **real keys and clicks** via `xdotool` (`apt-get install -y xdotool`; `key NAME real` / `click X Y real`) for
  when a simulated Esc or click does nothing. Key names in capitals (`A`). Keep these additions outside the repository
  and say in the report what you added (a later task moves the driver to `tools/`).
- **Brief lines to add:** `app.log` is off-limits to helpers; file names without brackets; "spend at least 20 minutes
  and 30 shots on each job before you call it done"; "before your answer, check the rules: no keys you did not read on
  the screen, the render lock before every long render".
- **Renders on 4 cores:** set the projects' quality to **Draft**, use the Time test and a short sample for videos;
  Final only small. A stuck render is **known** (0439 row 1 → task 0444): note it once, don't spend repeats on it.
- **First click only focuses** (B3 method note 1) – a driver limit, not a row.
- **Known rows:** wave 1's rows are being fixed (0444–0454). When a helper meets one, write it as "known (0439 row N)"
  with its count – no new row, no repeat. New rows only for what wave 1 did not report.

- **Version:** the newest `v0.2.*` tag when you start (`git tag -l 'v0.2.*' | sort -V | tail -1`; 0.2.297 at the time
  of writing) – name it in the report.
- **Helpers' files:** only invented / openly licensed models from the repository and the Learn window's sets, under
  plain names. Never the owner's STEPs, never the private vessel's equipment (CLAUDE.md section 6), never the Fresing
  400 or a test model of its size class.
- At most 3 helpers at once, never two Final renders at once; the budget per helper as 0436 section 6.
- Missing features go to an **Owner's picks** box at the top of the report (as 0440 did, with the choices written
  out); they are not fix tasks.
- **A4** ("queue the night's renders") starts from her projects of A1–A3: let helper 1 run A1, then A4 after helpers 2 / 3 have saved theirs (or give A4 the Learn window's crane if they are late – say which).
- She knows Blender: opening Full access when the app is in her way is in character – note **where** and **why** she did it (a row of its own kind: "left the app for Blender").

## Done when

- [ ] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold – check `git branch -r` and TASKS.md for 0444–0454)
- [ ] Owner's picks box at the top; known rows counted, not repeated
- [ ] Pictures for the worst rows in `tasks/0455/` (small crops); TASKS.md row "done – findings"

**Running beside it:** **0456** (B5 machines) and **0457** (B6 CNC + offshore) – each its own session and machine, no shared files. Code tasks run beside; nothing here touches their files.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:** nothing in the app.

**Tested and measured:**

**Runs:** none – every push touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Subagents:**

**Open points:**
