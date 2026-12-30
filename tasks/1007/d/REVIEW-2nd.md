# 1007d – Where a full run spends its time

Second AI · 30 Dec 2026 · main at `b6e93c8eb` · findings in progress

**Keep the tests.** Start by separating repeated set-up from the checks. The current plan is **159 jobs, 1,351 machine minutes** (1,227 Linux and 124 Windows), 10.0 minutes with machines free. The earlier 180-job figure predates 1004. These are estimates, excluding queue time, the optional trial job and release work.

## Set-up already in the plan

Run `python3 tools/ci_layout.py`, then count groups in its `--json` output. The cover check returned no problems. The 81 pytest jobs split 19 single, 31 double and 31 four-worker. Add one demo, 56 real-app jobs and 18 Windows, then precheck, build and verdict. At the rates in `tools/ci_layout.py:119–131,278–283`, the 156 matrix jobs budget **99.6 min** just to get ready (82 × 0.4 + 56 × 1 + 18 × 0.6). Add 16 Windows PC installs × 1.1, 81 pytest starts × 0.3 and 33 Linux + 16 Windows PC launches × 0.25. That makes **153.75 min** before counting starts inside individual scripts. It is a cost ceiling for these items. No change can recover all of it.

One difference to measure separately is the trial. A full run with recording on goes through `tools/test_reach.py each` (`.github/workflows/tests.yml:270–282`). A single start per pytest job does not describe that route.

### Local timings

Linux, four CPU quota, 16 GiB, Python 3.13. Three fresh destinations or processes, seconds in order. Other probes overlapped the later installs. The first four rows include process exit.

| Repeat | 1 | 2 | 3 | What can share it |
|---|---:|---:|---:|---|
| `git checkout-index --all --prefix=<empty-dir>/` | 7.18 | 10.00 | 9.32 | Local files only. At the median, 138 Linux matrix copies take 21.4 min, excluding network. A different runner still needs files. |
| `python -c 'import bpy'` | 1.11 | 0.81 | 0.79 | Blender module 5.2.3. Never assume every file imports it. |
| `python -c 'import bpy,OCP'` | 2.81 | 1.85 | 1.82 | Workflow lines 256–257 check imports before pytest. These times include the previous row. |
| `blender -b --factory-startup --python-expr "import bpy"` | 1.74 | 1.44 | 1.47 | Empty background launch, system 4.3.2 only. Not a GUI timing. |
| `tools/test_install_linux.py:24–53` build_linux_zip with the four pinned Linux wheels | 18.04 | 18.71 | 18.27 | Same 157,591,560-byte size all three times. Build once per tree, wheel set and Blender version, measure transfer before adopting. |
| Fresh BLENDER_USER_RESOURCES, install-file operator with enable on, same file as above (lines 70–78) | 17.42 | 18.63 | 23.42 | All three finished with the extension enabled. Keep this local to each job. |

The full-run path at `tools/ci_real_app.py:218–228,321–324` builds via Blender's CLI. The local zip used its 5.2.3 Python tool. The 5.2.3 executable and checksum both returned HTTP 403 here. At local rates, avoiding **55 builds saves at most 16.7 min** before moving about 8.67 GB. Break-even is under 18.27 s per extra download even with free upload. A build dependency can increase wall time. Study 0583 lines 135–141 measured only 15–17 s for build **and** install together on GitHub, so time a cached download there first. Do not copy a live profile across jobs (`ci_real_app.py:354–415` already needs special resets). Windows already shares its zip.

In the 81 pytest jobs I count **1,509 file invocations** with recording on (212 / 290 / 1,007 under 1 / 2 / 4 workers). `tools/test_reach.py:195–215,252–269` deliberately separates their memory, temp and settings. Even if every file loaded bpy, 0.813 × (212 + 290/2 + 1,007/4) / 60 is 8.2 machine minutes of import at that speed. Do not add that to the plan or trade isolation for it. The recorded file cost and start allowance can overlap. The optional trial's precheck of saved results is separate.

The PC check repeats prerequisites. Count `with` in Linux's pieces and `only` minus `own` in Windows' (`ci_layout.py:200–208,430–460,500–531`). Extra crane imports 12 Linux and 9 Windows, mesh 1 each, heavy import and scene 2 each, heavy web page 1 each. At recorded seconds that totals 44.5 + 51.4 = **1.60 min**. Group only where a dependency fits with its consumers. The 12 tour builds cover 149 set memberships for 145 distinct sets. Multiplying one recorded tour.build time by 11 would wrongly count different projects as the same work.

## First fault comparison – learning projects

For each of PC lines 1, 3, 4, 5, 6 I took one stop from its actual sixth (cutaway, copies, productvideo, sits_on, house). Built two real project files per stop under bpy 5.2.3. Called `fresing_render/pccheck/lines/workspaces.py:481–512` with that single stop and its saved build result, and `tests/test_tour.py:236–254` with the other file. Alternating files forces a fresh open. Both passed before and after each series. This isolates Go, excluding the build and the installed launcher.

After the real `blender/tour.py:1454` apply, change one result at a time in memory. All five PC checks caught the returned warning only. Pytest caught 19 of the 50 stop/fault pairs.

| One change | PC caught / 5 | Pytest caught / 5 |
|---|---:|---:|
| Clear camera | 0 | 5 |
| One frame late | 0 | 5 |
| Clear active shot | 0 | 3 (the stills) |
| Write a wrong tour tag after Go | 0 | 0 (checked before Go) |
| Drop active object | 0 | 1 (sits_on requests selection) |
| Return a missing-shot warning | 5 | 5 |
| Set render scale to 1%, force labels on, set fps to 1, or change output folder, separately | 0 | 0 each |

This is a reason to keep the direct Go assertions. For these five stops the installed check added no detection of those faults. The installed build, many stops in sequence and cancellation remain untested by this comparison. Keep them on the train.
