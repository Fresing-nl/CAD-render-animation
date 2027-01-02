# 1042b – Vans

**JOINED · waiting for your look at the first two vans.** [Open the comparison page](../../1042_page/b/README.md) · [Progress](PROGRESS.md) · [Measurements and sources](REF.md) · [Thirty priorities](WORST.md) · [Replacement parts](CONTACTS.md)

The six branches came into `task/1042b-vans` in the order below, starting from main at 897ab9246. The independent comparison covers the joined vehicles before the Full pass. The final look is still open. Full is opt-in for the single-cab rear tipper and the closed split-screen van. The classic remains off the public selection page. The other builds keep their previous levels.

**Open issues** The replacement-part survey found 82 contacts to inspect. The tipper hardware projects beyond the nominal body width. The motion checks cover paired movements at equal opening percentages. They leave independent timing and some fixed surfaces untested.

## Joining the six branches

- **0887d** Kept the current paint nodes, shared lamps, test split, wheel pairing and bus options. Fading uses paint age, leaving stripe width free. The earlier floor and handbrake fault was already addressed on main (ce166f409). The merge check regenerated unrelated crane animation curves differently on Linux. Kept the main reference data. Passed 35 older-van tests and eight slot checks. The three timed files took 434–514 seconds under concurrent local load.

- **0887e** Kept the current truck body modules, fitted narrower beams, corrected clearance of the cooler and low lift, and allowed for rear buffers and open curtains. Retained the main crane reference curves. All 67 body tests and 39 selected frame checks passed. The photo references and the independent list of thirty faults are here too.

- **0887f** Replaced the temporary fittings. Kept slots, crane and chassis rules and moved the extra materials into the current van palette. Kept the main crane reference. The 155 fittings checks passed. Of 86 selected frame checks, the lamp housing exceeded the traffic limit. Squared its corners in traffic only and passed all three affected lamp checks.

- **0887g** Used the current seats and glass openings, split long panes, restored the glazed long van, sized the aisle to the inner wall and retained the main blue beacon with a separate ambulance switch. Kept the main crane reference. All 39 passenger tests and 117 selected frame tests passed. Passenger tests draw the installed equipment separately and test the actual long van window cuts on the pressed shell.

- **0887i** Kept current paint, lights, wheels, frame and levels, and the main crane reference. Of 26 classic tests, the two distant outline checks failed. Restored the classic underfloor list for the silhouette measurement and both passed on rerun. Retained the source timing of 105.1 s. The first local pass took 597 s under load.

- **0903c** JOINED. Kept the large van offered as on main, kept the current slots and split tests, and moved plain test pieces off the public shelf. The 18 parts tests passed in 304 s. Kept the main crane reference. The pairwise mesh survey is separate from those tests.

## The two review vehicles

- **Full** The classic has two cargo leaves, a separate luggage hatch, engine lid and fuel flap. Both cabs use the pressed outer leaves and truck pedals. The chassis cab also uses truck seats. The shared truck bridge has a rear pivot and a five-stage lift in Full. Passed five dimensional, reaction, pin and stay tests and 38 selected frame tests. The generic length test had tried to put the dedicated classic platform on a large van. It now checks that refusal and both classic cabs instead.

- **Current main** Refreshed main to 1a0f69da1 on this branch. No vehicle files changed in that update. Both selected CI scheduling tests passed. The local precheck passed on the joined work. No remote run requested.

- **Clearance** Passed seven local Full checks. Tested all five telescoping stages against the frame, both crossmembers and forks at 25 heights. The former one-piece crossmember blocked the cylinder. Split it at the forks and moved the chassis tie. Removed the strip of inner wall between the classic cargo leaves. Tested 24 classic choices through the configurator. The part survey now includes all seven van designs.

- **Wheel travel and quality** Widened the classic cargo entrance and moved its rear hinge, eased the rear edge of each front arch, and made both frame checks permanent. Both assembly tests, eight engineering and choice checks and the existing Full availability test passed. Normal, Traffic and Far were baked separately. Updated the guide and the quality control.

- **Underneath** Cut away the bottom of the pressed cab between the sills and fitted the cradle and the routes to the rear hubs and fuel filter. The ten local tests passed together on these builds. Both vans returned zero 1023g rows with their panels closed and fully open. [Part contact list](CONTACTS.md) covers the standard mounts of all seven designs.

- **Your look** [Compare the two vans](../../1042_page/b/README.md). The last three split-screen checks passed, covering the closed body, distant outline and wheels.

## Measurements on the review builds

Each pair is **model / reference**, in mm. The drawings, manuals and body tables are linked in [REF.md](REF.md). Body dimensions exclude mirrors, aerials and handles unless specified.

| Check | Rear tipper | Split-screen delivery |
|---|---|---|
| Length | 6,199 / 6,125 | 4,302 / 4,280 |
| Cab or shell width | 2,014 / 2,033 | 1,759 / 1,750 |
| Roof height | 2,303 / 2,312 | 1,927 / 1,925 |
| Wheelbase | 3,640 / 3,640 | 2,400 / 2,400 |
| Front and rear tracks | 1,773 and 1,784 match | 1,375 and 1,360 match |
| Other widths | Mirrors 2,428 / 2,427, sideboards 2,076 / 2,087 | Engine lid 957 / 954 |
| Load access | Inside about 3,359 × 2,020 / 3,350 × 2,026, sides 395 / 400, tail 600 / 600 | Side opening about 1,199 × 1,246 / 1,210 × 1,255 allowing 44 for lining and seals |

