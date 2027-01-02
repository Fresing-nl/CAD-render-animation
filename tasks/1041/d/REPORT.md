# 1041d · One truck

All five tasks are included. The separate 1037i2 wear work was absent from main. The review pictures use light surface dust in the meantime.

[Eight cab views and comparison film](../../1041_page/d/README.md) · [Contacts in millimetres](CONTACTS.md) · [Progress](PROGRESS.md)

Lead's additional task numbers for 1041d on `task/1041d-one-truck`

`--also 1017q 1017o 1017n1 1017n2 1019a`

The two 1017n parts have their own change notes and Done rows. The parent was their shared heading. No queue entry, merge to main, release claim or version change here.

## Joining the parts

- Started from main at 2cc14acf6 after 1038c landed. Full history present. Installed the project merge driver.
- 1017q ac01a204f joined without conflicts. Kept its Full mounting stations, cab rig and split frame tests.
- 1017o 4dda00c65 met q in truck_space. Populate the rail feet first, then fit the cooler against the installed grille. Combined both guide sections and kept both original reports.
- The new hatch cache test failed with the reported unexpected driver argument. Assembly now transforms the four hinge fields and carries through the wiper control metadata. Both builds passed. The review shader now lays neutral dust on upward surfaces. 1037i2 is absent from the base.
- 1017n1 7de5a8c3b met o in cab_room. Replace the door lining before attaching the two wiper arms. Kept both reports. All 11 service tests passed.
- The first new pedestal test missed a sleeve by 59.48 mm. The three rigid bases and bench now have adapter ears over q’s captive nuts. The air base shares the frame’s slide offset. The cover wraps around the seat shell. Page, travel and mounting regressions passed.
- 1017n2 b2276fd0b met n1 in cab_things. Remove the furniture’s occupied mounts, then apply the front fitting restrictions and their explanations. Kept both reports. The page rejected the new pillow before the change. Bedding selection, reload, catalogue, fit and accessories passed together.

**1017r CAN START**

All four cab parts are together. Choose a lower or upper bed type to expose its sheet, blanket and pillow fields. They default to none. This was the handoff at 3132d923e, ahead of the suspension work.

## Joining 1019a

- 4e0f2aed9 met the newer truck_space. Kept the newer crane and hydrogen checks and the installed cab and engine interfaces.
- cooling.py keeps the short two-core pack and the new bends around the fan. The extra support for the tractor connections stays beside q’s extensions. The Full tractor regression failed before that support went back.
- Kept the landed 1036b entry and both 1039 reports. The tour dump conflicted. Regenerating it with the project tool reproduced main.
- The settle pass regenerated unrelated crane animation curves differently on this host. Kept main’s crane dump intact. No reference dumps differ from the fetched main.
- 21 original tests passed together. The loader also found the dashboard, hatch and floor across the cooler and fuel pipe, reproducible on main. The site cooler now ends below the hatch return. The floor ends at the sides of the raised tunnel. The loader and tractor regressions both passed on rerun.

## Motion work

The new 4×2 test first failed on the radius rod, bag, damper, hose, stay and stabiliser. The axle and frame now share revised pivots. A shorter stop on raised axles leaves room for both halves of the spring. Steering on a trailing axle now has a dropped arm. The stabiliser crosses below the shaft, the open crossmember over the transfer drive is shallower and the supports for the guards rise beside the rail. The two sides of the cable loops enter their unions from the wheel well. On the driven-front trucks the last sensor contact was on the rear dual tyre at droop. Turning its feed in towards the frame cleared the casing.

The cab checker also caught folded tube walls at close bends. The drawn rings now bisect the angle between the two runs, with more bend radius where there is room. Each pump has its own rise. Service runs pass around the floor ties, and the short site cab has a raised centre in its front tie.

## Main before the run

Fetched main 1a0f69da1. It includes 1040e. The Windows split, task rows and train record joined cleanly. The settle pass found nothing to regenerate. The CI tools suite passed 188 checks on its first pass. The plan repeatability check compared two different file timing lists while timings were being recorded. It passed alone after those writes ended. No CI tools changed here.

