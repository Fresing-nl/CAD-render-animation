# 1017k3 – What holds the cab together?

31 Dec 2026 · Engineering reading for 1017q · Full detail · findings only

**Start 1017q with the frame mounts, floor and door openings.** The chassis and cab draw different tilt bearings. On the low-entry cab one bearing comes up into the driver's seat rail. The door pins travel as much as 74 mm relative to the cab. The steps and recovery eyes have no continuous metal route to the rails. Adding detail to the outer panels would hide all four problems.

Read at c1 `ba983da08`, c2 `a4e2e932b`, shared 1017a `ff759d29f`. File paths under `fresing_render/core/vehicles/`. This is a geometry review. No strength or approval claim.

## 1 · What would come loose or tear away

All dimensions in mm, rounded to the nearest mm unless shown otherwise. Values taken from the models or their source are measurements. All proposed sizes marked G are guesses for drawing. L = `long_round/sleeper`, S = `site/day`, E = `electric/low_entry`. Left door. X forward, Y left, Z up. Gaps marked ≥ are rounded lower bounds from the closest pair of axis-aligned mesh boxes. A positive gap rules out direct contact. A zero gap proves nothing. An intermediate support could bridge a gap. I checked the surfaces and the parts list as well.

| What to measure in the assembled truck | L | S | E |
|---|---:|---:|---:|
| Door swing, degrees | 70 | 79 | 82 |
| Lower hinge pin centre travel, half / open | 30 / 58 | 33 / 62 | 39 / 74 |
| Upper pin centre travel, half / open | 37 / 71 | 36 / 68 | 36 / 68 |
| Check pin travel even with the strap fully extended | 48 | 50 | 46 |
| Sash foot to glass ≥ | 79 | 78 | 78 |
| Mirror doubler to nearest mirror foot ≥ | 13 | 114 | camera |
| Step hanger toe to nearest chassis rail ≥ | 465 | 473 | 522 |
| Bumper rail shoe to chassis rail ≥ | 395 | 277 | 650 |
| Cab hinge to chassis bearing eye pin ≥ | 473 | 325 | 775 |
| Bottom tilt eye to nearest cylinder foot ≥ | 139 | 83 | 516 |

### Cab, suspension and floor

**Two drawings of the same mount.** `chassis/rails.py` 190–213 places the front bearing at rail end minus 140 and the ram foot at rail end minus 750. `cab_kit.py` 1576–1617 builds another front bracket on the cab's pivot and locates the ram from a separate front station. On L the chassis pin for the ram is at (250, −469, 1020), its intended bottom eye at (500, −495, 815). On E the eye moves forward to x 880 while that pin stays at 250. In each truck the bottom eye intersects only the cylinder itself. Retain the cab-specific pivot, build one set of rail brackets from it and put the ram through an actual fork.

**The spare bearing occupies the seat rail.** In E the 1017a driver's foot actually intersects the chassis bearing, eye and pin. I also placed the Work driver's inner rail from b2 `3011a6579` on E at its slot plus the layout drop of +30.2. The rail spans x 513–1003, y 403–445, z 1125.2–1146.2. The pin spans x 828.5–891.5, y 432.5–507.5, z 1084.5–1145.9. Pairwise triangle checks gave 49 face pairs against the bearing, 41 against its eye and 42 against the pin. The outer rail had zero against all three. This is a fixed frame part through a sprung seat mounting. Resolve the duplicate bracket before moving the seat.

**Rear restraint has no seat on the beam.** In all three the top of `CAB LOCK CLAW` ends 5 below the underside of `CAB REAR BEAM`. The claw intersects just the rod and housing on S and E. On L it also cuts the cab and tunnel. The housing meets the chassis rail. The links draw a Ø26 rod up to the claw but no retained cross-pin on the cab. Follow `cab_kit.py` 1041–46, 1585–98. Keep the rear spring beam, gussets and damper lugs. Put a striker with backing plate on the rear cab crossmember, captured by a latch on the sprung carrier. Allow access for lateral alignment and show a positive release before tilt. Keep this connection independent of trim.

