# 1042c · Boats and work ships

## Design

Join 0892c, d, e, f and 0890e1 in that order. Keep current ship limits, frame tests and hardware fixes. The independent reviewer compares the two-pod harbour tug and the long-foredeck crew vessel with reference pictures and drawings. No repository edits by the reviewer. The worker owns code, tests, pictures and reports. Distances are in metres, turns in degrees, water at z = 0.

## Joining on main 897ab9246

- 0892c · 9436722b6 · 198 passed in the three new files. Kept the newer split frame tests, scheduler and generated lists. Combined finer lettering on curved hulls with the current fallback for long names. The 12 m three-engine console boat with arch measured 36,426 / 3,674 triangles at Normal / Light, the cabin boat 34,752 / 3,430. Both now fit. Older dimensional differences from individual reference craft remain listed in the 0892c report.
- 0892d · 346768591 · 76 passed. Kept current wood and rust, added concrete and stone. Both boat reports retained. The short pusher now draws 1.04 m light, estimated for the 140 t reference (formerly 224 t at 1.55 m). User-set loaded draught remains available. Kept recorded boat times from both branches and current frame timings. Kept main's step data over unrelated regenerated train and crane entries.
- 0892e · 2926e7df4 · Kept main’s hull plating, house overhangs and paints, the Far simplifier, and the offshore cameras and lettering. Five attachment tests exposed gaps after thinning cargo. The supply bridge now allows 21,000 triangles at Normal to leave its cargo intact. Bagged goods keep their supporting faces at Normal. The four short cabin pipes on the crew vessel now land in deck sockets (1023). A new check reproduced the 34 mm gap before the repair. All 39 boat kit tests passed.
  All 103 offshore checks passed in 419 s. Splitting this file for the runners.
- 0892f · 2c334fcb0 · 103 passed in 470 s. Retained the newer check for a missing deck width field, combined camera sets and added smooth finishes alongside ship paint. No duplicate material keys. Preserved main’s crane step data. Water sprayed from a cannon stays outside the steel envelope test. The four split offshore files passed again (21, 27, 29 and 26). Split small craft into three groups, two already timed and the last timing underway. Sailing heel, hood and parasol detail remain on the list after the first two.
- 0890e1 · 3fb97871a · 31 checks passed in groups of 21, 3, 4 and 3. The first ten layout and room checks also passed after repair. Reviewed the three ships from above, bow and stern and compared them to the assembled models. Kept current hull openings and bulb clearance, bridge overhang, placement defaults, paint, skin, named picture output, and Close-up limits. Added the original work-ship setback and tunnel queries, mirrored leg numbers, pose and lift. Translated the older numeric 'close' multiplier to 'fine'. Kept both reports. A folding crane used the newer transport ship's roof as a floor and failed its space check. It now stands on deck with a reserved footprint for the boom rest. Three ladder rail checks failed before the returns to the stringers were fitted. The original owner’s crane-to-leg case passed at all three tested levels.
- The unfiltered static checker on the large ships initially flagged 73 / 71 / 40 candidate contacts on the installation, construction and service ships. They include pivot connections and the ends of same-material rail sections. These counts are not counts of confirmed defects. The earlier service crane with the three disconnected hoses is replaced. Triage of the remaining contacts and the mixed reference dimensions belongs on the list after the two boats. No checker exceptions added.
- Split small craft passed again, 34 + 44 + 25. The final time for the first group is included here. Kept the original crane reference dump on this merge too. The regenerated differences were in other machines.

## JOINED

Brought in main 725f08528 after all five joins. The five groups account for 511 passing cases including the corrections above. Also passed 39 boat kit tests and 18 ship note, shared shape and frame checks. This is the single requested full run. The lead can take this commit with 0892c, 0892d, 0892e, 0892f and 0890e1 after GitHub confirms green. No queue or merge to main by this worker.

The brief requests GPT-6.3 Astra High. The session identifies itself as GPT-6 and does not expose the exact variant or effort. Two attempts to start the independent reviewer failed at environment selection. The review below is the builder's own. Git transport is available here, the Actions API is not.

