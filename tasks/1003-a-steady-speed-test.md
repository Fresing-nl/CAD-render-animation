# 1003 – One speed test turns good work red

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – can start · **Branch:** `task/1003-steady-stress-test`
**Area:** `tests/test_auto_joints.py` (`test_stress_model_steady`), `tests/steady.py` when the cause is there; `blender/auto_joints*.py` / `core/` only when the app itself became slower. No version, no `changes/` file unless the app changes.

On 29 December this one test was the only red one in the full runs of 0979 (52599075467: 11.15 scaled seconds, limit 10), 0988 (52607017021) and 0999b (52611822480), three tasks that do not touch it. On another machine 0979 measured 3.20.
1. Read the numbers of this test in the last twenty full runs, green and red (`python3 tools/ci_status.py --run <id> --log "suite"`): when did it begin, how far does it spread, does it follow the kind of machine?
2. Did the app become slower? Time it on today's `main` and on 0.2.715, same machine, five times. If so: name the task that did it and mend it there or write the row.
3. If not: write the test so that it counts work instead of seconds, as `tests/steady.py` and `docs/dev/testing.md` say. A search that really looks at all pairs must still turn it red: show that by breaking it once. The limit is not simply raised.

**Done when:** ten runs under a loaded machine (four busy cores) green · the broken version red · one green `[full run]` · queue with `--no-version`, end the turn.

## Report
