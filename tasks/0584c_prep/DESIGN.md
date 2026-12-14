# 0584c prep – The version at merge time: DESIGN

**Prep session:** Claude Code on the web, 13–14 Dec 2026 (overnight wave), branch `claude/task-0584c-prep-8byyds`;
prototype on **`prep/0584c-version-at-merge`** (never merged). **Draft – lead review.**
**Read:** study 0584 (picks: own train, one version per train run – all ★), study 0585 row C (0585b folded in), 0584a /
0584b reports, today's `tools/ci_precheck.py`, `tools/tour_versions.py`, `tools/ci_status.py` (claim), the function
list's and PC check's version fields, the three move-guard dumps of 0585d1 / d2 / d3.

## 1. In short

- **A branch never writes a version number again.** New entries say `"next"`; the What's new text goes into
  `changes/<task>.md`; a tour set's `changed=` and `tests/data/tour_versions.json` are not written by hand at all.
- **After the claim, one command writes every number:** `python3 tools/stamps.py --land` – merges `origin/main` (counts
  driver installed), sets both version files, turns every `"next"` (and any number the branch guessed) into the claimed
  version, writes the changed tour sets' `changed=` from their fingerprints, the tour record, the CHANGELOG section from
  the fragment (and deletes it), one commit. Measured on the real repository: **3.5 s**.
- **Replayed on 75 real releases (0.2.440 – 0.2.523):** the session's hand-written numbers turned back into `"next"`,
  its CHANGELOG section into a fragment, **its tour sets' `changed=` erased** – then `stamp` again: 69 the same tree,
  6 differ, **none with a wrong number** (§6a); the 18 changed tour sets found from their fingerprints alone.
- **Nothing changes in the app at run time.** `"next"` never reaches `main` (the precheck refuses it there and on a
  landed push); on a branch the app's readers already ignore it (What's new: not a version → not listed; PC check:
  read as 0.0.0). Tried: 5 real stamps set to `"next"`, 152 tests of the readers – all green after one fix (§5 R2).
- **One task, no owner question.** The train (0584d) reuses `stamps.stamp()` for a batch (several fragments → one
  section, already in the prototype).

## 2. What changes for a worker

