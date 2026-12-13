# 0664 – AI user tests, wave 5, block B12: CAD engineer – lifting, cranes, lead motions (findings only)

**Who:** worker · **Status:** open – can start (brief on `main` 13 Dec 23:5x) · **Branch:** `task/0664-ai-user-tests-b12-engineer-lifting`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0664-ai-user-tests-b12-engineer-lifting.md`, `tasks/0664/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

Run a block the way **0550** did (read `tasks/0550-ai-user-tests-b10.md` "Do" and its report's lessons, `tasks/0436-study-ai-user-tests.md`
"How to run" / "Rules that keep findings real", the helper brief `tasks/0436/brief_template.md`, the driver
`tasks/0436/drive.py` + `fr_drive.py` copied out of the repository). **The version:** the newest `v0.2.*` tag when you
start (0.2.523 at the time of writing) – name it. **No AI tester has used the app since 0.2.389 – 134 versions.**
Write each job in the persona's own words in `tasks/0664/jobs.md` first; never tell a helper where a button is. Helpers
Sonnet · High unless a job needs judgement of looks (Opus). Each row of findings: what the persona wanted, what they did,
what happened, severity, a proof (log line / screenshot crop / a minimal repro), and **"already a row?"** (grep TASKS.md
and the open study pages first – known rows are listed, not re-found).

| helper | persona | jobs (their words) |
|---|---|---|
| 1 | CAD engineer (E), new to rendering | a machine from Inventor (an invented painted / bare STEP – `tools/` makers) set up with joints; a lead motion "Boom up" that moves three joints and one made of two others (0572a–e); the drop-down live; a lifting plan of a skid with two slings round it (0602–0604f), with their own spreader made in a few clicks (0605–0608) |
| 2 | Lifting engineer (L) | a tandem lift with two cranes (0609–0612): hook both, propose, the master slider, a plan sheet per crane (PDF + DXF); the overhead crane in a drawn workshop (0617–0623 as far as merged) lifting a part; a moving crane stays smooth (0660); importing into a crane project (0661) |

Also check every number the plan sheets print against a hand calculation (two cases) – a wrong number is severity 1.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0664/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [ ] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0664/`
- [ ] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
