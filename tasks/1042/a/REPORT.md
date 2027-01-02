# 1042a – Trailers

**JOINED** · The first two trailers are ready for [the owner’s look](../../1042_page/a/README.md). [Engineering checks, limits and timings](#two-machines-for-the-first-look) follow the join notes.

## Design

Join the eleven branches on dd6826b91 in the listed order. Keep the current frame interfaces and drawing levels. Only the three-axle curtain trailer and the steered low loader go on to Full for this look.

The independent reviewer collects real pictures and drawings in scratch and compares the two joined models against them. I own the repository files, including REF.md and the ranked findings. Positions are metres behind the coupling, left and up. Use the existing trailer modules, hinges and moves.

- **0884d** Kept the current truck rig, Traffic wheel and variable neck clearance. Combined them with the detailed wheels and painted beams. 29 chassis tests passed. The list writer changed crane key counts in the steps dump on Linux. Neither trailer branch nor chassis touches those cranes. Kept the main dump. Clean dd6826b91 produced the identical local file (Git blob 84a39b373).

- **0884e** Kept current hinge and spin handling, field groups and chassis detail. Used the new closed bodies, lockers, door clearance and conditional choices. Two high-volume tests failed until the thin ladder frame asked for the axle and tyre data used by the detailed beams. All 92 now pass.

- **0884f** Merged body and load poses, arm clearances, the two reports and the design count. Kept the truck container helper and the existing x hinges. The two wells registered as coil have different sections and loads. The 420 mm flatbed well is coil_deep, the adjustable 300 mm curtain well keeps coil. 57 open-body tests and the trailer catalogue count passed.

- **0884g** Current assembly already keeps shared pivots. Kept its bake code, wheel detail and spin handling. Added the lighter large groups, longer neck clearances, new support rules and both kinds of load positioning. The independent suite found 22 cases where sizing a rack too early failed. The load now waits for its supports. 85 + 101 passed.

- **0884h** Kept main’s cab, rear lights, low coupling, body reach and hinged parts. The former recovery winch was gone, so the carrier uses the electric winch in _rooms. Cached the truck cargo mesh before paint. Five-axle twin wheels exceeded the Traffic limit by five triangles. They use the existing grouped tyre in Traffic now. 77 carrier tests and 5 truck and catalogue checks passed.

- **0884i** Retained the low lamp bar and added the narrower plate carrier. Wheel openings divert markers without putting them on unsupported sections. The two car_box bodies collided at import. The small open utility body is now small_box. Its own mass counts behind a ball. 138 tests passed.

- **Connect the overrun brake and clear the steel** The two missing pairs of flap brackets and the silo inlet and tee already came with the newer code. Five new regression cases failed at Close-up. Moved braces to the faces of the legs, clipped pipe height, routed hoses on longer bends and ended lamp cables at plugs on the arms. The overrun lever pulls an equaliser for the paired cables. All five checker cases and the 138 small-trailer tests passed. No change to checker allowances.

- **0884k** The app’s vehicle_loads protects user objects. The incoming panel and its operators use on_trailer and fr_trailer_load to avoid both collisions. Regenerated the settings, tour, functions and PC-check lists with those names. Kept the existing truck materials and added four missing cargo finishes. Load-dependent quantities wait for bed space. Cradled cable drums and drums filling a deck are distinct. Removing a temporary vehicle left straps behind in all three orientations until take_off explicitly cleared them. Added cleats, pins, hook returns and a test at both ends on two beds. The test exposed a corner cut across the rail at shallow turns. It is now retained. 24 core and 12 Blender tests passed.

- **0884n** Kept main’s part placement, spin, light and detailed axle shapes. Names for support reactions, travel by angles, payload envelopes and the node carrying a blade are separate from boat stands, categorical poses, excavator reach and car mass. A 20.7 t fifth-wheel reaction exceeded the three-axle tractor’s 19 t. The current 8x4_pusher with the same rear layout has 25 t available and replaces the branch’s second drawing. Verified 62 wind tests including Blender placements. Wind forces and road bends remain outside this transport preview.

- **0894c** Kept the current winch, checked roof clearance before fitting and retained the sheet cache. The test now builds the current city van with its own design. The deck planner reserves up to 15 mm more over a tilted roof for the 100 mm slices used during movement. The previous five-car fit is retained. 112 passed.

- **0884l** Kept the six published truck tables and the bus selection. Applied the neck and short overhang rules locally. Seed 94 exposed a drawbar combination of 18.97 m including projections. Both automatic choices and a fixed truck now respect the 18.75 m limit or the applicable long set or permit limit. Recorded the never-published trailer table on this baseline. 50 passed. Final proof follows the builds.

- **0884j** JOINED. Kept the current road height, carried objects and wheel blur, and added the sequencing and refusal callbacks. Combined motion settings, tour lists and the earlier curtain and container door tests. Wheel-driven shafts no longer get manual moves. Reduced the protruding flag and hinge ears on the powered truck lift and advanced its shape cache so the plate stops within 23 mm of the road. 44 Blender tests passed. The native timing under concurrent rendering was long. Checking the test groups next.

- **Refresh the branch from main** Integrated origin/main 1a0f69da1 after the joins. The list driver retained all eleven rows and the running 1042a row. The additional settle passed. No edits to the incoming CI tools.

- **Build the two working trailers in Full** Ten geometry and mechanics tests and two Blender rig tests passed. A separate 10,000 Full settings passed their round trips. The lateral steering sweep first found the rear guard at full lock. Moving it back 220 mm cleared both tyre paths at all 25 samples. No new checker exceptions.

- **Fit library cargo to its transport supports** The fitted RIB hull retains its bunk contact and uses the boat library’s console, wheel, screen, throttle and seat. The truck, bus, excavator and van use library designs fitted to the planner’s dimensions. Transport equipment is static, with the original light groups stripped. A test caught excess triangles on both machine carriers. The shared distance reducer now leaves space for chains. Ten targeted transport tests, the cover-choice test and a new cargo regression passed. The unmerged 1042g estate at eb363607f also reached the deck in a separate checkout with its wheels on zero. No sibling code imported. Classes without a registered body still use fitted shipping covers in their paint colours. This leaves bare passenger cars dependent on 1042g. Other fitted hulls keep their own transport geometry.

- **Show both trailers from matching cameras** The page has 56 rendered views, each under 300 kB. Checked the local links and added the generator choices and order of movement to the guide. The 25 positions of each of the 22 control pairs produced no checker findings. The first 0884l run reported zero faults in 10,000 combinations, including 1,298 long curtains and 251 deep loaders.

- **Centre steering when rebuilding a detached trailer** The saved 45° check left the moving copy turned after the fixed drawing had centred its wheels. A failing regression now passes with the other ten geometry checks. Split the long Blender motion file into 25 basic, 8 sequence and 11 road tests. All passed with recorded estimates of 86, 153 and 109 seconds. The guide and search checks passed all 32 cases.

## Two machines for the first look

[Page with the same cameras before and after](../../1042_page/a/README.md) · [Sources](REF.md) · [Independent inspection](FINDINGS.md) · [Progress](PROGRESS.md)

**Scope.** The eleven joins above are on the task branch only. The first two Full builds use the existing designs and the app’s part placement, wheel, paint, lamp, animation and caching code. Other trailer designs stay at their earlier levels. No new checker allowance. Stop here for the owner. The lead handles the queue and integration. Zero CI runs requested. Every push used the skip marker.

**Reproduce.** In the generator use Curtain side, smooth, three axles, 2.70 m body, sliding cloth roof, straps and no drop boards. Choose side guards, air tanks, a spare and the pallet box. On Deep loader with a goose neck use the detachable neck, beam axles and three forced-steered lines. Select Full explicitly. The exact choices are in [the test](../../../tests/test_trailer_full.py). For the photos the studio uses a common blue and a separate neutral material pass.

### How the first thirty points were used

- **1, 7–15, 24–28.** Each side has 25 running carriages, webbing, hinged catches and hooks. The two leaves of each bay meet at a crease of constant developed length. The roof runs on 20 bows. The header unlocks first. Four rows of loose boards lift off their supports and lower inside before three middle pillars swing. Four lock rods turn with cams before the doors fold back. Added front fittings, flap hardware, pallet contents and rear details. The folded fabric is regular and stiff. The post motion shows their release, without a second run along the rail.
- **2–6, 17–20.** The parked check shows the fifth-wheel wedge driving a yoke and opposed cylinders. Oil passes through detachable couplers, pipes clipped to the inner beams and branch fittings to steering cylinders. A pin joins each steering arm to the transverse rod. The neck has a valve bank, gauges, reservoir and a separate chock locker. The supports land first, then safety bolts and lines retract. The crosshead raises the hooks 178 mm and the neck travels 4 m with its equipment before two ramps unfold.
- **16, 21–23, 29–30.** The bogie has a centre trough, the well has flush end caps, replaceable deck panels and six pairs of recessed eyes. Lamp bezels surround the optics, warning-board posts sit behind the striped faces. This is a conventional beam bogie. The trough floor stays above those beams. It does not have the 550 mm deep pocket of the pendulum reference.

### Dimensions and checks

Distances in metres and forces in equivalent tonnes, on level ground with centred loads. Compare the labelled rows in [REF](REF.md). Published targets and drawn values are rounded. The two examples combine equipment from different sheets.

| Dimension | Source | Drawn |
|---|---|---|
| Curtain nominal length, width, overall height | K1/K2 · 13.62, 2.55, 4.00 | 13.60, 2.55, 3.97 |
| Pin height, axle pitch | K1 · 1.05–1.20, 1.31 | 1.15, 1.31 |
| Well length, width, deck height, neck including nose | L1 · 7.55, 2.74, 0.375, 3.75 | 7.55, 2.74, 0.375, 3.75 |
| Bogie pitch and deck | L3 · 1.36, 1.01 | 1.36, 1.00 |
| Conventional steering lock | L2 · 45° | 45° each way |
| Empty mass | K1 · 5.94, L6 · 16.50 | 5.93, 16.48 |

All those comparisons are within 2%. Length compares the nominal curtain bed with the quoted inside length. Clear opening width, tyre spacing, hose paths, pin bores, rates for changes of length, ram sizes and centre of gravity are estimates. The low loader keeps the app’s 235/75 R17.5 twins. L1's pendulum trailer has 245/70 R17.5s. No scaling of unlabelled drawing details.

| Trailer and load | Pin | Axle group | Per axle, equalised | Assumed payload arm from pin |
|---|---:|---:|---:|---:|
| Curtain, empty | 1.2 | 4.7 | 1.57 | — |
| Curtain, 20 t | 7.6 | 18.3 | 6.10 | 5.20 |
| Low loader, empty | 6.8 | 9.7 | 3.23 | — |
| Low loader, 20 t | 16.6 | 19.9 | 6.63 | 6.375 |

Moment balance uses a 7.63 or 12.41 m arm to the middle axle. Empty weight acts halfway from pin to rear. Group limits used here are 24 t on the road and 36 t on the heavy permit example. Both reactions stay positive. For a centred load the projected centre stays within the support triangle through 25 pitch positions using a conservative 4 m centre height. The app’s air adjustment is −70 to +100 mm. The conventional L2 catalogue quotes 270 mm total travel. These checks cover the app’s travel. Dynamic stability, side slopes, braking loads and hydraulic pressures remain outside the model. The numbers are for a scene, unsuitable for planning a real transport.

### Verification

- The new Full tests compare static and jointed geometry vertex by vertex at both ends. They check pin and group reactions, constant fold length, cylinder overlap, parking shoes on the road, clear hooks and ramps, and tyre clearance at both steering stops. The Blender tests find five grouped motions on the low loader and eleven on the curtain trailer and exercise representative sliders out and back.
- [Sweep script](sweep.py) checks paired positions of seven curtain controls and two neck controls. Run with the repository’s Blender Python. It samples 25 opposed positions per pair. It also checks 25 parked steering angles from −45° through +45°. The rear guard originally touched a tyre at both locks. Allowing 800 mm behind the last axle gives at least 35 mm clearance. The parked angle is shared across steered lines. Driving uses the existing path steering. Return the preview to zero before detaching.
- The paired samples exercise the existing 1023g checker. They do not prove every possible combination of independent controls or every sub-millimetre fit. The separate `--random 10000` pass checks edits, motion fractions and write/read round trips for 5,000 Full settings per machine. It passed. It does not draw 10,000 meshes.

### Cost

One construction on a pinned Linux CPU with Blender Python. Seconds include Python geometry generation. Other checks and renders ran concurrently, so the timings are indicative. Far counts are exterior triangles, with 24 reserved for lights from the limit of 300. Traffic and Normal limits are 6,000 and 60,000 respectively.

| Build | Earlier triangles | Now | Earlier seconds | Now |
|---|---:|---:|---:|---:|
| Curtain Far shell | 228 | 228 | — | — |
| Curtain Traffic | 4,722 | 4,722 | 0.181 | 0.141 |
| Curtain Normal | 41,171 | 41,171 | 1.099 | 0.986 |
| Curtain Close-up | 122,284 | 122,284 | 3.545 | 2.488 |
| Curtain Full | — | 172,692 | — | 2.528 |
| Low loader Far shell | 248 | 248 | — | — |
| Low loader Traffic | 2,772 | 2,772 | 0.289 | 0.526 |
| Low loader Normal | 30,753 | 30,749 | 1.343 | 1.337 |
| Low loader Close-up | 93,424 | 93,423 | 5.632 | 5.540 |
| Low loader Full | — | 141,222 | — | 3.496 |

Mass and rear clearance apply at all viewing distances to keep the same vehicle throughout a shot. The guard correction extends the low loader outline by 220 mm at the rear. Full is opt-in. The curtain adds 334 individual motion nodes, grouped under the controls of the whole mechanism.

### Handoff

- The brief specifies GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose a verifiable picker label or effort setting. High effort is appropriate for these joins and geometry checks. A second pair of eyes on the source drawings and the parked steering model would be useful.
- The 262-case trailer, carrier and car-deck run had 259 passes and three failures. Both 1,548-triangle machine loads exceeded their 1,500-triangle Traffic cap. The default unregistered car body also looked the same as the white shipping cover. All three passed on targeted reruns after the reductions and paint fix. The additional library cargo regression passed. The 50 random-generator tests passed again after the mass corrections.
- Deferred for the lead and the next round are bare bodies missing from the registered car library, checking further original drawing details and the owner’s comments on these two. The other models have not been lifted to Full.

- **Separate the load picker from vehicle presets** All 189 CI helper tests passed locally. The first precheck caught the duplicate order 1038. Moved just the incoming load picker to 1038.5 after presets. Rewrote the functions dump with identical bytes and verified all three function-list tests. Removed trailing spaces from six imported boat specifications. The second 10,000-combination proof produced the same counts with zero faults.

- **Hand off the first two trailers for review** The local ci_precheck passed with GitHub release metadata. It generated a plan only. The version, next stamps and tour versions stay with the lead. Verified all eleven required branch tips are ancestors, all first-parent work commits carry the skip marker, the review links resolve and git diff --check against main is clean. Stopped at the two-machine review point.

READY FOR THE LEAD: 1042a
