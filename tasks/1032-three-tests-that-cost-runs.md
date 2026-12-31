# 1032 – Three tests that turn good work red (31 Dec, lead)

**Who:** second AI · **Model:** GPT-6.3 Astra · Medium · **Branch:** `task/1032-tests-that-cost-runs`, from `task/1012-two-limits-by-the-clock` with `claude/serene-feynman-okbctn` (1022; it lands before you) and `main` merged in · **Area:** `tools/ci_*.py`, `.github/workflows/tests.yml` (only point 1), `tests/test_tour*.py`, `tests/test_server_0990b.py`, `tests/test_ci_tools.py` · every push `[skip ci]`, only the last one `[full run]` instead · `--no-version`

Read `docs/dev/github-runs.md`, `docs/dev/ci.md`, 1012's report. In the two nights before 31 December these turned finished work red again and again, never for a fault of the task.

1. **Suite 45 with the packaged self-test.** Eight branches were stopped at its 19 minutes (0862e, 1017c2, 1018c, 1018i, 1023f, 1023h, 1023i, 1028b), as far as their reports say with every test passed; and any new test file deals the suites out anew, so that two tests that skip for a missing library (`test_print_files`: trimesh, `test_web3d_keys`: meshopt) land in one suite, which allows one skip: 1018n, 1023h and 1023i then moved their tests into older files to get round it.
   - **1022 lets a piece that runs out of time hand its rest to new pieces.** See first whether that holds for the packaged self-test, which comes after the tests in the same job. If not: a job of its own, or the suite with the least to do, counted with its own recorded time.
   - A skip is allowed **by its test and its reason**, wherever that test runs, never by a number for a suite. A skip nobody listed is red, as today. A list entry that no longer skips is said.
   - A test: 30 made-up new files of all lengths, dealt out: no suite over the limit, none red by a skip.
2. **`test_server_0990b::test_100_interrupted_films`** (1018g2, 1018g5, 0890e5 twice, 1019c; it holds e5 and g5 up: **do this point first and say so in one push**): seed 30: the disk is full before the first picture has come, so there is no picture to look at, and the test asks for one. Find out whether the app says and keeps the right thing then (status, sentence, the run's folder on the server, going on after there is room); if so the test takes "none yet" as an answer **for that case only**, with a test of its own that makes it happen every time.
3. **1012, sent back on 31 Dec, 05:46** (run 52899763131): on `main` stood tour sets that its list of seconds does not know, and `_check_times` stops. Every task that adds a set would meet that. A set or line without a recorded time: a note in the summary, counted with the middle time of the others for the dealing out, never red. Its new times come in by themselves from a green run, as 1012 made it. Also in that run: `test_rail_net::test_ten_kilometres_with_sixty_turnouts_within_two_seconds`: a limit by the clock: `tests/steady.py`.
4. **Two more by the clock:** `test_lifting_in_hook_app::test_hanging_a_load_stays_quick` (0890e4), `test_maker_workshop_visible` (1018n: 2.06 s of 2.0): count the work or measure on the yardstick. Twice the work still turns them red: show it.

Say in the report how many jobs a full run has before and after, and its longest suite. "READY FOR THE LEAD: 1032".

## Report
