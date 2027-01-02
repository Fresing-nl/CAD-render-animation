# 1051c – Two entries at one place settle themselves

2 January 2027 · `task/1051c-entries-settle` from the finished 1051a branch at `0e13616ff`. Last code push `fc6a0d47d`. No version change.

**For the lead** – The stricter rule kept every entry checked, but increased conflicts from 85 to 152. Seven files now settle. Another 74 stop. I recommend checking the extra stops before adopting this as a time saver. No queue or merge. A separate Claude session still has to check the driver before the lead queues it.

## Replay of 20 December to 2 January

Every two-parent merge reachable from `main` at `338712384` in the interval, through 21:15 UTC on 2 January. For each of 1,994 commits I used its two real parents in their original order with `git merge-tree --write-tree` in isolated bare copies. Git built the common ancestors. I compared the driver at `0e13616ff` with `80222b338` (same driver as `fc6a0d47d`), applying each version's attributes to the four groups. Other files used ordinary Git in both copies. Each count is a **file in a merge**, even if another file also stopped that merge. One task can appear in several merges.

| File group | Conflicts before | Now settle | Extra stops | Conflicts after | Entries lost |
| --- | ---: | ---: | ---: | ---: | ---: |
| PC checks | 53 | 7 | 5 | 51 | 0 |
| Functions | 1 | 0 | 29 | 30 | 0 |
| Tour sets | 15 | 0 | 34 | 49 | 0 |
| Company-use tables | 16 | 0 | 6 | 22 | 0 |
| **Total** | **85** | **7** | **74** | **152** | **0** |

The seven newly settled files kept all 471 entries, including 18 additions. Five were motion (`110cbffd9`, `191ede81f`, `262770b1e`, `959509f90`, `ebd3dd9f8`), one lifting (`35078808a`) and one scene (`ce7f613b7`).

**Why the increase** – The old text driver joined 29 function files that Git alone would stop and the whole-entry rule refuses. Of 45 extra stops on otherwise clean text merges, 23 tour files use a variable (`HUB_SET`) for a set id, six tables already contain two rows numbered 8 in at least one input, 15 files have different edits of one entry and one scene file has insertions in the same gap alongside other edits. I kept the conservative rule. A variable id in unchanged surrounding code can therefore hold up a merge.

**Loss check** – For each of the 840 merge and file pairs where Git called the driver, I compared the result with the replay tree. Of these, 152 stayed open. In 26 the driver ran only to build a common ancestor and Git kept a parent file intact. In the 662 final files the driver produced, a separate reader compared Python syntax and ids against the inputs, respecting one-sided deletions. All 45,619 expected occurrences survived, including 2,297 additions. No company table was newly settled in this period. Real Git tests cover the table success case.

## The five recorded stops

I also replayed attempts that did not produce merge commits, separately from the table.

- **1018l and 1018m** against `16142b58a` (queue heads `13266e84c` and `1850328f4`). Both added `fr_drip`, `fr_house_lit` and `fr_pane` in `blender/buildings.py`. Main added the same keys in `core/building_looks.py`. Both common ancestors lacked these keys in each case. The existing `shared_lists._field_row` can combine file references for an existing key. It refuses two different definitions of a new key. Both conflicts reproduced. No change to `fields.json` or its rules.
- **1022** (`c802eb179` against `16142b58a`). Both changed the helper that divides the tour into parts. The separate `tests/test_ci_tools.py` conflict also remains.
- **1041e** (`cda38c8a1` against the train at `12e4c8283`, then against `03544de6f`). Both attempts still stop in motion. Along with new checks, the other side edited the existing moving-cable check. Settling just the end would ignore the whole-file condition.

## What changed

Git already called the driver for function files. Three extra patterns in `.gitattributes` and the matching list in `merge_train.py` connect the other files. The driver calls `tools/merge_entries.py`. It reads Python syntax without running it. It recognises `@line` definitions, `fn` calls, `stop` calls and `@tour_set` builders with literal ids. Table rows use the header and first cell. Numbered rows need a positive integer.

For competing additions, removing the new entries and their spacing must reproduce the base exactly on each side. Each task keeps its own order. At a shared position the first new id in each block determines which goes first. The driver reads the result again and checks the full entry sources. Ambiguous changes stay open. Even for a clean text merge, a missing entry or two different edits of one entry leave a conflict.

## Evidence

- Four real Git tests failed before the change. All 38 new tests and 17 existing driver tests passed on the final code. The wider local tests are running. The 10-second repeated-lines test timed out alone on both this branch and untouched `0e13616ff`.
- A separate Codex agent wrote the loss tests in a scratch directory. It hid an entry inside a triple-quoted string and a row inside a fenced example on clean Git merges. It also exposed nested registrations, disguised ids, invalid rows, shadowed helpers and assignments in defaults. I fixed the driver and added regression tests. The agent passed 95 cases both ways on `f6f6238bb`. I repeated all 95 both ways on `80222b338` with no failures.
- [Run 1](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53361400866) stopped at precheck on the missing time for the new test file. The timing command passed all 38 tests and recorded 15 seconds for the planner. [Run 2](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53361830051) passed precheck and is running.
- Linux Cloud workspace, quota of four CPUs, Git 2.56.1, Python 3.13.5. The brief specified GPT-6.3 Astra · High. This session identifies as GPT-6 Codex and does not expose the picker or effort. High was appropriate because a silently lost entry could reach main.
