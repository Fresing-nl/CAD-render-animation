# 1055 – Large models and long days (lead, 2 Jan 2027, 23:30)

**Why:** performance goes first (his word, 2 January; `tasks/1054-smooth-in-the-hand.md` has the bar and his PC). 1054 looks after the view, the interface and the places. These two look after his own machines and after a whole working day.
**Who:** second AI, a new chat each · GPT-6.3 Astra · High · rules: `tasks/SECOND-AI.md`, "Rules for all" in `tasks/1050-the-week-to-9-january.md` · starts from `main` · do not queue, do not merge into `main` · end with "READY FOR THE LEAD: <number>"

## 1055a – A large STEP file in, and a new revision of it

**His PC, Stress, 2 January** (11,228 parts, 1,995 different ones, 206 MB): import at Normal 39 s, the same from the cache 4.9 s, model update 41 s for 103 changed parts of 11,228; the helpers took 7.2 GB, 49 of them at once.

1. **Where do the 39 s go** (reading the file, making the shapes, sorting, building in Blender), and what waits for what? Helpers by memory and not only by cores: a PC with 16 GB and his work PC (Intel i7-12700) must not stand still.
2. **A revision costs what changed.** 1 % of the parts changed: what of the 41 s is reading the file again, what is comparing? Aim: a quarter.
3. **He sees something early:** big parts first, rough, while the rest comes in; he can turn the model meanwhile. Cancel at any time leaves nothing behind.
4. Before the import: one line with time and memory expected for this file on this PC, learned from the last ones, and the advice (Draft, leave out small parts) when it will not fit.
5. Measure with the public Stress model, a model with few but heavy parts, and one of 50,000 small ones. The shapes stay the same to the point (compared).

**Done when:** tables before and after with the machine named · rows in the PC check so that he can compare · joints, looks and steps of an updated model as before · the app's cache of older versions still read, or made anew by itself.

## 1055b – A whole working day without a fault

**Why:** each part is tested alone. He works for hours in one project, in any order, with large things in it. He saw on one evening: a white window, 26 GB, a processor at 100 %, a server that did not answer.

1. **A robot that works as he does,** in the real app, with clicks where that is possible: import, looks, joints, steps, a place, trucks, copies along a line, a crane, sea, cameras, Undo and Redo in bunches, Save, Save As, another project, back, a model update, windows opened and closed, Live preview on and off, Client view, Make and Cancel. The order by chance with a number, so that each run can be repeated.
2. **After every action it asks:** did an error appear anywhere · how long did the window not answer · memory before and after (what does not come back?) · does the saved file open the same · is what was undone really gone.
3. Twenty runs of an hour, on a small model, the Stress model and a 1 km² place. A table of what it found, worst first: lost work, crash, frozen over 2 s, memory that only grows, wrong, ugly.
4. **Mend the ten worst,** each with a test that failed before; the rest as rows for the lead. Files of a running 1052 or 1054 part: a row, not a change.
5. The robot stays as `tools/long_day.py`, started by hand on GitHub and with a short form in the PC check for his PC.

**Done when:** twenty runs, table, ten mended · an hour afterwards without a crash and without memory that grows by more than 300 MB once the project is small again · green full run.
