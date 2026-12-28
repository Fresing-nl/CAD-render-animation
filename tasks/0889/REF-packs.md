# Power packs of modular transporters: which real ones there are (26 Dec 2026)

**Why:** the owner's OK on 0889a's pictures came with: "in real life tho there are probably different types of powerpacks and different sizes for the different sizes of the transporter. this should be looked into".
Findings and a proposal; nothing is built. Adds to `REF-heavy.md`, "Power packs". **O** = read at the maker's page, **S** = from a search's summary only (page not opened), **E** = our estimate.

## What the app has now (0889a)

Two packs, `big` 4.73 m and `small` 3.23 m, both one diesel box 2.34 m wide, offered for all five kinds of module. On the two 3 m wide kinds the pack is 0.66 m narrower than the bed.
Its height already follows the bed: 1.10 m, less on the low kind.

## The real ones

| Pack | For beds | Power | L x W x H (mm) | Weight | Drives | Src |
| --- | --- | --- | --- | --- | --- | --- |
| [Scheuerle Z180](https://www.tii-group.com/tii-scheuerle/our-solutions/spmt/scheuerle-spmt), diesel | 2.43 m | 180 kW | 3,230 x 2,340 x 1,100 | – | [16 – 40 pendulum axles](https://www.tii-group.com/tii/press/detail/scheuerle-further-develops-power-pack-units-z180-and-z390) (two a line: 8 – 20 lines) | O |
| Scheuerle Z390, diesel | 2.43 m | 390 kW | 4,730 x 2,340 x 1,100 | about 8 t (S) | 26 – 80 pendulum axles (13 – 40 lines) | O |
| [Scheuerle ePPU](https://www.tii-group.com/tii-scheuerle/our-solutions/spmt/scheuerle-spmt-electric-drive), battery 320 kWh | 2.43 m | 390 kW | **the same box as the Z390** | "same weight range" as the diesel | up to 26 driven axles or 40 lines | O |
| Older Scheuerle Z350 | 2.43 m | 350 kW (E, from its name) | 4,200 x 2,310 x 1,100 | 7.2 t | 40 lines | S |
| [Cometto for ModulMAX SP-E](https://www.cometto.com/stock-vehicles/powerpackunit/46587/) | **3 m, low** | 186 kW | **4,000 x 2,990 x 900** | 6.0 t | – | O |
| Cometto, the larger one for the same modules | 3 m, low | 372 kW | not found | – | up to 48 lines | S |
| [Cometto hybrid](https://www.cometto.com/md/technology/high-performance-power-pack-unit/) | 2.43 m or 3 m | 186 kW diesel + 100 kW electric (S) | not found | – | – | O that it exists |
| [Goldhofer](https://www.goldhofer.com/en/heavyduty-modules/self-propelled-pst-sl-e) 155 and 207 kW | **2,400 wide** | 155, 207 kW | length not given | – | – | O |
| Goldhofer 360 kW | **2,400 or 3,000 wide** | 360 kW | length not given | – | – | O |
| Goldhofer 390 kW | **3,000 wide** | 390 kW | length not given | – | – | O |
| [Goldhofer E-PowerPack](https://www.goldhofer.com/en/press/current-news/european-premiere-in-heavy-haulage-goldhofer-e-powerpack-moves-gas-turbine-through-berlin) | – | about 340 hp, battery | not given | – | – | O |
| Mammoet electric, 194 kWh | 2.43 m | 350 kW | within the diesel pack's box | – | – | S |
| [Kamag PowerHoss](https://www.tii-group.com/tii-kamag/our-solutions/kamag-spmt-powerhoss): engine **inside** a module of 2, 4 or 6 axles, below the bed | 2.4 – 3 m | – | no separate pack | – | itself, coupled up to 1,320 t | O |

## What follows

1. **He is right.** Packs come in the bed's two widths (2.4 and 3 m), each small and large, and low ones for the low bed.
2. **Three drives:** diesel, hybrid, battery. The battery one has the same box; no exhaust and no tank, a charging socket (CCS up to 300 kW, or 44 kW from the mains).
3. **Small transporters** may have the engine built in: no pack at the end.

## Proposal (for the lead: a small follow-up after 0889a is on `main`)

- `PACKS` gets the bed's width as a third thing: a pack follows the module's kind by itself. 2.43 m kinds: as today. 3 m kinds: small 4.00 x 2.99 x 0.90 m, 6.0 t (O); large 2.99 m wide, length about 5.5 m, about 9 t (**E**, no source found).
- New choice "Drive": diesel · hybrid · battery. Battery: no exhaust, no fuel tank; battery covers, charging socket, its own screen.
- New choice "none, the engine is inside" for 2 – 6 lines, with a grille between the wheels.
- "Proposed by itself": small up to 12 lines, large to 25 as now; that is on the safe side of the makers' 20 and 40.
- Touches `spmt_frame.py`, `heavy_parts/packs.py`, the weights and the golden numbers of the wide kinds; saved transporters with a wide bed would look different, so do it before 0889a's looks are in many projects.
- Not found, ask again when a sheet turns up: length of the large 3 m pack, lengths of all Goldhofer packs, packs of half width side by side.
