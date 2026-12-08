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

## Report (worker, 7 Dec 2026)

**What changed**
- `fresing_render/core/guide_search.py` (new, plain Python): words (accents off, hyphen joins `G-code` → `gcode`, plural
  `s`/`ies` off, a short stop list), the index of **every `<a id>` anchor** (285: headings h2–h4 and the 87 paragraph
  spots – their title is the bold lead words; stacked anchors are aliases of one entry), the own words list, and the
  search. Tiers: exact 10 > word start (3+ letters) 7 > typo (5+ letters, one letter off) 5; fields: title ×4 >
  function names ×3 > own words ×2 > text ×1 (capped at 8 hits); rare words count ×2 / ×3; how much of the title was
  typed (+30 at most) and the level (chapter +30, section +15, sub-section +5). Every typed word must match (AND); when
  nothing has them all, the closest are shown as such. **Typo gate N = 3:** the typo tier is asked only when the exact
  tiers find fewer than 3 sections – "drag" (31 sections) never shows or marks "Draw"; "turntabel" (0) finds Turntable
  video first, with "Not found as typed – close to: turntable". Whole numbers only, ties in guide order, so Python and
  JavaScript sort the same.
- `tools/guide_search.js` = the same rules line for line, `tools/guide_page.js` = the box (Ctrl+K and / reach it, list
  under the box, ↑ ↓ Enter Esc, words marked, the section's first picture beside it) and the folding contents (the
  chapter you read opens, your section marked, follows scroll and links).
- `tools/build_guide.py`: `read_source()` = the one place that reads the guide's source (0537b changes only that),
  `index_entries()`, the index as JSON in the page, `--report` (never fails), a warning above 15 MB. Print: the full
  contents as before, no box (`@media print`).
- `docs/SEARCH-WORDS.md`: 52 rows of our own words ("arrow" → Labels, "STL" → Export mesh, "colour" → Looks …);
  a meaning that fits no section fails a test.
- `tests/data/guide_questions.json`: the study's 24 + 48 more = 72, every chapter, 5 typos.
- Guide: "Finding things in this guide" in "How the app is laid out", two lines in the chats' notes. CLAUDE.md: the
  two section-6 lines (under **User guide**) and `guide_search.py` in section 3.

**Questions** – ours · MiniSearch 7.2.0 (same index, the study's settings: boost title 4, functions 3, own words 3,
prefix, fuzzy 0.2) · Ctrl+F in today's page (Enter presses to the first hit inside the right section, "–" = never):

| question | ours | MiniSearch | Ctrl+F today (Enter presses) |
| --- | --- | --- | --- |
| turntable | 1 | 1 | 21 |
| turntabel | 1 | 1 | – |
| exploded view | 1 | 1 | 12 |
| hose | 1 | 4 | 80 |
| drag chain | 1 | 1 | 6 |
| change colour of a part | 1 | 1 | – |
| logo | 1 | 1 | 15 |
| hide parts | 1 | 1 | 1 |
| where are my renders | 1 | 2 | 1 |
| render in the background | 1 | 1 | 1 |
| g-code | 1 | 1 | 5 |
| crane capacity | 1 | 1 | – |
| camera | 1 | 1 | 83 |
| video | 1 | 2 | 92 |
| sea waves | 2 | 2 | – |
| update | 1 | 3 | 41 |
| wire rope drum | 1 | 1 | – |
| joint | 1 | 1 | 81 |
| label arrow | 2 | 2 | – |
| stl export | 1 | 1 | – |
| weld | 1 | 4 | 41 |
| x-ray | 1 | 1 | 4 |
| 4k resolution | 1 | 1 | – |
| graphics card | 1 | 1 | 29 |
| workspace | 1 | 5 | 4 |
| lock the project for a customer | 1 | 1 | – |
| settings | 1 | 1 | 23 |
| keyboard shortcuts | 1 | 1 | – |
| automatic backup | 1 | 1 | 3 |
| tutorial | 1 | 1 | – |
| favourites bar | 1 | 1 | 4 |
| install | 1 | 1 | 19 |
| first render | 1 | 1 | 3 |
| import step file | 1 | 1 | – |
| new revision of the model | 1 | 1 | – |
| obj fbx model | 1 | 1 | – |
| copy paste | 1 | 1 | – |
| move a part | 1 | 1 | – |
| rust | 1 | 1 | 14 |
| carbon fibre | 1 | 1 | 4 |
| paint scheme | 1 | 1 | 10 |
| aluminium | 1 | 1 | 6 |
| hydraulic cylinder | 1 | 1 | 1 |
| way cover | 1 | 1 | 17 |
| measure distance | 1 | 1 | – |
| chips | 1 | 1 | 5 |
| rain | 1 | 1 | 15 |
| clash check | 1 | 1 | 23 |
| music | 1 | 1 | 4 |
| camera path | 1 | 1 | – |
| render queue | 1 | 1 | 56 |
| sling | 1 | 1 | 4 |
| lift plan pdf | 1 | 1 | – |
| test tour | 1 | 1 | 4 |
| demo project | 1 | 1 | 13 |
| own lifting equipment file | 1 | 1 | – |
| export from inventor | 1 | 1 | – |
| licence | 1 | 1 | 22 |
| side panel gone | 1 | 1 | – |
| self test | 1 | 1 | 2 |
| cylnder | 1 | 1 | – |
| weater | 1 | 1 | – |
| hydrualic | 2 | 2 | – |
| materail picker | 1 | 1 | – |
| e-mail clip | 1 | 1 | 1 |
| web page 3d model | 1 | 1 | – |
| section view | 1 | 1 | – |
| boat rolling | 2 | 2 | – |
| person for scale | 1 | 1 | – |
| toolpath | 1 | 1 | 3 |
| tool change | 1 | 1 | 11 |
| coolant | 1 | 1 | 4 |

