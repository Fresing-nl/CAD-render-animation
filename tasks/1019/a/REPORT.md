# 1019a · Engineering report

[Three trucks and the drive clip](README.md) · [References](REF.md) · [Body handover](../LINES-API.md) · [Original survey](../REF-connections.md)

## Scope and base

Codex, GPT-6. The requested picker was GPT-6.3 Astra at High. This environment did not expose a picker label or an effort setting. High fits this work because a connection can look right and still pull apart on a turn.

The comparison starts at `4d8ee0fab` on `task/1019a-lines-two-ends`. This includes the body branch through `d6b60b4c3`, the cab branch through `31a7a7a50`, then main through `99dbb27a6`. The joint layout keeps both the hydrogen storage and the crane and body clearances. Both source branch heads remained unchanged on the last fetch. A final merge from main through `2ca736a42` added lead and task notes only. Only the running line and the request to the body makers went to main.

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
- `python tasks/1019/a/clearance.py` checks the tube surfaces against the listed steelwork, tyres, fan blades and shroud before thinning. Four chassis, rest and both stops, 0.35 radians of steering away from rest. The extra electric 6×2 exposed the two thermal returns grazing a spring hanger. Moving both unions forward and outboard cleared all twelve samples. The trucks were the site 6×4, the road 4×2, the electric 6×2 and the electric 4×2.
- The five existing drive, floor, chassis, axle and integration files initially gave 181 passes and six failures. Three charge-air bends touched the floor or tunnel. Guard heights differed across levels, and two saved Normal prints had changed. The six floor checks and all ten selected Normal, frame and wheel-fit checks passed on rerun. No reference prints changed.
- The wider frame checks found pipe clips at the gearbox foot, power take-off and retarder and a pipe crossing the shaft support on the town truck. The bundle now starts 1.545 m behind the front axle. Both dryer connections take air from the back of their tanks. The raised shaft support clears the bundle. All 11 cases passed on rerun with `python -m pytest -q tests/test_truck_drive.py -k 'test_it_cuts_into_nothing_on_the_frame or test_the_exhaust_goes_on_to_what_is_there'`.
- On the tall six the belt mesh gave 72 self-overlap entries and touched all six pulley rims. The detailed belt now sits between the lips and the back idler has the 13-litre setting. The new tall-six test builds the engine front and compares the belt triangles with themselves and with each pulley. The same check on the full unthinned Close-up parts of four_5, six_9, six_11, six_13, six_16, old_12, gas_13 and v8_16 returned zero for each. The belt remains a stationary surface and the fan has a separate bearing.
- For pictures, compile the small depth renderer as described in `pictures.py`, use a fresh review folder, then run `pictures.py long_round site electric` and `clip.py`. The drawings use the project parts with coloured routes projected over them. The 108-frame H.264 clip is six seconds at 18 fps. It uses split parts, the actual shaft joints and the travel limits. The paint stripes and counters are viewing aids. The cab views use the service pose at 87% of the tilt stop.

## Measurement

Linux, Python 3.13 and bpy 5.2.3. Each pair of workers met at a barrier before starting each build. From each checkout run the same [comparison script](compare.py) with the same empty directory and a different worker number, 0 at the base and 1 on the branch. A cold build has its own empty cache. A warm build uses the same cache as the preceding build. Times in seconds are sums across the default road, site and electric specifications. The site drawing on the owner page has a different axle choice.

| Detail | Base cold | Branch cold | Ratio | Base warm × 3 | Branch warm × 3 | Ratio |
|---|---:|---:|---:|---:|---:|---:|
| Full | 148.103 | 144.442 | 0.975 | 30.736 | 30.793 | 1.002 |
| Close-up | 155.965 | 158.416 | 1.016 | 3.027 | 3.423 | 1.131 |
| Normal | 236.378 | 239.180 | 1.012 | 1.260 | 1.255 | 0.996 |
| Total | 540.446 | 542.038 | 1.003 | 35.023 | 35.472 | 1.013 |

