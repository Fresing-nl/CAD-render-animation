# 0537b – Split the user guide's source: one file per chapter, 4 Motion and 5 Scene one file per section

**Who:** worker · **Status:** waits – after **0537a** (both change `tools/build_guide.py`), then **only when the lead
says "now"** (a quiet moment: not while 0481b or a big fix wave changes many guide sections) · **Branch:** your own
(`task/0537b-guide-split` or the session's)
**Started by:** lead, 7 Dec 2026 18:4x (the owner's pick 4 on the 0537 page, 18:37) · **Model:** Opus · effort Medium
**Area:** `docs/USER-GUIDE.md` → `docs/guide/` (one file per chapter, in order; **4 Motion** and **5 Scene & Render** as
folders of one file per section), `docs/guide/README.md` (the notes for the chats, from the top of today's file),
`tools/build_guide.py` (joins the files – one place, 0537a kept it so), new `tools/guide_carry.py`,
`core/functions.read_repo` (reads all guide files), `tools/ci_precheck.py` / `tools/ci_groups.py` (docs-mode file list),
`tools/build_release.py` only if it reads the file, `docs/SEARCH-WORDS.md` (may move into `docs/guide/`), CLAUDE.md
(section 3 layout + section 6 "its chapter of docs/USER-GUIDE.md" → "its file in docs/guide/"), every other file that
names `docs/USER-GUIDE.md` (grep `tools/`, `tests/`, `fresing_render/`, `.github/` – not `tasks/`).
**Not:** any change of the guide's text or anchors; the built page must be **byte-identical** apart from the build date.

## The owner's pick (0537 page, 7 Dec 18:37)

`4 chapters-sections` (★): one file per chapter; 4 Motion and 5 Scene & Render one file per section – same-day tasks
would meet in one file in ~5 % of cases instead of always (study 0537, "Structure"). He sees no difference in the guide.

## The work

1. Split by the headings (names `NN-<chapter-slug>.md`, folders `04-motion/NN-<section-slug>.md`; the order from the
   numbers, no separate order file unless you need one – say why). `docs/USER-GUIDE.md` is removed (no stub that tasks
   could keep editing).
2. **`tools/guide_carry.py`** for branches still editing `docs/USER-GUIDE.md`: after merging `main` (conflict on the
   removed file), it splits the branch's version the same way and merges each piece into its file with `git merge-file`
   (base = the split of the merge base) – no task loses its text; it prints what it did and stops on a real conflict.
   Test it on two real open branches that edit the guide (dry-run in a worktree) and on a made-up conflict.
3. `build_guide.py`, `functions.read_repo`, the precheck, the docs-mode file list, the release: all read `docs/guide/`.
   0537a's tests (links, questions, yardstick) keep passing unchanged.
4. CLAUDE.md: layout and the guide rules; a line in section 2 for workers: "a branch that edited `docs/USER-GUIDE.md`
   runs `python3 tools/guide_carry.py` after merging `main`".

## Tests

- the built page is identical to `main`'s before the split (apart from the date) – a test compares; every anchor of
  `core/functions.py` still found; `guide_carry.py` pytest (clean carry, a conflict); a full run.

## Done when

- [x] `docs/guide/` in place, `docs/USER-GUIDE.md` gone, the page identical, all readers changed
- [x] `guide_carry.py` tested on real open branches; its line in CLAUDE.md
- [x] report: files and sizes, how often branches would now meet (the study's `split_effect.py` again), the list of open
      branches that will need the carry, and an **"Owner's check"** (Help > user guide looks the same)
- [x] TASKS.md: this row done; 0537d's Status "can start"

**Running beside it:** the lead writes the list into the start prompt (many branches edit the guide; that is what
`guide_carry.py` is for). Merge quickly once green – every hour open means more branches to carry.

## Report (13 Dec 2026)

**Done.** `docs/USER-GUIDE.md` (9,872 lines) is now `docs/guide/`: 58 files, 777 kB. `README.md` holds the notes for
the chats and the tooltip style guide (the old comment, now visible on GitHub). Then `000-head.md` and one file per
chapter `NNN-<anchor>.md`. **4 Motion** (`090-motion/`, 17 files) and **5 Scene & Render** (`100-scene/`, 22 files)
are folders with one file per section. Files run from 0.5 kB to 84 kB (`020-start-here.md`).
- **Names and order:** a file is named after the anchor above its heading (anchors never change), and the order is the
  numbers in steps of 10. That is why the names are `090-motion`, not `04-motion`: the gaps let a new chapter or section
  go between its neighbours without renaming anything. There is no separate order file.
- **One reader:** `fresing_render/core/guide_source.py` (no Blender). `text(root)` joins the files into exactly the old
  text. `split` / `write` / `keys_of` serve the split and the carry tool. `build_guide.py`, `functions.read_repo` (the
  precheck's anchor check) and the 6 tests that read the guide all call it. Docs mode and lane runs already took
  `docs/` as a whole, so the CI file lists needed no change. `build_release.py` / `build_site.py` go through
  `build_guide`.
- **The page is byte-identical:** `main`'s page and this branch's page were built on the same day and compared with
  `cmp`, before and after merging 0549b's guide edit. `build_guide.py --report` gives the same text as on `main`: blame
  goes through the split, because a line last touched by the split takes its date from the old file.
- `learning.open_guide`'s web fallback (used only when the installed guide is missing) used to point at
  `USER-GUIDE.md` on GitHub. It now points at the built guide on the landing page (`…github.io/…/guide/#anchor`),
  which has a working anchor.
- **`tools/guide_carry.py`:** after `git merge origin/main` it cuts the branch's old file and the merge base's old file
  the same way, then runs `git merge-file` on each piece the branch changed. A new section gets a file between its
  neighbours, and a section the branch removed is deleted. Then it removes `docs/USER-GUIDE.md` and stages the files.
  On a real conflict it leaves git's markers, stages nothing and exits 1. It loads `guide_source.py` by its path, so a
  conflicted `fresing_render/__init__.py` cannot stop it (found in the trial).
  **Tried on 4 real old branches** (worktrees, after merging this branch):
  - `ccr-c4a40894-7tcubs`: clean, 26 lines.
  - `task/0196-sea-cutaway-in-view`: clean, 4 lines.
  - `prep/0620-workshop-tab`: 1 file left with markers.
  - `train/0473-batch-1`: 2 files left with markers.

  In all four, every line the branch added is in `docs/guide/` afterwards. The two conflicts are real: a plain merge of
  the old single file gives 2 and 4 conflicts on those branches.
- **Tests:** `tests/test_guide_source.py` (8 tests): the old file is gone; every file is one piece named after its
  anchor; split + join give the text back; every function anchor is found. For the carry tool, in a made-up repo: a
  clean carry with an edit, a new section, a removed section and an edit of the notes; a real conflict; a dry run; a
  branch that never touched the guide.
- **How often tasks would meet** (the study's `split_effect.py` again, `main` since 20 Nov, 321 commits, 2,071 pairs of
  tasks editing the guide on the same day): today 100 % in one file. One file per chapter: 19 %. **This layout: 12 %.**
  The study measured 5 % on fewer commits. "Start here" (63 commits), 6 Animation and "How the app is laid out" are now
  the busiest files.
- **Branches that will need the carry:** the running 0536k, 0579b4 and 0621b had no guide edit pushed at my start.
  They need it only if they edit `docs/USER-GUIDE.md` before merging `main`. Old unmerged branches with guide edits:
  - `prep/0620-workshop-tab`
  - `ccr-c4a40894-7tcubs`
  - `train/0473-batch-1`
  - `claude/brave-mayer-1pi4d9`
  - `task/0196-sea-cutaway-in-view`
  - `task/0148-pile-below-seabed`
  - `ccr-7e5989c2-wr63ch`
- **Found on the way (not changed):** merging these old branches, the counts merge driver (`tools/merge_train.py
  --merge-driver`) spun at full CPU for 5+ minutes on `fresing_render/pccheck/checks.py` and had to be killed. In
  the trial I overrode it with `git merge-file`. A lead point for the CI lane.
- **Runs:** 3 on GitHub. 1st `[full run]`: red only on 0660's timing test, red on every run of main's code since 0661 – fixed (ratio 2 x, see the test's comment; lead point). 2nd `[full run]` green after re-running 2 unrelated real-app pieces (ui_test_quiet, a PC-check piece over 10 min). Catch-up green, merged as 0.2.516. main moved 3 times with guide edits (0549b, 0579b4) – each time main's file was split again (this branch made no text edit of its own).

**Owner's check:** after the update, open **Help > Fresing Render user guide**. It should look exactly as before:
same chapters, same pictures, the search box works. Nothing in the app changed.
