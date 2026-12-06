# 0550 – AI user tests, wave 4, block B10: what the night of 5–6 Dec brought, used through the app (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0550-ai-user-tests-b10`
**Started by:** lead, 6 Dec 2026 23:5x (owner: "go all out" – research tasks; the app moved from 0.2.340 (B7–B9) to
0.2.389 with 49 versions no AI tester has used) · **Model:** Opus · effort High (the block's worker); helpers in the table
**Area:** none in the app – findings only. Pushes touch only `tasks/0550-ai-user-tests-b10.md`, `tasks/0550/` and
`TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.
**Not:** any file outside `tasks/` – no code changes, also not to the driver in `tasks/0436/`.

## Do

Run a block in the way of **0436's first wave** (read `tasks/0436-study-ai-user-tests.md` "How to run", "4. Rules that
keep findings real", "6. Size and cost", "7. Pilot"; the helper brief `tasks/0436/brief_template.md`; the driver
`tasks/0436/drive.py` + `fr_drive.py`, copied out of the repository as "How to run" step 3 says) and what waves 1–3
taught (section 7 of `tasks/0455-…-b4.md`, `0456-…-b5.md`, `0457-…-b6.md`, and the "What waves 1 and 2 taught" list in
`tasks/0485-ai-user-tests-b9.md` – the driver limits, `--home` per helper, the render lock, Draft renders, known rows).

**The version:** the newest `v0.2.*` tag when you start (0.2.389 at the time of writing; more may merge while you run –
name the one you used).

**New jobs – the features since 0.2.340** (write each job in the persona's words in `tasks/0550/jobs.md` first, the way
`coverage.py`'s `JOBS` are written; never tell a helper where a button is):

| helper | persona | jobs (what they want done, in their words) | model |
|---|---|---|---|
| 1 | Animator (A) | an exploded view of the crane made in its window, two pieces moved by hand, reopened later (0480c); steps that start together / last the whole animation (0480b); hand keys kept after a Build (0527); a camera path as a curve (0528); a CNC program on the time line with Look at the tool (0530) | Opus · Medium |
| 2 | Sales (S) | a quick look of the product in seconds (0513); a piece of the film only; a picture with labels before it is made + an e-mail clip (0514); a night queue of three outputs (0515); a client view where looks tried are not saved (0518) | Sonnet · Medium |
| 3 | Offshore / CAD engineer (E) | a ship built from modules brought from another project (0523, "Add model from project"); the sea cable in metres with a sea state in Hs / Tp and a bend-radius warning (0531); the joint arrows in their new types (0502); one Build of a cable line beside a big model (0532a's speed – the stress model) | Opus · Medium |
| 4 (after 1–3, alone) | Designer (D) | a material from Poly Haven / ambientCG and a 360° photo of his own kept for the next project (0506, 0507 – if the web machine is refused the sites, say so in one line and test the rest offline: "+ Add my own…", Keep…, the company switch); models named after their file, Open read-only, CSV for Excel (0522); the first start and text size (0519) | Sonnet · Medium |

Rules as before: only invented / openly licensed models from the repository and the Learn window's sets; never the
owner's STEPs, the private vessel's equipment or the Fresing 400; at most 3 helpers at once; never two Final renders at
once; spend at least 20 minutes and 30 shots on each job; no keys the helper did not read on the screen; known rows
(waves 1–3) are counted, not repeated; a known row still there after its fix merged is a new row.

## Done when

- [ ] `tasks/0550/jobs.md` (the new jobs) and the report in this file in 0436's format (In short, rows worst first,
      worked well, missing features, did they finish, coverage, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold – check `git branch -r` and TASKS.md)
- [ ] an **Owner's picks** box at the top for missing features (choices written out); pictures for the worst rows in
      `tasks/0550/` (small crops)
- [ ] TASKS.md: this row "done – findings"; report pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
