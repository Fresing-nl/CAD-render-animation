# 1026p – The sea makes room

**Keep the sea out of the air inside a hull first.** A wave beside the ship will still leave water in the boat. Keep a second, independent record of which openings water has passed through and how far it has travelled. A moon pool needs the opposite treatment from a hold.

Reading of main `b45f854f6` and 0890f `claude/practical-allen-ll88c4` at `e5ac8e806`. Findings from source. All sketches are generic sections, with `~` for water and `!` for sea in air that should be dry. No tests or renders.

## Where the water first goes wrong

```text
Open boat, rim above water         Lowering a deck, walls still clear
   |       |                           |             |
~~~|!!!!!!!|~~~                     ~~~|!!!!!!!!!!!!!|~~~
    \_____/                            |_____________|
```

Look down into the boat, or lower a level deck just below still water with the ends closed. In `fresing_render/blender/surroundings.py:3914–4003`, the outline feeds the bow, wake and foam. The mesh gets horizon, waves in Detailed and shore. There is no inside boundary in that path. The cut behind the stern (4008–4014) is a viewing box. A crest can show up in the middle before any edge is wet.

0890f's `tasks/0890/MOVES-API.md` explicitly leaves the submerged deck to this sea. In `core/ship_moves.py:144–166` the **mean** of four corner heights drives one returning sheet. The minimum is returned separately. Start level, lower only, and the extra height stays zero. In `blender/ship_water.py:344–376` the film and falls get keys, with one lift for the whole film. Neither removes the sea. The visible water on the way down therefore needs a cut even if the sheet on the way up looks right.

**Handoff.** The 0890f round 2 brief already assigns that ship's front, runoff and local disturbance to its worker. Ask for the edge and wet area at each time. Use those in 1026a instead of drawing a second flood on top.

## 1 · Fifteen views to set up

Use still water first, then a passing crest. Left is today's ordinary sea, right is what to look for. `#` means solid, `.` dry air, `*` froth or drops, arrows movement. A line through solid steel is usually hidden by the steel. A line through air can be seen. “Still” below means no response **to this object**. Wind waves, existing wake and shore motion can still play.

Paths below start in `fresing_render/`. Main has two different routes.

- **Sea alone** is the surface above. Motion of a floating thing is worked out from the sea. `core/floaters.py` and `blender/float_wet.py:1–18` do not send its displaced volume back. The ring is foam.
- **Patch** means “Moves the water” with the part included in a window, in a river or on a terrain with sea. `blender/wading.py:109–155,166–209` and `core/wading.py:175–186,322–340` already add a height difference to the sea. `core/moving_water_things.py:552–650` counts submerged columns, including air in a hold until it fills. Yet `core/moving_water.py:820–846` extends the visible surface under obstructions from neighbours. Counting air for flow does not keep a visible cabin dry.

### 1–3 · Look straight down, then from inside

```text
1  Open boat         ~|!!!!|~        ~|....|~
                       \__/            \__/
2  Deep hold          _|  |_          _|  |_
                     ~|!!!!|~        ~|....|~
                      |____|          |____|
3  Empty cargo        |____| floor    |....|
                     ~|~~~~|~        ~|....|~
                      |____| bottom   |____| floor
```

1. **Open boat.** Put the sole below sea level and keep the gunwale high. Sea shows between the seats. No inward rush or outward push. A patch can divert flow already. The new harbour hull option below can also hide the middle.
2. **Hold below the waterline.** Give the box a bottom and a high hatch. Look inside with the lid on, then off. The sea plane is there in both poses even if the lid hides it. Opening above water admits air. There should be no level change until a connected route gets wet. Inland ships already disguise this by keeping the drawn floor at least 12 cm above nominal water (`core/boats/ship_parts/inland_hold.py:43–56,126–138`).
3. **Cargo ship, Hatches open, In the holds → Nothing.** Here a calm view can look dry for the wrong reason. `core/boats/ship_parts/cargo_hatches.py:45–46,94–105,185–187,229–231` raises the floor, shortens walls and limits the opening. Depth 12 m and draught 8 m give water at −4 m relative to deck and floor at −3.85 m. The cargo calculation uses −10.54 m (`core/boats/ship_goods.py:83`). A crest over 15 cm relative to this hull can still show. No independent fill or drain. Restore the visual depth only with the cut, including the walls, hatch opening and ladder.