**Belt and seat.** The base `cab_inside/plain_seat.py` 45–55 has a 460 long foot and bellows. For the incoming integrated belt, trace b2 `cab_inside/seats.py` 39–85, 123–155, 225–228. Guide and lower anchor load the reclining back, the buckle loads the lifting frame. Both paths must reach locked pivots, carriage, both 490 × 42 × 21 rails, four fixing points, floor crossmembers and sills, then cab mounts. The front and rear bolt stations are 448 apart with the rear bolts 38 inboard of the rails. Neither the floor skin nor rubber bellows supply that structure. Put captive plates below both stations before closing the floor. Keep the slider and a socket clear of the tunnel at each stop. A pillar-mounted belt would need its own reinforced upper guide and lower anchor.

**Bunk.** L alone has a berth in this trio. The base `cab_inside/plain_bunk.py` 15–28 closes a 30 × 40 frame around 60 × 12 slats. Both long members meet only bunk parts. For b3 `25f3550f5` keep the Ø12 hinge pins, side plates and 9 × 156 × 44 rear flanges. Support the front on the storage uprights and carry the rear screws through the lining into a transverse rail between rear posts (`plain_bunk.py` 65–88, `bunk_storage.py` 21–35). On L those flange centres are x −707.5, y ±963, z 2016 in cab coordinates. Leave the rear window clear. Provide a positive catch when folded, reachable clear of the swinging edge.

For the upper berth I compared the extra `long_round/high` slots in cab coordinates. The two b3 roof clips centre at y ±920, width 42 (`plain_bunk.py` 29–43). The c2 Work side rails end at |y| 874 and bows at 844. Even the clip's inner edge misses the side rail by 25. Carry webbing → Ø24 bar → clips → dedicated bridge to the side rails. Fit that bridge before the roof skin. Show the ledge released or clear through the swing. S and E have no bunk load here.

### Door, latch and mirror

In c2, follow `cab_behind/_mounts.py` lines 11–32. The door already knows its pivot. In door coordinates its x is zero. Now follow `cab_behind/door.py` lines 13–16 and 77–84. Both pins are placed 40 mm back from a horizontal slice of the outline, independently of that pivot. The skin fit (`fittings.py` 31–50) shifts their y with height. Both leaves, ears and pins go round with the door (`cab_room.py` 822–840). There is no matching stationary ear in this assembly. A pin that orbits the supposed hinge cannot join the moving leaf to a fixed pillar.

For q, start from the actual door axis. Put rigid, coaxial barrels there and form the offset **leaves** to reach the door reinforcement and the pillar nut plate. Leave a path to insert and retain each pin. Measure the pin centres relative to the cab at shut, half and full travel.

**Lock and check strap.** In c2 `cab_behind/door.py` 88–98, 108–130 the fork turns 38° on a spindle but finds no striker on the fixed rear jamb. In E it intersects the handle and pocket in the shut position. Put the striker through the B-pillar return into a captive plate. Align it with the fork throat at the actual seal compression, permit adjustment with the door open and keep the release cable clear of the pane. The check pin belongs to the sliding strap on the door. It has no pillar clevis and still wanders 46–50 at full travel. On S at full opening it intersects the hinge pin. Fix the clevis to the A-pillar, swing the strap about it and solve the length through a swivelling guide. The detents must set the stops.

**Side impact.** The beam is an 8 deep × 41 high solid strip with two 3 × 5 strips and 55 × 18 × 43 end blocks (`door.py` 42–47). In S and E the forward block intersects only the beam and its returns. In L the rear block touches the seal and simulated hem. Neither end shows a welded connection to a reinforced edge. The beam itself ends at least 17 short of a hinge leaf. The minimum box gaps to the lock case are about 620 / 290 / 246, mainly vertical. Carry both ends up the door edge channels to the hinge and latch boxes. Keep the impact member outboard of the glass sweep. Do not fasten through the glass pocket.

**Mirror.** The 78 × 10 × 64 plate and two heads on 46 centres are identical on every door (`door.py` 85–87). On L and S the plate has no triangle intersection with either foot. E carries the camera wing around z 2448 and the doubler at z 1389. Read the actual foot locations from the selected arm (`cab_kit.py` 1429–41, 1452–58). Tie each conventional foot to the window surround and hinge reinforcement with an inner spreader and crush sleeves. Provide a separate upper hard point and sealed lead for the camera. Fit the nuts before closing the frame. Check folding, glass descent and removal from the dry side.

### Steps, bumper and front equipment

