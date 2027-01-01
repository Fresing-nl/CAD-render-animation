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

31 Dec · `task/1032-tests-that-cost-runs` · no version. The brief specified GPT-6.3 Astra · Medium. The session identifies itself as GPT-6 Codex and does not expose the picker or effort. Medium seemed appropriate for the checks. The two prerequisite branches needed an extra integration test.

**Full plan** on the combined starting tree (1012 a677a4edc, 1022 8c8b57e67, main c3e35abf6) and after 1032, including setup and excluding any jobs needed for unfinished work.

| | Before | After |
| --- | ---: | ---: |
| Jobs | 172 | 171 |
| Linux test and real-app jobs | 152 | 152 |
| Windows jobs | 17 | 16 |
| Longest test suite | 8.0 min | 8.0 min |
| Suite 52 including packaged self-test | 7.8 min | 7.8 min |

The packaged test stays in its job. Its last three times were 110, 140 and 112 seconds. 1022 already stops pytest four minutes earlier for it, on top of the four minutes for closing the job. The unfinished pytest files go to new jobs. The test with 30 added files (1–842 seconds) checks coverage, the 14-minute ceiling and skip handling. The same test name and exact reason travel together across jobs. A different reason or test fails, even alone. A listed test that runs appears in the summary. I also checked the actual JUnit output for trimesh and meshopt together.

**Film** went first in d16c6c20e. 1022 had waited for a picture. The interruption can now happen before it. Only a full receiving disk with STOPPED, the make-room and Render again message, retained manifest and fingerprint, and no evidence of any picture qualifies. Earlier pictures must survive byte for byte. Holding both workers at the fingerprint verified the empty folder, then Render again recovered all 12 pictures and the video and cleared the server copy. All 23 server tests passed, including the 100 interruptions. No app change.

**New times.** The Linux and Windows plans use the median of the other lines in the same group and list the estimates. That saved one Windows job. The four unrecorded sets drive_sea, rail_tracks, rail_works and road_shapes built together in Blender 5.2.3 in a 78 s test. The summary named all four at the 5 s planning median. JUnit passed all four measurements to the log. The first observation cannot fail the aggregate check. The existing green full run recording step supplies the history for later plans. I kept main's whole-set Learning hub split and 1022's newer timing tables. I separated 1012's Heavy warnings and failures from 1022's clock and unfinished work, which had used the same two variable names.

**Work checks** on Linux, using steady.steps to count app function calls and loop jumps. I ran the hanging and rail operations twice inside the counter. For each workshop phase I added the actual counts from two fresh mill scenes and replayed the assertion. Repeating a call on an already built room reused work. Each doubled case below failed independently.