### 4–6 · Keep the camera just above the floor

```text
4  Shut gate       ~~~||!!!!!|      ~~~||.....|  pumped out
                      ||_____|         ||_____|
5  Side walls       ~|!!!!!!!|~      ~|.......|~  before spill
                     |_______|        |_______|
6  Stern low       ~~~~~!!/          ~~>*.../
                      ___/             ___/       bow high
```

4. **Dock.** Close a model gate across an otherwise wet cut. The ordinary surface continues inside, even with waves. Terrain can already isolate a hollow (`core/wading.py:344–349`, `blender/shore.py:347–366`). A movable plate does not set a stored basin level. A shut wet dock must **keep** its water. Only a dry start or pumping justifies the right picture. Thin ticked walls can leak in a patch.
5. **Sinking deck with side walls.** Lower between deck height and wall top. The open sea takes every low spot immediately. With closed ends there should be none. With open ends admit water there first. Once both wall tops spill, look for `|~>*...*<~|` and then one collision line. See the 0890f trace above.
6. **Stern first.** Trim until the stern sill alone is under. Intersection with the sloping deck can look like advance, but even a sealed sill gives it. Stop lowering. The intersection stops in flat water. A real tongue keeps moving uphill until it loses head, divides round blocks and leaves the bow dry if high enough.

### 7–9 · Follow the connection below

```text
7  Moon pool      ~|!!|~~|!!|~      ~|..|~~|..|~
                   |__|  |__|        |__|  |__|
8  Caisson         |     |           |     |
                  ~|!!!!!|~         ~|.....|~  sealed base
                   |_____|           |_____|
9  Pile           ~~~##~~~         ~^##~v~~   flow →
                     ##              ##
```

7. **Moon pool.** A clear shaft through the bottom has water today, correctly. Surrounding dry compartments can show the same waves. Keep the centre wet even inside a closed outer outline. The existing surface has no independent shaft oscillation. The generic patch leaves a clear bore open. A small hole can disappear in the harbour approximation below.
8. **Caisson.** Compare a closed shoe to an open foot clear of the bed. The ordinary sea crosses both. Only the vented open one should equalise from below. Seating it can trap water. `moving_water_things.py:200–240,594–595,650` can obstruct flow across a standing bore without emptying it. Air compression and pumps are separate choices.
9. **Pile.** A solid pile hides the intersection. No interior to empty, no reflected hump from the ordinary mesh. Tow through a current or impose flow in a patch and get a cushion, side jets and alternating eddies. A thin deep pile can deliberately have no foam in 0864a (`core/water_edge.py:33–34,142–144`).

### 10–12 · Watch just after crossing

```text
10 Pontoon ↓       [####]             [####]
                 ~~~####~~~         ~^*####*^~
11 Car →           _/[]\_             _/[]\_   *
                 ~~O~~~~O~~~        ~~O~~~~O^*~~
12 Load ↑          [####]             [####]
                                       *  *
                 ~~~~~~~~~~         ~~>\_/<~~
```