**Two more loads stop short.** On each truck the first `HANGER TOE` intersects just its own seat and frame washer. The first `RAIL SHOE` intersects the beam, gussets and end plate, plus the guard hanger on L and E. Neither connects directly to the chassis. Trace the load inboard from the tread and aft from the tow eye with the outer plastics removed. Provide real outriggers and dropped rail extensions.

- **Entry.** In c2 `cab_behind/steps.py` 18–43 the two bearers, 33 × 18 hangers, returns and tie make a plausible local frame. Both left frame washers on all three meet only their toe and bolt. Take the eccentric tread load through two triangular outriggers to separate rail web fixings with a lower reaction for the overturning moment. E's forward toe is at x 1416, beyond the rail end at 1000. Pick up the forward extension there. Leave mud and water a way out, and room to withdraw the tread bolts from below. The moving entry edge and grab handles need their own sill and pillar pads, clear of the fixed steps under cab bounce.
- **Crash beam and tow eye.** In c1 `cab_behind/impact.py` 23–58 each 64 × 105 × 92 shoe is centred at |y| 425. The 18 thick end plate has four apparent fasteners but no chassis-side joint. Carry tow pull from the threaded receiver back into both walls of a boxed rail extension. Give it a removable access cap and room to turn the eye. Transfer impact via the 80 high beam and paired replaceable brackets. Keep the lower guard's support independent of the plastic cover. The separate 62 high guard on L/E is roughly half the 120 reference below. S substitutes a skid plate. A skid plate alone says nothing about underrun resistance.
- **Hatch.** c1 `service.py` 165–190 gives two Ø12 pins at y ±370, fixed clevises, moving arms and a centre hook. The brackets meet the bulkhead. The hook intersects only the safety catch in all three. Provide a loop on an inner hatch crossrail and a reinforced latch seat below. Carry the upper hinge reactions into the cowl beam with a moving leaf on the hatch return. Give stays pivots at both ends, a positive stop, and removable clips accessible with the lid supported. The catch and stays must clear the tilt path.
- **Service loads.** `service.py` 10–26, 44–60, 117–143 puts the bottles in 8 thick cradles and the wipers on a 10 × 60 channel. Give cradles bottom lips and bolted ears. Carry spindle torque into the cowl through both ends of a flanged channel. In `cooling.py` 19–35 the header ends at w + 28 and the nearest edge of each mount starts at w + 36. Rubber air baffle fills the 8 gap. Bridge it with a real header tab, lower saddles and upper rubber retainers. Keep access for lifting the cassette. Coordinate the equipment layout with k2.
- **Lamp.** `lights.py` 19–30 calls the support three-point. Both feet are on one lower line and the first foot intersects only the carrier and washer in each cab. Provide two lower bosses and a separated upper reaction on a removable frame corner bracket. Keep the adjusters accessible and leave a rear withdrawal path for the Ø80 cap after its 38° turn.

## 2 · What could not be assembled as drawn

**Close the load paths around openings.** In 1017a `cab_kit.py` 444–458 gives an open sheet a 1.5 back and closes its boundary. Already closed pieces keep their geometry. The dark backing is offset 34.5 at Full, the lining 40 and the room survey allows 60 to the lining (1379, 1638–65, `cab_room.py` 29). None of these offsets gives a pillar section. The 14 wide border under the door and the 12 deep trim riser (1880–89) stop at the opening. I could not trace a closed sill between front and rear posts in any of the three. E has no separate `ENTRY SILL` in this build.

For a front hit, follow the cab's floor rails and toe board into both sills, separately from the bumper load on the chassis. For roof loading, follow the windscreen header and rear header through the top corners, A-posts, latch posts and rear corners into the floor perimeter. Tie the two sides together at the front and rear cab mounts. Keep the door aperture continuous around the arch. The existing `CAB ROLL BAR` across the front suspension (1610) serves suspension roll control. It cannot carry roof loads.

### Sections to draw in a cutaway

Envelope dimensions below are local section sizes. **G** means a modelling guess, including all suggested clearances and fastener sizes. The reference gauges come from individual examples linked below. They do not specify a buildable or certified truck.

