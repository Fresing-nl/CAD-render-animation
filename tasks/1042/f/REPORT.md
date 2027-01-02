# 1042f – Heavy carriers and straddling machines

**JOINED** on the task branch from main at 897ab9246, including 1038c. The two older branches are inputs only. No queue or release.

- 0889b · cff6e9d41 · kept the body board and shelf discovery, added the one heavy machine loader. 121 tests passed.
- 0889e · 90bc70431 · kept main’s vehicle pieces, assembly, discovery and far shapes. The hoist now gives each piece its hinge. The box uses the relocated trailer wall drawing. The old separate nodes argument would occupy the place of the Full level. The two saved straddle choices stay in the compatibility list.
- A pot carrier also has a list of moves. Asking it to stack a container raised a missing wheel setting error. The joint setup now checks for the hoist first. The regression uses a real carrier. The unrelated van rejection still checks its saved choices without building a whole van.
- The first shared list refresh regenerated unrelated animation curves and empty train fields. A second refresh against that output was repeatable. Keep main’s original animation reference data here because neither incoming branch edits the animation examples.
- 1023 findings contained no carrier rows. See [measurements and sources](REF.md) and [independent comparison](COMPARE.md) for what the old drawings missed.
- 0889e tests passed in Blender 5.2.3 on Linux. 29 shape checks, 44 sling checks, 9 joint and move checks and one executable note. Timings recorded for each file.

## Revision after the owner’s first look

[Compare the first Full version with the revised pair](../../1042_page/f/README.md) · [Photo log and measurement sources](REF.md) · [Portal elevation](../../1042_page/f/drawings/port.jpg) · [U-frame elevation](../../1042_page/f/drawings/pot.jpg) · [Progress](PROGRESS.md)

The owner asked whether these came from real photographs and 2D drawings, and wanted closer agreement. These are engineering interpretations of two vehicle types. The portal has a real side diagram, more than 25 photos and the maker’s technical sheet. I kept its 3.70 m inner wheelbase because the illustration appears to show a different variant. The 80 t U frame has published dimensions and capacity, descriptions of patent drawings and protection details from a TII brochure. The two complete slag carrier photographs show platform machines. I could verify neither a dimensioned U-frame drawing nor a photograph with the panels open. The steelworks photo set still falls short of the brief. The linked dimension sheets are new projections of our models.

**Ravel 30.** Moved the lower ladder and its landing between the wheels, fitted fork fenders, spring boots and deep end guards, set the inner flanges to 3.47 m and corrected the outer dimensions. The six supply links fold with the hoist. The independent reviewer found several ropes passing beside their blocks. The straight falls now join the lower returns and separate upper leads or sockets. [See the ropes in the grooves](../../1042_page/f/full/port-return.jpg). The engine, steering drives, link lengths, rope paths and drum details are estimates. Steering remains individual, where the sheet describes central cylinders with rods.

**Cinder 80.** The new canopy lip, rear slats, reverse operating station, 90° hood and inner tyre protection follow the brochure descriptions. The original shallow inner wall did not define a closed vessel. The revised cast wall and dished floor give 21.000 m³ to the brim by independent mesh integration. The pictured fill is at least 300 mm below it. The reviewer found the tip drive hard to identify. [The circular housing on the arm](../../1042_page/f/full/pot-drive.jpg) surrounds the rotating trunnion. Its internals, actuator sizing and actual load transfer remain unverified. The lighter tractor nose differs from the platform machines in the photos.

Both use the truck instruments with lower yard speed scales. Glare and dark outside glass remain. The controls, casing and fitted components should not be used as evidence of the original service layout.

| Full with load | First triangles | Revised triangles | First build, s | Revised build, s | Revised empty dimensions, m |
| --- | ---: | ---: | ---: | ---: | --- |
| Ravel 30 | 315,919 | 331,088 | 5.406 | 5.567 | 10.300 × 4.8692 × 12.500 |
| Cinder 80 | 185,530 | 200,386 | 2.030 | 1.659 | 11.2084 × 7.296 × 3.850 |