These are the paired results at `462461079` before the last pipe, support and belt adjustments. The CPU ratios overall were 1.003 cold and 1.002 warm. The first Close-up warm total exceeded the 1.10 target. For that reason I repeated the paired Close-up measurement at `2849baa51` with `close 15` after the two script arguments, before the belt adjustment. The 45 warm builds took 43.196 s on the base and 43.789 s on this branch, **1.014×**. Wall time by truck was 0.993× road, 1.027× site and 1.013× electric. Median paired ratio was 0.998×. CPU totals were 17.669 and 17.486 s. The three cold builds took 258.935 and 229.736 s respectively. The repeated Close-up counts were 266,703, 270,981 and 286,860. Other processes shared this machine during these measurements.

| Placed triangles | Road | Site | Electric | Ceiling |
|---|---:|---:|---:|---:|
| Full | 732,617 | 636,642 | 632,400 | 1,500,000 |
| Close-up | 266,985 | 271,531 | 287,072 | 300,000 |
| Normal | 52,193 | 56,633 | 51,573 | 60,000 or 64,000 for site |

The final 10,000 seeded layouts contained **370,291 lines**. The installation checks and drive input checks returned no faults. The layouts covered six cab designs, seven engines and ten axle arrangements. There were 429 electric and 63 bonnet trucks. The individual circuit counts were 105,130 brake air, 63,059 low voltage, 60,902 sensor, 48,570 fuel, 36,812 coolant, 20,000 steering oil, 19,142 charge air, 9,571 urea, 3,835 high voltage, 3,128 hydraulic oil and 142 exhaust. The three drawings use 34, 44 and 55 individually identified runs, respectively.

## Independent checks

The tester worked outside the checkout. The first pass found a front sensor lead that pulled tight at droop, a posed network that could disguise an already missing or misplaced end, and tyre and leaf-pack crossings. The new solver checks the unposed installation first. The moving runs now have a longer sensor loop and different bends for dual wheels. The first pictures also hid the rear connections.

On the second comparison with the photographs, the tester identified a floating pair of amber beacons, a gap under the socket stand, fuel and urea in the electric legend and brake endpoints hidden behind tyres. The roof accessories now tilt with the cab, the stand has a bolted bearer, the legend follows the installed power unit, and a wheel-off picture names the four fittings. Numbers on the underside views correspond to the individual connection lists.

## What the evidence does not establish

- The 10,000 checks cover the registered circuits and reserved geometry. They do not prove every mesh pair is clear on every possible build. The separate mesh run samples four chassis. A service trace can be checked up to its manifold without establishing a continuous path through every casting or the rest of the vehicle.
- Remaining work from the survey includes the complete compressor and dryer distribution, the onward fuel, dosing, intake and exhaust-treatment connections where no matching unit is fitted, internal engine and electrical harnesses, auxiliary hydraulic hub feeds, retarder water and the self-contained body systems. A frame union is the handover to the body makers. See the [request](../LINES-API.md) for fire equipment, cranes, lifts and working bodies.
- The sums and motions use drawing ratios and estimated stroke allowances. They do not certify a particular manufacturer's gear set, hoses, brakes or load ratings. Linkage eyes, the walking beam, folded guards under every body, fan drive and belt motion, all cab suspension combinations and the hydraulic and independent struts still need individual checks across their full swept volumes.
- The clip exercises the rig functions directly. The ordinary editor has no new drive control. The dedicated service pose handles hinge looms. Other callers of the legacy cab drawing still use its rear loops. The later cab and body work needs to use the same hookup.

## Local status and handover

Both new test files have recorded times from `tools/ci_status.py --time`. The joint rerun passed 21 tests and the added tall-six regression passed separately. The 300-truck suite sample remains in place. The six-second clip decoded to 108 frames at 1280 × 720 and the page lists agree with the 133 numbered routes. The last belt adjustment does not change the numbered routes. The pictures were drawn before that adjustment.

`python3 tools/ci_precheck.py` passed locally. GitHub release enumeration was unavailable and the check used the main fallback. The output also notes the unchanged 0.2.755 version, the combined branch's road_vehicles tour record, pending stamps and unrelated groups without recorded times. The lead owns the version and landing stamps. No release or tour record was rewritten here. All pushes used `[skip ci]`. Awaiting the owner's look at the pictures and clip. No full CI run, queue entry or merge into main.
