# 0537 – Study: how the user guide is best made – search, finding things, keeping it current

**Who:** worker · **Status:** running (4 Dec 2026); findings only, `[skip ci]` · **Branch:** `claude/jolly-rubin-w4s8aw`
**Started by:** lead, 4 Dec 2026 (owner 22:28) · **Model:** Opus · effort Medium
**Area:** findings only: `tasks/0537-study-user-guide.md` (report), `tasks/0537/` (prototype scripts, a prototype guide
page, pictures), a pick page `tasks/0537_page/` (index.html + img/, radios with the ★ ticked + a Copy bar). No change to
`fresing_render/`, `docs/` or `tools/`.
**Not:** rewriting the guide; the build tasks (the lead briefs them after the owner's picks).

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

- [ ] report (In short · measurements · routes with prototypes · recommendation · proposed tasks · open points) +
      prototypes + pick page on the branch; TASKS.md row → "done – findings"; push the report, the page and the row to
      `main` (`[skip ci]`)

**Running beside it now:** findings only – touches no app or docs file. Many running tasks append to
`docs/USER-GUIDE.md`; a proposed split must say how it lands while they do (one task, at a quiet moment, lead keeps the
order).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