One warm-import local build each, with the original choices. The empty U frame is 1.89% longer and 1.33% wider than published. Its height matches. With the upright pot on board it measures 11.9501 × 7.296 × 4.0954 m. The outer dimensions of the 20 ft portal stay the same with a box. The earlier axle load and level-ground calculations still use the same positions and assumed masses. They do not predict safe operation.

**Checks.** All 16 straight rope sections meet their upper and lower connections within 1 mm. At 25 hoist heights the ends of the six links stayed within 2 mm in Blender. Separate triangle sweeps at 25 steps found no contact between the selected wheel, fork and fender parts and the steps, wheel beams or buffers, or between non-neighbouring supply links and the selected surrounding frame parts. The leaf, cylinder and 625 lift-and-tip checks remain in place. These checks cover selected pairs. They do not certify every contact, flexible line, travel limit, steering mode or load.

All 212 local tests passed using Blender 5.2.3 on Linux. That includes 194 shape and sling tests, the executable straddle note, seven Full checks in 41.63 s and ten joint and motion checks in 51.18 s. Both loaded Full builds returned zero checker rows. Far uses 298 triangles for the portal and 286 empty or 310 loaded for the U frame. The local precheck passed. I verified the 70 linked pictures and drawings on the review page, their file sizes and the local links.

Stopped at the same two machines. All pushes carry `[skip ci]`. No GitHub full run, queue or merge.

## First review at d37a820ff


[The two pilots, with pictures](../../1042_page/f/README.md) · [Guide to the controls](GUIDE.md) · [Progress](PROGRESS.md) · [Dimensions and load assumptions](REF.md) · [Independent list of the thirty problems](COMPARE.md)

The one-over-two straddle carrier with a normal 20 ft box and the 80 t slag-pot carrier are the review pair. The two older family branches supply the other machines as they were. Full is opt-in. The picker and the rest of the family wait for the owner.

- Both use the truck cab fittings, with a compact seat base, steering column, pedals, instruments, screen and levers. The portal has floor glass, an upper flight and a landing. The tractor has a rear entrance, heat guards and a tread outside the wheel housing. Each door carries its own glazing. The power units have a hinged lid, grille, fan, cooling and service fittings.
- The portal has eight individually steered wheels, four driven hubs, braces and a supply run down both sides. At the first review a reeled lead moved with the falls. The revision above replaces it. Hollow spreader sleeves, guide shoes and upper leads replace blind girders and unconnected blocks. Three electrical doors open separately.
- The tractor turns on the joint while the U frame carries the lifting arms. A fixed barrel and a sliding rod join each pin pair. The split drawing uses explicit positive Y for the arms and pot because the app's named Y hinge has the opposite sign. The cast pot has reinforcing webs and the arms have a trunnion drive. Bringing the hooks inboard and narrowing the inner webs stopped the arms cutting the rear beam and axle when lowered.

### First measurements

One local build per entry with imports warm, in seconds. Same choices before and after, load fitted. These are indicative times on the shared Linux host. The old Full request returned Close-up. The triangle counts include the loads.

| Machine | Level | Before triangles | After triangles | Before s | After s |
| --- | --- | ---: | ---: | ---: | ---: |
| Portal | Traffic | 2,452 | 2,452 | 0.103 | 0.098 |
| Portal | Normal | 31,066 | 31,066 | 0.730 | 0.726 |
| Portal | Close-up | 106,750 | 106,750 | 1.979 | 1.441 |
| Portal | Full | 106,750 | 315,919 | 3.111 | 5.406 |
| Pot | Traffic | 1,276 | 1,276 | 0.045 | 0.043 |
| Pot | Normal | 16,276 | 16,276 | 0.477 | 0.377 |
| Pot | Close-up | 40,396 | 40,396 | 0.754 | 0.616 |
| Pot | Full | 40,396 | 185,530 | 0.800 | 2.030 |

The empty Full drawings pass the 2% test in all three dimensions. The portal set to 20 ft measures 10.375 × 4.9612 × 12.4528 m. The pot vehicle measures 11.2084 × 7.296 × 3.850 m. The loaded portal spans 10.375 × 4.961 × 12.453 m, the loaded tractor and pot 11.944 × 7.296 × 4.095 m. The pot projects beyond the vehicle envelope. A spreader set for 40 ft also projects past the buffers.

