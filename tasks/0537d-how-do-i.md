# 0537d – A "How do I …" chapter at the top of the guide: Sales, Engineers, Animators

**Who:** worker · **Status:** waits – after **0537b** (it writes into the split guide) · **Branch:** your own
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

- [ ] the chapter (~30 questions, three groups), links all resolve (0537a's test), every question found in the top 3
- [ ] the usual release steps; report with an **"Owner's check"** (open the guide, read three answers, follow one)
- [ ] TASKS.md: this row done
