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
- On 26 Dec no waiting task changes `CLAUDE.md` or `docs/dev/` any more: nothing known is left that conflicts with this.
- `app` is the largest area (27 KB): `notes.py <word>` rather than the whole file.
- Model and effort: Opus · Medium was right.

**Sent back once (24 Dec 19:52, `CLAUDE.md`), second round**
- `main` merged (16 tasks had written their notes in `tasks/layout/`, 0863e and 0880b still in `CLAUDE.md`): this branch's
  `CLAUDE.md` kept, 0863e's notes to `tasks/layout/0863e.md`, 0880b's rule on new settings into section 6 and
  `docs/dev/new-function.md`.
- **Found by it:** 8 of the 16 files that landed are (partly) a list of files, not `- ` notes, and
  `notes.py core/underwater.py` missed them; the text of 4 was not read at all (the merge's commit message says "10 of the 17":
  a miscount). `notes.py` reads these forms now (a test in
  `tests/test_notes.py`), and each of the files has its `Area:` line.
- Tests on the web machine: 68 + 174 + 2 passed. GitHub: a second `[full run]`, 51682595825 (the owner's instruction), green
  at the first try, 178 jobs, 39.6 min

**Sent back a second time (25 Dec 17:47, `CLAUDE.md`), third round**
- 0877a landed first, as foreseen. Its rule on long test files is in section 2, the new names of the tour tests in section 5,
  `docs/dev/new-function.md` and `testing.md`. The ten note files that landed since got their `Area:` line; `notes.py` finds the
  modules of all of them.
- Tests on the web machine: 246 passed. GitHub: `[full run]` 51823922596 (the owner's instruction), green at the first try,
  178 jobs, 22.2 min.

**Sent back a third time (26 Dec 01:29, `CLAUDE.md`), fourth round**
- 0868b landed (its notes were here already) and 0862b, whose lesson on writing a mesh at every frame now stands in
  `tasks/layout/0862b.md`. The 29 note files that landed since say their area.
- GitHub: `[full run]` 51883051405 failed twice for reasons outside this task and no test failed: the precheck was cut off at its
  10 minutes (0909 has mended that since), and in the re-run one test job was stuck while it fetched the code. Meanwhile
  0909 landed and conflicted in `tools/ci_precheck.py`: its version taken, the note on `CLAUDE.md`'s size put back in.
- Tests on the web machine: 246, then 0909's and the notes' 127 passed. (0909's tests read the last commit: run them, and the
  precheck, after a merge is committed; before that they say "someone took your version number".)
- GitHub: a new `[full run]`, 51889739046: 2 of 186 jobs red in tests this task cannot reach (it changes no file of the app and
  neither test); only those jobs run again, still going when this was written.
- **For the lead, two tests that fail at random:** `tests/test_render_server.py::test_both_cards_share_the_film_and_the_faster_does_more`
  (0878a) reads a file while a very short film is made and saw none of it on GitHub (`assert 0 > 0`; 90 of 90 passed on the web machine); real-app
  `welds` "Cancel stops the picker" (22/23) is back although 0791 mended it.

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

## Report 0880b

**Chat / date:** Claude Code on the web, 24 Dec 2026, Opus · High (right: the work was in finding where a joint or step is
copied by hand). No version: nothing the owner sees changes, and no module uses it yet.

**What changed**
- `blender/module_props.py`: a module writes `SCENE_PROPS`, `MAKER_PROPS`, `JOINT_PROPS` or `STEP_PROPS = {name: property}`
  and is found by name. The settings go on the classes of `props.py` before Blender registers them; nothing there moved.
  How to write one: its docstring and `tasks/layout/0880b.md`. The rule is in `CLAUDE.md` section 6.
- **Which places, and why:** of 68 tasks landed since 12 Dec (`git diff` of each train merge), 19 touched `props.py`: 9 added
  to the project's settings, 5 brought groups of their own, 2 the maker's, 1 a joint's, 1 a step's, none an object's. So
  those four; objects are left out. One more place is one line in `PLACES`.
- Joints and steps take plain settings only: a list or pointer would be lost at a model update or a copy. A joint made again
  from its plain data (model update, copy, Use this set-up on…) now carries its modules' settings by itself.
- The start stops with a sentence at: one name in two modules, a name `props.py` or Blender has, one class name for two
  groups (also twice in one file, as `FRShip` was), a wrong type or unit, too long a name. A test finds a line that stands
  where the start would not look (`steps/`, inside an `if`).
- `fields.json` names the module's file; the checks of list items, row indexes and lane runs see the new way too.

**Tested and measured** (4-core web machine)
- An invented module (`tests/module_props_child.py`, test crane): save, open, copy, model update, duplicate step, scene copy,
  app off and on; undo and redo in a real Blender. A project saved with the same settings written in `props.py` reads the
  same, one from before them has the defaults, and one saved in between by an app without the module loses nothing.
- Start of the app: 1.56 s against 1.85 s on `main` (processor time, best of 6): not slower.
- GitHub: one `[full run]` (51623597277, 59 min: GitHub was short of machines). Everything green but one Windows piece, whose line
  `web3d.surroundings` stopped because Edge gave no answer in 45 s (the job took 10.6 min, 6.2 planned); only that piece was run
  again: green in 4.2 min.
- The undo check needs a real Blender: it runs on a web machine, **not on GitHub** (said in the test).

**Independent tester** (a subagent): no value lost for ordinary settings. Mended after it: a joint's setting with its own
`get` / `set` was lost at a model update (now refused), a line in the wrong place was ignored without a word, ticks / bytes /
matrix on a step broke the drag-copy (refused), five unclear stops.

**Open points for the lead**
- **An older fault, not from this task:** Vehicles on their wheels > Update makes the vehicle's joints new and loses what the
  user set on them (measured: the new settings on all 18 joints, and `swing_top` from `props.py` as well). Track sets and a door made again
  also create joints; only read, not tried.
- Duplicate step sets one setting after the other: an `update=` that changes another setting can change the copy. Also the
  old way; written in the docstring.
- Tasks that are built already keep their additions in `props.py`; nothing has to move.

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
- **After 0880a is on `main`:** `docs/dev/new-function.md` still says a step kind's fields "go at the end of `FRAnimBlock` in
  `props.py`"; it is `STEP_PROPS` now (a list or a pointer still in `props.py`). Not changed here: the two branches would
  have conflicted. The old `CLAUDE.md` says the same in its step-kind rule, which 0880a takes out.
- `web3d.surroundings` ran into the browser's 45 s again on a slow Windows runner.

## Report – 0880c (24 Dec 2026)

**Model:** the session's (Sonnet 5.6) – right for it. No subagents. No version (tests and search words only).

**What changed**
- `tests/search_judge.py` (new): one judge for both test files. **Hard:** every question in the top 3 in the guide and in the app; over all 309 questions ours beats MiniSearch (sum of 1/place higher, at least as many first places). **Warning only:** one question where MiniSearch is a place higher while ours is in the top 3.
- A top-3 failure names the question, what stands in front with its points, and the line for `docs/SEARCH-WORDS.md`, tried first: it says when the line is not enough (one-word questions get no extra points for their line).
- Test of the test: the guide with 20 invented sections passes both rules; a search made worse (title = text, no level or phrase points) fails the top 3 and the yardstick.
- `core/guide_search.py`: unchanged, no fault found.

**The ten closest before** (places still spare before the question drops out of the top 3; points to the next wrong section; our place, guide / app). The app's places were the same as the guide's.

| Question | Spare | Gap | Place | Done |
| --- | --- | --- | --- | --- |
| light theme | 0 | 3 | 3 | own line → #look |
| length on the reel | 0 | – | 3 | own line → #lay-window |
| how do I make a lifting plan | 1 | 1 | 2 | own line |
| a joint that stops at its limit while the other goes on | 1 | 1 | 2 | own line → #follow-curve |
| video | 1 | 3 | 2 | a line does not help (one word) |
| wire rope drum | 1 | 3 | 2 | own line → #drums |
| weater | 1 | 10 | 2 | no line (a typed mistake) |
| crane in the hall | 1 | 14 | 2 | own line → #overhead-crane |
| type the colours | 1 | 17 | 2 | moved to #looks-words alone |
| label arrow | 1 | 76 | 2 | own line → #labels |

Also given a line: free hdri (moved to #poly-haven alone), render the place before the machine is imported, make hills.
Still close after: video and weater (2nd place each: room for one more section in front, not two).

**Tested:** the three guide-search test files, 66 passed (web machine); the full run on GitHub – one speed test outside this task (`test_gcode_accel.py::test_timing_a_40000_line_program_stays_quick`, 1.03 s against 1.0 s on that runner, passes on the web machine) was red once and re-run. **Runs:** 1 full run + 1 re-run of one job.

**Open:** the G-code speed test is tight on a slow runner (for the lead).

