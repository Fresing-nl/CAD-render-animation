# 1042d · Forklifts and port machines

Working on the two examples for review. Started at 897ab9246 with 1038c already in.

## Bringing in the earlier work

* 0891c · Kept the newer fork sizing, steering links, telehandler support, materials, module limits, smooth surfaces and drawing tools. Both earlier reports stay. The shared tests had been split on main. The old reach test failed with a missing function. The truck tests now call the split checks, retain the random seeds and share the ready list.
* The diesel fork bar in 1023 was already clear on main (8e18b255e). Added a direct test at the lowered position. The width limit on hand-spread forks is already in c6c5b50da.
* The list tool generated different crane animation curves on this machine. Neither incoming machine branch changes that scene. Kept the main reference data.
* 0891e · Port machines use the shared frame, steering and material library. Kept the shared parts list for the drawing tools. Fixed a naming conflict between port body inputs and the part register. The two example builds and seven warehouse checks passed. Longer tests started locally.

**JOINED** · 0891c then 0891e on this branch only.

## The two examples

[Pictures for review](../../1042_page/d/README.md) · [Sources](REF.md) · [Thirty findings](REVIEW.md) · [Dimensions, travel, loads, triangles and times](ENGINEERING.md).

* Warehouse, 1.6 t · Section guides, load and carriage rollers, four reeved leaf chains, drum with pressure and return, fork tilt and shift, sliding tray with 24 cells, rear access to the controller and pump, lamps and the cab library seat. The second look found a guard foot in the tray path, the belt gear in the walls and the shift ear in a tilt arm. All three are clear in the revision.
* Port, 45 t · Front and rear frame passages for the shaft, diesel, pumps, cooler and tanks, covers with stays, sliding cab with an outward-opening door, rear steering with two tie rods, two lift rams and a telescoping box with mouth and heel pads. The four locks turn with no load and stay engaged under a container.
* Measuring at the actual first row caught a shortfall of 650 mm. With the longer inner box and stroke the lock plane reaches 15.781 m against 15.710. The three calculated balance loads exceed the corresponding ratings. They are estimates for the model. The maker gives rated loads only.
* The first sweep caught 35 contacts when turning the frame at full width or at certain boom angles. A clearance stop now accounts for the boom, cab and front tyres. The new sweep reported zero pairs on both machines. It covers rigid groups in 41,250 two-control poses, including the cab door. The separate complete checker returned zero faults in ten selected poses. No new exceptions.

## Work and review

The requested profile was GPT-6.3 Astra High. The session identifies the worker as Codex based on GPT-6. It does not expose a more precise model or effort setting. A separate read-only reviewer examined the starting machines and the revised views. The independent pass and numerical follow-up each found problems missed by the other.

The two earlier branches were joined in order on the task branch. Brought in main again through 1a0f69da1. No push to main. The running row is on this branch. No queue entry, version claim, release or GitHub CI run. Every step used the requested skip marker.

## What remains open

* The pictures include ten warehouse reaches plus 21 related electric-truck comparisons. They fall short of 25 pictures of the warehouse type itself. I found 41 port views including five with the boom off. I did not verify the exact open engine bay or underside against a matching service photo. The linked inspection galleries and service book indexes are leads.
* Battery wiring, internal plumbing and the winding on the hose drum are simplified. Wound turns stay on the drum as it turns. The model omits the changing wrap count. The rear cover and side panels show access, with fasteners represented in their installed positions. The drum spring and tyre compliance are not simulated.
* The checker compares rigid groups using its existing clearance tolerances. It does not prove that every flexible line, fastener or same-group joint is clear through continuous travel. The stability calculation assumes level ground and centred loads. It is not a load chart.
* The other machines wait for review. The examples remain outside the public picker.
