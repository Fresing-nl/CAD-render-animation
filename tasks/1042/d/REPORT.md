# 1042d · Forklifts and port machines

Working on the two examples for review. Started at 897ab9246 with 1038c already in.

## Bringing in the earlier work

* 0891c · Kept the newer fork sizing, steering links, telehandler support, materials, module limits, smooth surfaces and drawing tools. Both earlier reports stay. The shared tests had been split on main. The old reach test failed with a missing function. The truck tests now call the split checks, retain the random seeds and share the ready list.
* The diesel fork bar in 1023 was already clear on main (8e18b255e). Added a direct test at the lowered position. The width limit on hand-spread forks is already in c6c5b50da.
* The list tool generated different crane animation curves on this machine. Neither incoming machine branch changes that scene. Kept the main reference data.
* 0891e · Port machines use the shared frame, steering and material library. Kept the shared parts list for the drawing tools. Fixed a naming conflict between port body inputs and the part register. The two example builds and seven warehouse checks passed. Longer tests started locally.

**JOINED** · 0891c then 0891e on this branch only.
