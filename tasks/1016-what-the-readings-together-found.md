# 1016 – What the five readings of 30 December found, that no open chat mends

**Started by:** lead, 30 Dec 2026, 14:4x · **How to work:** `tasks/SECOND-AI.md`, "Building". One branch a part.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | Lorries stand on the bridge they drive on | GPT-6.3 Astra · Medium | – |
| **b** | Two cranes, one load: each hook carries its own gear, a shared spreader counts once | GPT-6.3 Astra · High | 0999a on `main` |
| **c** | A company's sling table with two different units is refused | GPT-6.3 Astra · High | – |

# 1016a – Lorries stand on the bridge they drive on

**Branch:** `task/1016a-lorries-on-bridges` · **Area:** `blender/vehicle_sets.py`, `core/vehicles/many.py`, tests, `changes/1016a.md`. **Not:** `core/roads.py`, `road_decks.py`, `interchange_layout.py` (0629f, 0989), rails (0904g, 0905e2)

`tasks/1011/d/REVIEW-2nd.md`, finding 3; the lead checked the code: `start_at` always looks from the terrain's height, so vehicles put "Along a road" that runs over a bridge land on the ground or on the road below, up to 6.9 m too low.
1. The place on the road carries its road and the metres along it, and starts at that lane's own height. Only then the wheels look for the ground.
2. Not "the highest surface": a lorry on the lower road stays on the lower road. Both roads tried at the same point.
3. Look for the brothers: queue, parked in bays, at the quay, change a set again, pictures of a set saved before; a loop of an interchange over itself.

**Done when:** a test that failed before for the diamond of the review, both levels at one point; three interchange kinds, 200 vehicles by chance, every wheel within 2 cm of its own road · one `[full run]`, report below, "READY FOR THE LEAD: 1016a".

# 1016b – Two cranes, one load: each hook carries its own gear (when 0999a is on `main`)

**Branch:** `task/1016b-each-hook-its-own-gear` · **Area:** `blender/lifting_multi.py`, `lifting_multi_sets.py`, `lifting_multi_table.py`, `lifting_multi_gear.py`, `core/lifting_multi.py`, tests, `changes/1016b.md`