These measurements fall within 2%. Across the projecting bed hardware the tipper measures 2,140 mm, 2.5% over the published 2,087 mm if that dimension includes the handles. The table uses the sides as the measuring faces. Ground clearance and the centre of mass still need measured confirmation.

### Weights, steering and lift

| Check | Rear tipper | Split-screen delivery |
|---|---|---|
| Empty with driver, front / rear kg | 1,483 / 857 | 486 / 584 |
| Load added, kg | 1,160 | 1,000 |
| Loaded, front / rear kg | 1,570 / 1,930 | 940 / 1,130 |
| Front / rear limits, kg | 1,800 / 2,100 | 950 / 1,150 |
| Turning diameter used, m | 13.9 | 12 |
| Calculated inner / outer wheel angle | 41.27° / 31.58° | 30.20° / 23.58° |

The estimates in [the load tests](../../../tests/test_vans_full.py) use moments about the front axle. Distances below are metres behind that axle and above the road. The tipper calculation uses 1,839 kg at (0.78, 0.82), plus 501 kg at (3.365, 1.14) and payload at (3.365, 1.25). Its front fraction at gross is 44.9%, above the 40% guideline. The classic uses 1,070 kg at (1.31, 0.75) with payload at (1.31, 0.93). Both estimated centres project inside the narrower track at a static 25° side slope, empty and loaded with the bed down. Payload here is a mass budget. These calculations cannot establish stability while tipping or a safe working load.

The Ackermann calculation takes the outside front wheel centre as the turning circle. [The assembly tests](../../../tests/test_van_motion_full.py) sweep each front tyre to the larger lock in both directions over 25 positions. They test all four tyres at ride height and an estimated 45 mm bump and rebound against the listed wheel boxes, steps and body surfaces. No tyre intersection remained in that sample. This checks clearance with displaced wheels. Spring deformation, preload and body roll remain unverified.

The five-stage ram runs from 484.51 to 1,941.74 mm between pins at 48° tip. The 1,457.23 mm travel leaves 10.77 mm of the reference stroke. Stage diameters run from 105 down to 45 mm in 15 mm steps. The 25 positions check centres, overlap and clearance against the chassis, crossmembers and forks. The service prop appears at full lift. Pressure, thrust and loaded tipping were outside this geometric check.

### Panels and interchangeable parts

The 25 equal opening steps check hinge centres, stay engagement and pairs of the principal moving groups, excluding a panel against its own carrier. No pair in that sweep intersected. The 1023g line checker returned zero rows on each vehicle closed and fully open. These checks do not cover every door against its jamb, every combination of different opening angles or the fastening of every clip.

The configurator accepted all 24 classic alternatives in the test. They include bumpers, lamps, mirrors, spare wheel, rims, awning positions, roofs, rack, door and body choices. The page shows the two-colour finish. The larger [parts survey](CONTACTS.md) compared 1,037 accepted combinations on the standard mounts of seven designs. Three more combinations were refused by design. Of the 82 distinct contacts, 63 were on the large van, four on the older large van and 15 on the medium van. These include trim returns and lamp housings. A triangle intersection alone cannot distinguish a fitted joint from an unwanted overlap. Different lengths, other mount positions and three-part assemblies remain unchecked.

## Detail and build cost

Local unpainted geometry builds with Blender 5.2.3 on Linux. Times are individual wall-clock observations under varying CPU load. They do not establish a speed change. The before pictures use the joined Close-up builds. The lower levels are sums from the app's piece bakes, excluding lamp overlays.

| Build | Before triangles · seconds | Full triangles · seconds | Full cab triangles | Normal | Traffic | Far |
|---|---:|---:|---:|---:|---:|---:|
| Rear tipper | 130,510 · 122.02 | 368,807 · 34.89 | 296,605 | 48,927 | 6,631 | 244 |
| Split-screen delivery | 97,106 · 52.36 | 321,647 · 15.67 | 296,495 | 48,383 | 7,134 | 200 |

Both cabs stay under the 300,000 module limit. Both vehicles stay under 60,000 at Normal and 12,000 at Traffic.

## Repeating the checks

- Run `python -m pytest -q tests/test_van_motion_full.py tests/test_vans_full.py` with bpy. Ten passed in 72.53 seconds on the final geometry.
- Run `python -m pytest -q tests/test_van_classic.py -k 'split and (nothing_stands or same_outline or (limits and closed))'`. Three passed. The Full selection regression also passed.
- Run `python -m tools.van_pairs` in the same environment to list contacts. Count each design and option pair once.
- The offline guide built and the local CI precheck passed before the final underside pass. No complete repository run, desktop interaction check or remote CI run was requested. No queue entry or merge into main.

The task specified GPT-6.3 Astra at High. This session identifies itself as Codex on GPT-6. It did not expose a more specific model or effort setting, so I cannot confirm that selection. The local checks caught real problems in the ram and wheel paths. Visual approval and the unresolved contact classification still need separate judgement.
