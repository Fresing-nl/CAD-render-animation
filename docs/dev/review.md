# Review and the helper

Read this for: the Review list and card, marks, the helper's tools and its proposals. See also: `joints`.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **blender/review_marks.py ui_review.py ops_review.py** – task 0779: **Review** (left panel) – the motions' list, the card over the
  3D view (core/review_bar.py = where its pieces lie, what a click hits, typed values; tested without
  Blender), test move (``Move``: puts the pose back, also before a save / undo / load), a try from the
  card (review_try), marks that fall with their reason (never while a try is open), Check all as a
  job. ``S`` = this session only; nothing is saved in the project, marks lie in the review folder. A
  card button that changes the project runs through ``ops_review.later`` (its own undo step); the
  Client view: list, card and test move only
- **blender/helper.py review_proposals.py** – task 0780: the helper's tools (core/helper_tools.py, 0774) on the open project –
  ``helper.session(scene, run)`` + ``helper.call(ses, tool, args)`` is the ONE door (0781's link uses it;
  lock and AI level read at every call, faults said in words). A changing tool writes nothing: ``Sink.propose``
  makes ONE card per call (its records in 0776's store with ``before`` / ``parts`` / checks), a refusal of
  the app (``_not_movable``) comes before the card. ``accept`` = the card whole or not at all, one undo
  step, values read back; the scene stamp ``fr_rv_accepted`` lets undo / redo move the card along; a value
  changed meanwhile is said, not written; ``example`` = three cards for the tour, PC check and pictures.
  The list "Proposed" is in ui_review.py, the card's layout ``core/review_bar.proposal_layout``. A new
  field a tool may change = ``target`` / ``read`` / ``words`` / ``_set`` there
