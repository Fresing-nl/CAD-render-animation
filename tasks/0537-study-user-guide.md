# 0537 – Study: how the user guide is best made – search, finding things, keeping it current

**Who:** worker · **Status:** done – findings (4 Dec 2026); findings only, `[skip ci]` · **Branch:** `claude/jolly-rubin-w4s8aw`
**Started by:** lead, 4 Dec 2026 (owner 22:28) · **Model:** Opus · effort Medium
**Area:** findings only: `tasks/0537-study-user-guide.md` (report), `tasks/0537/` (prototype scripts, a prototype guide
page, pictures), a pick page `tasks/0537_page/` (index.html + img/, radios with the ★ ticked + a Copy bar). No change to
`fresing_render/`, `docs/` or `tools/`.
**Not:** rewriting the guide; the build tasks (the lead briefs them after the owner's picks).

## The owner's picks (7 Dec 2026 18:37 – page https://claude.ai/artifact/Be6CuM74pGvEZEm2XHUwhT)

`0537 pick: 1 A-one-page · 2 full · 3 minisearch · 4 chapters-sections · 5 one-chapter · 6 folding · 7 full · note: own search must match or beat MiniSearch on every test search (MiniSearch only as test yardstick, not shipped); own synonyms list; typo help only when exact finds little`

| # | Choice | Picked | Build |
| --- | --- | --- | --- |
| 1 | Search in the guide | A – today's one page + a search box + folding contents (★) | 0537a |
| 2 | Search inside the app | full – Fresing menu + Learning hub, Go there · Show me · Guide (★) | 0537c |
| 3 | The search engine | **his note replaces the ★: our own search, the same rules in the guide and the app; MiniSearch only as the test yardstick (never shipped) – ours at its place or better on every test question; own synonyms list; typo help only when exact finds little** | 0537a (rules in `core/guide_search.py`), 0537c reuses them |
| 4 | Split the source | one file per chapter, 4 Motion and 5 Scene per section (★) | 0537b (quiet moment) |
| 5 | "How do I …" | one short chapter, Sales / Engineers / Animators (★) | 0537d |
| 6 | Contents column | folding, your section marked (★) | 0537a |
| 7 | Checks | full: links, index, test questions top 3, size warning, a report of sections behind / without a picture (★) | 0537a |

## Owner's wish (4 Dec 2026 22:28)

"Improve the user guide, with such as a search function" – a study first: how is the guide best made?

## Today (lead's check on `main`, 4 Dec 22:3x – re-check before you rely on it)

- One Markdown file `docs/USER-GUIDE.md`: ~586 KB, ~7,600 lines, 19 chapters, ~180 headings, 193 pictures in
  `docs/img/` (made by `tools/guide_screens.py` from the test models).
- `tools/build_guide.py` turns it into **one self-contained HTML page** (pictures inside, works offline, prints to PDF);
  the release puts it in the extension (`fresing_render/guide/user_guide.html`) and next to Install.bat. The Help menu
  opens it; `blender/learning.py` `open_guide(anchor)` opens it at a function's section (the installed copy, else the
  GitHub page). The function list (`core/functions.py`) gives each function its guide anchor.
- No search except the browser's Ctrl+F; no table of contents beside the text (check). Settings > Keys has its own
  search field (a model for "search in the app").
- Every task updates its own chapter (CLAUDE.md 6), so the guide grows every day; the Learning hub and lessons point
  into it.

## Do

1. **Measure today's guide:** page size, time to open on the web machine (and say what that means for the owner's
   PC), how long a reader scrolls to a function, how many sections have no picture / are older than their function's
   `changed=`, broken anchors (a script in `tasks/0537/`).
2. **What good guides do:** Blender's manual, Autodesk's help (Inventor / Fusion), and 2–3 well-liked product docs;
   doc builders (MkDocs Material, Docusaurus, Sphinx, Pagefind / MiniSearch / Lunr for offline search). What each
   gives: search (typo-tolerant, results with the section and a picture), a contents column, "on this page", task-based
   pages ("How do I …") vs. panel-by-panel, short videos / GIFs, version notes, print / PDF. Short, with sources; licences
   of any tool you propose (the app is GPL; the guide ships inside it).
3. **Routes (2–3), each with a working prototype on a slice of the real guide** (e.g. chapters "Getting started" +
   "4 Motion"): e.g. A) today's one page + a search box and a contents column, index built in at release, fully
   offline; B) a small offline site (one page per chapter) with search; C) search **inside the app** – a search field in
   the Fresing menu / Learning hub that finds functions, guide sections and lessons together (the function list + a
   section index) and opens the right one. Measure size and open time of each; say what each costs to keep current when
   ~10 tasks a day change the guide.
