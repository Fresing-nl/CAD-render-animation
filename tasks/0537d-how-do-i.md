# 0537d – A "How do I …" chapter at the top of the guide: Sales, Engineers, Animators

**Who:** worker · **Status:** done – 0.2.519 · **Branch:** your own
(`task/0537d-how-do-i` or the session's)
**Started by:** lead, 7 Dec 2026 18:4x (the owner's pick 5 on the 0537 page, 18:37) · **Model:** Sonnet · effort Medium
**Area:** one new chapter file at the start of `docs/guide/` (after "How the app is laid out", before "Start here"),
`docs/SEARCH-WORDS.md` (its new words), `tests/data/guide_questions.json` (each question added), the guide's contents.
**Not:** changes to other chapters' text (only links into them); new pictures (link to sections that have them); app code.

## The owner's pick (0537 page, 7 Dec 18:37)

`5 one-chapter` (★): one short chapter, ~30 questions in three groups – **Sales** (a picture for a quote, a turntable
for the client, a web 3D page …), **Engineers** (joints and an exploded view, a clash check, a lifting plan …),
**Animators** (a product video, labels, the render queue overnight …) – each 3–6 steps with links into the reference
chapters. The questions also test the search.

## The work

1. Pick the ~30 questions from what the app does today (the function list `core/functions.py`, the Learning hub, the
   lessons) – what each group most often wants. Every question is a heading with its own anchor (`how-…`).
2. Each answer: 3–6 numbered steps in the guide's style (the comment at the top of the guide's README), every button
   name exactly as the app shows it (check the code / the function list – **no invented buttons**), a link to the
   reference section; a "Next:" line where a lesson fits.
3. Every question goes into `tests/data/guide_questions.json` with its anchor; the 0537a test must find it in the top 3
   (add words to `docs/SEARCH-WORDS.md` where needed – never rename other sections for it).
4. Rules: never the employer or a client; never the Fresing 400; the cable-lay examples stay general (the demo vessel's
   equipment is private).

## Done when

- [x] the chapter (~30 questions, three groups), links all resolve (0537a's test), every question found in the top 3
- [x] the usual release steps; report with an **"Owner's check"** (open the guide, read three answers, follow one)
- [x] TASKS.md: this row done

## Report

**What changed:** new chapter `docs/guide/015-how-do-i.md` (between "How the app is laid out" and "Start here"): 32
questions – Sales 9, Engineers 11, Animators 12 – each with an anchor `how-…`, 3–6 steps, button names taken from the
guide's own sections (no new buttons), links into the reference sections, "Next:" to a lesson where one fits.
32 questions added to `tests/data/guide_questions.json` (all in the top 3). Three older questions ("new revision of
the model", "hydraulic cylinder", "hydrualic") and two of mine accept the matching `how-…` answer as well as the
reference section, because the new chapter now ranks first for them. The new anchors are in `READING`
(`core/functions/__init__.py`); `tests/data/functions_dump.json` rewritten (`--write`); `CHAPTERS` in
`tests/test_user_guide.py` has `how-do-i`. The contents rows are 2 px tighter (`tools/build_guide.py`): the extra chapter
row made the open contents 1052 px, over one screen.
**Not done:** no new pictures, no app code, no other chapter's text, no SEARCH-WORDS lines needed.
**Runs:** 3 full runs: first red (function-list dump), second red on real-app `liftdrawing` (task 0660's known
timing test; re-run of that job green), then the catch-up green (10.8 min). GitHub was short of runners: the second run
queued 1.5 h.
**Owner's check:** open the guide (Help > Fresing Render user guide), press Ctrl+K and type "turntable for a client",
read "How do I make a turntable video for a client?", and follow its steps in the app.