The whole Far budgets stay at 300 and 600 triangles respectively. The portal uses 298 with or without the box. The tractor uses 286 empty and 310 loaded. The old large wheel had no radius for the current baker. The current eight-sided wheel costs 22 triangles, so its individual allowance went from 20 to 22 and its duplicate box went away. Wheel pairs use the corner path. The power head includes the cab and uses the truck cab's 300,000 triangle ceiling only at Full.

### First checks and boundaries

- The local 1023g check on both loaded Full specifications at rest and on the two assembled drawings returned zero rows. The earlier drawings produced twelve portal rows and two pot rows. The checker alone missed real collisions.
- Swept each cab door, lid and switchboard leaf through 25 positions against fixed geometry and all 25 positions of every other leaf on the same machine. Bearing pins are intentional mates. The sweep caught the beacon, a rail and a brace. The new positions passed.
- Checked all four cylinder eye locations and rod overlaps in the split assembly at 25 steps, each steering direction on the portal at 25 radii, 25 piston positions for assumed spring travel and 25 hoist heights. Checked 25 unloaded arm angles against the fixed U frame, excluding the common pivot pin. Checked the bowl against the arms and the pot against the frame at 25 × 25 combinations from level arms to 30° and upright to 115° pour. The pins sit in their hooks.
- Static axle reactions and level-ground support margins are estimates in [REF](REF.md). No rated lift chart, fluid simulation, dynamic stability claim or certification. The spill, the load's changing mass and independent spring animation are outside these tests. The checks do not prove every possible moving pair, hand-keyed joint combination, hose bend, line termination, size or optional load. The cab fittings are fixed in the two assemblies. Motion of the cylinder rods follows the saved pose. An arbitrary manual joint edit need not operate its dependants.
- The photo requirement is incomplete. The portal set covers more than 25 photos. Only two show complete slag carriers in the steelworks set, supplemented by pots and related machinery. No open-panel view was verified. The portal elevation and maker text were available. The pot patent figures were available as descriptions only. Engine internals, controls, panel hardware, steering and tipping drives include design assumptions. No maker images or marks are shipped.
- The independent comparison came from a separate agent. The requested model and effort were GPT-6.3 Astra · High. This environment identifies Codex based on GPT-6 and does not expose an exact picker label or effort. I cannot verify that selection. The moving assemblies warranted the higher level of checking.
- Rechecked main at 1a0f69da1. Only TASKS.md overlapped and a trial tree comparison was clean. The newer changes concerned Windows installation checks and task bookkeeping. Status changes stay on the task branch. No push to main, queue, release, version change, full GitHub run or merge into main. All task pushes carried `[skip ci]`.

### Independent check before the first stop

The independent reviewer checked all 31 initial Full pictures against the earlier photos. They found the seat, switchboard, exposed rams and lower tractor convincing. They flagged the climb between decks, hard-to-read instruments, similar dashboards, dark outside glass and sparse steering and tipping detail.

I found that the grating openings still lay over a roof beam. I moved the flights to the inside of that beam, added through-deck handholds and tested a 360 × 420 mm vertical passage from each landing through the structure. This is a geometry check, not an access safety standard. I also raised the instruments above the dash, removed the sample 80 km/h reading in favour of parked needles, and separated the hoist and lift indications. The glass remains dark from outside. Both use a common truck control layout. The rear heat protection, visible plumbing and drives are still simplified.

Local results on Linux with Blender 5.2.3 were 204 passing tests from the joined branches and seven passing Full checks in `tests/test_full_carriers.py`. The latter took 50.33 seconds on the last timed run. The local precheck passed, including a retry with release lookup after the sandbox blocked that read. Its plan is an estimate. No GitHub run was requested.


The first page had 51 pictures including the new landing and through-deck view. All image paths and local links checked. Stop here for the owner before the other machines.

READY FOR THE LEAD: 1042f
