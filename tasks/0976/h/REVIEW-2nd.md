# 0976h – Water, roads and real places (second AI, GPT-6, 29 Dec 2026)
**Verdict** – Follow-up needed. Branch checks on Linux, Blender 5.2.3.
- **0629e** – Check grades after adding the ground plane (M). In `road_interchange.py:493–514`, a diamond on gy=.02 reaches 7.00% on the side road at 114 m. A trumpet with up=9, gy=−.02 passes check() but its loop reaches 6.36% at 264 m (core settings). test_road_interchange.py:62 measures only Δh/Δs, omitting the tilt.
- **0629e + 0847d** – Keep both paths in the `roads.py` lane_offset conflict (S). On the 26.2 m motorway, lane 1 is −8 m. `lane_middle(26.2,4,1,'right')` gives −3.275 m. Drive uses that offset at road_way.py:182.
- **0838c + 0864a** – Adapt `vessel_work.py:613` when merging (S). Keeping 0838c’s bake with animation.py:2802 on 0864a leaves fps missing (extra ease argument). The other side drops key_streams.
- **0850a + 0862c** – Combine both cuts in `maker_water.py:190–198,441` (M). The conflict offers either the fall cut or moving water’s holes. Taking just one leaves the old surface across the other.
- **0863c** – Preserve later stamp edits (S). Call `make_place.sign` with a fixed credit and stamp note “Concept 12”, edit to “Concept 13”, sign again. Lines 779–793 put 12 back in the picture and restore 12 after credit removal.
- **0863c** – Bound the whole map or refuse polar squares (S). `place_store.Square.of(89.999,0,1000).box()` stops at 89.993804° N, excluding its own centre. Inherited corner sampling in real_place.py:149–154.
- **0898b + 0898c** – `git merge-tree --write-tree a48321052 076891601` conflicts at find_in.py:194. Keep FRSoilSettings, FRCarried and FRJets alongside FRFloating or search loses settings (S).
- Wash rebuild, crane rebuild, falls and moving water jumps passed. Local server saw map bounds and tile requests after consent. Cycles wet-band test matched at 80×80, one CPU sample, 0.75 s render. No live servers, full queued films or GPU.
