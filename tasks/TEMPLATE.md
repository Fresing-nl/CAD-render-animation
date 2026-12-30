# NNNN – Short title

**Who:** lead / worker / owner · **Status:** open · **Branch:** `task/NNNN-short-name`
**Started by:** (chat / date) · **Area:** (files or parts of the app this task changes)

## Goal

What the owner gets when this is done, in one or two sentences.

## Background

What is known already: measurements, earlier attempts, links to code, decisions the owner made.

## Done when

- [ ] ...
- [ ] Tests added/updated; full suite passes
- [ ] (UI) screenshots checked with tools/ui_screens.py
- [ ] (Windows-only code) reviewed by a chat or helper that did not write it
- [ ] (tour or functions changed) version fields: `since="next"` on new entries / stops / PC-check lines, `added="next"`
      on a new tour set; a changed set's `changed=` is written by the merge train (task 0584c / 0584e)
- [ ] (a task with a version) What's new in `changes/NNNN.md` (`# <title>`, then the lines – `changes/README.md`)
- [ ] (a page, pictures or a clip for the owner's OK) it starts with **Meant to reach · Reached · Not part of it · Next**, short, in his words (`tasks/OWNER-PAGES.md`)
- [ ] (a clip for the owner's OK) it lies in the private repository `Fresing-nl/fresing-render-clips` as `NNNN/clip.mp4`, never here: the second AI looks at it first (`tasks/CLIP-REVIEW.md`)
- [ ] Report below filled in and pushed to the task's branch, then queued for the merge train
      (`python3 tools/merge_train.py --queue`, CLAUDE.md section 2) – no pull request

## Not in this task

What to leave alone (other chats may be working there).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