Precheck passed with 178 jobs. It could not list releases through the API. The large-ship budget and equipment checks passed again after the rail changes.

READY FOR THE LEAD: 1042c, joined

## The first two for review

Joined head verified at [896dc90d5](https://github.com/Fresing-nl/CAD-render-animation/commit/896dc90d53b9df07eff82aa1803f2d1d12eaf55e). All subsequent work is separate from that head. See [the reference sheet](REF.md) for measurements and 30 photographs of each family, further machinery references and the 30 priorities. Used the project's prior measurements of general arrangements because the original PDF hosts were inaccessible. The open covers are component references, not verified views inside these exact two boats.

### Full on request

The tug and catamaran now have separate deck openings and engine spaces, opening covers with fixed pins, seals, dogs, stays and inner panels, ladders, machinery foundations, twin diesels, filters, reduction gears, pipework and tanks. Added deck doublers and web frames, chain pipes through the deck and hollow chain lockers, reused the cab suspension seats and fitted the bridge screens. The tug has clearance pockets for the rotating nozzles. The crew boat has extra transfer beams, guarded bow screws and clearance changes to cargo, rails and deck crane.

The new test failed on the joined branch because Full returned Close. It subsequently caught an orphaned searchlight lens on the tug. Passing the correct pivot into the searchlight maker keeps the lens, lamp and fork together. The standard checker caught five doubled-back hose ends on the crew crane. They now terminate directly at the manifold. All ten new cases passed in 37.18 s. The unfiltered static checker reported zero findings on 1,606 and 2,222 parts respectively. No new exception rows.

### A second pass on the crew crane

The old lifting rod lost engagement before full height. The new test reproduced the fault at step 18 of 24 intervals. The revised 1.165 m barrel and 1.155 m rod at unit scale keep at least 40 mm of engagement and base clearance over the sampled travel. Both rams were measured at 25 steps from the folded position to a 74° boom. Slewing while unfolding also exposed two contacts between the post and the fixed hoses. The fixed lines now feed ports below the swivel. The unfiltered checker passed again on 2,223 parts. The eleven Full tests passed in 48.09 s, including the lift with a 62° swing. A further 39 shared kit and six tug checks passed.

[The other 58 designs, in priority order](REST.md) cover the remaining drawings brought in by the joins. The long-foredeck vessel was already on main.

### Floating at the marks

The [drawing and photograph sheet](REF.md) identifies the comparison boats. For each displacement the test bisects the height of a horizontal seawater plane through the closed Full hull, using 1.025 t/m³. Positive height means the mark is submerged. KG is the assumed height of the centre of gravity above the hull datum. Initial transverse GM is KB + BM − KG. LCB is the longitudinal centre of buoyancy relative to midships, positive forward.

| Case | Mass (t) | KG (m) | Water above mark (m) | GM (m) | LCB (m) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tug, lighter estimate | 440 | 3.65 | −0.128 | 2.224 | −0.719 |
| Tug, 2312 sheet | 491 | 3.70 | +0.126 | 1.989 | −0.743 |
| Crew, 26 m light comparison | 73 | 2.45 | −0.016 | 14.842 | −3.031 |
| Crew, 26 m loaded comparison | 100 | 2.80 | +0.271 | 11.136 | −3.036 |

At the marks the meshes displace **465.66 t and 74.45 t**. The transverse centres of buoyancy are within 0.25 mm and 1.87 mm of centre in the sampled cases. With centred masses and longitudinal balance the initial restoring slopes are positive. Neither heavier comparison floats at the mark. The project’s existing layout estimates at the marks are 461.85 and 74.22 t. They use a separate hull resolution and remain unchanged.

The tug’s nominal length, beam and depth are within 0.3% of the 2312 sheet. Its deepest part and mast are 5.595 m below and 14.495 m above the model waterplane. At 491 t its implied deepest draught is 5.721 m, 2.2% over 5.6 m. The catamaran’s aft deck, foredeck and transfer platform are within 1% of the project survey. The 10.2 m beam differs by 28% from the narrower 7.97 m comparison. The catamaran’s deepest fitting is 2.15 m below its mark. Neither the 2% target for all dimensions nor real loaded trim and stability has been demonstrated. Actual mass distribution, free surfaces, wind, tow and side loads and an inclining test are missing. No ballast or marks were moved to force agreement.

### Triangle counts and make times

Default designs, one local build per entry with `bake.model`, no rendering. Each cell gives triangles / seconds. Jobs ran concurrently, so times illustrate the scale of the work. The crew vessel’s Close and Normal counts differ slightly between runs. Both remain inside the limits.

| Level | Tug before | Tug now | Crew before | Crew now |
| --- | ---: | ---: | ---: | ---: |
| Full, explicit request | — | 279,121 / 7.51 | — | 274,087 / 6.79 |
| Close | 187,970 / 7.22 | 187,970 / 4.34 | 189,205 / 4.94 | 189,461 / 3.28 |
| Normal | 75,732 / 5.16 | 75,732 / 7.24 | 74,842 / 3.41 | 74,730 / 5.43 |
| Light | 7,647 / 0.50 | 7,647 / 0.81 | 6,956 / 0.27 | 6,956 / 0.44 |
| Far | 296 / 0.01 | 296 / 0.01 | 234 / 0.01 | 234 / 0.01 |

### Scope of the checks

- The [implementation note](../../layout/1042c.md) explains how to select Full. No new automatic level or menu. The tests and pictures use the two default hull sizes. Other lengths and custom fittings still need clearance checks.
- The hatch, screw and steering tests use 25 points, with the pods at ±180°, rudders at ±35° and covers at 0–102°. The combined test compares all moving groups with each other and the fixed structure at 25 simultaneous poses. It flags new pairs by name relative to the first sample, so it can miss a change within an existing contact. It does not test all combinations of independently timed movements. Static mounts and bearing contacts still need human inspection.
- The engine spaces and deck fittings are modelled for the camera. The arrangement, material thicknesses, loads on the frames and routing are estimates. Small lockers, service panels, dog release, the complete hydraulic, exhaust, cooling and ventilation systems and all towing-gear fastenings are unfinished. The cases above do not establish safe working loads.

### Close-up corrections

In the deck view the tug's loose end stopped in the middle of a separate coil. Only 90 mm of the original line spanned the deck in the regression test. The winch now pays out one continuous 90 mm line that lies in a spiral on the deck. Both chain runs have eyes through the first upright links. The tug's anchor beds are farther outboard of the fairlead feet.

Adding the opposite 62° crane swing caught the boom on the cradle on the first step. Widening the cradle put it in the way of the jib pin on the return-side sweep. Keeping its width and shortening the cheeks from 240 to 140 mm at unit scale cleared both paths. The combined motion test passed again. The standard checker returned zero findings on the final 1,607 tug parts and 2,224 crew vessel parts. The displacement envelope excludes appendages and assumes the crew vessel's bow tunnel bores are closed for this calculation.

The final 12 cases in `tests/test_boat_full.py` passed together in 52.59 s. Both directions of slew are covered. The fresh photographs use the revised cradle and the joined towline.

## Waiting for the owner's look

[Open the 52 pictures](../../1042_page/c/README.md) or view `index.html` in the same folder locally. The first pair on each boat shows the lid closed and open. The following comparisons use matching cameras. Both page formats and their local links were checked. The largest JPEG is 90,241 bytes.

Local precheck passed with 178 planned jobs. GitHub release and run status were unavailable through the API. Only [the joined delivery](https://github.com/Fresing-nl/CAD-render-animation/commit/896dc90d53b9df07eff82aa1803f2d1d12eaf55e) requested a full run. All steps since then skip CI. The branch is stopped at these two examples, awaiting the owner's answer. The lead handles queueing and merging.

READY FOR THE LEAD: 1042c