`tasks/1011/b/REVIEW-2nd.md`. **Corrected 30 Dec, 14:5x: the first text here said that this can only refuse a good lift. That was wrong. It can also pass a bad one.** Not repeated by the lead: repeat each first.
1. **A wrong green:** the weight of all slings is split evenly over the hooks. A heavy chain on one crane and a light wire on the other: the crane with the chain showed 99.66 % of its tandem limit, by hand it is 100.27 %. Each hook gets the gear that hangs on it; only what they really share is split.
2. **Too much:** a spreader that both cranes carry is counted in the shares and once more in the gear (0.4 t too much on each hook in the review's case).
3. **An old answer:** the starts of two cranes swapped keeps the old rope angles and says nothing. Both saved keys hold each crane's start.

**Done when:** each a test that failed before, worked out by hand in the test; unequal legs both ways round, right at a limit; two and three cranes, with and without a spreader, level and tilted; chart, line pull and tandem limit · one `[full run]`, report below, "READY FOR THE LEAD: 1016b".

# 1016c – A company's sling table with two different units is refused

**Branch:** `task/1016c-units-in-sling-tables` · **Area:** `core/sling_standard.py`, `core/lifting_library.py`, tests (`tests/test_sling_steel.py`), guide line, `changes/1016c.md`

The same review, "Contradictory units": a table whose `units` say `kg lb m` is read as kilograms or as pounds by the order of the words, without a notice. So a limit can become more than twice as high. Repeat it first.
1. Two different units of mass, or two of length, in one table: refused with one sentence that names both and says what to write. The same unit twice is fine.
2. Both orders, chain and wire; the picker, the import from a file and a table already in a project: that one keeps its place, its checks go grey and the sentence stands there.
3. Look for the brothers: crane charts, own lifting gear, shackles, any other table with a text for its units.

**Done when:** each a test that failed before · one `[full run]`, report below, "READY FOR THE LEAD: 1016c".

---

## Reports

### 1016b – Each hook carries its own gear

Built on `task/1016b-each-hook-its-own-gear` from `main` at `81467f07e`, with 0999a including 0982 at `6760b4199` merged first. Only this branch was pushed. Queue left to the lead.

Repeated all three findings before changing the calculations. Linux, Blender 5.2.3 as a Python module, two AT-100s at 50% of the played lift.

- The hook with the 40.50 kg chain changed from **99.66% green to 100.27% red** on either side. Its share was 2,039.65 kg plus the chain and the 1,000 kg block against 3,072 kg allowed. The 3.51 kg wire stays on the other hook. At the limit itself the check passes and one gram above it fails.
- With the 800 kg spreader each hook went from 3,815.4 to **3,415.4 kg**. Each carries 2,400 kg of beam and spreader, 15.4 kg of legs and its block. That gives 17.79% of the chart, 23.72% of the tandem limit and 282.91 kg line pull.
- Swapping starts with no direct holds used to leave both keys unchanged. Both now change, the drawing asks for Propose again and the refreshed checks flag both crossed ropes red. An incomplete assignment clears the old bars until repaired.

Each set item counts once. Gear shared by several hooks is divided equally among just those hooks. The hang solver distributes the spreader bodies. Direct holds use the assigned points and their own leg lengths. Propose includes the gear when comparing boom positions. Changing the point connections also changes the keys.

Local checks passed on Linux. 12 new tests, 154 in multi-crane core, independent and break tests, 33 in app, 0688, table, sets and plan sheets. The new tests cover two and three cranes, level and 5° tilted, with and without a spreader, including a third crane outside the shared pair. Hand calculations check chart, line pull and tandem use. The original cases failed with the full table. For speed the new tests sample 0%, 50% and 100% and skip weld detection. The existing table tests run unchanged. Local precheck passed.

One [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52805288587) for `9cf7fcb4d` passed on the first attempt. 163 jobs passed including the verdict, 8 skipped. No rerun.

No new sling strength checks. The user still checks sling and shackle ratings separately. Starts were swapped through the Blender data functions. No manual Windows session. The user instructions are in `changes/1016b.md` within the assigned area. No subagents.

Codex GPT-6. The brief requested GPT-6.3 Astra · High. The exact picker label and effort are unavailable here. High was appropriate given the false green and the need to verify the load paths independently.

### 1016c – Units in sling tables · second AI · 30 Dec 2026

**Branch** `task/1016c-units-in-sling-tables` · code `9a131b49d` · **first GitHub run red, superseded below**.
Codex (GPT-6). The brief's GPT-6.3 Astra · High was appropriate for a lifting limit and stored checks.
The session did not expose the exact model variant or effort setting.

- Repeated the review first. Swapping `kg lb m` to `lb kg m` changed the chain from 1.428816 to 3.15 t and the wire rope from 1.973127 to 4.35 t. Both passed without a warning.
- One reader now rejects conflicting mass or length units in either order, names both once and says to write only one. Repeats keep their scale. Tested file import, picker, gear window, plan list and a load already on the hook. Refresh clears the affected ratings and shows the reason on grey checks without rewriting the set or hang.
- A saved sling has the table's id, name and version, but no original unit text. Only a matching version in the available library can reveal a conflict. An absent folder or a different version leaves the saved values alone. After correcting the file, pick the size again to update the saved limit.
- Checked crane charts and supports, own gear, shackles, repeated CSV headers, wave columns and tilt tables. Separate tilt columns and individual cells may still state their own units where the reader converts each separately. Updated the guide and What's new.
- Linux locally, including Blender 5.2.3 as a module. The first regression run had 24 failures before the fix. Afterward 1,010 core, 126 app and 34 guide tests passed, including retries. The drag timing passed alone at 0.412 ms per step after 0.584 ms in the group. Used a writable test cache and served the guide over localhost because Chromium blocked local files. Precheck passed.
- One [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52774284899). 158 jobs passed. The Make a crane timer in r22 reached 1.52 s against 1.50 s. Linux suite 49 timed out at 19 min. All 44 tests in its six lifting and gear files passed locally in 252 s. GitHub refused the failed-jobs retry (HTTP 403) and the separate r22 retry. The lead can use **Re-run failed jobs** on that run. No second full run, queue or push to main.

### 1016c – Continuation, 31 Dec 2026

- Merged main at `30e585ce2` into the task branch in `eaebbad70`. The lift check keeps the current gear inputs, cable and landing checks from main. It also checks for conflicting units in the matching table of a hung load.
- Linux with Blender 5.2.3 as a module, 260 sling, library and lift path tests passed. Five focused cases passed separately, including four with new assertions on when to reuse a result and one for the sea chart after a chain size change. Precheck passed after committing the merge.
- One new full run requested by the lead after 1027, the second overall. See the [branch runs](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1016c-units-in-sling-tables) for the verdict. Queue and merge stay with the lead.
- Codex (GPT-6), exact variant and effort unavailable. The requested High effort fits the risk of showing an old lifting limit.
