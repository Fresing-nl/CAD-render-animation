# 1007l – The generated world together

Second AI · 30 Dec 2026 · findings only · local detached main `43b7ed3e0`. No GitHub run.

**Train warning.** Choosing one side wholesale loses either the caption timing for a film in pieces or the source credit for a real place. Repeat with a detached copy of that main and merge 0863c `f3de48ce5` first. The following lines refer to the first conflict marker in the unmerged file.

| Incoming | File and line | Keep and check |
|---|---|---|
| 0863c | `fresing_render/core/brand.py:287` | Keep both defaults, `caption_first=1` and `credit=()`. A resumed piece must use its original frame and a real-place quick look must still name its sources. |
| 0863c | `docs/COMPANY-USE.md:150` and `fresing_render/licenses/COMPANY-USE.md:150` | Take row 12 from 0863c including both Dutch services, row 13 from main including the resumed frames and checksums. Keep the two notices identical. |
| 0863c | `TASKS.md:889,909,1096` | Let the train settle by task number. Preserve newer unrelated statuses and move the landed task only once. |

## The remaining clashes, in train order

Paths below omit `fresing_render/` for the app. Repeat with `git merge --no-ff --no-commit` one tip at a time in the detached copy, settling locally before taking the next. These are marker lines **at that step**. Lines shift with earlier choices. For reproducibility I kept the current side of conflicting lists, docs and test data for the local probes. Those are **not** the recommended train choices. Use the rows below. Only the findings file travels to main.

| Incoming tip | File and line | What must survive |
|---|---|---|
| 0863d `9d21d357b` | Both COMPANY-USE copies 151 | Extend row 12 with the optional far tiles and satellite host. Keep main's 13 throughout. |
| 0906c `814352e73` | Both notices 151, `core/place_store.py:37,50,121,343,401,889` | Add ProRail to the notice, imports, file matcher, sources, estimates, request selection and kept data. Keep far data. Only map, heights and cover are basic. A far request must carry the rails choice through recursion. A missing optional server must never send an own-server user to a public one. |
| 0906c | `blender/place_fetch.py:42,73,420,459` | Union imports, server names and progress weights. Rail failure leaves the map tracks, far failure leaves the near place. Keep the two retry routes distinct. |
| 0850b `6b7e11d9b` | `__init__.py:352,579` | Register and unregister both rails and falls views once. |
| 1025 `50f252b7f`, 1020j `b6db18e4f` | Only task rows for 1025. 1020j also `docs/guide/100-scene/097-real-place.md:45` | Keep the question before replacement and the explanation of narrow spans and guessed heights. |
| 0863f `119581617` | Both notices 151, `core/place_store.py:37,50,150,175,375,437,990,1063,1155` | Keep both source families and their credits, JPG as well as ZIP and compressed JSON, all optional items out of required keys, estimates, reading, coast notes and skipping unused credits. **Two meanings of _dutch** at 437. Rail tests any of nine points. Fine ground, roofs and local photo need the whole square and size check. Keep separate decisions. Carry air and rails through the far call. |
| 0863f | `blender/place_fetch.py:42,65,79,434,458,477,495,823` | Keep both size limits, names, weights, no-track and already-fetched coast skips, both paged readers and old-good-data fallback. Rail takes job and share, the whole-file dispatch also passes a key. Match the call to the reader. Include rail in the failure words. |
| 0863f | `core/place_nl.py:950,960`, `core/real_place.py:1284,1295` | Forward all options through the coast call. Pass ProRail to the maker and set roofs and close roads before its stages. The same dyke must support a track, a measured roof and a road following the slope. |
| 0863f | `blender/make_place.py:180,190,613`, `blender/ops_real_place.py:425` | Retain approved state, far data and near photo on one job. Save bounds, fresh stamp and roof count. Apply or clear the last photo and preserve credit. |
| 1015a `586a43343` | `blender/make_place.py:58,681`, `ops_real_place.py:512`, `web3d_around.py:88` in the same folder | Capture gardens with the approval. Keep falls inside the stamp passed to 1025, with separate keys for extras and object records. After success refresh the photo choice and clear the selected piece. Export both falls and extras. |
| 0906b `6680103fe` | `blender/make_place.py:411,627,694`, `core/place_fit.py:309,389` | Draw both extras and railway in the waiting scene. Include rail summary and track fingerprint with the earlier record. Report rail omissions plus actual extras notes, suppress the obsolete “bridges come later”. Compare all four of tracks, falls, extras and parts. |
| 0906b | `blender/ops_real_place.py:190,429,586`, `ui_real_place.py:88,114,218` | One source list for estimate, consent and fetch. Neither side alone requests both photos and tracks. Use the rail-aware make with coast level, far, near and approval arguments. Retain both ticks and both test options. |
| 0906b | `core/functions/scene.py:278`, `pccheck/lines/scene.py:3498`, `tools/ui_test_real_place.py:13,588` | Keep pieces, far and rails, both checks and both example sequences. Recount checks after combining, neither 34 nor 27 alone covers both. |
| 1021a `ab603d89d`, 1020a `fd4dd76d1`, b `17beecddf`, c `b5b4c9362`, d `a69f89dbd` | No further app conflicts. c and d each hit `tasks/1020-the-generated-world-made-really-well.md:147` | Append all three planner reports. A clean merge does not connect the planners or AI to the page. |

**Shared files** (same order). Settle TASKS by row as above. Remaining marker starts were d 889, 0906c 849, 0850b 889/908/1085/1137, 1025 905/966, j 907/1098, 0863f and 1015a each 905, 0906b 849/910, 1021a 905/956/1086, 1020a and c each 889/910/1096/1126, b 905. At guide 41 for 1015a then 0906b keep Dutch detail, editable pieces and railway sections. At `tests/place_server.py:61,104,260` keep both fake services, URLs and routes. At `tests/test_place_fetch.py:746,790,805` distinguish whole-country from border cases and keep both failure suites. At `tests/test_make_place.py:474` keep both grass and Dutch cases.

Under `tests/data/` combine `guide_questions.json:492` (Dutch and gardens) and `compat/fields.json:23361,9296` (photo, extras and rail fields). Regenerate references from the union. `tour_dump_0585d3.json` hits 300 hunks at 2778–10388 with 0850b and 307 at 2789–16510 with 0906b, including stop ids and indices. `functions_dump.json:8660,8704` needs far and rail. `pccheck_dump_0585d1.json:6817,6829,6838,8988,9657,10330,10470,11201` needs falls, far and rail lines plus their indices.