ours first 68/72, top 3 72; MiniSearch first 62, top 3 69, not found 0; Ctrl+F first hit right 5, not found 30, median presses when found 10

Every question in our top 3 and at MiniSearch's place or better. Not first: "label arrow" (2nd – Joint arrows' title
has both words; Labels has "label" in its title and "arrow" from the own list), and 3 others at 2 or 3.

**Measured** (web machine, 4 cores, headless Chromium, `file://`):
- page size 12.12 MB → 12.96 MB (+0.84 MB: index 0.78 MB, scripts 25 kB). Below the 15 MB warning.
- open time to "load", median of 5, two series each: 886 / 862 ms before → 935 / 866 ms after (no clear difference;
  the runs vary by ±150 ms).
- first search: 71–79 ms to read the index (once, on the first focus of the box) + 2–4 ms; later searches 2–7 ms.
- the folding contents while reading Cylinders at 1920×1080: 807 px tall from 135 px down = ends at 942 of 1080. The
  tallest chapter (Start here, 19 sections) open: 985 px of the test's 1032. On GitHub's Chrome it was first 1036 px
  (1019 here): every row now has a fixed pixel height and section rows stay on one line (cut with "…", full title as
  tooltip).
- `build_guide.py --report` (1.8 s, needs the git history – it says so when there is none): 12 sections behind their
  function, 53 sections without a picture.

**Pictures** (2560 px, `tasks/img/`): `0537a-typo-turntabel.png` (typo result, marked as such),
`0537a-drag-chain.png`, `0537a-label-arrow.png`, `0537a-contents-cylinders.png`.

**MiniSearch** is fetched at test time only (`tests/outside_code.py`: npm 7.2.0, sha256 checked, unpacked to
`~/.cache/fresing-tests/minisearch-7.2.0/` – `FRESING_TEST_CACHE` moves it), run by `tests/guide_yardstick.js`; a test
fails when the word "minisearch" is in the page. Nothing of it is in the repository, the release or
`THIRD-PARTY-NOTICES.md`.

**Owner's check**
1. Help > Fresing Render user guide.
2. Press Ctrl+K – the cursor jumps into "Search the guide" (top left).
3. Type `turntabel` – first row **Turntable video**, above it "Not found as typed – close to: turntable".
4. Type `label arrow` – **Labels** among the first rows; ↓ and Enter opens it.
5. Click **4 Motion** > **Cylinders** in the contents and scroll – chapter 4 stays open, the row you read is marked, the
   other chapters fold.

**For 0537c (the app's search) – reuse from `core/guide_search.py` as it is:** `Search(entries).find(text)` (the
`Result` rows: id, title, path, line, typo, partial, close, marked), `read_page_index(html)` (the index out of the
built guide), `words()` / `near()`, `function_names(FUNCTIONS)` and `read_own_words()` + `attach_own_words()` (the own
list), `snippet()`. The tiers, weights and the gate are constants at the top of the file – change them there and in
`tools/guide_search.js` together (`tests/test_guide_search.py` compares 272 queries).

**Runs on GitHub**
- 47887165285 (`[full run]`, 705e120f): red – the folding contents with "Start here" open were 1036 px on GitHub's
  Chrome (limit 1032; 1019 here). Fixed by fixed-height rows; a test keeps them so.
- 47900101098 and 47900506009 (the fix's two pushes, 6300da6f / 5d8a9c0c): **startup failure** – GitHub refused to
  start them (no jobs, no message through the API, "cannot be retried"); no other branch's push failed so. The old red
  run had stayed "queued" at GitHub; I cancelled it.
- 47902518561 (started by hand on 5d8a9c0c, mode full): green, 31 min.
- 47960559757 (merge of main + 0.2.413 after the first claim, 9306f5d4): green on its second try – the PC check Full
  crashed once in Blender (segfault in `looks_plain_steel`, code this task does not touch; the same job passed when re-run).
  While it re-ran, task 0551d took the claim over (45 min without a push): the version went to others.
- 47999083837 (merge of main + 0.2.419, 29acefc1, mode full – main had brought core files): green, 38 min. My
  fast-forward was refused (task 0572a's report had just reached main) and my command still gave the claim back; task
  0546 took 0.2.419. Lesson: unclaim only after checking that the push to main went through.
- 48029458080 (merge of main + **0.2.422**, 5a560892, mode full): green → fast-forward of main, release v0.2.422.
- In all: 7 runs of my own (1 red on a real fault, 2 startup failures at GitHub, 1 crash re-run, 3 merges with main
  because the claim moved on four times while I waited – ~5 h of waiting for the claim).

**Open points**
- Ctrl+K, "/", the arrows and Esc were tested with Chrome's own key events in headless Chromium (Playwright) and in the
  test's script; on Windows Chrome / Edge a page may take Ctrl+K (it does here) – the owner's check step 2 confirms it.
- 12 sections behind their function (`--report`) – for the guide lane, not done here.
