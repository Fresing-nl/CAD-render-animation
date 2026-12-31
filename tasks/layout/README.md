# Notes on new modules, one file per task

A task that brings new modules, or learned something the hard way, writes it here, in **`tasks/layout/<task>.md`** – and
adds no line to `CLAUDE.md` or `docs/dev/` (three finished tasks were sent back in one night for such lines, 24 Dec 2026).
`python3 tools/notes.py` reads these files together with `docs/dev/<area>.md`: nobody puts them together by hand.

```
# 0880b – Settings groups found by name

Area: model, app

- **blender/registry.py** – what it is for, what others call, what to raise when it changes, the hand-over note
  (`tasks/0880/…-API.md`). A few lines per module.
- **One sentence that says the lesson** (task 0880b): what went wrong, why, what to do instead.
```

- **`Area:`** one or more names of `python3 tools/notes.py` (the files in `docs/dev/`). Forgotten: the notes are still found
  by name and by word, and `notes.py` says so; nothing goes red.
- A note starts with `- ` and its module's name (or the lesson) in bold: that is how it is found.
  A list of files (`core/x.py    what it is`), in a code block or not, is read too; write the folder in front of the name.
- **A note of an older task that is no longer true:** correct it where it stands (`notes.py` prints file and line).
- Your branch still added lines to section 3 or 8 of the old, long `CLAUDE.md` and now conflicts: take `main`'s version
  (`git checkout --theirs CLAUDE.md` while you merge `main` into your branch), put your lines here, `git add` both. Only a
  changed **rule** (sections 1, 2, 4 – 7) is written into the new `CLAUDE.md` again, by hand.