4. **Structure:** should the guide be split (one file per chapter in `docs/guide/`, so two tasks rarely edit the same
   file)? A "How do I …" layer for sales / engineers / animators (the owner's three audiences)? What the guide's tests
   should check (anchors, pictures, every function has a section).
5. **The pick page** for the owner: one card per choice with an explanation and a picture of the prototype, ★ on your
   recommendation, radios + a Copy bar; it ends with the proposed build tasks (file sets, order – `docs/`, `tools/
   build_guide.py`, `learning.py`, the Help menu) and what stays LATER (translations, videos …).

## Done when

- [x] report (In short · measurements · routes with prototypes · recommendation · proposed tasks · open points) +
      prototypes + pick page on the branch; TASKS.md row → "done – findings"; push the report, the page and the row to
      `main` (`[skip ci]`)

**Running beside it now:** findings only – touches no app or docs file. Many running tasks append to
`docs/USER-GUIDE.md`; a proposed split must say how it lands while they do (one task, at a quiet moment, lead keeps the
order).

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker), 4 Dec 2026. Branch `claude/jolly-rubin-w4s8aw`. Pick page:
`tasks/0537_page/index.html`.

### In short

- **Today's guide** is one page of **10.9 MB** (586 KB of text, 97,000 words, 193 pictures = 7.7 MB inside), **259
  screens** tall at 1920 × 1080. It opens in **0.44 s** on the 4-core web machine (headless Chromium, from the file).
  On your PC: expected about the same or faster (not measured there); your browser's own start comes on top.