The raised 6×2 exposed the lift piston against its plate. Shortening that stroke brought the skirt across the adjacent spring seat. The small bag now sits on an inboard shelf with the arm reaching back to the pin. The short site cab needed another 46 mm over the vent and an outboard bend around the fan. Both cases passed in the installed mesh regression.

The 504-truck test uses reproducible random specifications, signed steering limits, opposite and equal stops, moving service ports and the rod relative to the moving air spring seat. It runs in four groups of 126. All four passed. The separate mesh test checks actual surfaces at eight positions per example. All 10 line and 13 drive and motion cases passed, including the 300 other installation checks. A short drive first rejected a 33 mm elbow where the intermediate bend doubled back. The two remaining straights now meet directly.

## The four cab parts together

- The service carrier check first found no upper lamp fixing. Each removable lamp carrier now rises to the upper aiming ear, clear of the cap. The 1017o cable already takes a direct bend to the socket. Scuttle ties reach the A posts and the cooler tabs tie the side frames into the stays above the rubber mounts.
- The joined road cab test checks both ends of each lamp bracket, scuttle tie, cooler tab, saddle, hatch arm and stay foot. The new lid has a crossrail, a striker loop on the moving plate and a fixed catch seat. The bonnet keeps its own hinges.
- The electric pump feed and return crossed two layers of the finished floor. The return now drops into the central opening. The low entry needs the lower route under its longitudinal rail. The rounded cab’s header bleed now turns in before rising. Each route failed in the fitted-floor test before correction.
- [Cab motion](cabs.py) used 19 sizes, both steering sides and 25 positions from shut to open. All eight seat sleeves lined up with the floor bolts. No tested seat, door, sill, bunk or service-to-frame pair crossed. Tilt is fixed on the bonnet cab. The checks move the fitted bunks where offered and retain the standard deck where a replacement does not fit.
- The frame tests passed 20 cases, service 11, front types 20 and furniture 26. The front and reload checks passed 17. These runs include the mixed seats, choice fields, save and reload, service controls and fitting checks.

## Suspension evidence

The [contact table](CONTACTS.md) records the worst frame of each pair in 1019a and the worst positions across the axle sets. The original film had eleven touching pairs. The replay had none across the same 108 frames. Of 90 axle and rear spring pairings, six cannot take a walking beam. All 84 supported ones completed both steering stops at four combinations of wheel travel. The old hose solver interrupted 20 original sweeps. Those are marked individually.

The [comparison](../../1041_page/d/suspension.mp4) gives the road tractor, site tipper and electric truck five seconds each. It uses the two revisions' actual running gear at matching commands, viewed from the same camera. It shows the rear axles. The raised tag and driven front checks are in the table. The film and pictures preceded the final hidden bracket and service hose adjustments. The measurements and tests cover those separately.

## 1023g on the complete trucks

[1017q witness set](../../1017/q/check.py), Full, Work, seed 3, few personal items. I ran it on the starting main `2cc14acf6` and the joined truck with 1040e. Parts with identical build keys were reused. All 19 installed mount and pin checks passed. The three extra door comparisons include half travel and fully open. Each cell gives findings before → after. Comparing **kind, both part names and multiplicity** gives zero new rows in all 25 states. The total went from 633 to 301. The remaining rows include accelerator spring self-crossings, older cab spring and steering contacts, and electric air conditioning pipe ends. They remain open. No checker allowance changed.

