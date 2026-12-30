# 1016 – What the five readings of 30 December found, that no open chat mends

**Started by:** lead, 30 Dec 2026, 14:4x · **How to work:** `tasks/SECOND-AI.md`, "Building". One branch a part.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | Lorries stand on the bridge they drive on | GPT-6.3 Astra · Medium | – |
| **b** | A spreader shared by two cranes counts once | GPT-6.3 Astra · High | 0999a on `main` |

# 1016a – Lorries stand on the bridge they drive on

**Branch:** `task/1016a-lorries-on-bridges` · **Area:** `blender/vehicle_sets.py`, `core/vehicles/many.py`, tests, `changes/1016a.md`. **Not:** `core/roads.py`, `road_decks.py`, `interchange_layout.py` (0629f, 0989), rails (0904g, 0905e2)

`tasks/1011/d/REVIEW-2nd.md`, finding 3; the lead checked the code: `start_at` always looks from the terrain's height, so vehicles put "Along a road" that runs over a bridge land on the ground or on the road below, up to 6.9 m too low.
1. The place on the road carries its road and the metres along it, and starts at that lane's own height. Only then the wheels look for the ground.
2. Not "the highest surface": a lorry on the lower road stays on the lower road. Both roads tried at the same point.
3. Look for the brothers: queue, parked in bays, at the quay, change a set again, pictures of a set saved before; a loop of an interchange over itself.

**Done when:** a test that failed before for the diamond of the review, both levels at one point; three interchange kinds, 200 vehicles by chance, every wheel within 2 cm of its own road · one `[full run]`, report below, "READY FOR THE LEAD: 1016a".

# 1016b – A spreader shared by two cranes counts once (when 0999a is on `main`)

**Branch:** `task/1016b-shared-spreader` · **Area:** `blender/lifting_multi.py`, `lifting_multi_sets.py`, `core/lifting_multi.py`, tests. `tasks/1011/b/REVIEW-2nd.md`: two cranes with one 800 kg spreader each show 0.4 t too much. **Too much, not too little: it can refuse a good lift, never pass a bad one.** Not repeated by the lead: repeat it first. After the mend no lift may show less than what hangs on the hook, worked out by hand in the test for two and three cranes, with and without a spreader, level and tilted.

---

## Reports

### 1016a – Lorries on bridges

- Each planned road place keeps the lane and metres to its front axle. The wheel search starts at that lane's height, including the slope across the lane. The two visits to a point on a loop use different distances. A queue that follows a lane uses its profile too. Free queues, bays and the quay keep their previous placement.
- No new saved fields. Existing pictures use the saved vehicle positions. **Shuffle** or change the set to place it again. Vehicles changed by hand stay put. The interchange's own through lanes and slips are still outside **Along a road** (1011d finding 6). The loop test uses a line that crosses itself.
- Blender 5.2.3 on Linux. Before the fix a truck on B stood at 0.005 m. With the review's road names and draw 5, checked both roads at (1051.75, −7.7103) by changing the saved set from B to A1 (2). Heights within 2 cm of 6.86125 m and 0.005 m respectively.
- 38 local tests passed. On Diamond, Trumpet and Cloverleaf crossings, 200 randomly selected trucks in Blender gave 1,062 wheel positions, worst difference 6.7 mm from the road including the 5 mm ribbon lift. The shorter repeatable test samples 200 positions with one truck layout, 800 wheel positions, worst 0.36 mm. Guide built.
- One [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52764737639) on d9c835f95 passed in 24.9 minutes. No queue or merge.
- Codex, GPT-6. The brief specified GPT-6.3 Astra · Medium. The exact picker label and effort were not visible in this session. Medium looks suitable for this change.