10. **Pontoon set down fast.** Key a flat box down, then stop. Sea alone gives the same level as for slow placement, apart from ambient motion. The foam of a floater cannot travel away as a height pulse. A patch can push water and make spray. Look for an outgoing crest, then recovery where water can close in, never a cavity inside a still solid box.
11. **Car entering water.** Follow the bumper into a ford. Without a patch no bow rise. A drive can get wet marks and selected parts can already push, spray and trail water. Water also shows in a low hollow cabin unless excluded. The gap between axles under a high chassis must stay wet. `blender/moving_water.py:335–412,560ff` treats wheels and track groups specially. Whole vehicle selection and detailed tread spray belong to 0862d.
12. **Load lifted out.** On bare sea the waterline drops relative to the load without a closing depression or returning drops. A patch can respond to withdrawal. Wet marks (`blender/wading_machine.py`) and 0864a's keyed shine and drip pattern (`blender/water_edge.py:208–212,798ff` on that branch) do not empty a bucket. Distinguish a flat plate shedding beads from a cup retaining water until tipped.

### 13–15 · Look through gaps

```text
13 Wheel →          .--.               .--.  *
                  ~~(##)~~           ~~(##)^~~
14 Rock → flow    ~~/###\~~         ~^/###\~v~
15 STEP twins     ~|!!|~~|!!|~      ~|..|~~|..|~
                   |__|  |__|        |__|  |__|
```

13. **Wheel.** Rotate a wheel half immersed. No separate rise on sea alone. In a patch `core/moving_water_things.py:377ff` turns the profile into a body to stop the false stream through a rim. Flow and spray respond. A genuinely open spoke gap can be lost. Do not cut the axle's bounding box.
14. **Rock.** Solid hides sea inside. No wave shadow from an ordinary loose prop. A patch responds to current round the shoulders, terrain shore maps can shelter water behind an island. Drown the top. Water above it must return, even if the footprint is unchanged.
15. **Owner's STEP hull, represented by two generic open boxes.** Import as separate solids with a bridge high above them. Ordinary sea remains in both air spaces and the gap. A selected ship may get wake and trim. `core/hull_read.py:1–23` can count overlapping solids and infer a filled hull for draught, without cutting the mesh. Keep water in the gap and under any overhang. A missing plate and a deliberate inlet can look identical to rays. No private model inspected.

### Three branches that change the answer

Read the layout notes on main (0838c, 0862b/c) and the additional ones on these snapshots. Recheck after merge.

- **0862e** `9b1abddf9`, `tasks/layout/0862e.md`. `core/moving_water_hulls.py:620–628` admits a selected hull in terrain sea at a whole-film maximum speed ≤1.5 m/s and either depth ≤3 × max(draught, 0.1 m) or wall distance ≤max(length, 10 m). Open sea keeps the wake. `read_hull:100–152` spans lowest skin to rail, repairs small holes (up to four column areas), and has no individual hold states. A narrow moon pool can be repaired away. `sink:575–604` lowers interior corners and shifts edge corners on the river. Sea gets only the lowering, with all four neighbours over 97% covered. A thin side can still leak visually.
- **Check the height datum before reusing that cut.** On 0862e, `blender/moving_water.py:1101–1115` calls `sink` after `SeaPatch.picture`. `core/wading.py:175–184,229,322ff` gives a sea **offset**, while `patch.app` includes world level. At a covered corner with offset 0, level +5 m and `deep` 1 m, line 588 takes `min(0, 5−1−0.05) = 0`. At zero level it gives −1.05 m. `blender/wading.py:335–341` adds that result to the sea. Same relative pose, different exclusion. This is a calculation from the lines, unverified in Blender. Repeat at −5, 0 and +5 m, including a nonzero crest.
- **0838d** `1d853f721`, `tasks/layout/0838d.md` adds real wake ridges and a fast transom hollow with “Wake waves” then “Fast boat”. Neither classifies air. **0864a** `4a8c4a3db`, `tasks/layout/0864a.md` adds wet steel and nearest-skin foam. A higher wet mark on a wall is separate from reflecting waves (0864b).

## 2 · Numbers for the picture

Use metres and seconds, gravity `g = 9.81 m/s²`. These are scale checks for a shot. Neither the water nor the ship's imposed path predicts loads, stability, flooding safety or allowable speed.

### Getting over the edge and across the deck