| Member | As drawn | Section and joint for q |
|---|---|---|
| A-post and screen header | Glass surround, pillar trim and shells. c1's 17 × 45 scuttle posts stop 27.5 short at each end of the service wall | G 85 × 50 closed post, 80 × 45 header. Press inner and outer hats, reinforce the lower hinge pocket and overlap the header corners. Try 1.5–2 primary sheets from the cab study. |
| Latch post and rear corners | No separate striker reinforcement or rear post section found | G 100 × 50 latch box and 70 × 45 corner, 1.5–2 walls, local 3 backing. Capture nuts before closing. Continue up into the roof rail and down past floor level. |
| Sill and floor | Entry border and tread. Seat feet land on the floor | G 110 high × 75 wide closed sill, 80 × 50 under-seat hats, 1.5–2 walls. Overlap the crossmember ends on the inner sill and add a local sleeve under each clamp bolt. |
| Roof | c2 `roof.py` 21–55 uses the same 60 wide × 29 deep hat for bows and side rails, 3 thick across the flats, about 10 of flange each side | G 60 × 29 × 1.2 secondary bow, closed 75 × 45 × 1.8 side rail. End the transverse bow on flattened tabs. Put a boxed ring and short trimmers around the vent. |
| Door edge and beam | 2 service panel, Ø6 tube for a hem, solid strip low in the door | G 0.9 outer over 1.2 inner with 10 hem, 45 high × 20 deep hat beam in 1.5 sheet if glass permits. Tie the ends to reinforced jambs before hemming. |
| Cowl and firewall | c1 `bulkhead.py` 49–86 lofts a 3 sheet, then adds separate flutes and 18 × 6 return bars | G 1.5 pressed wall with integral beads, 65 × 40 × 1.8 upper crossrail and flanged side closures. Carry both ends into A-posts and the lower lip into the toe board. |

**A workable assembly order**

1. Stamp the floor, inner sides and rear panel. Punch access, datum and coating holes first. Form beads with radiused ends, relief at intersecting flanges and an open draw direction. Weld seat plates, hinge nuts, striker cages, bunk rail and mount doublers while both faces are reachable. Then close the floor boxes.
2. Fixture the two sides to floor and rear wall. Join cowl and headers. Check aperture diagonals and both hinge axes. The current roof bows and longitudinal channels pass through one another at the same depth. Their surfaces intersect on L/S/E. Flatten or notch the ends and put an actual two-sheet lap there. Get the welding gun in from the open roof before applying the outer roof and sealing the seams.
3. Give each resistance spot two contacting sheets and electrode access from both sides. The c1 Ø10 marks on 115 pitch centre at y 786 against a 6 wide return centred at 790. The centre is 1 outside the return. The c2 Ø8 marks, seven per edge, vary from about 63 to 125 pitch with door height. Neither row establishes a joint. G start with 18–22 of flat lap, Ø5–6 witness marks and 35–50 pitch, locating each mark on the flat away from bends and holes. Show weld impressions with sealant over the wet seam.
4. Let primer enter and air leave every closed pocket. G paired Ø20–30 process holes with high vents and low drains, then plugs where required on the dry side. Leave permanent drains open. c2 `door.py` 31–40 cuts two 36 × 10 slots in a vertical service panel above the bottom of the pressing. Give water past the scraper a downward route through the actual bottom return at both ends, clear of the hem adhesive. Seal the service openings behind the trim. c1 `service.py` 140–145 closes both ends of a 946 sill. Add a fall and outfalls away from electrical boxes.
5. Fit the door beam, edge boxes and nuts with the outer panel off. Hem the skin, coat the assembly, then insert regulator and lock through the ports. The service holes are each narrower than the complete beam. Keep the window path clear before fitting the moisture barrier. In c2 `fittings.py` 24–28 and c1 `_front.py` the washers and hex heads end at the fixing face. Provide a hole, shank and nut or threaded boss where visible. G reserve a straight Ø25 × 50 socket path for small heads, larger for mounts. Leave more than a pin length for extraction, including the 94 door pins. Install the hatch, lamps and guard from outside after the supporting frame is in place.

## 3 · What could not move as intended

**Tilt.** I also used the unmodified 1017a Full split cab, hatch open, `CabModel.posed` at tilt shares 0, 0.05, 0.0501, 0.5 and 1. Measure the distance between the two rear damper eye centres on one side. Moving the control by one ten-thousandth at the threshold makes the two eyes jump back to their parked spacing.

