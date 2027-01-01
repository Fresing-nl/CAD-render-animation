# 1028 – Things for streets and for the land

**Started by:** lead, 30 Dec 2026: 1020b, c and d place only what the app has; what it does not have stands on their "wanted" lists. The owner the same evening on houses: "going for very realistic look".
**Goes on from:** 1015c (`tasks/1015/THINGS-API.md` on `claude/lucid-planck-w4062d`: how a thing is asked for and drawn, its levels and limits), 1015d (yards and quays, the same way in a folder of its own).

| Part | What | Folder |
| --- | --- | --- |
| **a** | Streets: what 1020b wants | `fresing_render/core/street_things/` |
| **b** | Land: what 1020c wants | `fresing_render/core/land_things/` |

**The same for both**
**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1028a-street-things`, `task/1028b-land-things`, from 1015c's branch · **Area:** your folder, its name in `FOLDERS` (one line in `core/garden_things/__init__.py`), looks only where none of 1015c's fits, tests, `tasks/1028/<part>-THINGS.md` (the table, for 1020b / c and 1015e). Not: any place maker, any button. The lead queues it after 1015c and his OK
1. **Look first:** 20 photos opened, makers' sheets for sizes, links only, 40 rows with pieces in mm (`tasks/1028/REF-<part>.md`, early to `main`, `[skip ci]`).
2. **Draw every thing at its three levels** within 1015c's limits. Close-up holds at 1 m: thickness, screws, seams, edges, cloth and rope that hang, dirt where it comes by itself. At least three kinds of each that differ in shape, not only in colour; by country where 1020d's table says so (`tasks/1020/REGION-API.md`).
3. Signs, maps, posters and plates: invented words and names, no real company, no real place, no copy of a designer's piece.
4. It works: a hinge where it opens, a foundation, feet or bolts; what must stay free before it (`free`); what it stands on (`on`).
5. **Pictures** in `tasks/1028_page/<part>/`, 1600 wide: each thing at 1 m and 4 m, one scene of 15 together, new beside old, sun and overcast, a link to a photo below each. An agent that did not draw them compares; what it names is mended first.
6. Tests, one `[full run]`, report below, "READY FOR THE LEAD: 1028<part>".

# 1028a – Streets

Benches (six), bus and tram stops with shelter, flag, timetable case and bin, bicycle stands and racks, street name plates, speed, parking and direction signs with posts and back plates, traffic lights with their boxes, lamp posts by region (town, road, old, path) with door, cable and lamp head, parking meters and pay posts, bollards (eight), guard rails, tree guards and grates, posters and boards, letter boxes, electricity and telephone cabinets, hydrants, charging posts with their cable, drains, gullies and covers with their frames, kerb stones that are lowered, road works (barriers, cones, lamps, plates, sand bags, a small hut), containers for glass, paper and clothes, underground containers, bins on collection day, a kiosk, a market stall with its cloth, scooters and bicycles that stand and lie, a skip.

# 1028b – Land

Drinking trough, feeders, salt lick, electric fence with its unit and insulators, field gates (six) and stiles, bales round, square and wrapped, silage heap with its cover and tyres, clamps, water tank, irrigation reel and pipes, beehives, scarecrow, hay rack, log piles, hunting stand, wayside signs and benches, picnic tables, playground (swings, slide, climbing frame, seesaw, sand pit, spring horses) with its safe floor, goals large and small with nets, basketball, tennis and volleyball nets, floodlights, dug-outs, small stand, allotment sheds, greenhouses, bean poles, compost, headstones of many ages (no names), a chapel's bench and pump, vineyard rows with posts, wires and trained vines, orchard trees on wires, hop poles, and **crops as plants**: maize, wheat, rape, potatoes, beet, sunflowers, grass before the cut, each young, high and as stubble, for thousands at far.

---

## Reports

### 1028a · Streets · 30 Dec 2026

Built on `task/1028a-street-things` from 1015c at `6a6d0c7df`. [Placement table](1028/a-THINGS.md) · [Pictures](1028_page/a/index.html) · [44 photo and dimension notes on main](https://github.com/Fresing-nl/CAD-render-animation/blob/main/tasks/1028/REF-a.md).

- 44 street ids, three levels, at least three shapes each, seven benches and eight bollards. Country choices use the 16 profiles and fallback. Reused the garden looks, bicycle and bin parts. One registration line. The garden inventory test now checks its own folder. No placement or app changes.
- 49 paired views at 1 m and 4 m and the same 15 pieces in sun and under cloud. The independent `visual_check` agent compared pictures with the photos. Fixed supports and pivots, lettering and displays, the flag at the roof, barrier rails, the bag tie, skip ribs, crate supports and the cycle stand approach. The agent changed no files.
- 281 local tests passed across the street, garden and Blender suites. The final rerun included all 51 street tests. Checked 1,258 combinations of choices at three levels with form zero, plus all fallen forms. All fit the triangle limits. The default models passed the checks for overlapping faces and size at distance. Precheck and Ruff passed.
- One [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52838937876) at `8b9a011a0` failed in Linux suites 41 and 62 (72.9 min, 160 jobs passed, eight skipped, two failed suites and the failed verdict). The colour inventory included two street files. In `2e471355f` I changed their split material strings to complete 1015c look names. The 36 before/after meshes, normals, triangles, material indices and names matched. Verified locally after the single run.
- **Open on 1015c.** Ran `tests/test_colour_inventory.py` and the key check in `tests/test_compat_fields.py` on an archive of `6a6d0c7df` and on the corrected branch. Identical failures apart from elapsed time. The inventory lacks seven garden files (base, bikes, buildings, children, living, mess, work). The compatibility list lacks `fr_g_c`, `fr_g_w`, `fr_garden`, `fr_garden_level`, `fr_garden_shape` and `fr_gardens`. Please resolve these with 1015c before queueing. No street entries remain in either failure.
- Dimensions include estimates. I checked the scanned maker sheets after drawing and could not reopen the modern product pages. Regional signs are visual approximations. The lead handles approval and queueing. When joining branches, retain the other folder registrations and reports.
- Brief setting **GPT-6.3 Astra · High**. Codex exposed the GPT-6 family only, so I cannot confirm the exact picker label or effort. High was appropriate for the geometry and picture checks.

### 1028b – Design

Use 1015c's registry, metres and front at −y. Separate stock, harvest, rural, play, sports and plant families.
Use named styles, reserve access in Info and share shapes by number modulo the plant forms.
Reuse garden parts where the construction is the same. Keep a square metre as the crop unit.
The independent picture check reads the gallery against REF-b, with no writes to the branch.

### 1028b – Land, handover recorded in 1031c

The fetched branch ended at `b38c2675e` with the design above. This handover records what the integration could verify.
The [53 entries](1028/b-THINGS.md) cover field and vineyard equipment, playgrounds, sports, garden plots and seven seasonal crops.
[Gallery](1028_page/b/README.md) · [reference notes](1028/REF-b.md).
The house compatibility example keeps a field gate and two patches of stubble. The crane example still has both garden and yard objects.
In 1031c all 57 land tests passed, including sizes and triangle limits, gate access, crop instances and reuse. Eight shared inventory and layout checks passed too.
