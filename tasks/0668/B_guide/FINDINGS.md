# 0668 – area B: guide and search (0537a, 0537b, 0537c, 0537d) – the worker's own checks
Measured on: the 4-core web machine, plain Python (the built guide's index and `core/guide_search.Search`, the same
rules the page and the app's search use – `tests/test_guide_search.py` proves the two agree).

## Extra check: the guide's search finds each function entry
For each of the 348 entries of the function list its title was searched; pass = its guide section (an alias anchor
counts as the section it lands on) among the first 3 results, the rule `tests/data/guide_questions.json` uses.
Result (`search_every_function.py` → `search_every_function.txt`): **347 of 348 in the top 3**, 1 in the top 10:
1. **K** `animation.vessel_step` "Vessel at work step" → its section `vessel-work-step` comes 5th, after `vessel-work`,
   `vessel-motion`, `demo` and `workspaces` (the word "step" is too common to lift it). Fix idea: a line in
   `docs/SEARCH-WORDS.md` for `vessel-work-step` ("vessel at work step, the step that ...") or the section's title
   with the word "step" in it. Still on main: yes.

## The function titles are paragraphs (shown in What's new)
2. **K** `core/functions/*.py`: the `title` is "what the owner calls it", but 73 entries have titles over 100
   characters (median 52), 32 of them added in 0.2.390 – 0.2.523: `scene.ambientcg` 513 characters (0510),
   `scene.assets` 465 (0508), `view.part_rows` 362 (0476b), `scene.blendkit` 360 (0511), `scene.poly_haven` 345 (0509),
   `scene.overhead_crane` 339 (0617). What's new (`blender/welcome.py:497`) wraps each title at 62 characters: an owner
   who updates from 0.2.420 to 0.2.523 gets 13 entries drawn as **36 lines**, `scene.ambientcg` alone 9 lines
   (`whats_new_lines.txt`). The search does not suffer (a long title still finds its section). Fix idea: a title of
   a few words (≤ ~60 characters, the rest belongs in the guide), a precheck limit on new titles. Still on main: yes.
