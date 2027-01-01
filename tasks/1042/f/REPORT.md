# 1042f – Heavy carriers and straddling machines

**JOINED** on the task branch from main at 897ab9246, including 1038c. The two older branches are inputs only. No queue or release.

- 0889b · cff6e9d41 · kept the body board and shelf discovery, added the one heavy machine loader. 121 tests passed.
- 0889e · kept main’s vehicle pieces, assembly, discovery and far shapes. The hoist now gives each piece its hinge. The box uses the relocated trailer wall drawing. The old separate nodes argument would occupy the place of the Full level. The two saved straddle choices stay in the compatibility list.
- A pot carrier also has a list of moves. Asking it to stack a container raised a missing wheel setting error. The joint setup now checks for the hoist first. The regression uses a real carrier. The unrelated van rejection still checks its saved choices without building a whole van.
- The first shared list refresh regenerated unrelated animation curves and empty train fields. A second refresh against that output was repeatable. Keep main’s original animation reference data here because neither incoming branch edits the animation examples.
- 1023 findings contained no carrier rows. See [measurements and sources](REF.md) and [independent comparison](COMPARE.md) for what the old drawings missed.
- 0889e tests passed in Blender 5.2.3 on Linux. 29 shape checks, 44 sling checks, 9 joint and move checks and one executable note. Timings recorded for each file.