| Work | One | Two | Must be below |
| --- | ---: | ---: | ---: |
| Hang four chains | 32,609 | 65,218 | 48,000 |
| Walls | 177,016 | 353,952 | 260,000 |
| Doors | 63,395 | 126,790 | 92,000 |
| Rail network (1022's check) | 1,661,954 | 3,323,908 | 2,500,000 |

**Verification.** Local precheck passed against main. The CI tools, handover and local-run tests first gave 253 passes, one skip (no Xvfb here) and nine failures at the two shared variables. After the fix all nine passed in a 35-test rerun including the new Heavy handover case. Five tour checks passed, plus the four-set build. The broader lifting, workshop and rail run passed all 128 tests. All 48 tests in the final focused workshop, hook and rail run passed. These checks cover Python work. A slowdown entirely inside native Blender code can escape the counts.

One final push requests the full run. This environment permits Git access to the selected repository and blocks GitHub's Actions API, so I cannot verify its conclusion here. No queue or merge into main.

### Afternoon follow-up after 52966138462

31 Dec · GPT-6 Codex. The requested picker setting was GPT-6.3 Astra · Medium. The session does not expose the exact picker or effort. Medium suited this follow-up. No subagents.

Brought main with 1022 into this branch, including its whole-set balancing and automatic choice of job length. On the same Linux machine, the current main plan has 177 jobs and this branch has 176 (157 Linux, 16 Windows and 3 other jobs). The longest planned Linux test suite is 8.2 minutes on both.

- Only the exact skip message decides whether a skip is known. Names still tell us when a listed test runs. A new test can need the same browser or Windows window. A changed message, a missing message or a missing bpy still fails.
- Measurements under one second give neither a warning nor a failure. The reported 0.8 s against 0.1 s now passes. At 1.0 s against that same median it fails. Longer jobs keep both thresholds.
- Merge ecca6b62c kept both parents' identical five-second print_model entries in different positions. The 1012/1022 side had 8d777e75d's row after cablelift. Main had bd9b7819d's row higher up. Kept main's position. All three checks failed locally before the fixes.

**Piece 58 of 52968385994.** Rebuilt the plan from 1017s (3268b0f69). Ran its four files with the relevant skip conditions. Of 43 cases, 40 passed including the crane's reach check. The browser, trimesh and meshopt checks skipped. On that same JUnit file the old summary gave “2 tests were skipped (at most 1 allowed)”. This branch gave zero unexpected skips and named the crane test that ran. The regression test repeats those outcomes and then changes one reason to prove the job fails.

The list reader stops at the first duplicate. After print_model it found under_water. Checking every key found six more repeated rows in all. Five agreed. For road_vehicles I kept 1012's measured 38.04 s over the earlier 9 s. The table now has 148 unique keys. A comparison against 15ae4b176 found no earlier value lost or changed. All 22 shared-list tests and four tour checks passed together.

**Run 52958806783.** This Cloud environment allows Git access to the selected repository but blocks the Actions API. I could not replay the full historical logs of either run. I checked out the test sources at 0ef96840c and ran the ten files with the browser and Windows window skips. The summary accepted all 13 skips with zero unexpected ones. Of 104 cases, 90 passed immediately. The one failure was a missing site/style.css in my temporary checkout. It passed separately with that file restored from the same commit.

**Local checks.** Precheck passed (release listing unavailable). The broader CI, handover, local runner and shared-list run had 290 passes, one Xvfb skip and the duplicate under_water fixed and retested above. Six focused checks passed, then both updated regression tests passed again with the piece 58 example. This is the second full-run request after the first red run. Its result still needs checking on GitHub. No queue or merge into main.

### Evening follow-up after 52985299604

31 Dec · GPT-6 Codex. The brief asks for GPT-6.3 Astra · Medium. The exact picker setting and effort are unavailable here. Medium suited the work. No subagents.

**Seed 69 had a third possible outcome.** “Not here: picture 1 of 1–12” means 2–12 had arrived. The sender lists every missing number. An empty delivery would say “pictures 1–12”. The test waits for a published manifest before interrupting the server. Seed 69 stops the server about 260 ms later and briefly blocks reads of picture 12.

I reproduced the exact FAILED sentence and absent server folder. I stopped the server after it accepted the job, then simulated a claim for picture 1 left after restart. The worker saw 1 taken, made 2–12 and could not finish the video. The sender verified all eleven files and reported the gap. A failed job can acknowledge its partial output. The server checks the receipt against every file on disk before deleting the run (sender.release, Run.confirmed, Farm.receive). No finished picture was lost. Render again brought all twelve correct pictures and the video. Seed 69 itself finished normally locally. The original log is unavailable, so the late claim is a reproduction, not proof of what held picture 1 on that runner.

The old assertion failed on that reproduction. The test now keeps a separate record of pictures made outside the server folder. Only after a server interruption on the read-fault path may a failed job release its folder. The test checks the record against the PC files byte for byte, the fingerprint, the exact missing numbers, the absence of a video and a successful retry. I tried marking 1 as made, corrupting 2 and removing 2. Each failed the check. Disk-full cases still require the server folder. No app change.

**Skip audit.** On main at 07e8f4959 I examined all 1,157 importorskip calls (15 imports) and 64 skipif calls. The real photo test produced the reported OpenImageIO skip. Its JUnit file failed the old summary and passed the new one. Only the first-quarter parameter is listed for reporting. Added exact reasons for optional print readers, resource, platform, permissions and external tools. Missing pinned packages, the app module and an absent real pack still fail. Only the documentation job may lack OCP. An unexpected import error inside an optional package still fails.

**Plan on Linux.** Main had 173 jobs and this branch has 172 (153 Linux, 16 Windows, 3 other). The longest planned Linux test suite is 8.4 minutes on both.

**Local checks.** All 24 server tests passed, including 100 interruptions. Seeds 30 and 46 stopped with the disk-full message. All 210 CI and shared-list tests passed, plus seven focused tour, lifting, workshop and rail tests. Four final checks passed together after isolating the late claim on one restarted card and testing parameter reporting. Precheck passed against main with release listing unavailable. It named the four new untimed tour stops and planned each at 5.1 s.

This is the third full-run request, after the two red runs above. The Cloud repository connection permits Git and blocks the Actions API, so the lead still needs the hosted verdict. No version change, queue or merge into main.
