# 1017j – Cab checks

[Pictures and the independent comparison](../../1017_page/j/README.md)

## Choice and movement

There are 19 sizes, each with a left and a right driving position. For each of those 38 rooms I resolved Work truck, Comfort and Show truck, then tried 200 mixtures across the rooms. I counted the meshes at Full, reusing identical part IDs and dimension keys and counting mirrored copies twice. The sum of the largest choice in each slot bounds any mixture of those three sets in the same room.

| Choices | Inside | Behind panels |
| --- | ---: | ---: |
| Work truck | 231,922 | 119,476 |
| Comfort | 244,254 | 131,256 |
| Show truck | 262,714 | 135,344 |
| Largest choice per slot | 263,146 | 135,344 |
| 200 mixed cabs | 256,430 | 132,524 |
| Limit | 350,000 | 250,000 |


[Repeat the count](measure.py) with the project's bpy Python. The 200 mixed cabs use seed 1017 for the sequence. Accessories have a separate stress check in `test_cab_details.py`. Even with the Show truck interior, four 48-character neon plates, six gathered curtains and the other items in that test, the total stays below 350,000.

The fit checks include the ends and middle of the controls’ travel. The app’s Figure reached each grip, the wheel and both pads separately in all 38 rooms. The leg check uses the shoe length and ankle height, an 80 mm knee allowance at the dashboard and 60 mm at the tunnel. This is a reach check on one body size. It does not certify every possible driver or every simultaneous combination of joint angles.

The first independent mesh pass found the lever by the armrest, a seat release against the mat, drawer and divider clearances, and supports near the pedal travel. The joined tests retain the four limiting examples alongside the separate tests of seats, bunks, door hinges, lifts and controls. The dash supports move outboard over raised footwells. A bunk fitting follows the lower bed's lift. The door pocket follows its own leaf. A hang-up on the front tilt support and the second engine and fan under the bonnet were duplicate parts. Full now uses one of each.

## Build and view

I compared the tested starting point `0ef96840c` with the assembled code at `175dbeb27`. Each fresh Python process used the same core, bpy 5.2.3 and the same truck. I timed `truck_frame.make(sp, "full")` after creating `sp` with `vehicles.new("truck", design="truck_long_round", seed=3, quality="full")`.

| Measurement | Before | Assembled |
| --- | ---: | ---: |
| Make a Full truck, wall time | 24.16 s | 24.58 s |
| Parts | 2,203 | 4,621 |
| Triangles in the complete truck | 424,033 | 721,403 |
| Median frame time, first pass | 123.5 ms | 178.7 ms |
| Median frame time, reverse test order | 112.7 ms | 219.8 ms |

For each turn I combined the truck's vertices and indexed triangles, centred the model and drew it through 360 degrees in 60 steps at 1280 × 720, with five warm-up frames. I timed the depth-tested OpenGL draw through `glFinish` on Mesa llvmpipe with a single software thread. I ran before, assembled, assembled, before. These timings include rasterization. Blender's window, material shaders and a hardware GPU would give different results. A first comparison while tests were running took 31.76 and 34.11 s to build. The table uses the quieter repeat.

## Ten complete trucks

I used the 1023g checker from `cf568e1eb` on `truck_frame.make(spec, "full")`, with seed 3 and a few personal things. Each row uses the actual selected size. I repeated the affected rows after changing the water pipes. The table covers the complete model, including rear lighting, brakes, running gear and bodywork.

| Cab | Drive | Set | Parts | Triangles | Checker rows |
| --- | --- | --- | ---: | ---: | ---: |
| Long round, high | Left | Show truck | 5,080 | 767,831 | 25 |
| Electric, low entry | Right | Work truck | 3,762 | 567,335 | 21 |
| Old bonnet, day | Left | Comfort | 3,880 | 625,063 | 24 |
| Town, crew | Right | Show truck | 5,461 | 750,119 | 22 |
| Site, day | Left | Work truck | 4,564 | 629,574 | 19 |
| Long square, high | Right | Comfort | 4,785 | 738,193 | 24 |
| Electric, day | Left | Show truck | 4,139 | 588,995 | 30 |
| Town, day | Right | Work truck | 4,549 | 613,975 | 18 |
| Long round, extra high | Left | Comfort | 4,772 | 746,844 | 25 |
| Old bonnet, sleeper | Right | Show truck | 4,682 | 710,274 | 23 |