| Cab | Rear damper at 5% → 5.01% | Front damper shut → full | Ram shut / half / full | Tilt |
|---|---:|---:|---:|---:|
| L | 587 → 470 | 396 → 998 | 605 / 869 / 1112 | 60° |
| S | 556 → 466 | 392 → 873 | 602 / 799 / 984 | 55° |
| E | 566 → 470 | 396 → 833 | 605 / 835 / 1034 | 50° |

`cab_kit.py` 1097–1125 removes both lock rods at any positive tilt. Above 5% it restores the springs and rear dampers to rest while continuing to stretch the front dampers. The front spring heads travel with the cab. The rod model (1033–40) can grow without a stroke limit. Define the sprung cradle and its pivot, keep each damper attached to its own two lugs, rotate the cab about one bushed pin per side after releasing both rear locks. Constrain ram stroke or show real telescoping stages. Provide an accessible mechanical safety stop and a clear sweep for hoses and cab corners.

**Glass and vent.** c2 `door.py` 51–64, 127–130 and `_mounts.py` 61–105 move the pane and shoes on the same node. The vertical gap above the sash feet persists through 520 / 310 / 266 of travel. At full descent the L glass triangles intersect the lock spindle, pulley bolt, release cable and motor wire. S hits the release cable. E did not show those contacts. Fit a lower sash to the actual glass edge, separate cable and glass planes, then set the lower stop. The roof lid turns about the pin line but only the lid is assigned to the vent joint. On L and S at full opening it intersects no other surface. Attach a moving leaf, a fixed leaf on the ring and a lock keeper opposite. Allow seal compression and release before lifting. The closed sheet under the vent was already disclosed by c2.

**The checker turns Y hinges backwards relative to the maker.** Compare `parts.py` 292–303 with 1023g `build_check.py` 579–629 and `core/clash.py` 616–626. At −12° the L vent's box centre rises 64.3 using `parts.opened`, falls 69.1 using `posed`. At +100° the L flap arm goes forward 42.4 in the maker, aft 42.4 in the checker. I repeated every moving whole-truck station below with the maker's transforms and passed those parts to 1023g. Row counts stayed identical. Use the maker's motion for the clearances above.

## 4 · What looks wrong at close range

- Keep hinge barrels, washers and bolt heads rigid. `fittings.py` 31–50 offsets every vertex with the skin grid. Fit only the leaves and brackets to the pressing. Use separate rigid bosses and true circular bores.
- Keep the door hem continuous round the actual door edge. The current round bead follows a service panel inset 53, well inside the skin edge. Fold the outer sheet over the inner flange and leave a narrow sealed lap visible at the bottom.
- Keep the roof line clear of the loom. In all three the first bow intersects `ROOF WIRE` as well as a socket. Route the wire below the flanges or through rolled, grommeted holes. Show the retaining clip beside the hole and a service loop at the socket.

## Local 1023g reading

Used `fresing_render/core/build_check.py` from `ff2dc8a3b` in the maker's package context. For each branch separately, use `spec.new` for truck, design `truck_<kind>`, cab size above, seed 3, Full, default drive. Select Work truck explicitly in each available behind slot (five c1, three c2). Use `truck_frame.make` at Full, split true, within the Close kit context as in the checker's prepare function. Run `check` on all placed parts, then `joints` and `posed` on the same model at half and full travel. No exclusions. For c1 release the catch −32° and turn the flap arm 50° / 100°. For c2 turn the left door, extend its check, lower its glass and open the vent together at 50% / 100%.

| Whole truck | c1 parts | c1 rows shut / half / full | c2 parts | c2 rows shut / half / full |
|---|---:|---:|---:|---:|
| L | 1,960 | 17 / 17 / 17 | 1,815 | 15 / 15 / 16 |
| S | 2,185 | 14 / 14 / 14 | 2,092 | 12 / 12 / 13 |
| E | 1,739 | 18 / 18 / 18 | 1,648 | 16 / 16 / 16 |