- It **has** a contents column (chapters + sections, 139 links – the brief's "no contents" was not right), but the column
  is itself **4.7 screens** tall and does not show where you are.
- **Finding something today:** a function's section lies on median **121 screens** down. With Ctrl+F, of 24 everyday
  searches **8 find nothing** (a typo, or words that never stand together: "crane capacity", "stl export"), only **3**
  land on the right place at the first hit, and the median is **18 presses of Enter** ("camera": 80, "joint": 66).
- **Prototype A** (the same page + a search box + folding contents): **16 of 24** searches put the right section first,
  **23 of 24** in the top 5, typos included; the first search takes **0.1 s**, every next one a few ms. The page grows
  by **0.64 MB** (5.9 %); everything stays offline in one file.
- **Prototype C** (one search inside the app over functions, guide sections and lessons): **15 of 24** first, 21 in the
  top 3; a function row has **Go there · Show me · Guide**. Builds its index in 50 ms, a search ≤ 20 ms (plain Python).
- **The guide's health is good:** 0 broken anchors, 0 broken links (118), 0 missing or unused pictures; all 246
  functions name a section that exists. **49 of 142** chapters / sections have no picture; **10 functions** changed after
  their section was last edited (candidates to check, list below).
- **Many hands:** 183 commits changed the guide in 14 days (13 a day, ~14 tasks a day); 10 merges had to settle the
  guide by hand. With **one file per chapter**, only **17 %** of same-day task pairs would still meet in one file; with
  4 Motion and 5 Scene split further per section, **5 %**.
- **Recommendation ★:** A first (only `tools/build_guide.py` changes), then split the source at a quiet moment, then C
  (search in the app), then a short "How do I …" chapter. **Not** B (a site of pages): it costs a second output for
  print / PDF, a new package shape and a link map, and gains only open time that is already 0.45 s.

### Measurements (script `tasks/0537/measure.py`, `open_time.js`, `ctrlf.py`, `split_effect.py`; 4-core web machine)

| | Today | A: one page + search | B: page per chapter | C: in the app |
|---|---|---|---|---|
| Size | 10.9 MB | 11.5 MB (index 0.55 MB, engine 87 kB) | 9.4 MB in 22 files (pictures as files) | index 0.55 MB + ~300 lines |
| Open (load, median of 5) | 0.44 s | 0.46 s; index built at the first key: 62 ms | Motion page 0.09 s, contents 0.03 s | index 50 ms once |
| Search | Ctrl+F only | 16/24 first, 23/24 top 5 | same engine | 15/24 first, 22/24 top 5 |
| Contents | 139 links, 4.7 screens | chapters folded, the chapter you read open, its section marked (1 screen) | same | – |

Every search of `tasks/0537/queries.json` (24 typical questions, the right section named by me):

| You type | Ctrl+F today: Enter presses (hits) | A: place | C: place |
|---|---|---|---|
| turntable | 18 (32) | 1 | 1 |
| turntabel | nothing | 1 | 1 |
| exploded view | 12 (13) | 1 | 1 |
| hose | 72 (220) | 5 | 3 |
| drag chain | 5 (29) | 1 | 1 |
| change colour of a part | nothing | 3 | 4 |
| logo | 13 (61) | 1 | 1 |
| hide parts | 1 (1) | 1 | 1 |
| where are my renders | 1 (1) | 2 | – |
| render in the background | 1 (1) | 1 | 1 |
| g-code | 12 (19) | 1 | 1 |
| crane capacity | nothing | 1 | 1 |
| camera | 80 (180) | 1 | 3 |
| video | 86 (159) | 2 | 2 |
| sea waves | nothing | 2 | 2 |
| update | 37 (165) | 3 | 2 |
| wire rope drum | nothing | 1 | 1 |
| joint | 66 (391) | 1 | 1 |
| label arrow | nothing | – | – |
| stl export | nothing | 1 | 1 |
| weld | 37 (147) | 3 | 3 |
| x-ray | 4 (17) | 1 | 1 |
| 4k resolution | nothing | 1 | 1 |
| graphics card | 27 (50) | 1 | 1 |

The guide itself: 19 chapters, 123 sections, 40 sub-sections, every heading with its anchor; the longest are the
Animation section (7,400 words), Cables (2,450), A person changes the tool (2,000), Weather (1,970). Chapter 4 Motion
holds 27,000 words (28 %), 5 Scene & Render 15,000. Edited most in 14 days: 4 Motion (48 commits), Start here (32),
5 Scene (31). Possibly behind their function (`changed=` / `since=` newer than the section's last edit + 2 days):
`panel.families`, `learn.question`, `looks.weld_symbols`, `looks.rules`, `offshore.cables`, `offshore.settle`,
`cnc.doublearm`, `cnc.air`, `cnc.coolant`, `milling.toolpath` – a change does not always need new text, so these are
for a look, not faults.

### What good guides do (sources checked 4 Dec 2026)

- **Blender's manual** (Sphinx): contents tree, a search, one page per topic, a zip of the HTML for offline use – but
  in the offline copy the search shows only titles (bug report T89619) and the zip download broke for a while (issues
  104654 / 104660): offline search is where generated sites are weakest.
  https://docs.blender.org/manual/ · https://projects.blender.org/blender/blender-manual/issues/104654
- **Autodesk (Inventor / Fusion):** help.autodesk.com with a contents tree, search, "What's new" per version, videos
  in the pages; offline help is a separate installer (~570 MB for Inventor 2025, English), chosen in Application Options.
  https://help.autodesk.com/view/INVNTOR/2026/ENU/ · https://autodesk.com/inventor-2025-help-download
- **Diátaxis** (used by Canonical / Ubuntu, Gatsby): split by what the reader wants – tutorials (learn), how-to guides
  (do a job), reference (look up), explanation. Our guide is reference by panel; the lessons are the tutorials; the
  missing layer is **how-to** ("How do I make a turntable for a client?"). https://diataxis.fr/
- **Doc builders:** MkDocs Material (MIT) – search that works offline only with its "offline" plugin (the index
  inlined), as one site of pages; Docusaurus (MIT) and Sphinx (BSD-2) – sites; **Pagefind (MIT) does not work from a
  file** (it fetches its index; browsers refuse `fetch` from `file://` – Pagefind issue 482). Our guide opens from a
  file, so the search must have its index inside the page or in a `<script>` file.
  https://squidfunk.github.io/mkdocs-material/setup/setting-up-site-search · https://github.com/CloudCannon/pagefind/issues/482
- **Search engines that work in the page:** MiniSearch (MIT, v7.2.0, prefix + typo-tolerant search, field weights;
  used in the prototypes), Lunr (MIT), FlexSearch (Apache-2.0), Fuse.js (Apache-2.0). All allow shipping inside a GPL
  app; MIT needs its notice kept (the prototypes put it in front of the code). Licences read from the npm / PyPI
  registry entries, 4 Dec 2026. https://github.com/lucaong/minisearch

### Routes with prototypes

- **A – today's page + search + folding contents** (`tasks/0537/build_proto.py a`; committed slice
  `tasks/0537/proto_a_slice.html` = Getting started + 4 Motion, 4 MB – open it in a browser, press Ctrl+K). The index
  (title, chapter, the function names that point at the section, a few other words people use, the text) is built when
  the guide is built and lives in the page; results show chapter › section, a line of text with the words marked and the
  section's first picture; ↑↓ Enter Esc; Ctrl+K or / jumps to the box. **Keeping it current:** nothing per task – it
  is made from the guide at every build. Cost: one build task.
- **B – a small site, one page per chapter** (`build_proto.py b`): 19 chapter pages + contents, the pictures as files,
  the index as `search-index.js` (works from a file), `index.html#cylinders` goes on to `09-motion.html#cylinders`
  (checked: the app's `open_guide(anchor)` would keep working). **Keeping it current:** nothing per task either, but the
  build, the release (a folder in the extension and next to Install.bat instead of one file), the e-mail / print / PDF
  use (needs a second "whole guide" page) and the tests (links across pages) all change.
- **C – search inside the app** (`tasks/0537/app_search.py`, picture from real Blender 5.2.3 with
  `blender_search_mock.py` – a mock panel, not the app): one field finds functions (from the function list, with where
  they sit in the side panel), guide sections and lesson steps; a function row offers **Go there** (opens its panel),
  **Show me** (its lesson step or Learning-hub stop) and **Guide** (`learning.open_guide`). Drawn the way Settings >
  Keys draws its search. **Keeping it current:** nothing per task – the function list is already kept by the precheck;
  the guide index ships with the guide (built at release). Upkeep: the short list of other words people type.

### Structure

- **Split the source:** `docs/guide/NN-<chapter>.md` in their order (`docs/guide/ORDER` or the numbers), 4 Motion and
  5 Scene as folders of one file per section; `build_guide.py` joins them, `functions.read_repo` reads all of them, the
  notes for the chats move to `docs/guide/README.md`. **Landing while tasks run:** one task at a quiet moment the lead
  picks; it adds `tools/guide_carry.py`: a branch that still edits `docs/USER-GUIDE.md` merges `main`, runs it, and it
  splits the branch's version the same way and merges each piece into its file (`git merge-file`, base = the split of
  the merge base) – no task loses its text. CLAUDE.md 6 ("its chapter of docs/USER-GUIDE.md") changes in the same task.
- **"How do I …" layer:** one short chapter at the top, ~30 questions in three groups – **Sales** (a picture for a
  quote, a turntable for the client, a web 3D page), **Engineers** (joints and an exploded view, a clash check, a
  lifting plan), **Animators** (a product video, labels, the render queue overnight) – each 3–6 steps and links into
  the reference chapters. Its questions double as the search's test list.
- **Checks the guide's tests should add** (today the precheck checks anchors and the function list; the build fails on a
  missing picture): every internal link resolves; the index has every anchor; the 24+ test questions find their section
  in the top 3 (a test that fails when a heading is renamed so it can no longer be found); a size budget (warn above
  15 MB); a **report** (not a failure) of sections behind their function's `changed=` and of sections without a picture.

