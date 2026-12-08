# 0537a – The user guide gets its own search box and folding contents

**Who:** worker · **Status:** can start (7 Dec 2026) · **Branch:** your own (`task/0537a-guide-search` or the session's)
**Started by:** lead, 7 Dec 2026 18:4x (the owner's picks on the 0537 page, 18:37) · **Model:** Opus · effort High
**Area:** new `fresing_render/core/guide_search.py` (the search rules, the index, the search – plain Python, no Blender;
**one source of truth** for the guide now and the app later, 0537c), `tools/build_guide.py` (index into the page, the
same rules in the page's own JavaScript, the search box, the folding contents, `--report`), new `docs/SEARCH-WORDS.md`
(the own list of other words people type), `tests/test_user_guide.py`, new `tests/test_guide_search.py`, new
`tests/data/guide_questions.json`, a test-only helper that fetches MiniSearch (see step 4), `docs/USER-GUIDE.md` (only:
the notes for the chats at the top + a short "Finding things in this guide" paragraph in "How the app is laid out"),
CLAUDE.md section 6 (two lines), `tools/ci_groups.py` only if the new tests need a group.
**Not:** splitting the guide's source (0537b, later); search inside the app (0537c – but build `core/guide_search.py` so
0537c can call it as it is); the "How do I …" chapter (0537d); any change to the app's panels, menus or `learning.py`;
shipping MiniSearch or any other outside search code.

## The owner's picks (0537 page, 7 Dec 18:37)

`0537 pick: 1 A-one-page · 2 full · 3 minisearch · 4 chapters-sections · 5 one-chapter · 6 folding · 7 full · note:
own search must match or beat MiniSearch on every test search (MiniSearch only as test yardstick, not shipped); own
synonyms list; typo help only when exact finds little`

What that means for this task:
- **Pick 1 A:** today's one self-contained page stays (offline, e-mail, print / PDF as today) + a search box + folding
  contents.
- **Pick 3 + his note (this replaces the study's ★ "MiniSearch in the guide"):** **our own search**, the same rules in the
  guide and (0537c) in the app. **MiniSearch is never shipped** – not in the page, not in the extension, not in the
  installer, not committed to the repository. It is used **only in a test, as the yardstick**: for **every** test
  question our search must put the right section **at the same place or higher** than MiniSearch does.
- **"Own synonyms list":** one list we write ourselves (`docs/SEARCH-WORDS.md`) – "arrow" → Labels etc. No outside
  thesaurus.
- **"Typo help only when exact finds little":** the lead saw on the page that the prototype's fuzzy search marks "Draw"
  for "drag". Typo matches are used **only when exact words, word starts and the own list together give too few
  results**; then they are shown as such (e.g. a line "Also close to: turntable").
- **Pick 6 folding:** chapters folded, the chapter you read open, your section marked.
- **Pick 7 full:** the checks listed under "Tests".

## Facts on `main` (lead, 7 Dec – check, don't trust)

- `docs/USER-GUIDE.md` ~654 kB (was 586 kB at the study, 4 Dec), one file, ~8,150 lines; chapters from line 80 (How the
  app is laid out) to 8144 (Troubleshooting). Pictures in `docs/img/`.
- `tools/build_guide.py` (~9.8 kB): `render()`, `build()`, `_toc()`, the page template `PAGE`; `tools/build_release.py`
  calls `build_guide.build(<stage>/guide/user_guide.html)`. The Help menu and `blender/learning.open_guide(anchor)` open
  that file at an anchor – **anchors must keep working exactly as today**.
- The study's material on `main`: `tasks/0537-study-user-guide.md` (report), `tasks/0537/build_proto.py` (route A
  prototype: the index fields `t` title, `p` chapter › section, `k` function names + other words, `x` text, `img`, `l`
  link; the box; Ctrl+K / "/"; ↑↓ Enter Esc; folding contents; MiniSearch settings at its line ~122: fields t / k / x,
  boost t 4, k 3, prefix, fuzzy 0.2, AND), `tasks/0537/app_search.py` (the plain-Python matcher: whole word, word start
  3+ letters, one letter wrong 5+ letters), `tasks/0537/queries.json` (24 questions with their right anchors),
  `tasks/0537/search_test.js`, `tasks/0537/measure.py`. **Reuse them, don't start over.**
- The study's numbers (4 Dec, guide 0.2.361): MiniSearch in the page 16 / 24 first, 23 / 24 in the top 5; "label arrow"
  found by neither (no section says "arrow").
- `core/functions.py` gives every function its guide anchor and names – the index's `k` field reads it (as the
  prototype does). `THIRD-PARTY-NOTICES.md` exists – **nothing to add** (nothing outside is shipped).

## The work

1. **The rules, in `core/guide_search.py`** (plain Python, pytest, no `bpy`): words (lower case, `-` joined, a short stop
   list), the index built from the guide's sections (title, chapter › section, anchor, first picture, text) + the
   function list's names + `docs/SEARCH-WORDS.md`; the search: every typed word must match (AND), tiers **exact word >
   word start (3+ letters) > own-list word > typo (one letter wrong / missing / extra / two swapped, 5+ letters)**, field
   weights (title > function names > own-list words > text, text capped), **typo tier only when the tiers above give
   fewer than N results** (you pick N with the questions; say it in the report). Results: anchor, chapter › section, a
   text line with the typed words marked, the first picture, and whether it came from a typo. Deterministic order (ties
   by place in the guide). Keep it small and readable – 0537c reuses it.
2. **The same rules in the page:** `build_guide.py` writes the index as JSON into the page and a small JavaScript port
   of the rules (our own code, GPL like the app). **A test proves the Python and the page give the same results** (the
   same ids in the same order, top 10) for every question and for ~200 generated queries (single words of section
   titles, word starts, one-letter typos). Run the JavaScript with `node` in the test (check what the CI runners have;
   if `node` is missing there, add it to the workflow pinned – the test must run in CI, not skip).
3. **The box and the contents in the page** (from the prototype): the search box always at the top; Ctrl+K and "/" jump
   to it (check that Chrome / Edge give Ctrl+K to the page; if one doesn't, "/" and a click still work – say so in the
   report); results list chapter › section, one line of text, a small first picture; ↑↓ Enter Esc; **the results never
   cover the box**; snippets without stray spaces before full stops; never an internal name (lesson ids like
   `basics_animate`) in a result. Contents: chapters folded, the chapter you read opens by itself, your section marked
   (≤ 1 screen at 1920 × 1080). Print / PDF: box and folding hidden, the full contents printed as today. The page keeps
   working from a file, offline, in one file.
4. **The yardstick test (MiniSearch, test only):** a test helper fetches **MiniSearch 7.2.0** at test time from the npm
   registry (pinned version + sha256 of the tarball, kept in a cache folder outside the repository – the same idea as
   0511's pinned outside release at test time; find its helper and reuse the pattern), builds MiniSearch with the
   prototype's settings over the **same index**, and for **every** question in `tests/data/guide_questions.json`
   asserts: **our place ≤ MiniSearch's place** (not found = 99). Never copy MiniSearch's code into the repository, the
   page, `dist/` or the extension; a test asserts the built page contains no "MiniSearch".
5. **The questions** `tests/data/guide_questions.json`: the 24 of `tasks/0537/queries.json` + at least 16 more you write
   from the guide (everyday words, a few typos, two-word questions; at least one per chapter) – each with the anchor(s)
   that count as right. Every question: right section **in our top 3** (pick 7), and **at MiniSearch's place or better**
   (his note). "label arrow" must pass (own list).
6. **`docs/SEARCH-WORDS.md`:** a plain table "people type | it means" (e.g. arrow → label, leader; colour → looks;
   STL → export mesh) – start with what the questions need, ~30–60 lines; no outside word lists. A note at its top for
   the chats: when to add a line.
7. **Checks (pick 7) and `--report`:** the test fails when an internal link does not resolve, a section is missing from
   the index, or a question falls out of the top 3; it warns (not fails) above **15 MB** page size.
   `python3 tools/build_guide.py --report` prints (never fails): sections behind their function's `changed=` / `since=`
   (as the study's `measure.py` did) and sections without a picture.
8. **The guide and CLAUDE.md:** a short "Finding things in this guide" paragraph (Ctrl+K or "/", what you can type, the
   folding contents) in "How the app is laid out"; the chats' notes at the top of `docs/USER-GUIDE.md`: a section is found
   by its title words, its function names and `docs/SEARCH-WORDS.md`. CLAUDE.md section 6 (the guide rules near
   "Style guide: the comment at the top of `docs/USER-GUIDE.md`"): two lines – "a new section whose everyday word is not
   in its title adds a line to `docs/SEARCH-WORDS.md`" and "a new function adds a question to
   `tests/data/guide_questions.json`".

## Tests

- `tests/test_guide_search.py`: the rules (tiers, AND, the typo gate – **"drag" never marks or ranks "Draw" when "drag"
  has exact hits; "turntabel" still finds Turntable first**), deterministic order, Python = page (node).
- `tests/test_user_guide.py`: links, index completeness, questions top 3, the yardstick, size warning, no "MiniSearch"
  in the page, anchors used by `core/functions.py` all present (as today).
- Pictures for the report (Playwright + Chrome, 2560 px wide + 100 % crops): the box with "turntabel", "drag chain",
  "label arrow"; the folding contents while reading Cylinders; a typo result marked as such.
- Measure on the web machine: page size before / after, open time (median of 5), the first search and a later one.

## Done when

- [ ] own search in the page, the same rules in `core/guide_search.py`, Python = page proven by a test
- [ ] every test question in our top 3 and at MiniSearch's place or better (table in the report: question · ours ·
      MiniSearch · Ctrl+F today)
- [ ] typo help only when exact finds little ("drag" ≠ "Draw"); the own words list; folding contents; print unchanged
- [ ] MiniSearch only in the test (fetched pinned at test time), nowhere in the repository or the outputs
- [ ] `--report` lists; guide paragraph; CLAUDE.md lines; the usual release steps (version, CHANGELOG)
- [ ] report with an **"Owner's check"** (≤ 5 steps: Help > user guide, Ctrl+K, type "turntabel", "label arrow", read
      Cylinders and see the contents fold) and what 0537c should reuse from `core/guide_search.py`
- [ ] TASKS.md: this row done; 0537b's Status "can start when the lead says (quiet moment)"; 0537c's Status "can start"

**Running beside it (lead 7 Dec 18:4x – check `git branch -r` and `tasks/MERGING.md` first):** no running branch
touches `tools/build_guide.py`, `tests/test_user_guide.py`, `THIRD-PARTY-NOTICES.md` or a `core/guide_search.py`.
`docs/USER-GUIDE.md` and `core/functions.py` are in many branches – you only read `functions.py`; in the guide you add
one paragraph and change the notes at the top – whoever merges later merges `main` first. **0537b (split the guide's
source) waits for you** – keep the guide reading in `build_guide.py` in one function (`SOURCE` → sections) so 0537b only
changes that one place.