| | Today (CLAUDE.md sections 2, 6, 7) | With 0584c |
| --- | --- | --- |
| a new function entry / PC-check line / tour stop | `since="<the version it comes in>"` – a guess while building, fixed by hand after the claim | `since="next"` (a PC-check line's third argument `"next"`) |
| a new tour set | `added="<version>"` | `added="next"` |
| a function made visibly better | `changed="<version>"` | `changed="next"` |
| a tour set whose build / stops / helpers / model changed | `changed="<the branch's new version>"` + `tour_versions.py --record` | **nothing** – the land step finds it by its fingerprint |
| What's new text | a CHANGELOG heading `## V – date – title`, written after the claim | `changes/<task>.md`: `# <title>`, then the lines – any time while building |
| after the claim | merge main, both version files, CHANGELOG heading, stamps, tour record, recount – by hand (~1.6 min median, study 0584) | `python3 tools/stamps.py --land`, push once |
| a lost claim, claimed again with a new number | renumber everything by hand | `--land` again: its own numbers and its heading move to the new one |

## 3. Files (shared ones marked ⚑)

| File | Change | In the prototype |
| --- | --- | --- |
| `tools/stamps.py` (new) | the stamps, fragments and the land step (§4) | yes, 560 lines |
| ⚑ `tools/ci_precheck.py` | `changes/` is a document path; `stamps_only` takes `"next"` → V and an inserted `changed="V"` (the catch-up stays a catch-up); `check_next`: on `main` and on a push that raised the version, a `"next"` or a `changes/` file is a problem ("run `tools/stamps.py --land`"), on a branch a note; `check_versions` on a branch: a note when no fragment yet | yes (24 lines) |
| `tools/tour_versions.py` | `"next"` is a version word; on a branch a changed set is a note "the land step writes it" (never "write changed=…") | yes (6 lines) |
| ⚑ `fresing_render/core/functions/__init__.py` | `VERSION` takes `"next"` (`problems()` is the precheck's and the tests') | yes (1 line) |
| ⚑ `tools/ci_status.py` | `_after_claim`'s "Next:" line names `--land` | yes (3 lines) |
| `tests/test_stamps.py` (new) | §7 | yes, 13 tests |
| `tests/test_tour_versions.py` | the two repository tests run as a branch (`raised=False`); the precheck holds `main` and a landed push to `raised=True` | yes |
| `tests/test_tour_split.py`, `test_pccheck_split.py`, `test_functions_split.py` | the move guards of 0585d1 / d2 / d3 leave out the version words (§5 R2) | yes |
| ⚑ `CLAUDE.md` | section 2 "Take the version number last", "Catch-up runs", "One merge at a time" step 3, section 6 "PC check line", "Test tour stop" / "Version fields", "Function list", section 7 steps 1–2, the command list, section 3 (`changes/`, `tools/stamps.py`) | no – the worker writes it (§8) |
| `changes/README.md` (new) | the fragment's form in five lines | no |
| `docs/DEVELOPMENT.md` / `docs/UPDATES.md` | where they say "raise the version" | no (check) |

Not touched: the release jobs (`release_tools.py` reads CHANGELOG.md as today), the app's readers of `since=` /
`changed=` (`core/start.py`, `core/learning.py`, `pccheck/core.py`, `ui_tour.py`), `tools/merge_train.py` (the driver
merges version lines as before), `tests/data/compat/fields.json` (no saved field: this is CI mechanics).

## 4. Interfaces (`tools/stamps.py`)

```
NEXT = "next"
CALLS = {"fn": (since, changed), "line": (since,) + 3rd positional, "stop": (since, changed), "tour_set": (added, changed)}
STAMP_FILES = core/functions/*.py, pccheck/*.py, pccheck/lines/*.py, blender/tour.py, blender/tour_sets/*.py

Stamp(path, call, word, value, lineno, col, end_lineno, end_col, ident)        # byte offsets of the string constant
find_stamps(src, path, shared=None) -> [Stamp]        # AST; ident = first argument / id= (tour.py's HUB_SET resolved)
all_stamps(root) / ref_stamps(ref) -> {(call, ident, word): value}
set_values(src, [(Stamp, value)]) -> src              # only the string constants change: formatting, comments stay
fork_version(ref, main_ref) -> "0.2.N"                # the version where the branch FIRST left main (first parents)
own_stamps(root, main_ref, since_v)                   # not as main has it AND ("next" or a number > since_v)
next_problems(root) -> [str]                          # "next" left / changes/ file left
read_fragment(text) -> (title, body)                  # "# title" + lines; refuses "#"/"##" headings inside
changelog_section(V, date, [(task, title, body)])     # one task: today's heading "(task N)"; several: "### title (task N)"
add_changelog / renumber_changelog(text, main_text, V) # a heading main lacks gets V (a lost claim)
tour_set_stamps(root, main_record, V) / write_tour_sets(...)   # changed= set or inserted, added= for a new set
write_record(root)                                    # tests/data/tour_versions.json
stamp(root, V, since_v=, main_ref=, today=, no_version=) -> Landed(version, stamps, sets, changelog, fragments)
to_next(root, main_ref, since_v, task)                # the day it lands: own numbers -> "next", own heading -> fragment
CLI: --check · --land [--version V] [--task N] [--trailer …] · --to-next [--task N]
```

`--land`: refuses a dirty tree; reads the claim from `tasks/MERGING.md` on `origin/main` (`ci_status.read_claims` /
`is_me`) unless `--version`; exit 3 = no claim; merges `origin/main` if the branch lacks it (exit 4 = conflicts: settle,
commit, `--land` again); `merge_train.recount_merge()`; `stamp()`; `git add -A`; one commit `Version V: the numbers at
merge time …` + trailer. **The brief adds:** `--push` (default on: push once, no pipe – lesson
`fastforward-then-unclaim-separately`), refuse when there is neither a fragment nor an own heading (a versioned claim
without What's new), and run `to_next`'s CHANGELOG check before it writes anything (the prototype writes the stamps
first).

"Own" is decided against **main as merged** by key (call, id, word), and with the **fork version** as the floor, so a
guess (0.2.511 written while main was 0.2.510, main now 0.2.523) and an earlier lost claim's number are both found, and
a stamp main already has is never touched. A renamed id keeps its old number unless it is newer than the fork.

## 5. Risks and what the prototype found

- **R1 – the catch-up must stay a catch-up.** The land commit changes stamp lines, the version lines, CHANGELOG,
  `changes/` and `tour_versions.json`. `beyond_merge` / `stamps_only` accepted numbers and empty stamps; the prototype
  adds `"next"` → V and one inserted `changed="V"` (a set that had none – 9 of 72 sets today).
  `test_the_landed_push_is_stamps_only_for_the_catch_up` runs the precheck's own `stamps_only` on a land.
- **R2 – three move guards keep the stamps.** `tests/data/pccheck_dump_0585d1.json`, `tour_dump_0585d3.json` and
  `functions_dump.json` (0585d1 / d3 / d2's "a pure move" checks) store every `since=` / `changed=` / `added=`. A
  branch that adds a line already re-writes them (their docstrings say so); with `"next"` the land step would then
  make them stale and the catch-up red. Found by the trial (2 of 152 tests red); fixed by leaving the version words out
  of the comparison (both sides). For the lead: these three dumps are rewritten by every task that adds a line, stop or
  function – a conflict spot of their own; their move is done – worth retiring (not in 0584c).
- **R3 – a stamp the tool does not know.** Only `fn` / `line` / `stop` / `tour_set` calls in `STAMP_FILES` are read
  (1,228 stamps today: since 863, changed 294, added 71; every one has an id, no two share a key). A new kind of stamp
  elsewhere would keep `"next"`: the brief adds a plain backstop to `check_next` – any `="next"` after `since` /
  `changed` / `added` anywhere under `fresing_render/` on `main` is a problem.
- **R4 – the transition.** Branches running the day 0584c lands still guess numbers and write CHANGELOG headings by
  hand. `--land` handles them anyway (own numbers > fork version, an own heading renumbered); `--to-next` is there for
  a branch that wants to change now. The precheck keeps accepting the old way (a raised version with its heading) – it
  only adds "no `next` left". 0584d removes the old way.
- **R5 – the record leaves the branches.** `tests/data/tour_versions.json` is no longer written while building, so a
  branch's record is stale – a note on a branch (as today before the version is raised), a problem on `main` and on a
  landed push. One conflict spot less (every set-changing task rewrote it).
- **R6 – dates and order.** The heading's date is Amsterdam's at the land; the section goes above the newest heading
  (merges are one at a time; the train writes one section per batch).
- Not a risk: the app. `"next"` on a branch: What's new skips it (`start.vtuple` → `()`), the PC check reads 0.0.0,
  `test_pccheck`'s "no line newer than the app" passes. `main` never has it.

## 6. Measured (web machine, 4 cores; `tasks/0584c_prep/`)

- **Replay of 84 releases 0.2.440 – 0.2.523** (`replay.py`, `replay.txt`): for each release, a worktree at the
  session's land commit; `to_next` against the release before it; every tour set `changed="next"` put back to main's
  value (or taken out) so the tool has to find those sets itself; `stamp` with the release's number and date; `git
  status` = the difference from what the session wrote. **75 replayed: 69 the same tree, 6 differ – none with a wrong
  number** (§6a). 23 tour sets' `changed=` were erased; the tool found the **18 changed sets from their fingerprints
  alone**, exactly as the sessions had written them (the other 5 were new sets: `added=`). 9 not replayed: the replay
  could not tell which `main` the land merged (the session merged `main` again after its land: 4 "no release before
  it in its history", 5 with several sections `main` lacked – `to_next` refuses those, as it should).
- **First pass** (`replay_first.txt`, an older "main" guess, sets not erased): 81 of 84 the same tree; the 3 others
  were the replay's guess of "main" (a branch merged main twice) and 0585d2's own move of `functions.py` into
  `functions/` (main's stamps were in a file the glob of the time did not name).
- **Fixes after a land, today** (`after_land.txt`): of 84 merges, 22 changed files between the session's land commit
  and its release; **4** of them a stamp / CHANGELOG / record / version file (0.2.453, 0.2.454 CHANGELOG; 0.2.472 a
  PC-check line; 0.2.474 the version file). The gain of 0584c is less hand work and **no version in any branch** (what
  the train needs), not many saved mistakes.
- **The land step on the real repository** (5 stamps "next" + a fragment): 3.5 s, `next_problems` empty after it.
- **`"next"` in real files** (function `poses.realistic` since, `joints.rotate` changed, PC-check `pc.gpu`, tour stop
  `looks`, set `crane` changed): `test_functions`, `test_tour_versions`, `test_start`, `test_learning`, `test_pccheck`,
  `test_pccheck_split`, `test_tour_split`, `test_apptools`, `test_lessons`, `test_stamps` – 150 passed, 2 red (R2),
  then green after the fix; `test_functions_split` likewise.
- **Lane run** of the prototype branch (run 49242740227, 6276bb0): green, 2 pytest pieces, 4.8 min. Locally the CI-tool
  tests with the prototype: 224 passed (`test_ci_tools`, `test_claim_queue`, `test_ci_precheck_0464`, `test_functions`,
  `test_tour_versions`, `test_stamps`, `test_tour_split`).

### 6a. The replay's differences

| Release | Task | What differs | Verdict |
| --- | --- | --- | --- |
| 0.2.458, 0.2.465, 0.2.499, 0.2.523 | 0619, 0617, 0622d, 0535 | a **new** tour set: the session wrote `added="V", changed="V"`, the tool only `added="V"` (and the record's `changed` empty) | both pass the precheck; the tool's is what the rule asks ("added= when new") |
| 0.2.469 | 0585d2 | two function `since=` that main already had | replay only: 0585d2 itself moved `functions.py` into `functions/`, so main's stamps stood in a file the tool's glob does not name |
| 0.2.482 | 0534 | one blank line in CHANGELOG.md | formatting |

So in 75 real merges the land step wrote no number a session would not have written.

## 7. Tests (prototype `tests/test_stamps.py`, 13, 3.9 s)

Every kind of stamp found with its id (positional PC-check `since`, `HUB_SET` resolved); the real repository reads
cleanly (> 1,000 stamps, unique keys); a land writes the version files, `"next"` → V in all four kinds, the changed set's
`changed=` inserted, a new stop, the record, the CHANGELOG section above main's newest and the fragment gone, main's own
stamps untouched, `tour_versions.check(raised=True)` clean; the land commit is stamps-only for the catch-up; a lost
claim lands again with the next number (stamps and heading); a branch from before 0584c: a stale guess → `"next"`, a
hand heading → `changes/<task>.md`; three broken fragments; several fragments → one section that `parse_changelog`
reads (the train); `main` / a landed push refuse `"next"`, a branch only notes it; the function list and the tour
accept `"next"`. **The brief adds:** `--land` end to end on a clone with a local origin (claim line read, merge, a
conflict → exit 4, `--push`), the backstop of R3, and an **independent tester** who did not write `stamps.py` (CLAUDE.md
section 2: give an agent that did not write the code the job of breaking it).

## 8. Pieces

One task, **one session** (Opus · High): the files are few and tightly tied (the precheck's catch-up rule, the tour
rule and the land step must agree word for word). Inside it:

1. **P0** – `tools/stamps.py` from the prototype + the brief's additions, its tests.
2. **P1** (worker) – `ci_precheck.py`, `tour_versions.py`, `functions/__init__.py`, `ci_status.py`, the three move
   guards, `test_tour_versions.py`.
3. **P2** (subagent, Sonnet · Medium, after P0) – the independent breaker: tests from the brief's rules only, against
   `stamps.py` and the precheck's `stamps_only` / `check_next`.
4. **P3** (worker) – `CLAUDE.md` (the sections in §3), `changes/README.md`, the switch-over (§9).

Lane: Quality & delivery (CI tools); after 0584a (done), 0584b (done), 0583d (done), 0585a (done); **before 0584d**.
**No version** (`--claim --no-version`): no app behaviour changes – `functions/__init__.py` only widens a check.

## 9. The day it lands (the lead sends this to every running worker session)

> 0584c is on main: version numbers are now written at merge time. When you next merge main: new entries say
> `since="next"` (a PC-check line's third argument `"next"`, a new tour set `added="next"`, a function made better
> `changed="next"`); your What's new lines go into `changes/<your task>.md` (`# <title>`, then the lines); do not write a
> tour set's `changed=`, do not run `tour_versions.py --record`, do not raise the version or write a CHANGELOG heading.
> After the claim, run `python3 tools/stamps.py --land` instead of the hand edits of step 3, then push once.
> Numbers or a heading you already wrote by hand are fine: `--land` moves them to your claimed number
> (`python3 tools/stamps.py --to-next` turns them into "next" now, if you like).

A session that holds the claim or is in its catch-up the day it lands finishes the old way; nothing breaks for it.

## 10. Questions

**For the owner:** none – this is merge mechanics; What's new reads exactly as today (one heading per version, the
task's title and lines).

**For the lead:**
1. ★ 0584c as one session with a breaker subagent (§8) · or two tasks (checks first, then the land step) – the checks
   alone would let `"next"` in before anything writes it.
2. ★ No version for 0584c itself · or a version (functions/__init__.py is in the app package).
3. ★ `--land` pushes itself · or the worker pushes (one more step to forget).
4. The three move-guard dumps (R2): ★ leave out the version words now (prototype), retire them in a small later task ·
   or retire them in 0584c.
5. ★ Keep accepting the old way until 0584d · or refuse a hand-raised version a week after 0584c.
