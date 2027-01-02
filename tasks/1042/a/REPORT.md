# 1042a – Trailers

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
