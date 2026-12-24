# 0880 – Shared files that send finished tasks back (0880a – c)

**Started by:** lead, 24 Dec 2026. In the night of 23 to 24 December ten finished tasks were sent back or waited, most of them for reasons outside their own work: lines added at the same place of `CLAUDE.md` (0871, 0873a, 0856e, 0860g) or `props.py` (0846d, 0857f, 0866a's neighbours), and two guide-search tests that went red with tasks that were green alone. Each time costs a session, a full run and hours.

One green `[full run]` each, report, queued with `--no-version` when nothing in the app changes.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | `CLAUDE.md` short again: the module notes in files of their own | Opus · Medium | **now** |
| **b** | New settings groups found by name, not added to `props.py` | Opus · High | **now** |
| **c** | The guide-search tests judge a task, not the mix | Sonnet · Medium | **now** |

---

# 0880a – `CLAUDE.md` short again

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** the session's
**Area:** `CLAUDE.md`, new `docs/dev/layout/` (or a better place, named in the report), the tests that read `CLAUDE.md`, `tools/ci_precheck.py` if it needs a rule. No app code

Every session reads `CLAUDE.md` at its start: 331 KB, 2,988 lines on 24 December, about 40 % of it section 3 (one note per module). That is usage spent before any work begins, in every session of every task.

1. **Section 3 becomes a map:** one line per folder and per lane, at most 120 lines, with the file that holds the notes. The notes themselves move, word for word, into one file per area (cables, sea and ships, lifting, workshop and outdoors, vehicles, joints and motion, looks, web page, tests and tools …). A session reads only its area.
2. **Section 8** (learned the hard way) the same way: what everybody needs stays (at most 60 lines), the rest goes to the area it belongs to.
3. **Section 2:** rules that no longer hold (the time before the merge train, slot numbers of November) go out; what is history in a sentence goes to the task that it came from. Nothing that is a rule today is lost: a list in the report, old place → new place.
4. **Aim: `CLAUDE.md` under 90 KB.** Say what it was and is, in bytes and lines.
5. **`tasks/layout/*.md`:** since 24 December a task writes the notes on its new modules there, one file per task (rule at the top of section 3). Fold in those that are on `main`, and keep that way for the future: a task adds a file, never a line in a shared one. If the area files can be put together from single files without a hand edit, better still.
6. A branch that still adds lines to the old section 3 will conflict once: the rule says "take `main`'s `CLAUDE.md`, your lines go to `tasks/layout/<task>.md`". Write it where a worker who is sent back will see it (the train's own message for this file).

**Done when:** a new session finds the notes of any three modules within two steps (tried by a subagent that knows only `CLAUDE.md`) · every test that reads the file is green for the right reason · sizes before and after.

---

## Report 0880a (24 Dec 2026, claude/festive-wright-2sq5mi)

| `CLAUDE.md` | before | after |
| --- | --- | --- |
| bytes | 332,006 | 58,870 |
| lines | 2,995 | 656 |

**What changed**
- **Section 3 is a map:** a table of 22 areas, 5 files on one subject each, and the folders. The notes stand in
  `docs/dev/<area>.md` (2 – 27 KB each).
- **`python3 tools/notes.py`** (new): `core/liquid.py` prints the notes on that module (none: its own docstring), `undo` the
  notes with that word, `--area cables` one area, nothing the areas. It reads `tasks/layout/<task>.md` together with the area
  files, so nothing is ever put together by hand and no two tasks write in one file. A task's file says `Area: cables`;
  forgotten, it is still found and nothing goes red.
- **Section 8** keeps what everybody needs, one line each; all 215 lessons stand in the area files.
- **A task sent back for `CLAUDE.md`** reads in the train's line what to do (`merge_train.claude_hint`). The precheck writes
  a note, never red, when the file passes 90 KB.
- `tasks/layout/` held only its README, so there was nothing to fold in. The lines that 0868b, 0834c and 0866a still add to the
  old section 3 are already in `tasks/layout/<task>.md`, word for word: those three were ahead of this one in the train's queue.

**Old place → new place**

| Was in `CLAUDE.md` | Is in |
| --- | --- |
| 3, the notes on modules | `docs/dev/<area>.md`, "Modules" |
| 8, the lessons | `docs/dev/<area>.md`, "Learned the hard way"; the short form of the general ones stays in 8 |
| 2, merge train: what it does, for the lead, the claim path, claim expiry; reuse and catch-up runs; who writes version numbers | `docs/dev/merge-train.md`; the order 1 – 6 stays in 2 |
| 2, lane runs, width, red piece, red run, new test: the details | `docs/dev/github-runs.md`; the rules stay in 2 |
| 5, "Automatic tests on GitHub": modes, jobs, width | `docs/dev/github-runs.md`; a summary and the commands stay in 5 |
| 5, assets pack checks | `docs/dev/assets-pack.md` |
| 6, baseline, saved fields, format and upgrade chain; 7, a release that raises `FORMAT` | `docs/dev/project-format.md`; the short rules stay in 6 |
| 6, panel, Settings section, step kind, operator class, tooltip, PC check, tour, function list, lesson, guide | `docs/dev/new-function.md`; a checklist stays in 6 |
| measurements and ways of working that a later task replaced | `tasks/0880-old-claude-md.md`, word for word, by task (one file, not spread over old task files) |

**Rules put right on the way** (they contradicted each other): tests at "every push" → "in your `[full run]`"; the full suite
locally at "every change" → GitHub does it; "helper agents only for …" of 5 Nov out, Round 2 of 21 Dec has the rule; "update
your branch once before merging" → the train does it; when a second `[full run]` is right after a task was sent back.

**Tested** (4-core web machine)
- Every word of the old sections 3 and 8 is in the area files at least as often as before, but for 11 words of headings
  (a script). Every sentence of the other sections is in `CLAUDE.md`, `docs/dev/` or the history file, or was reworded on
  purpose; that check found one lost line (`--unclaim --force`), put back.
- **A subagent (Sonnet) that was told to use only the new `CLAUDE.md`** found the notes of three modules (plants, cables,
  areas) in **one step each**, and three ways of working (Settings row, sent back, claim path) in one each. Its remarks led to
  the rules put right above.
- `tests/test_notes.py` (new, 9 tests on made-up notes). `test_ci_tools.py`, `test_claim_queue.py` and `test_merge_train.py`
  read the claim path where it stands now. GitHub: `[full run]` 51622112756 green at the
  first try, 174 jobs, 62 min (GitHub was short of machines); one run was enough.

**Open points**
- At 17:00 seven unmerged branches add lines to the old file: 0857f, 0866a, 0863e, 0868b and 0834c (on a train then), and
  `jolly-ride`, `intelligent-turing` (0825a). Any that is not on `main` before this one conflicts once and moves its lines.
- **0868b, 0834c or 0866a landing first makes this branch conflict in `CLAUDE.md`, so the train will most likely send it back
  once.** Then: merge `main`, take **this branch's** `CLAUDE.md` (`git checkout --ours CLAUDE.md`; their notes are here already;
  look with `git diff` for lines of any other task), push (a catch-up run), queue again.
- `app` is the largest area (27 KB): `notes.py <word>` rather than the whole file.
- Model and effort: Opus · Medium was right.

---

# 0880b – Settings groups found by name

**Who:** worker · **Model:** Opus · effort High (saved projects) · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/props.py` (the end of the scene's, joint's and step's groups, `register`), `blender/registry.py`, tests, a note in `tasks/layout/0880b.md`. **Not:** moving the groups that are there

`props.py` has 9,256 lines and nearly every task adds to it, mostly at the same few places. Settings pages and the add-on's preferences already solve this: a module says `PREFS = {…}` and is found (0585f, `prefs.gather`).

1. **The same for the project's settings:** a module with a line `SCENE_PROPS =` (also for joints, steps, objects: decide which are worth it from the last 40 tasks' changes) gives its own `PropertyGroup` classes and the name they get. Found by the same search, registered in a fixed order.
2. Two modules with one name, a name that `props.py` already uses, a class name used twice (it happened: 0837b and 0839b both had `FRShip`): the start stops with a plain sentence, and a test says it first.
3. **Saved projects read exactly as before.** Nothing that exists moves. `fields.json` and its check see the new way as well as the old one.
4. Try it with one invented group in a test: save, open, copy, model update, undo, a project of an older version.
5. The start of the app is not slower (measure).
6. The rule for `CLAUDE.md` section 6 in two lines: new settings go in the module's own file.

**An independent tester** tries to lose or mix up a saved value.

---

# 0880c – The guide-search tests judge a task, not the mix

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `tests/test_user_guide.py`, `tests/test_app_search.py`, `tests/guide_yardstick.js`, `core/guide_search.py` only if a fault is found there, `docs/SEARCH-WORDS.md`

`test_our_search_beats_minisearch_on_every_question` and `test_every_question_finds_its_function_or_section_in_the_top_3` turned at least six trains red on 23 and 24 December with tasks that were green alone: every new guide section shifts the weights a little, and a question that stood just first falls to second. 0868a mended two questions by hand; the next ones will follow.

1. **Measure how close it is:** for each question the gap between the right answer and the next one. List the ten closest.
2. **What must hold on every run:** every question in the top 3, in the guide and in the app; over all questions together ours is better than MiniSearch. **What only warns:** one single question where MiniSearch is a place higher while ours is still in the top 3. (Lead's choice: the yardstick was meant to prove that our search is good, not to stop a crane for a wave.)
3. The closest ten get search words of their own now.
4. A guide with twenty invented extra sections still passes: that is the test of the test. A search made worse on purpose still fails.
5. When it fails it says which question, which section pushed in front, and the line to add to `docs/SEARCH-WORDS.md`.
