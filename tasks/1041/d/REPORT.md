# 1041d · One truck

## Joining the parts

- Started from main at 2cc14acf6 after 1038c landed. Full history present. Installed the project merge driver.
- 1017q ac01a204f joined without conflicts. Kept its Full mounting stations, cab rig and split frame tests.
- 1017o 4dda00c65 met q in truck_space. Populate the rail feet first, then fit the cooler against the installed grille. Combined both guide sections and kept both original reports.
- The new hatch cache test failed with the reported unexpected driver argument. Assembly now transforms the four hinge fields and carries through the wiper control metadata. Both builds passed. The review shader now lays neutral dust on upward surfaces. 1037i2 is absent from the base.
- 1017n1 7de5a8c3b met o in cab_room. Replace the door lining before attaching the two wiper arms. Kept both reports. All 11 service tests passed.
- The first new pedestal test missed a sleeve by 59.48 mm. The three rigid bases and bench now have adapter ears over q’s captive nuts. The air base shares the frame’s slide offset. The cover wraps around the seat shell. Page, travel and mounting regressions passed.
- 1017n2 b2276fd0b met n1 in cab_things. Remove the furniture’s occupied mounts, then apply the front fitting restrictions and their explanations. Kept both reports. The page rejected the new pillow before the change. Bedding selection, reload, catalogue, fit and accessories passed together.

**1017r CAN START**

All four cab parts are together. Choose a lower or upper bed type to expose its sheet, blanket and pillow fields. They default to none. Suspension and the combined motion and picture checks follow on this branch.

## Joining 1019a

- 4e0f2aed9 met the newer truck_space. Kept the newer crane and hydrogen checks and the installed cab and engine interfaces.
- cooling.py keeps the short two-core pack and the new bends around the fan. The extra support for the tractor connections stays beside q’s extensions. The Full tractor regression failed before that support went back.
- Kept the landed 1036b entry and both 1039 reports. The settle pass regenerated unrelated crane animation curves differently on this host. Kept main’s crane dump intact.
- 21 original tests passed together. The loader also found the dashboard, hatch and floor across the cooler and fuel pipe, reproducible on main. The site cooler now ends below the hatch return. The floor ends at the sides of the raised tunnel. The loader and tractor regressions both passed on rerun.

## Motion work

The new 4×2 test first failed on the radius rod, bag, damper, hose, stay and stabiliser. The axle and frame now share revised pivots. A shorter stop on raised axles leaves room for both halves of the spring. Steering on a trailing axle now has a dropped arm. The stabiliser crosses below the shaft, the open crossmember over the transfer drive is shallower and the supports for the guards rise beside the rail. The two sides of the cable loops enter their unions from the wheel well. On the driven-front trucks the last sensor contact was on the rear dual tyre at droop. Turning its feed in towards the frame cleared the casing.

The cab checker also caught folded tube walls at close bends. The drawn rings now bisect the angle between the two runs, with more bend radius where there is room. Each pump has its own rise. Service runs pass around the floor ties, and the short site cab has a raised centre in its front tie.

## Main before the run

Fetched main 1a0f69da1. It includes 1040e. The Windows split, task rows and train record joined cleanly. The settle pass found nothing to regenerate. The two layout coverage cases passed. Checking a local planning test that reported a failure and the rest of the CI tools file separately from the truck tests.

The raised 6×2 exposed the lift piston against its plate. Shortening that stroke brought the skirt across the adjacent spring seat. The small bag now sits on an inboard shelf with the arm reaching back to the pin. The short site cab needed another 46 mm over the vent and an outboard bend around the fan. Both cases passed in the installed mesh regression.

The 504-truck test uses reproducible random specifications, signed steering limits, opposite and equal stops, moving service ports and the rod relative to the moving air spring seat. It runs in four groups of 126. All four passed. The separate mesh test checks actual surfaces at eight positions per example. All 10 line and 13 drive and motion cases passed, including the 300 other installation checks. A short drive first rejected a 33 mm elbow where the intermediate bend doubled back. The two remaining straights now meet directly.
