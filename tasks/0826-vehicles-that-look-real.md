# 0826 – Vehicles that look real, of every kind (0826 study and proof, then 0826a – …)

**PICKED by the owner, 23 Dec 2026: all ★ → 0836b – h.**

**Who:** worker · **Model:** Opus · effort High (new shapes; the way chosen here decides the look of all that follow) · **Status:** done – findings (22 Dec) · **Branch:** `claude/jolly-rubin-2yy3wf`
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

**Done – findings, 22 Dec 2026.** Pick page `tasks/0826_page/index.html` (https://claude.ai/artifact/Ak9zSSiywy2aebFtKxZivx), seven choices. References and method `tasks/0826/REFERENCES.md`, vehicle list and hinge table `tasks/0826/VEHICLES.md`. Prototype on branch `claude/jolly-rubin-2yy3wf`, `tasks/0826/proto/` (never merged). Everything measured on the 4-core web machine, Cycles on the processor. Nothing in the app changed, no app tests run.

**Answer:** make them ourselves, shaped in code (way A). One truck cab carries the whole range. First twelve: port and factory.

### Can this session see pictures? Yes
Photos and drawings inside PDFs, and its own renders, all in Claude Code on the web. Ten hosts for makers' sheets and model shops were added to the owner's environment with his OK. Wikimedia refused downloads (too many requests), so it was left alone.

### The three ways

| | A · shaped in code | B · CAD surfaces | C · from others |
| --- | --- | --- | --- |
| Triangles, van / truck | 59,215 / 59,060 | 226,252 / 179,774 | 3,624 / 946 |
| Made in | 4.9 / 3.5 s | 101 / 23 s | – |
| Render at 5 m (1280×720), van / truck | 23 / 26 s | 24 / 28 s | 22 / 19 s |
| Render at 150 m | 1 s | 1 s | 1 s |
| Work in this session | about 1 h for both vehicles and the kit, corrections included | about 25 min more, on A's finished shape | 10 min |
| Owner | Fresing | Fresing | the maker, licence per model |
| Weak point | references take the time | breaks when the shape changes: the corrected van needed new tables by hand, 314 of 413 edge roundings failed, the screen's black edge runs over the pillar | see below |

How A works: one smooth closed body from a cage of few points; doors, glass, lamps and seams are cut out of it with outlines, as a press shop does; each edge rolls into its gap. So a new cab is the same cage with other numbers.

**Way C, licences read at the source** (22 Dec; not legal advice):

| Source | May it ship inside a sold app? | In a customer's film? |
| --- | --- | --- |
| TurboSquid ([licence FAQ](https://www.turbosquid.com/help/en/articles/9937423-royalty-free-license-faq)) | **No:** the app may not import any open 3D format or export any 3D model | yes |
| CGTrader ([terms 21A](https://www.cgtrader.com/pages/terms-and-conditions)) | only if the user cannot get the model out | yes; "editorial" models no |
| Fab, Standard licence | inside a project, not by itself | yes |
| Sketchfab | per model; most vans and trucks are real makes, download needs a login | with credit |
| BlenderKit | Royalty Free: not as an asset pack; CC0: yes | yes |
| Kenney, Quaternius | yes (CC0) – toys | yes |
| Khronos sample truck | CC BY 4.0 with credit, but its logo is a trademark | without the logo |
| 3dmodels.org | not read: the site refuses programs | – |

Tried: the Khronos truck (its logo painted out for our picture) and Kenney's pickup. No model of others is in the repository. **The owner on the red pickup: "looks like a basic toy".** It does; no better free truck with a clear licence was found.

### What makes it look real
Each thing left out once, at 5 m; how many of the vehicle's pixels change visibly:

| Left out | Van | Tractor | Triangles saved, van / tractor |
| --- | --- | --- | --- |
| Rounded body shape | 45 % | 28 % | – |
| Clear coat | 7 % | 30 % | 0 |
| Interior and its shadow | 9 % | 11 % | 3,000 / 2,300 |
| Dirt and wear | 10 % | 6 % | 0 |
| Dark edge of the glass | 5 % | 4 % | – |
| Panel gaps | 4 % | 4 % | 8,400 / – |
| Mirrors | 2 % | 4 % | 1,600 / 2,700 |
| Lamps with reflector and lens | 3 % | 3 % | 4,300 / 3,800 |
| Number plate | 1 % | 0.5 % | 2,100 / 1,800 |
| Tyre shape | 1 % | 1 % | 7,100 / 8,300 |
| Underside | 0.4 % | 0.4 % | 2,300 / 2,300 |

At 20 m the numbers are the same within 1 point, the body shape within 2. Area is not everything: lamps are small, but the eye goes there. **Cheapest gain: paint and dirt, no triangles at all.** Most triangles for little: tyre tread; 0836b can thin it. (Triangle savings were measured before the last shape correction.)

### Three levels

| Level | Limit | Van / tractor | 1 · 50 · 500 vehicles, 960×540 | Memory at 500 |
| --- | --- | --- | --- | --- |
| Near, 5 m | 60,000 | 59,215 / 59,060 | 5.6 · 8.8 · 9.4 s | 887 MB |
| Light, 20 m | 6,000 | 5,869 / 5,799 | 6.7 · 9.4 · 9.8 s | 715 MB |
| Far, 150 m | 300 | 290 / 290 | 5.6 · 7.6 · 7.0 s | 630 MB |

500 vehicles share their shapes: placed in under 0.7 s. Each really different vehicle costs its own memory.

### References and what they changed
The way of `FROM-PICTURES.md` was followed. Scale from the wheelbase gave the overall length within 0.22 % (Crafter) and 0.08 % (Volvo). A camera was fitted to three photos; check points that did not set it were 29 – 38 mm off in the middle, 68 at most. **It found what the square views hid:** the van 30 mm too broad a side at the top, the cab's front corners rounded off by up to 170 mm. Both corrected before the final pictures.

- Main sizes within 2 %, except the sleeper cab's height (−2.4 %).
- Outline within 30 mm: van roof, screen, bonnet and width yes. **Not yet:** the tractor's roof front edge (109 mm), its rear edge (61), its nose at three heights (39 – 47), the van's bumper below 0.55 m (114) and at 1.2 m (49).
- **Short of the brief:** three square-on pictures per vehicle exist only for the tractor. The van has full drawings of one real van and the sizes of three more.
- **Badge: the owner's Fr mark** (his wish while this ran), raised, on both grilles and the van's rear door, from the outlines in `site/brand/fresing-render/`. Plate, grille and lamps are invented. Whether a stranger sees a maker in them was judged only by this session; the pick page asks the owner.

### One cab family: yes
Distribution, day, sleeper and high roof, as tractor and as rigid truck with a box: five trucks from one cage and four rows of numbers, 58,822 – 59,060 triangles each. A building-site cab (higher, steel bumper) and a crew cab were not tried.

### Variants
Paint, dirt, load, open doors, light bar, company colour and lettering all on one van. The lettering is placed by hand in the prototype, not read from the brand kit. Lamps are a stand-in with the kinds and states of `LAMPS-API.md`; 0836a's lamps replace it.

### For the build tasks (0836)

| Order | Task | Takes from here | Own files |
| --- | --- | --- | --- |
| 1 | 0836b kit | `kit.py` (cage → body → cut), `wheels.py`, `common.py` (seats, steering wheel, mirrors), `looks.py` (paint, dirt), `far.py`, `lamps.py`'s names; the van and the tractor as first two | `core/vehicles/kit.py`, `spec.py`, `paint.py` |
| 2, side by side | 0836c trucks | `truck.py` `CABS`, `box_body` | `trucks.py`, `truck_bodies.py` |
| | 0836d trailers | wheels, box body | `trailers.py` |
| | 0836e vans, cars | `van.py`; start with drawings of a second and third van; a car body is the hardest cage | `vans.py`, `cars.py` |
| | 0836f machines | wheels, glass, lamps. **Split:** f1 forklift 3 t and 16 t, reach stacker, terminal tractor · f2 self-propelled trailer, telehandler, aerial platform, wheel loader, excavator | `site_port.py`, `site_work.py` |
| 3 | 0836g, h | as briefed | |

- **Do in every task:** reference sheet first, `scale.py`, `camera_fit.py` and `outline.py` before the first good picture.
- **Crane trucks (0807b, d)** can take the cab (cut to the crane's cab height), wheels with tread, glass with its black edge, lamps, mirrors and steps once 0836b is on `main`. Their frames and crane parts stay their own. Today's cabs need not wait.
- **0598:** axles, steering line and door hinges are in `VEHICLES.md`; every wheel and door is a part of its own.

### Model and effort
Opus · High. Right for the kit, the two bodies and the photo fit; Medium would do for trailers. No subagents.
**GitHub runs:** none (only `[skip ci]` pushes).