| Cab | Size | Shut | Half | Open |
|---|---|---:|---:|---:|
| electric | day | 31 → 13 | — | — |
| electric | high | 32 → 15 | — | — |
| electric | low_entry | 21 → 11 | 21 → 11 | 21 → 11 |
| electric | sleeper | 32 → 15 | — | — |
| long_round | extra_high | 25 → 13 | — | — |
| long_round | high | 25 → 13 | — | — |
| long_round | sleeper | 25 → 13 | 26 → 13 | 25 → 13 |
| long_square | day | 23 → 11 | — | — |
| long_square | high | 24 → 13 | — | — |
| long_square | sleeper | 24 → 13 | — | — |
| old_bonnet | day | 30 → 18 | — | — |
| old_bonnet | sleeper | 29 → 17 | — | — |
| site | day | 19 → 7 | 19 → 7 | 19 → 7 |
| site | short_day | 20 → 8 | — | — |
| site | sleeper_low | 23 → 9 | — | — |
| town | crew | 32 → 12 | — | — |
| town | day | 26 → 12 | — | — |
| town | long_day | 30 → 12 | — | — |
| town | sleeper | 31 → 14 | — | — |

## Handoff

The six fitted clearance regressions passed together. Ten electric, site and rounded front fit cases passed again after the bracket work. All eight cab photographs are separate JPEGs. The side-by-side H.264 file has 360 frames at 24 frames per second.

All 14 new test files passed their individual timing runs. The local precheck passed with the full plan. The environment permits Git access to this repository but does not expose the GitHub Actions API or the releases list. I cannot verify a run number or a green run here. The final push requests one full run. If the second-scene case in test_place_far_break fails there, 1041f owns that case. I did not see that failure in the truck runs.

The assigned level was **GPT-6.3 Astra · High**. High was appropriate for the geometry and motion checks. The runtime identifies itself as Codex on GPT-6 and does not expose the exact picker variant or effort. No subagents were used.

## Round 2 · 2 January 2027

Merged main `5313e272e` first. No conflicts. The three regenerated lists match main. All five tasks above stay in. The queue numbers are unchanged.

- The split floor now belongs to Full alone. The older drive keeps its original crossmember depth, mudguard stays and steering height. All six saved Normal trucks matched their reference drawings again.
- Restoring the solid floor exposed an 11 mm fuel pipe crossing it on the closed loader. That engine only shows the lower assembly. Its line now connects the filter hose to the pump below the manifold. I checked the pipe against the neighbouring parts on four and six cylinder engines. On all six variants it touched only the pump and hose.
- I measured 133.3 mm under the front stabiliser arm and then 113.1 mm under the steering clamp on five small-wheel sets. The drawn arm and rig share the higher pin. The steering drop now leaves room for the clamp. The lowest part on the small test truck is the link eye at 140.9 mm. All 15 axle sets passed. Four town trucks cleared both steering stops at four combinations of wheel travel.
- I reproduced mudguard and stay contacts on 24 crane trucks. The support height now follows the wheel position, suspension travel and guard ribs. Raised beams and the removable crane’s coupling bear on the rails. The studs end inside the beams. On the rear timber crane the oil tank strap and holder move forward together to clear the folding underrun arm.
- Both charge-air elbows on the short bonnet crossed the grille. The cores, hoses and fittings now use the same compact pack dimensions.

No test, limit or reference drawing changed. The assigned level was **GPT-6.3 Astra · High**. High suited the moving clearances. The runtime identifies itself as Codex on GPT-6 and does not expose the picker variant or effort. No subagents ran.

### Round 2 checks

All five rows from run 53220270561 passed locally, including the reruns after repairs.

- 27 cab checks, 31 truck integration checks and 11 cab service checks passed.
- The 15 axle sets passed after the clamp repair. The other 33 chassis, steering stop and motion checks passed. The four crane groups covered 180 whole trucks. The 11 line and crane mount checks included 300 random builds.
- All 124 checks in the nine files named by the lead passed across the runs. I cached the pinned MiniSearch package. Chromium blocked file URLs and its command line timed out. For the browser check I served the generated guide on localhost and used Playwright to return Chromium’s DOM after eight seconds of real time at 1920 × 1080. The test and guide were unchanged. The guide still warns about its 37.5 MB size and some top-three search rankings.
- The local precheck passed in full mode. The GitHub API was unavailable here, so the precheck compared the version with main. The lead can check the [full run on the task branch](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1041d-one-truck). No queue entry or merge into main.