### Reading the cab rows

* **Track release and carriage plate.** The bent release enters the seat carriage at both rail pivots. It turns with the runner. The plate is solid across those pivots, without separate drilled sockets. This is a local joint in the seat. The floor test checks that the release clears the mat.
* **Brake and accelerator return springs.** Three tight turns wind around the hinge pin, with a short tail at each end. The checker reports neighbouring turns and the bent ends of the same wire. Each pedal is also checked against the dash foot and mat at rest, halfway and at the stop.
* **Air spring hose, washer feed hose, charge cord and bottom hem.** These are short returns on the seat valve line, the feed to the washer tee, a coiled lead and the stitched edge along the folds of a curtain. The reported spans belong to the same part in each case. The results can include local folds in the tube mesh. They are retained for the individual detail passes.
* **Air conditioning pipe and foot pan.** The condenser line stops 54 mm short of its nearest sheet on the electric day cab. The checker names that surface because it is closest. The line needs a termination on the outside circuit. It does not enter the foot pan.
* **Engine tunnel rear and cab rear beam.** Both come from the original outside shell and rear suspension in `cab_kit.py`. The black back closure extends into the cross beam. This is a genuine overlap in that older detail. The inside service lid and bunk box are separate parts.
* **Fuel tank and cab rear spring plate.** The tank under the crew cab reaches the spring mounting plate by 10 mm. This is the existing external mounting clearance. It is separate from the header tank under the front floor.
* **Fan cap and ferrule.** These are the centre fittings at the fan hub. **Front cross tube and fan blade** is a real remaining frame and driveline conflict on the electric truck. It also occurred before the cab edits. The bonnet check concerns the second fan and engine from the old cab.
* **Hoses at the stepped floor.** The first fit put the high tank and cooler into the floor. Lowering the tank brought hoses into the blade sweep. The new route follows the side of the shroud and starts at a shorter pump elbow. The regression checks mesh contact with the actual blades, floor and lid in town, site and square cabs. The hose connections and the shroud have simplified seats.

The other rows concern the lock and brake lines, rear lamp leads, shifting rod and steering gear, body motor and drum wiring and trailer connections. None belongs to a joint between the six cab assemblies. Their names and counts follow, including repeated left and right findings.

| Finding | Parts | Rows |
| --- | --- | ---: |
| Crossed lines | MOTOR WIRE, DRUM DRIVE CABLE | 6 |
| Loose end | AIR CONDITIONING PIPE, FOOT PAN | 1 |
| Loose end | BRAKE HOSE, CHASSIS RAIL | 29 |
| Loose end | BRAKE HOSE, ENGINE MOUNT | 1 |
| Loose end | BRAKE HOSE, STARTER | 5 |
| Loose end | BRAKE HOSE, TRAY MOUNT | 2 |
| Loose end | LAMP CABLE, CHASSIS RAIL | 20 |
| Loose end | LAMP CABLE, REAR LAMP ARM | 20 |
| Loose end | LOCK HOSE, AXLE HOUSING | 2 |
| Loose end | LOCK HOSE, BRAKE HOSE | 7 |
| Loose end | LOCK HOSE, TORQUE ROD EYE | 1 |
| Loose end | SHIFTING ROD, CHASSIS RAIL | 2 |
| Loose end | STEERING HOSE | 1 |
| Overlap | ENGINE TUNNEL REAR, CAB REAR BEAM | 2 |
| Overlap | FUEL TANK, CAB REAR SPRING PLATE | 1 |
| Self crossing | ACCELERATOR RETURN SPRING | 10 |
| Self crossing | AIR HOSE | 12 |
| Self crossing | AIR SPRING HOSE | 6 |
| Self crossing | BOTTOM HEM | 8 |
| Self crossing | BRAKE RETURN SPRING | 10 |
| Self crossing | CHARGE CORD | 9 |
| Self crossing | LAMP CABLE | 20 |
| Self crossing | TRAILER CABLE | 12 |
| Self crossing | WASHER FEED HOSE | 2 |
| Through steel | FAN CAP, FAN | 10 |
| Through steel | FAN FERRULE, FAN | 10 |
| Through steel | FRONT CROSS TUBE, FAN BLADE | 2 |
| Through steel | TRACK RELEASE, CARRIAGE PLATE | 20 |
| **Total** | | **231** |