- **New lead for c1.** Each c1 has two extra front lamp cable self-crossing reports. On L at (1287, −842, 850) and (1280, 848, 851), depths 9.8 and effectively zero. Inspect the tight turn in `cab_behind/lights.py` 42–43. The hand check below explains the tight turn.
- **Already in the earlier reports.** Both L models show the rear tunnel and rear cab beam overlapping 67.3 at (−806, −384, 1131). The open door floor warning reappears on L and S at full travel. The joined c1 flap arm moves while the hatch skin stays on body. The picture rig has a separate sweep below.
- The other shared rows concern hoses and leads, the charge pipe and engine belt on L/S, or three high-voltage cable crossings of the catwalk beam on E. These belong with the running gear review. The checker filters pairs by names, nodes and size (`build_check.py` 122–152). It cannot tell that two pins should be coaxial or a lock should have a striker.

**Check the picture rig separately.** I used c1's `tasks/1017_page/c1/pictures.py` 16–67, Work, doors shut, cab and its fixed pieces without the rest of the chassis. Run 1023g on the result of `fitted` with hatch/tilt shares 0/0, ½/0, 1/0, 1/½ and 1/1. This moves the outer skin too. Rows were L 3/3/3/3/4, S 2/2/2/2/3 and E 3/3/3/3/3. Two lamp leads throughout, plus L's tunnel/rear beam, E's known plug board hoop and at full tilt an extra floor/tunnel row on L and S. The latter pair travels together, so a change in the checker sampling grid after rotation could explain the new row. It needs a section before calling it a new clash.

With the lid shut, the shortest distance sampled from the first flap arm's vertices to the hatch triangles was L 111.6, S 0.7, E 12.7. Arm/skin intersecting triangle pairs were 0 / 87 / 0. At full tilt those counts were unchanged. A sampled distance is not an exact minimum. Look at that joint with the cowl hidden. On the L and E arms the pin end is accounted for but the hatch end needs a bridge.

**Hand checks.** Compare centres of mesh bounds before and after each pose. For contact, I used Blender's triangle bounding volume trees on the named parts, ignoring empty meshes. A surface intersection can be planned contact, a crossing or a fit. It says nothing about weldability. For the lamp lead, the last two specified path points are only 2 apart on a Ø12 cable. The smoothed centreline on L doubles back at the socket, from z 788.1 down to 783.8 then back to 788.1. The same 2 spacing occurs on S and E. End with a straight tangent into each gland and compare again. The zero-depth row alone would be weak evidence.

## Reference details used

