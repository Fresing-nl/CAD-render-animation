# 0877 – Tests: shorter pieces, and only what can have changed (0877a, b, later c, d)

**From:** study 0788, build tasks T2, T3, T5, T6. **The owner picked on 23 Dec 2026:** the new way · two processors of 32 cores with 256 GB · a rented day first · tests in a virtual machine of their own · a test runs again only when something it uses has changed. Windows parts stay at GitHub.
**This repository is public:** nothing about the owner's home, network or customers.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (T2) | The five longest test files in pieces of at most 5 minutes | Sonnet · Medium | 0867 (it cuts one of them) |
| **b** (T3) | The skipping, on trial at GitHub: it only says what it would skip | Opus · High | 0876b |
| c (T5) | The test machine: a clean process per test file, queue, answer on the commit, night run | Opus · High | the rented day, the machine, 0878e; brief later |
| d (T6) | Skipping switched on for branches | Opus · High | two weeks of b without an unexplained miss, c; brief later |

---

# 0877a – Shorter pieces

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** (lead, 24 Dec) · **Branch:** the session's
**Area:** the five longest test files (0788 names them by 31, 17, 10, 7 and 6 minutes; take today's five from `tools/ci_times.json` and a green run), `tools/ci_layout_times.json`. No app code

**Added 24 Dec:** the real-app tests `startupdate` and `tourui` grow with every tour set and stopped several tasks at their time limit (0837b, 0847c, 0825a). 0868a made `startupdate` start from the newest versions only (34 s): check that both stay under 5 minutes with 40 more tour sets, and cut `tourui` by set if not.

On a machine of 64 cores the longest single file decides how long a run takes. Cut by subject, one shared set-up per process where the set-up is what costs. Every check of today is still made: a list before and after. **Done when:** no file over 5 minutes on GitHub · one green `[full run]`, its times recorded · report, queued (`--no-version`).

## Report 0877a (24 Dec 2026)

**Done:** the longest test files are cut into pieces. The longest was about 30 minutes; now the longest is under 6.
No app code changed. Full run 51676843222 green: 12.7 min, 174 jobs.

**One point of "Done when" not fully met:** three files were over 5 minutes in that run – `test_lifting_make_app_kb_d_long`
346 s (one single crane build, cannot be cut; 192 s on an earlier runner), `test_site_turbine_standin_project` 335 s,
`test_site_thor_loop_8` 312 s. GitHub's machines differ by 1.4 x and more; on a typical one they stay under.

**What changed**
- 21 test files cut; a new piece says `SPLIT_FROM = "test_x"`, and a lane run that picks `test_x` picks it too
  (`ci_groups.with_pieces`).
- `ci_status.py --record` now adds up a file's seconds over its jobs (it kept only the last job's).
- `tools/site_projects/fetch.py` (a tool, not the app): the clone goes into place in one step, as test files now fetch
  at the same time.
- Tour build: a piece is now a tenth of the tour, so it gets at least the 55 s of slack a quarter had before (run
  51673999577 was red on 127 s against 85 recorded). **This loosens the time limit of one piece.**

**Checks, before and after:** every test collected on `main` in the 21 cut files is still collected (1059 → 1085, none
gone). Added: "every set is in a piece" checks, more tour build and Thor pieces, and the KB-200 fixed-hook motion as
two halves (every move still checked).

**Times recorded:** from lane run 51664484935; the five pieces cut last are estimates. The final run's times were not
recorded: that commit would need another full run before the queue takes the branch.

**Real-app tests:** `tourui` builds three fixed sets (57–72 s) and `startupdate` only the newest changed ones
(32–79 s): neither grows with 40 more tour sets, so no cut.

**Open**
- `modalundo` (about 451 s) and `undo0683` (about 405 s), real-app tests, are over 5 minutes; outside this task.
- `lessons` failed once on "side panel closed: Show me still does the step" (run 51669104284, not touched here) and
  passed when re-run.

**Runs:** one lane run, three full runs (one with the flaky lessons check, one red on the tour time limit, one green).
Sonnet · Medium, no subagents: right for the work; most of the time was waiting for runs.

---

# 0877b – The skipping, on trial

**Who:** worker · **Model:** Opus · effort High (release tooling) · **Status:** running (24 Dec, claude/compassionate-ride-oj6fu0) · **Branch:** the session's
**Area:** new `tools/test_reach.py`, `tools/ci_shard.py`, `tools/ci_precheck.py`, `.github/workflows/tests.yml`, their tests. The prototype on `claude/keen-pascal-cnlr1p` is read, never merged

1. **Recorder:** per test file what it ran, opened, looked for, listed and started; with the Blender version, the Python packages, the test's own files and the settings.
2. **Trial only: every test still runs.** Each full run says in its summary what it would have kept, and in hours what that saves.
3. **A weekly list:** each red result the skipping would have kept as green, with its cause. No unexplained line for two weeks is the condition for d.
4. The three things that always run (the app loads; the short tests that read lists; anything without a record). In doubt it runs.
5. Records small, kept where a run of any branch finds them, thrown away by age. No secret and no path of a person in them.
6. The recorder makes a run at most 5 % longer; measured.

**An independent tester** (a subagent that did not write it) gets the 34 tries of 0788 and makes twenty new ones: a change that should make a test run, and does not.
**Done when:** all known tries are caught · trial runs at GitHub on every full run · report with the first day's list, queued (`--no-version`).
