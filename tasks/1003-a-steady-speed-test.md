# 1003 – One speed test turns good work red

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** done · **Branch:** `task/1003-steady-stress-test`
**Area:** `tests/test_auto_joints.py` (`test_stress_model_steady`), `tests/steady.py` when the cause is there; `blender/auto_joints*.py` / `core/` only when the app itself became slower. No version, no `changes/` file unless the app changes.

On 29 December this one test was the only red one in the full runs of 0979 (52599075467: 11.15 scaled seconds, limit 10), 0988 (52607017021) and 0999b (52611822480), three tasks that do not touch it. On another machine 0979 measured 3.20.
1. Read the numbers of this test in the last twenty full runs, green and red (`python3 tools/ci_status.py --run <id> --log "suite"`): when did it begin, how far does it spread, does it follow the kind of machine?
2. Did the app become slower? Time it on today's `main` and on 0.2.715, same machine, five times. If so: name the task that did it and mend it there or write the row.
3. If not: write the test so that it counts work instead of seconds, as `tests/steady.py` and `docs/dev/testing.md` say. A search that really looks at all pairs must still turn it red: show that by breaking it once. The limit is not simply raised.

**Done when:** ten runs under a loaded machine (four busy cores) green · the broken version red · one green `[full run]` · queue with `--no-version`, end the turn.

## Report

**Result: the test now counts the work, so the machine's speed no longer turns it red.** Sonnet, effort Medium (right). No version, app unchanged.

- **The three red runs:** 11.15 (0979), 10.11 (0988), 11.09 s (0999b, a runner whose yardstick was quick: 0.070) against 10. Green runs do not print the number, so no spread over twenty runs: only the whole test's time (224–469 s, 22 green and red runs of 29 Dec). The kind of machine is not in the logs.
- **Web machine, five runs each, same model:** today's `main` 8.8–11.4 s, 0.2.715 8.8–9.3 s (the search's files are identical): **no slower than 0.2.715.**
- **For the lead:** before 0852j (23 Dec) the same search took 6.4–7.4 s here; 0852j's loose parts and sliding doors added about 35 % (and 105 → 125 MB). It is work of a new function, not mended here; it can have a row if Find joints should be quicker.
- **The new check** (`STRESS_WORK`, about 1.5 x today): pairs of parts 27,010 (≤ 40,000), loose-part distances 615 (≤ 1,000), box values to find near pairs 104 million (≤ 160 million), by the whole search 738 million (≤ 1.1 billion), Python loop turns and calls 5.6 million (≤ 8.5 million). Memory ≤ 300 MB as before. **A clock bound of 30 s stays** as a guard against a slow-down the counts cannot see (NumPy work on other data than the parts' boxes).
- **Broken on purpose, both red:** the sweep looking at every later part (1.50 billion box values, time 14.9 s); a plain Python loop over all pairs (132 million turns; time 11.9 s, which the old limit would hardly have seen).
- **Ten runs beside four busy loops:** all green, counts identical; the clock read 6.6–12.0 s (the old limit would have failed two).
- **Runs:** one `[full run]` (52634248249). One piece red for another reason, green on "re-run failed jobs": Windows "u: the in-app update", stop d ("the note and its lock are on the disk", `(77, False)`), 8 min against 2.2 planned – task 0973's new update test; if it comes again it needs a row.
- No subagents.

