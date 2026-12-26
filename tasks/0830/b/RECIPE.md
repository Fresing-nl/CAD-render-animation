# From STEP to film: a lift from the quay onto a deck (task 0830b, app 0.2.637)

Count on about an hour before rendering (an estimate from the two tests: they had the lift itself after 15 minutes). Choose the workspace **All functions** at the top left first.

1. **Import.** File > *Import STEP…*, click the customer's file, *Import STEP*. Press **Ctrl+S** and give the project the customer's name.
2. **The place.** 5 Scene & Render > *Quay*. The ship with deck and containers comes with it.
3. **The crane.** 8 Lifting plan > *Start the Lifting plan…* > *I understand*. Equipment: pick a crane of the right size (for 100 t: AT-100), *Place…*, look from the
   top and click on the quay, close to both the module and the deck.
   **It is a sample:** for a real plan ask the rental firm for the load chart and enter it in a copy of the crane. Without that the sheet is only an illustration, and it says so on every page.
4. **The load.** Set *Pick* (top bar) to **Top**, click the module. Load > *Use selected parts*. Type the **customer's mass**; the app's number is only an estimate.
5. **The gear.** Rigging > *Find lift points*. Choose sling and shackle. Longer legs stand steeper and carry less. Leave a margin: under 90 %.
6. **Hang it.** Hook & capacity > *Above the load*, then Rigging > *Hang on the hook*. Is it red? Take stronger gear, or *Move…* the crane closer.
7. **Hang it level.** Read the tilt. Above about 1°, type a length of its own at each lift point. For each point: √(a² + b² + h²), with a and b the point's distance sideways
   from the centre of gravity (the black and white mark) and h the height of the hook above the lift points (the *Measure* button in the top bar gives such distances). Hang it again. *(Task 0656 will do this sum for you.)*
8. **Start on the ground.** Hook & capacity: set *Clearance* to **0.02 m**, *Above the load*, *Hang on the hook*. Now the film begins with the module on the quay.
   Only do this after step 7: a crooked module would go into the ground, and the app refuses.
9. **The path.** Lift path & checks > *Set-down point…*, click on the deck. Stay away from the containers and the rail: **the app does not check the ship.**
   Enter the ground pressure allowed and the mats, then *Check along the path*. Over 75 % crane use: pick a nearer spot.
10. **Look for yourself.** Drag the time line from start to end, once from the top and once from the side. Watch the gap to the containers, the rail and the ship's house.
11. **Shorter film.** 6 Animation: the *Slew* takes about half the time. Shorten it, and move the steps after it forward (drag their bars in the time line). Then *Check along the path* again.
12. **The camera.** Press **Stop animation** first. Turn the view so that the boom never hides the module (look from the ship's side, or from the quay's end),
    5 Scene & Render > Camera > *Where I look now*. Then 6 Animation > *Fit camera to the whole motion* and *Build & play*. Look through the camera: is it yours?
13. **Look before you render.** *Quick look* makes a grey film of the whole lift. The app stands still meanwhile; that is normal. Set the 3D view to **Solid** first.
14. **One real picture** with *Render image*, Draft. This picture also goes on the first page of the plan sheet.
15. **The sheet.** Plan and drawings: names and date, then *Plan sheet (PDF)…*. If it says "Changed since the check", press *Check along the path* first.
    **Write by hand on the sheet that quay, ship and containers were not checked.**
16. **The time.** 6 Animation > Video: size and quality, *Time test (2 frames)*. Then add the film to 7 Render queue, remove old and stopped jobs, and start it for the night.
17. **The 3D page.** Make > 3D page: tick *Animation*, *Surroundings on the page* > **None** (otherwise the crane stands on open sea), *Export…*. Quay and ship are not on it: tell the
    customer, or send only the film.

Steps 7 and 8 were worked through with the app's own functions on a tester's project (tilt 5.2° → 0.1°, start 2 cm above the quay, all checks the same colour); steps 1 – 6, 9 and 13 – 17 were done by the
testers. Steps 10 – 12 come from what went wrong for them: that *Stop animation* keeps the new camera was tried, the shorter film was not.
