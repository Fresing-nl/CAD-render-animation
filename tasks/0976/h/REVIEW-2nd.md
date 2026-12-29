# 0976h – Water, roads and real places (second AI, GPT-6, 29 Dec 2026)
**Verdict** – Follow-up needed.
- **0863c** – A 1 km map at 89.999° N, 0° excludes its own centre. `place_store.Square.of(89.999,0,1000).box()` stops at 89.993804° N. `real_place.py:149–154` takes only corners. Even 89.99° misses the point 400 m north. Inherited error. Bound the full area or refuse polar squares (S).
- **0898b + 0898c** – `git merge-tree --write-tree a48321052 076891601` conflicts at `blender/find_in.py:194`. Taking either side drops settings from search. Keep FRSoilSettings, FRCarried and FRJets alongside FRFloating (S).
