# notes
22:57 start, skipped setup
22:5x import Pipe and beam ok (setup wizard skipped; file browser: needed click twice)
23:00 clicked Fresing > Search... then typed 'lift' -> app no answer 2+ min (hang or crash?)
08:02 (14 Dec) session cut overnight, app closed; restarting, redo import. Search hang = 1 of 2
08:08 reimported Pipe and beam; trying Fresing>Search... 2 of 2
08:10 Search... hang again (2 of 2): clicking Fresing > Search... alone, no typing -> app stops answering
08:06 app restarted after hang; job1 start
08:15 workspace dropdown 'Essentials' > 'Lifting plans' reveals 8 Lifting plan (not found via Fresing menu; Search hangs). Start the Lifting plan...
08:25 Placed AT-100 by clicking in view while view was inside crane (the preview crane filled the view; no way to see where I click) -> crane landed on top of the pipe. Search for how to move
08:35 two AT-100 placed (2nd Place button only at bottom of Equipment>Add a crane list, first one at top; hard to find)
08:50 job1: both cranes Working, load PIPE.ASM 3 parts 1.72 t, 2 lift points added with Add lift point, crane1 Above the load -> radius 11.36 boom 13.59 use 14%. Need how to do tandem (2nd crane)
08:13 (real clock; earlier note times were guesses) job1 started 08:06
08:14 finding: 'Sling leg B WLL 29% ... red, your limit is 90%' contradiction; tandem (2 cranes hooked) not found - load hangs on active crane only; timeline scrub works as slider
08:15 Gear window: 2nd crane hook dropped by drag -> 'tandem lift (shown – solved in a later version)'; 'two hoists or cranes on one load are solved in a later version'. TANDEM NOT SUPPORTED. adding tile by click does nothing, must drag.
08:16 after closing Lifting gear window, the right side panel (Fresing tab) is gone: only thin tab at right edge; wheel scrolling hit the 3D view (view zoomed far out, blank)
08:18 job1: sheet 7 pages + 10 DXF written to Documents/Renders (fast, <2s). sheet lacks sling forces/angles/gross load. gear window leftover 2 crane hooks printed on sheet as 'Lifting gear set – 2 items' + 'solved in later version'
08:22 MY APP IS GONE (pid 1126 not running, no answer) right after 'wheel up 40' on side panel following DXF export; suspected crash. earlier 'Search hang' may also have been death of the app (only 1 blender process listed = other tester's). restarting
08:23 job1 done (partly). start job2: new project
08:24 job2: Fresing>Surroundings maker> Workshop tab: 30x15, doors 1, 'Overhead crane' greyed: tooltip 'comes with a later update'; made workshop; window drawn partly garbled
08:26 job2: Add a roller door: 'Click on a wall to add a roller door' - clicks on 3 walls did nothing (3 of 3). Door default on long wall mid, cannot find way to put door at short end
08:28 job2: workshop made 30x15, Yard loads imported + 'Place the machine' (clicked at 12.43,8.41). Set-up window overlaps main window completely (left part), cannot get to workspace switcher / close it (Esc does not close) -> save blind via File>Save
job2 08:3x: opened Workshop lift.blend via Open; Set-up window still overlaps left side
job2 08:33: File>New project (Ctrl+N then 'New project') closed the stuck Set-up window; reopening Workshop lift.blend
job2 08:36: reopening Workshop lift.blend brings the Set-up window back on top of the left panel and the workspace is Essentials again (workspace dropdown unreachable) -> workaround: New project, switch workspace first
job2 08:40: Make a crane types: only Mobile telescopic / Crawler / Knuckle-boom. No overhead (bridge) crane anywhere; hall's 'Overhead crane' tick greyed 'comes with a later update'
job2 08:47: crane placed first then Yard loads.step imported afterwards: works; load overlaps crane at origin
job2 08:52: Load > Use selected parts on PUMP SKID.ASM: 7.64 t (estimate, volume 0.973 m3), gross 8.64 t (hook block 1.00)
job2 08:36 (real clock; earlier job-2 times in this note were guesses): saved crane+load project: Save As default folder = Documents/Fresing Render, default name AT-100 (took crane's name; typed name ignored in my attempt) -> At-100.blend in Documents. Hook & capacity: Above the load r 9.95 m, boom 12.80 m @31.5, row 10 m cap 35.80 t, use 24 % (8.64/35.80); Hook to here click at near spot: r 4.27 m, row 4.5 m cap 72.40 t, 12 %
job2 08:38: workshop 30x15 added to crane+load project; Set-up window squeezes right panel to ~110 px, labels cut; saved; budget over -> wrapping up
