# notes
Sun Dec 13 22:55:46 UTC 2026
job1 start 22:57
22:58 imported Brackets via Import STEP>Import settings>Continue. Pic: 3 bare parts look black in solid view (suspected metal w/o env)
23:03 Live preview shows paint/bare correctly (j1a ok). Solid view shows bare steel black.
23:05 saved Brackets.blend. job1 brackets ~10min (22:57-23:06)
23:08 imported Service crane (20 parts)
23:14 made BOOM.ASM rotate joint by Add rotate joint > clicked pivot pin face in side view (used gizmo Y). 
23:22 trolley slide joint made; trolley doesn't ride boom (message 'rests on BOOM.ASM but does not move with it' + button 'sits on BOOM' click does nothing, 2 of 2). trying Follows a joint
23:30 found 'Sits on' field in Set-up fold of trolley joint -> BOOM; trolley now rides boom. Button 'sits on BOOM.ASM' (2 of 2) did nothing; 'Follows a joint' auto-picked boom rotate with 5mm/turn (wrong)
23:47 cover rotate joint: clicked top face near front edge (axis vertical), Axis buttons X/Y/Z give confusing results: X->axis toward viewer(depth), Y->vertical-ish; not found how to get a hinge along an edge. also draws ghost cover (orange outline blue) + green moved copy
23:55 Lead motions: top bar > Lead motions > Make one... opens editor window. new item named 'Lead motion 2' (why 2?)
00:12 stuck ~15 min on Lead motion rows: no visible way to add a joint as row; 'Record bars' counts 0 sliders when dragging joint values; Add field lists only lead motions. Accidentally opened Text editor Find&Replace sidebar in editor strip. Trying app search.
--- resumed after usage limit stop Mon Dec 14 08:01:47 UTC 2026
08:05 after restart: crane project was never saved (my miss). File>Recover>Last Session -> error 'Cannot read file /tmp/quit.blend'. trying Auto Save
08:3x redone crane: boom rot, trolley slide (Sits on BOOM via Set-up fold; 'sits on' button no-op 3 of 3), cover rotate. Green joint overlay of trolley/cover not at the real part's position in top view (suspected display). cover Axis X button gives sliver
freeze: after top bar Lead motions > Make one... (this session, 1 of 1) app unresponsive >12 min at 170% CPU; restarting. Project saved before (Service crane.blend)
search (left panel 'Search the app') for 'lead motion' gives 20 results with Go there / Show me / Guide: opening Guide
found: editor window scrolls; 'More ways to give it joints' (From two poses / Record Set start-Set end / Pick a joint then type values) hidden below fold; empty-state text says 'a joint above' (wrong, it's below)
09:xx lead motion 'Boom up' made with 3 rows via More ways > Pick a joint (typing name+Enter; clicking dropdown items did not work 3x). next: Show the crane
'Show the crane' built (nested Boom up 0-50% + trolley 1800->0 50-100%). editor warned about double-moving trolley (good).
job1 end: lead motions Boom up / Show the crane work via popover/Keep open sliders; cover opening not visibly clear. viewport redraw lags until later.
JOB2 start Mon Dec 14 08:24:38 UTC 2026
saved as /root/Yard loads.blend (not Documents; Save As dialog opened in /root, my path typing did not take). Pump lift name not used.
job2: Lifting plan hidden in default workspace (tab 8 greyed); found via Essentials dropdown > 'Lifting plans' workspace (1 click worked this time)
job2: Lifting plan = tab 8 in 'Lifting plans' workspace. Equipment: AT-100 sample crane placed (huge vs skid), Working pose; hook&capacity showed 13%
job2: Load = PUMP SKID.ASM 8 parts 7.635 t (est). Spreader beam.step imported (4 parts) via right Import STEP. Left Favourites 'Import STEP' only switches the tab (friction). crane use shows 114% in view after import.
job2: 2 lift points A,B on SKID FRAME added via Add lift point + clicks (hover shows 'Lift point on ...'); hard to hit a rail, pump/frame picked wrongly several times
job2: Make lifting gear window: A STEP file > Pick a STEP file read Spreader beam: 1 top + 2 bottom points proposed, own mass 4.44 t, WLL not typed (red). Typing WLL=15 t (my own invented number; the persona has no plate)
job2: gear window: cards (2 slings round a part) built hook>master link>2 slings. Own beam card in 'In this project' strip; clicking Master link + beam = 'master link is full'; clicking Crane hook + beam = beam hangs NEXT to master link (not between); dragging a node only moves it. Own beam not listed in Rigging > Spreader dropdown (only SB-10/25/50, LF-20). Side panel stays squeezed narrow after the gear window.
job2 end: PDF /root/Renders/Yard loads – lift plan.pdf 16254 bytes 2 pages A4. Slings round part from spreader hooks 'come later' - app refuses; beam not on sheet (Rigging: 2 slings round a part, 4 items 4.4 kg). Put on the load did not hang on hook (Sling legs not checked).