### Proposed build tasks (the lead briefs them after the picks)

1. **0537a Guide search + folding contents** (route A): `tools/build_guide.py` (index, box, contents), MiniSearch
   inside the page with its notice, `THIRD-PARTY-NOTICES.md`, `tests/test_user_guide.py` (+ the question list),
   `docs/USER-GUIDE.md` notes for the chats (one line: how a section is found). Opus · Medium, Docs lane. No app code.
2. **0537b Split the guide's source** at a quiet moment: `docs/guide/`, `tools/build_guide.py`, `tools/guide_carry.py`,
   `core/functions.read_repo`, `tools/ci_precheck.py` / `ci_groups.py` (docs-mode file list), CLAUDE.md 6 + layout,
   `tools/build_release.py` only if it reads the file. Opus · Medium. Lead holds the lane while it lands.
3. **0537c Search in the app** (route C): `core/search.py`, the field in the Fresing menu (a function window) and the
   Learning hub, rows with Go there / Show me / Guide, the index beside the guide (`fresing_render/guide/`), function
   entry, guide section, tooltips, PC-check line, tour stop. Opus · Medium. After 0537a (it uses its index).
4. **0537d "How do I …" chapter** for the three groups + the word list. Sonnet · Low. After 0537b.

**Later:** the guide in Dutch / German; short videos or moving pictures per function (the site has some); "new in
0.2.x" marks beside sections from the function list (`since=` / `changed=`); the same search on the landing page;
asking questions in your own words (an AI) – none needed for the picks.

**What changed:** findings only – `tasks/0537/` (scripts, the question list, the slice prototype), `tasks/0537_page/`,
this report, TASKS.md. Nothing in `fresing_render/`, `docs/` or `tools/`.

**Tested and measured** (4-core web machine, Chromium from Playwright, Blender 5.2.3; the guide of `main` at 0.2.361):
see the tables. Not measured: open time on your PC (Windows, your default browser).

**Open points / follow-up tasks:** the four tasks above; the 10 sections to look at; "label arrow" finds nothing in
either prototype (the Labels section never says "arrow" – the word list or the text needs it); a search engine of our
own (same rules in the page and the app) instead of MiniSearch is possible but not needed – an option on the pick page.
