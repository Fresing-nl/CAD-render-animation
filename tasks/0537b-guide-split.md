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

- [ ] `docs/guide/` in place, `docs/USER-GUIDE.md` gone, the page identical, all readers changed
- [ ] `guide_carry.py` tested on real open branches; its line in CLAUDE.md
- [ ] report: files and sizes, how often branches would now meet (the study's `split_effect.py` again), the list of open
      branches that will need the carry, and an **"Owner's check"** (Help > user guide looks the same)
- [ ] TASKS.md: this row done; 0537d's Status "can start"

**Running beside it:** the lead writes the list into the start prompt (many branches edit the guide; that is what
`guide_carry.py` is for). Merge quickly once green – every hour open means more branches to carry.
