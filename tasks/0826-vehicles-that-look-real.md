# 0826 – Vehicles that look real, of every kind (0826 study and proof, then 0826a – …)

**Who:** worker · **Model:** Opus · effort High (new shapes; the way chosen here decides the look of all that follow) · **Status:** running (22 Dec) · **Branch:** `claude/jolly-rubin-2yy3wf`
**Started by:** owner, 22 Dec 2026: "vehicle models for backgrounds should be modeled to be realistic. and all kinds of vehicles."
**Area:** `tasks/0826/`, `tasks/0826_page/`; a prototype on the session's branch, never merged
**Not:** driving, steering, paths (study 0598, waits for the owner's picks) · the cranes (0807) · parts to resize (0827)

## Goal

A quay, yard, road or building site gets vehicles that hold up in a picture from 5 m, and look right from far away by the hundred.

## Today

- The app has **no vehicle** as a prop. Its props are a person, container, pallet, barrier, IBC, gas rack, tool trolley.
- The trucks under the new cranes (0807b, d: `tasks/0807/b/four_fronts.jpg`, `tasks/0807/d/cab_KB-50.jpg` on their branches) are built from flat plates and round edges. They read as a truck, but not as a real one: flat faces, white squares as lamps, no curved glass, no seams that catch light. **That way is not enough for a car or a van.**
- 0815 puts simple vehicles on the quay ("Things around").

## Do

1. **List what is needed, by place** (quay and port, factory yard, road, building site, farm, airport, at sea is 0597): cars, vans, pickups, trucks and trailers, tankers, buses, forklifts, telehandlers, reach stackers, straddle carriers, terminal tractors, self-propelled trailers, excavators, loaders, dumpers, bulldozers, rollers, tractors, trains, bicycles, emergency vehicles. Rank them for the owner's work (offshore, port, factory); say which 12 come first.
2. **Try three ways on the same two vehicles, a delivery van and a truck tractor,** same light, 5 m, 20 m and 150 m:
   - **A** curved panels as smooth subdivision cages written in code (few points, crease edges, seams cut in);
   - **B** CAD surfaces with OpenCascade (as 0807, but with lofted and curved panels, filleted edges);
   - **C** finished models from others: which sources allow shipping inside a sold product and in a customer's film, **read at the source**, per model. One example each, never committed when its licence is not clear.
3. **What makes it look real,** measured by leaving each out once: body curve, panel gaps, curved glass with a dark edge, lamps with reflector and lens, tyre shape, paint with clear coat, dirt and wear, interior shadow, number plate, mirrors, underside.
4. **Three levels** in one model: near (≤ 60,000 triangles), light (≤ 6,000), far (≤ 300) for hundreds on a road. Times for 1, 50 and 500.
5. **Variants from one model:** paint, dirt, load, doors open, light bar, company colour and logo from the brand kit. No real maker's shape, grille, badge or name: invented, and checked side by side with the usual ones.
6. Wheels, axles and hinges as separate parts at the right places, so 0598 can drive them later without a new model.
7. **Pick page** in the owner's form: the three ways beside each other, full size; the 12 vehicles; where they show in the app (Add prop, Things around, roads, the Assets window); each choice with a ★.

## Done when

- [ ] the two vehicles in the best way, 2560 px, from 5 m on the quay and on a road, beside a photo-like reference described in words
- [ ] each way: hours per vehicle, triangles, render time, who owns it
- [ ] the rows for the build tasks: a kit first (lamps, glass, wheels, seams, paint), then sets that run side by side, one owner per file; what the crane trucks (0807b, d) can take from the kit
- [ ] report below; `tasks/`-only pushes, `[skip ci]`; no version, no `[full run]`

---

## Report (filled in by the chat that did the task)

_Not started._