1. Trace the boundary of each space. Split at every change of sill, opening, gate or wall. A rail with gaps is quite different from a solid bulwark. At the same instant, put crest and sill in world coordinates including tide, trim, roll and the local wave. Take the positive head `H = max(0, outside level − sill)` for slow approach. The first spill is where this becomes positive **along an open route**. A local wave can beat the lowest still-water edge. A dry low spot behind a wall cannot start a flood.
2. **How much enters.** For a broad lip spilling freely, a useful first estimate per metre is `q = 1.7 H^1.5` in m²/s. At critical flow the depth is `2H/3` and speed `sqrt(2gH/3)`, giving 1.705 as the ideal coefficient. Multiply by open length, never the whole perimeter. [USACE HEC-RAS, High Flow Computations](https://www.hec.usace.army.mil/confluence/rasdocs/ras1dtechref/6.6/modeling-bridges/hydraulic-computations-through-the-bridge/high-flow-computations) gives a metric range 1.38–1.71 and sums segments (search excerpt). This is an analogy for a deck edge. Approach speed, edge shape and tailwater matter. Use local energy head if approach speed matters. Once submerged on both sides, use a two-sided flow calculation that goes to zero at equal levels and reverses with head.
3. **How quickly the white toe travels.** [Castro-Orgaz & Chanson, Ritter’s dry-bed dam-break flows, 2017](https://staff.civil.uq.edu.au/h.chanson/reprints/Castro-Orgaz_Chanson_efmc_2017.pdf) gives `2 sqrt(g h₀)` for sudden release of a reservoir of depth `h₀` onto a level, dry, frictionless bed. Its tip has vanishing depth. The paper also shows overprediction with friction. Use `h₀ = H` only for a comparison shot. A weir-fed deck has a limited supply. Do not prescribe both this tip and a full layer behind it.

| Steady head H | Free flow per metre | Speed at lip | Ideal dry tip | Time to centre of 20 m deck at tip speed |
|---|---:|---:|---:|---:|
| 0.05 m | 0.019 m³/s | 0.57 m/s | 1.40 m/s | 7.14 s |
| 0.20 m | 0.152 m³/s | 1.14 m/s | 2.80 m/s | 3.57 s |
| 0.50 m | 0.601 m³/s | 1.81 m/s | 4.43 m/s | 2.26 s |

At 20 cm head, two 10 m openings admit about 3.04 m³/s. After 3.57 s even steady inflow supplies just 10.9 m³, averaging **5.4 cm** over 20 × 10 m. Showing 20 cm everywhere then would require 40 m³. An advancing thin edge, a deeper body and a brief pile-up where opposing flows meet read better. Carry foam with the entering water and converging streams, then let it tear apart. The current `tasks/0862/WATER-API.md` section 2 leaves 14% after 2 s. On a slope or with unequal feeds the meeting line moves away from centre. [Shipping of water on a two-dimensional structure, JFM 525](https://doi.org/10.1017/S0022112004002691) describes a plunging front trapping air on a model barge. A height grid misses that first overturn.

### Where displaced water goes

- Slow entry excludes the submerged solid plus trapped dry volume. Open flooded space no longer excludes its water. [OpenStax section 14.4](https://pressbooks.online.ucf.edu/osuniversityphysics/chapter/14-4-archimedes-principle-and-buoyancy) relates buoyancy to displaced fluid weight (excerpt). For imposed motion, compute volume from geometry. A vertical-sided 10 × 4 m pontoon going 0.25 m deeper relative to the surface excludes 10 m³ more. In a closed basin of 1,000 m² plan that means 10 mm of rise. For 0.25 m downward **world travel** instead, solve the feedback too, giving `10/(1000−40) = 10.4 mm`. In open sea the surplus flows away. A box held still has no permanent raised collar. Lowering at 0.02 versus 1 m/s sweeps 0.8 versus 40 m³/s at the same waterplane. Once fully submerged at fixed volume it can still stir water but adds no further displaced volume.
- Fast entry can send a crest outward from the contact line with a sheet and spray. If an air cavity trails a descending object it narrows, falls shut and can throw up a jet. Withdrawal draws water back in. [Peters et al., JFM, disc impact](https://doi.org/10.1017/jfm.2013.160) found crown breakup conditional and sensitive to air. [Bergmann et al., cavity dynamics](https://arxiv.org/abs/0804.0748) concerns a penetrating disc (excerpt). Neither supplies a universal splash height for a ship. For timing, a gravity scale for a 1 m feature is `sqrt(1/g) = 0.32 s`. A drop launched vertically at 2 m/s rises 0.20 m and returns to launch height in 0.41 s without drag. Treat launch speed and foam amount as art controls.
- [Stewart, Linear Theory section 16.1](https://geo.libretexts.org/Bookshelves/Oceanography/Introduction_to_Physical_Oceanography_(Stewart)/16%3A_Ocean_Waves/16.1%3A_Linear_Theory_of_Ocean_Surface_Waves) gives `ω² = g k tanh(k d)`, `k = 2π/λ`. A 4 m wavelength in deep water has 2.50 m/s crests inside a packet moving at 1.25 m/s. A long wave in 1 m depth travels at about 3.13 m/s. Use the local current on top. A single expanding texture moving at crest speed would carry deep-water energy too fast.

### At a wall and in its lee

For a fixed straight vertical side in nonbreaking waves mirror the incident direction about the normal. Reflect the phase as well. At normal incidence with full reflection the sum is `2a cos(kx) cos(ωt)` measured from the wall. A 0.25 m incident amplitude gives ±0.50 m at the wall and a node a quarter wavelength out. With amplitude reflection factor `R` the wall excursion is `(1+R)a` for in-phase reflection. Let the wet mark follow that rise and retreat. Excess over the top can spill. Do not apply a second doubling to 0864a's band. See [clapotis and its references](https://en.wikipedia.org/wiki/Clapotis). Slopes, motion, breaking and transmission change this limit.

Behind a long barrier reduce the incoming train and bend energy round its ends. [Bosboom & Stive section 5.2.4](https://geo.libretexts.org/Bookshelves/Oceanography/Coastal_Dynamics_(Bosboom_and_Stive)/05%3A_Coastal_hydrodynamics/5.02%3A_Wave_transformation/5.2.4%3A_Diffraction) gives about 50% of incident **height** on the geometric shadow boundary for a regular wave at constant depth, about 70% for irregular directional waves. Deeper inside it falls. A narrow pile compared to wavelength hardly shelters at all. Current eddies can persist in that quieter water.

### Coming up

Keep depth in each connected pocket. Reverse flow through low gaps first when inside head wins. For a wide lip draining freely use the same weir rule from inside. With area `A`, open width `b` and a level floor at the sill, `h(t) = (1/sqrt(h₀) + 1.7 b t/(2A))^−2`. From 20 cm on 200 m² with 20 m free edge, half the depth goes in 10.9 s. With 2 m it takes 109 s. A film can end with water aboard.

For a small fully wetted scupper use `Q = 0.62 A_open sqrt(2g Δh)`, following this app's `core/liquid.py:18–23,63,431ff`. Use inside level above the opening centre for a free jet, level difference for a drowned outlet, wetted area as it uncovers and the permitted direction for a flap. A 0.10 × 0.10 m clear opening under 0.20 m head passes about 12.3 L/s. Stop at the sill, leave trapped pools, throw the falling stream from actual openings with the ship's velocity and fade the wet mark last. No drain through a sound wall.

## 3 · Ways to draw it

**One visible sea.** `blender/surroundings.py:2138–2180` builds rings around a moving centre. A key on vertex 812 would follow the camera. Key a hidden, fixed-order set of points in object or world coordinates and have Geometry Nodes sample it at the **evaluated** sea position. The result belongs to that sea object. Independent drops and the vertical falls from 0890f can still be instances. No second uncut ocean under the deck.

**Cost basis.** One 20 s take at 25 fps = 500 pictures, 40 ms per picture for real time including the rest of the scene. The examples below are arithmetic, **not benchmarks**. MB = 10⁶ bytes. A keyed hidden mesh with one XYZ triplet per sample per picture costs `12 × samples × 500` bytes in raw shape coordinates. Three scalar channels can ride in that triplet by index. Allow extra for Basis, keys, evaluated copies, normals, topology, render acceleration structures and undo. Use adjacent absolute shape keys with linear evaluation time or only two active relative keys at a time. Avoid millions of separate animated properties. Check Blender's actual memory and evaluation cost before scaling this up.

| Way and files, existing unless marked new | What the eye gets and what can go wrong | Build and memory for the take | Live view and render |
|---|---|---|---|
| **A · Cut the dry interior.** `core/hull_read.py`, `core/moving_water_things.py`, new `core/sea_room.py` and `blender/sea_room.py`, `blender/surroundings.py`, `underwater.py` | A dry boat seen from above and inside, with water left in shafts. Clip against the air volume bounded by the inside of the hull and its open rim extended upwards. A Boolean against the steel alone misses the air. A convex outline erases wells. Coarse face deletion leaves teeth or a slit. No outgoing wave. | Read the rigid shape once. For example, 128 × 64 samples storing floor and rim as floats plus one byte of classification take 0.074 MB. Follow the rig, no 500 copies. Four thousand nearby face decisions per picture give 2 million per take before boundary splits. | Live with the rig. Cull by box, refine and split only crossed faces. Render refines the seam further. A full mesh Boolean per hull per frame has no demonstrated budget. |
| **B · Push the water out around the outline, preserving volume.** `core/hull_read.py`, `core/floaters.py`, new `core/sea_room.py`, `blender/wading.py` as a sampling example | A broad lift at entry, a pull on exit and a return to level. Fits a slow pontoon, weak for jets, multiple reflections or wakes in a turn. A permanent bulge looks wrong. | 128 × 64 submerged columns × 500 = 4.10 million column samples plus band integration. Keep 128 edge samples of height, width and flux per picture, 0.768 MB raw. | Preview a pose or two known poses. Evaluate the baked band only near the outline, e.g. 8,000 points × 500 = 4 million reads before interpolation. Both views need the same integral even if mesh density differs. |
| **C · Bake a shallow deck grid from its edges.** `core/liquid.py` for moving floors and drains, `core/moving_water.py` for flow, `core/ship_moves.py` and `blender/ship_moves.py`, `ship_water.py` on 0890f | Shows separate fronts, delayed centre, obstacles, retained water and scuppers. One depth cannot represent air beneath a plunging tongue or several decks in one column. Give separate levels separate grids. | 80 × 20 m at 0.5 m = 6,400 cells. Two substeps per picture give 6.4 million cell updates. Eight working floats per cell cost 0.205 MB before scratch arrays. Depth, foam and wet fraction as keyed triplets cost 38.4 MB. | No history while dragging. Show the cut and sills, then the keyed sheet after Build. 3.2 million grid samples in 500 pictures at one per cell. Render can smooth normals but must keep the same dry boundary. Halving cell length costs 4× storage and about 8× solving at a fixed stability limit. |
| **D · Ready ring waves and drops.** `core/wake.py`, `blender/wake_waves.py` and `wake_fast.py` on 0838d as examples, `blender/moving_water_look.py` for drops | Good for a fast set-down, a lifted load or short shot. Start along the contact line for a long object. A circle from its centre would run through it. No basin balance, shielding or faithful breaking. | One pass over 500 poses for contact events. 32 events × 12 float parameters = 1.5 kB before key overhead. Even storing 256 moving drop positions each picture adds 1.54 MB. | Analytic radius, decay and crest phase from keyed time. Limit to four overlapping packets × 8,000 local points = 32,000 evaluations per picture, 16 million per take. Cull by time and distance. No packet for a static first pose. |
| **E · Reuse 0862 water.** `core/moving_water*.py`, `core/wading.py`, `blender/moving_water.py`, `wading.py`, `moving_water_gpu.py` | Best of these for a pile, tyre, rock, current, quay and interacting bodies. One height, coarse thin walls, deep water approximated, no separate water on a deck. A harbour hull can shift corners on the river only. | 0862a's 140 × 130 cells at 20–24 ms per picture imply 10–12 s of solver work for 500, excluding settling and drawing. About 1.7 MB per kept state, 850 MB for all, versus 400 MB shared limit. A new compact bake of just three floats per **corner** would be 110.8 MB for 141 × 131 × 500. Full four-triplet sea data would be 443.3 MB before drops. | Today a timer and frame handler can still solve. For 1026 use completed keys only. At 0862e's reported 22 ms to draw a finished hull picture, 500 such draws alone would cost 11 s. River measurement, no guarantee for a keyed sea. |
| **F · Key an arrival time per point.** New `core/sea_room.py` and the same 0890f deck reader | A cheaper fallback for one continuous spill. Propagate earliest arrivals by open neighbouring cells with travel time distance/speed. No crossing walls, foam near the time contour. Misses collisions, backflow, repeated overtopping and trapped volume. | One priority queue pass over 6,400 cells and about 25,600 directed links, per independent event. Arrival, departure and peak depth as three floats need 0.077 MB per event. | Compare keyed time with each arrival, about 3.2 million comparisons per take. Render the same approximation. Label it even when a camera hides the error. |

### What the estimates mean

- **Time sensitivity for the unbuilt ways.** At an illustrative 1 million column or cell updates/s, B's sampling would take 4.1 s and C's two-step bake 6.4 s. Divide by the measured rate in millions/s when known. A and F have one shape or path construction per unchanged input. D needs only the trajectory scan. For any extra modifier **each 2 ms per frame adds 1 s** to 500 frame evaluations, before shading or motion-blur samples. Aim for ≤5 ms added for A, B or D individually in the live view and ≤10 ms combined. These are proposed limits. If already over 40 ms, even meeting them will not give real time.
- **Existing measurements to compare against.** `tasks/0862/WATER-API.md` sections 4–7 and the 0862e report on `9b1abddf9` are processor results on the four-core web machine. The hull example took 33 ms solving plus 22 drawing, 66–68 ms whole step, 92 ms beside 11,500 parts. A kept picture beside those parts still took 47 ms. On `1d853f721`, 0838d round 2 reports 60–61 → 69–77 ms playing for the 225 m ship. The first fine cuts added 190 ms. At 640 × 360, 16 samples, its render was 20.3 → 22.0 s. Repeating that one view 500 times would add **850 s**. This prices the existing wake, not a forecast for a new modifier. On `4a8c4a3db` the wet band and foam alone took a quay ship from 6.8 to 9.1 s at 480 × 270, 24 samples. Do not add ratios from different shots.
- **Why E is not ready-made playback.** See `blender/moving_water.py:51–53,_turn,prepare,sync` and `core/moving_water.py:1320–1395`. The 45 ms allowance, checkpoints and replay help editing. A jump or background render can require more work. For a strict keys-only take, finish the chosen window at Build, store just what the shot needs and bypass further solving for that window. Keep CPU sea behaviour. Changing the shared solver also touches its shader twin. If the reduced keys cannot carry the existing drifts, spray and foam, retain 0862 as a separate feature and offer the lighter picture explicitly. Never silently change appearance at render.
- **The hidden cost of a cut.** `blender/underwater.py:65–94` compares the lens with the wave surface and exempts the cut-away box. A camera 1 m below outside level in a dry hold can still get the underwater look after a perfect surface cut. Query the same dry space and local liquid height there. Check shadow, reflection and underside rays too. A transparent patch in just the camera shader misses them.
