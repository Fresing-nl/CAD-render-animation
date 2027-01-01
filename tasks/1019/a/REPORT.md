# 1019a · Engineering report

[Three trucks and the drive clip](README.md) · [References](REF.md) · [Body handover](../LINES-API.md) · [Original survey](../REF-connections.md)

## Scope and base

Codex, GPT-6. The requested picker was GPT-6.3 Astra at High. This environment did not expose a picker label or an effort setting. High fits this work because a connection can look right and still pull apart on a turn.

The comparison starts at `4d8ee0fab` on `task/1019a-lines-two-ends`. This includes the body branch through `d6b60b4c3`, the cab branch through `31a7a7a50`, then main through `99dbb27a6`. The joint layout keeps both the hydrogen storage and the crane and body clearances. Only the running line and the request to the body makers went to main.

## What changed

- The makers and the assembled check share the same pipe paths. Each line has an installation record separate from the fitted parts. A missing return, swapped socket, different node, wrong medium, changed diameter, non-finite length, bend below the minimum or entry over 2 mm out fails with a reason. The end directions point out from the fittings. Moving runs retain their cut length by varying the depth of a loop.
- The eight fixed runs pass under the crossmembers in clips. The layout reserves the rail webs and crossmembers. The right-hand circuits change with the power unit. Fuel senders, battery, urea and traction pack fittings now terminate at frame connections. The two air tanks have separate valve feeds. The PTO pump has two couplings. A fitted silencer or upright stack takes the downpipe at its inlet instead of midway round the inlet bend.
- The hot water pipe goes round the fan. The lower return approaches the cooler from below. Separate water and charge-air legs, vent and hot-side branch use the engine and cooler placements. The charge-air bends clear the floors in the cab integration tests. The electric pump has a manifold. A direct electric axle has three separate phase leads per motor.
- Both rear lamp cables meet grommets and harnesses. The steering box has two hoses to its manifold. Each brake and speed pickup goes to its own valve or socket, and lock hoses go to solenoids. The loader's oil tank clears the slew cylinder on the integrated body branch. This last change was already there when the two branches were joined.
- The frame carries the bumper shoes and step hangers on bolted feet, the radiator on its saddle and the trailer panel on a bearer. The rear underrun brackets have packing plates. The tilt cylinder has a pin between clevis ears. The cab supplies the front hinge and rear spring brackets. The step and shoe locations follow the cab recesses. The dimensions without a maker sheet are estimates.
- More room above the rear tyres, lower front air spring seat, shorter sliding piston and a rod inside each conventional damper. The older saved Normal geometry keeps its original guard dimensions.
- The drive calculation uses input turns, signed gear ratio, final reduction and each wheel's steering arc. It checks for exactly one shaft input at each driven axle, except the direct electric drive. It handles neutral, reverse, driven front and through axles, differential locks, hub stages, retarder sign and pump engagement. It uses the application's wheel, suspension, joint and placement code. The service pose takes roof accessories along and routes five constant-length lines beside the cab hinge.

## Repeating the checks

Use the project Python with bpy from the repository root and `PYTHONPATH=.`. All checks here are local.

- `python tasks/1019/a/measure.py` draws specifications with seeds 0 through 9,999 over all six modular cabs. The original seed lists can also be supplied as three JSONL files, distributed by seed modulo three. It assembles the connection records and evaluates the drive. The suite takes the first 300. The random sample alone did not choose hydrogen, gas or direct axle motors, so those have separate cases.
- `python -m pytest -q tests/test_truck_lines.py tests/test_truck_motion.py` covers the loader from `tools/build_check.py`, raw loader parts, deliberate faults, gear sums, actual shaft joints and slide overlap, wheel arcs, actuator limits, guard meshes, suspension and tilt. The loader has six brake hoses, two steering hoses and two rear lamp cables. The detailed scan returned no findings on the assembled loader. The extra test checks the raw pieces before the budget pass can thin them away.
- `python tasks/1019/a/clearance.py` checks the tube surfaces against the listed steelwork, tyres, fan blades and shroud before thinning. Three trucks, rest and both stops, 0.35 radians of steering away from rest. The extra electric 6×2 exposed the two thermal returns grazing a spring hanger. Moving both unions forward and outboard cleared all nine samples.
- The five existing drive, floor, chassis, axle and integration files initially gave 181 passes and six failures. Three charge-air bends touched the floor or tunnel. Guard heights differed across levels, and two saved Normal prints had changed. The six floor checks and all ten selected Normal, frame and wheel-fit checks passed on rerun. No reference prints changed.
- For pictures, compile the small depth renderer as described in `pictures.py`, use a fresh review folder, then run `pictures.py long_round site electric` and `clip.py`. The drawings use the project parts with coloured routes projected over them. The 108-frame H.264 clip is six seconds at 18 fps. It uses split parts, the actual shaft joints and the travel limits. The paint stripes and counters are viewing aids. The cab views use the service pose at 87% of the tilt stop.

## Independent checks

The tester worked outside the checkout. The first pass found a front sensor lead that pulled tight at droop, a posed network that could disguise an already missing or misplaced end, and tyre and leaf-pack crossings. The new solver checks the unposed installation first. The moving runs now have a longer sensor loop and different bends for dual wheels. The first pictures also hid the rear connections.

On the second comparison with the photographs, the tester identified a floating pair of amber beacons, a gap under the socket stand, fuel and urea in the electric legend and brake endpoints hidden behind tyres. The roof accessories now tilt with the cab, the stand has a bolted bearer, the legend follows the installed power unit, and a wheel-off picture names the four fittings. Numbers on the underside views correspond to the individual connection lists.

## What the evidence does not establish

- The 10,000 checks cover the registered circuits and reserved geometry. They do not prove every mesh pair is clear on every possible build. The separate mesh run samples three chassis. A service trace can be checked up to its manifold without establishing a continuous path through every casting or the rest of the vehicle.
- Remaining work from the survey includes the complete compressor and dryer distribution, the onward fuel, dosing, intake and exhaust-treatment connections where no matching unit is fitted, internal engine and electrical harnesses, auxiliary hydraulic hub feeds, retarder water and the self-contained body systems. A frame union is the handover to the body makers. See the [request](../LINES-API.md) for fire equipment, cranes, lifts and working bodies.
- The sums and motions use drawing ratios and estimated stroke allowances. They do not certify a particular manufacturer's gear set, hoses, brakes or load ratings. Linkage eyes, the walking beam, folded guards under every body, belt clearances, all cab suspension combinations and the hydraulic and independent struts still need individual checks across their full swept volumes.
- The clip exercises the rig functions directly. The ordinary editor has no new drive control. The dedicated service pose handles hinge looms. Other callers of the legacy cab drawing still use its rear loops. The later cab and body work needs to use the same hookup.
