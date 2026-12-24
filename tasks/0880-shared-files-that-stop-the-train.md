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

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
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

