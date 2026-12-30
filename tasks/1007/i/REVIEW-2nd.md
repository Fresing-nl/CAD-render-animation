# 1007i – A street of the new houses, all together

Second AI · 30 Dec 2026 · findings only

**Verdict – follow-up needed before using the houses together.** A hand edit can vanish on the next change. The list of additions and the picture can disagree even when the house passes its check.

## Faults in the combined sources

Paths below start in `fresing_render/`. G = `core/building_gen.py`, H = `core/building_grow.py`, D = `core/building_draw.py`, B = `core/building.py`. Line numbers include c's fourth level at `7dc85fcc3`.

1. **Another change silently drops saved work.** G:1550–79 and H:255–64,287–303. Start with `h = H.grow(G.make("row",217,"nl_thirties"))`. Set `h = G.change(h,"plot/fence","none")`, round-trip B.to_data through JSON and B.from_data, then `H.change(h,"bell",None)`. Hedge is back, edits and dropped both empty. The same sequence loses a renamed house and a hand-set solar panel. H.check flags the intermediate house, but the next change silently uses the old base. Conversely G.again on the original grown 217 gives number 218 with 217's growth base. Removing the bell takes it back to **217**. Make both edit paths update one recipe and replay the edits, including suppressed ones, or refuse a stale base before it replaces work.
2. **Removed panels still appear.** H:26–33 filters additions, D:113–116 calls the older life list. Use `h = H.grow(G.make("row",3,"nl_thirties"),fixed={"solar":None})`. H.things returns only chairs. Count `D.draw(h,"full").whole().tag` by Drawn.place and there are **30** faces at `main/solar`. A user deleting roof panels cannot trust the film.
3. **The drawing ignores the dated list.** H:22–23,145–148,282–284, D:219–232 and `tasks/1018/DRAW-API.md:75–78`. Copy the original 217 and remove only `more["growth"]` from the copy. This drops 14 entries including a bay, house number and meter box. Compare both whole meshes, look lists and every Pack.KEYS array. Identical at block, light, full and close (172, 1,335, 16,031 and 16,031 triangles), no warning. Existing features drawn independently can look right by accident. New Parts, changed openings and roof records do travel separately. Draw the remaining entries once by ID, with their actual positions, and use H.things for the other dressing.

## What merges

Detached from `224de922d`, plain `git merge --no-edit` in the order below. I kept the receiving side of conflicting notes for the experiment and read the reports at their own tips. These are instructions for combining the lines, not changes made to main.

- **1018a `dfe877cd8`, b `365d2ca72`, c `14b8a7d16`, i `dbe3481cf`.** No code conflict. a, b and c stop in `TASKS.md` where older rows meet newer decisions. Keep current unrelated rows and dependencies, move a to Done once, retain b's and c's latest owner decisions until their own landing. In `tasks/1018-buildings-of-every-kind.md` at the new 1018i heading, c puts its report where main adds i and j–n. Keep the briefs and put “Report 1018c” under Reports alongside a and i. i merges cleanly.
- **1015c `6a6d0c7df` and d `abcdc08e8`** merge cleanly. **1015e `4160db9a9`** brings earlier work including Real place and 1015a. The two sides of `tests/test_workspaces_independent.py:1322` each raise the same ceiling to 206 for one distinct exception. Keep both exceptions (update preview and Real place Cancel) with **`assert len(allowed) < 207`**. Taking either side alone loses one allowance.
- In that same merge keep the newer statuses and released rows in `TASKS.md`, preserve 1015b's move to 1018 and p/c/d/e/f in `tasks/1015-a-real-place-looks-lived-in.md`, insert a/e designs and reports once each. Keep ship steering plus map and credit terms in `docs/SEARCH-WORDS.md:280`, deduplicate older rows. Append the three Real place questions after the five rail/ship questions in `tests/data/guide_questions.json:478`. Rebuild `tests/data/tour_dump_0585d3.json:2810` with both Real place stops and rail tracks, numbering consecutively. Choosing one file wholesale loses stops.
- **1015f** had no published ref at the first check (`git ls-remote --heads origin claude/gracious-lovelace-wxykr0`). Check again before handover.

The later c `7dc85fcc3` (close) and d `2bdf1c2d7` (page) merged cleanly on top. The shared catalogue still stops at `garden_things/__init__.py:32` when calling `things()` with both folders. The duplicate reel is already in 1015e's report, so excluded from the findings.
