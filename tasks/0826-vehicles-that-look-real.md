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

## Added by the owner, 22 Dec 2026, evening (read this also when you have already started)

His words, shortened: use the internet and real trucks as reference to draw from: pictures, 2D drawings, specifications. The usual European cabs with their wide range of set-ups (cranes, box bodies and so on), a range of trailers for trucks and for cars, vans, SUVs. Headlights and the other lights work, worklights too. Colours, paint schemes and configurations. Placed at random, chosen when placing, or changed afterwards. Ships and boats the same (0837).

He made a whole ship this way in another chat today and calls it a great success. So:

1. **Reference first, then the shape.** Per vehicle: at least three real ones of that class, side, front, rear and top drawing or a square-on photo, the maker's body-builder sheet for the sizes. Write `tasks/0826/REFERENCES.md`: links, date read, a table of measured sizes (length, width, height, wheelbase, overhangs, screen angle, sill and lamp heights, wheel Ø, gaps) and what makes the class recognisable, in words. Lay your outline over the drawing on your own machine and give the largest difference. The aim: within 2 % on the main sizes, 30 mm on the outline.
2. **What comes from a real one, and what does not.** Sizes, proportions, layout, where lamps, steps, tanks and seams sit: yes. A maker's badge, name, grille pattern, lamp signature or model name: no. Each of our vehicles is a mix of its class, and a stranger must not be able to name the maker. No reference picture or drawing goes into a repository.
3. **Can this session see pictures?** Try in the first ten minutes: one photo, one PDF drawing. Write in the report what worked, because it decides where the build tasks run. If you can only read text: go on with the tables, and put the line "WAITING FOR YOU: this session cannot look at pictures" at the end of your next message; the lead then has the reference sheets made in a project chat.
4. **The van and the tractor you already have:** hold them against the references and correct them before the final pictures.
5. **Prove set-ups on the tractor's cab:** one cab, three widths or heights (day, sleeper, high roof), as a tractor and as a rigid truck with a box body. That shows whether one cab family carries the range.
6. **Lamps:** show the van at dusk with its lamps on. The lamp kit itself is 0836a, which runs beside you: use its note `tasks/0836/LAMPS-API.md` if it is there, and name your lamps as it does.
7. **The pick page also asks:** which set-ups first (list of 0836), which paint schemes, and how placing works (choose · random · change later).

8. **Read `tasks/0826/FROM-PICTURES.md`** (22 Dec, late): how the owner's ship was made from public drawings and pictures, how exact it was and what went wrong. Scale from the wheelbase, check on the length; fit a camera to each photo.

## Done when

- [ ] the two vehicles in the best way, 2560 px, from 5 m on the quay and on a road, beside a photo-like reference described in words
- [ ] each way: hours per vehicle, triangles, render time, who owns it
- [ ] the rows for the build tasks: a kit first (lamps, glass, wheels, seams, paint), then sets that run side by side, one owner per file; what the crane trucks (0807b, d) can take from the kit
- [ ] report below; `tasks/`-only pushes, `[skip ci]`; no version, no `[full run]`

---

## Report (filled in by the chat that did the task)

_Not started._