- [Freight cab frame and weld order, Fig. 1 and assembly sequence](https://patents.google.com/patent/WO1997010138A1/en) shows posts 8/10/12, transverse members 14/16, sill 24 and welding access through the unfinished roof. [Medium and heavy cab structure](https://patents.google.com/patent/CA2282747C/en) shows the floor turning up into the firewall and its connection to the A-posts.
- [Scanned commercial cab, §2.1 and Fig. 2](https://www.mdpi.com/2673-4117/7/3/137) reports nominal 1.5–2.0 primary sheet on one cab, including A-posts, roof rails, sides and floor reinforcement. [Heavy vehicle inspection guidance, §§5–7](https://vehicleinspection.nzta.govt.nz/virms/hvsc/technical-bulletins/modifications-to-truck-cabs) explains the risks of mismatched stiffness and welding unknown steel. Neither supplies universal section dimensions.
- [UN R29, §§2, 5.3 and Annex 3](https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX%3A42019X1850) gives the frontal, A-pillar and roof load cases and the importance of retaining the cab and keeping doors shut. [UN R93, §§1.3, 6.2 and 10.3](https://eur-lex.europa.eu/eli/reg/2010/93(2)/oj/eng) gives front guard section heights 100 for N2 and 120 for N3, with exclusions including N2G/N3G. The site label alone does not establish a category.
- [Workshop manual 60.00–60.01](https://www.alfp.net/manuals/condorwsman/CondorWS_60-Cab.pdf) shows the safety stop, paired hydraulic locks on suspension, cab-side pins and their alignment. [Tilt cab suspension](https://patents.google.com/patent/US3948341A/en) illustrates pivot bushings and suspension arms. [Step bracket, Fig. 4](https://patents.google.com/patent/US4925235A/en) follows the load through a U-bracket and tank support to the rail.
- [UN R14, §§2.3 and 2.10](https://eur-lex.europa.eu/LexUriServ/LexUriServ.do?uri=OJ%3AL%3A2011%3A109%3A0001%3A0054%3AEN%3APDF) includes the seat and affected vehicle structure in the anchorage system. [Truck bunk, wall fixing 15](https://patents.google.com/patent/US7636964B2/en) illustrates a fixed wall support.
- [Door hinge-to-latch reinforcement, claim 1](https://patents.google.com/patent/US8602483B2/en), [formed door with integral hat, 1.0–1.5 sheet example](https://data.epo.org/publication-server/rest/v1.2/patents/EP1360079NWB2/document.html) and [mirror reinforcement, Fig. 3](https://patents.google.com/patent/US9669762B2/en) illustrate joint arrangements. These illustrate possible joints.
- [Coating access and drainage, Fig. 7](https://patents.google.com/patent/US20150375791A1/en), [panel drainage guidance](https://doi.org/10.4271/780916) and [door skin repair guide, bottom drains](https://www.moparrepairconnect.com/dA/e4006fe968/Collision_Reference_Guide_NonStructural_Sheet_Metal_Guide_1-document.pdf) distinguish process openings from permanent water exits.

## Limits

Local geometry only. I read c1 and c2 separately on their shared base and compared the b2 and b3 interfaces in the same coordinates. I did not merge them, run a test suite, or assess every accessory, drive side or size. No load capacity, material grade, fatigue life, crash performance or regulatory compliance can be inferred from these meshes. Exact production gauges, tools, fastener grades, weld schedules and full continuous motion remain unverified.

Second AI · Codex (GPT-6) · brief specifies GPT-6.3 Astra · High. The exact picker label and effort are unavailable in this session. High suits the cross-branch motion and mounting checks.

## Fix rows for the lead

Small = local geometry, medium = one assembly and its mating parts, large = shared dimensions or moving assemblies across files. G values are drawing guesses. Paths below are relative to the vehicles folder except the checker.

| Order | File and part | What q should be able to show, mm | Size |
|---|---|---|---|
| 1 | `cab_kit.py`, `truck_space.py`, `chassis/rails.py` · mount stations | One pivot per side, one lower ram fork. Remove duplicate bearing through E rail. Zero pin-axis offset throughout tilt. | Large |
| 2 | `cab_kit.py`, `cab_room.py`, `cab_inside/seats.py` · cab ring and floor | Close G 85 × 50 posts into G 110 × 75 sills and bridge both seat fixing rows 448 apart. Keep L tunnel clear of rear beam. | Large |
| 3 | `cab_kit.py` · springs, rear locks and tilt | Bridge 5 claw gap with a retained striker. No jump at 5%. Show actual ram extension up to L 1112 eye spacing and stop. | Large |
| 4 | `cab_behind/_mounts.py`, `door.py`, `cab_room.py` · hinges, check and lock | Stationary pillar fittings. Pin travel relative to cab zero. Rear keeper engages, check clears lower hinge, both beam ends tied into jambs. | Large |
| 5 | `cab_behind/impact.py`, `steps.py`, `chassis/rails.py` · recovery, guard and access | Bridge shoe gaps 277–650 and both toes per side, including forward E toe. Pick the appropriate guard section. Keep wheel sweep free. | Large |
| 6 | `cab_behind/roof.py`, `cab_inside/plain_bunk.py`, `bunk_storage.py`, `cab_kit.py` · roof and bunk | Flanged bow ends, bridge the 25 upper clip gap, rear rail behind both hinge plates, supported front and stowed lock. | Medium |
| 7 | `cab_behind/door.py`, `_mounts.py`, `fittings.py` · pane, mirror and hem | Close 78–79 sash gap. Clear all 520 / 310 / 266 of glass travel. Match both feet or upper camera pad. Drain at lowest fold. | Medium |
| 8 | `cab_behind/bulkhead.py`, `service.py`, `cooling.py`, `lights.py` · service carrier with 1017o | Bridge both hatch arms, hook and stays. Join scuttle to posts, span 8 at headers, add lamp top mount and reroute Ø12 lead. | Large |
| 9 | `cab_behind/roof.py`, `_mounts.py` · vent | Cut and reinforce opening, join lid to Ø10 pin by a moving leaf. Verify released catch at 0°, 6°, 12°. | Medium |
| 10 | `fresing_render/core/build_check.py`, `fresing_render/core/vehicles/parts.py` · checker owner | Compare Y rotation using one actual vertex before accepting motion results. L lid must rise, arm must go forward. | Small |
