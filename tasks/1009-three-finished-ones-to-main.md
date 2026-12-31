# 1009 – Three finished ones brought to `main`: 0989, 0986, 1005

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – starts when 0629e, 0905d1 and 0925 are on `main` · **Branch:** the three tasks' own branches, one after the other
**Started by:** lead, 30 Dec 2026, 02:0x · **Area:** only what is named below

## Goal

Three good pieces of work of the second AI land. Each is green on its own branch and clashes with something that lands before it; their chats cannot go on (its usage ran out).

## What to do

For each: check out its branch, merge `main`, settle, `python3 tools/merge_train.py --settle` for the lists, the tests of the area, one `[full run]`, report line, queue under its **own** number. Push all three before you wait: they do not need each other. Both sides' reports in the `tasks/` files stay.

**1. 0989** – `task/0989-places-three`, `core/roads.py`, the pinned heights that are not kept (0629e changed the same lines). Take 0989's way (all pins read in one go) **for every road**, with 0629e's third reason: crossing or roundabout · **bridge** (`road.decks`) · else pins too close to each other. One test for each of the three sentences.
When it still stands in the queue: queue again with the new green commit.

**2. 0986** – `task/0986-vehicles-keep-links`, `core/vehicles/picture.py` (0905d1 made `made(p)` there). The reflected letters are turned **before** both uses: `pieces = [p.for_instance() for p in d.frame.drawn(sp, False).pieces()]`, nothing inside `made`. The matrix further down has to be the turned piece's too. `test_page_letters` shows it.
**One thing the lead saw while reading; repeat it first:** a vehicle from a department's folder brings its logo in its file. Put it down, then change its body or colour with **Change…**. The project keeps only the logo's name, `ops_truck_page.sent_logo` now answers only for a vehicle that comes straight from the file, so the picture should turn into the name in letters. Before 0986 any file in the list with that name was taken (which was the fault 0986 mended). If it happens: a placed vehicle keeps the picture it has (it is packed in the project); a test for it. If not: one line in the report.

**3. 1005** – `task/1005-guide-together`, three texts:
- `090-motion/088-look-into-the-ground.md`, step 3: "Tick **Cut the ground open**. Without a film yet? Lower the boom into the ground first. Drag the opening slider to see more or less of the cut." (it is a tick box).
- `100-scene/210-web3d.md`, Part info: Labels are in **6 Animation** (1005 is right); the sentence about the material group is `main`'s ("can show a built-in **material group** instead. A group you named yourself stays private.").
- `docs/SEARCH-WORDS.md`: the rows of both.
Then the questions of both searches, all of them. **The chat left no report:** write it in `tasks/1005-the-guide-in-one-piece.md`: how many questions, all in the first three? Its points 3 and 4 (the same button has one name everywhere; the workspace table) looked at by you. Its point 5, the app's faults the five reports name, as a list with file and line, not mended.

## Done when

- [ ] 0989, 0986 and 1005 queued, each with a green run
- [ ] The question about the logo answered
- [ ] 1005's report written
- [ ] Report below

## Not in this task

Anything else those branches could do better: a line in the report.

## Report
