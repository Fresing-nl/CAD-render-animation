# 1042e · Building site

## Source branches

- From main dd6826b91 including 1038c. First join b9f374d9c brings 0891f and 1037c. Kept main's wheel steering, raised chassis, telescopic cylinder details, quick plug plate and lock diameter. Retained the trailing half, axle roll and tool clearances. Removed the superseded loader and scissor placeholders. Made room in the bottom rail for the lock feeds and seated the grab valve block in a 1 mm register. Both contact checks failed before those changes.
- The list tool regenerated an unrelated crane animation with different key counts. Kept main's recording. No crane animation changes here.
- Second join d5c68b666 keeps the main steering linkage, adds the site spindle, extra equipment and joystick options. The small concrete mixer wheel and the drill head now have distinct names. Both prevented loading the catalogue. A 7 m pin request crashed the 20 t preview. The preview now uses the same limit as the warning. Reduced the roof corner tessellation on the domed backhoe cab to stay inside its Close-up budget. The shared crane recording again stays at main.
- Third join 0811e7b9e. Kept the tilt and attachment settings, main's four test files and the test for choosing the levelling beam under a rotor. The old combined test and its second half no longer apply. The merge tool warned about two old timing records. Replaced the attachment time with the local run and left out the redundant second half. Preserved main's crane recording as above.

**JOINED** on task/1042e-building-site. All three are local joins here. No queue entry or merge to main. 47 attachment tests passed, including end positions under a tiltrotator. This brings in the earlier attachment work. The new pin and coupler changeover is after the two-machine stop.

The source tips above are b9f374d9c (1037c), d5c68b666 (0891g) and 0811e7b9e (0908e). Their integration commits are b7fe087ea, a34e3d2af and d47650504 in that order. Refreshed from main 1a0f69da1 at 6c0117437. The running row is on the task branch.

## First two for the owner's look

[Review pictures](../../1042_page/e/README.md) · [Progress](PROGRESS.md) · [Sources](REF.md) · [Independent inspection](LOOK.md) · [Measurements and checks](MEASURE.md) · [Where the code lives](../../layout/1042e.md)

In the guide choose the modern diesel 20 t wheel loader or 19 t bulldozer in Full detail. Start with the side covers, then swing the fan clear. The loader hinges the rear grille sideways. The dozer lifts it. The comparison page shows the inherited and revised machines from matching cameras, followed by service views and a walk around.

- **Loader, round four.** Cut through the hood for pressed vented panels with folded edges, seals, hinge pins, stays and locks. Put the filters facing the opening. The bay has a diesel, air cleaner, exhaust, cooling pack, tanks, battery tray and pipework. The drive passes through the waist. Reworked the rear rails and mounted the valve bank and cab clear of the joint at both 40° stops. Kept the inherited segmented bucket edge.
- **Dozer.** Set track contact, clearance, roof, shoe spacing, blade and ripper travel from the drawings. Added service openings around the lift towers, side lockers and steps, belly guards, exposed roller hubs, motor connections and feeds for the blade and ripper. Added shank washers and cotters. The ripper uses two telescoping stages to fit its travel.
- **Both.** Fitted the suspended work seat from the common cab parts. Separated seat tilt from blade tilt. Each cab door turns on its own pin. Fitted stays and guarded work lamps. Full adds the bay and cab detail only to these two configurations. The guide and change note cover the visible controls.
- **Joined tools.** A digger mulcher cylinder crossed the flap hinge by 14 mm. Moved the pins with their ears. The grab and loader feed fixes are recorded above. The existing attachment options came across with 0908e. Changing between pins, mechanical wedge and hydraulic hook on camera remains for the next part of 1042e.

## Local evidence

| Check | Result |
| --- | --- |
| Yard, dumpers, skids, earthmoving, site machines, attachments | 32 + 45 + 51 + 75 + 29 + 47 passed |
| New Full checks | 7 passed, including half-open hardware, dimensions and cylinder travel |
| Targeted frame and preview checks | 23 passed |
| Digger and levelling beam selection | 219 passed and one mulcher failure initially. All four mulcher cases passed after repair. Only the affected cases were repeated. |
| Cylinder pin distances | 12 cylinders within stops over 5,625 poses. Smallest reserve 2.12 mm. |
| Detailed 1023g inspection | No findings at 450 sampled poses in 18 pairs. No new exception. Run [travel.py](travel.py) from the root with the project Python. |

During development the checker caught the fan motor, seat linkage and handle, a motor plate, a door at the walkway and the loader mounts at steering lock. The fixes preceded the final sweeps. The drilling rig also exposed a missing Full flag in shared track code. The site and skin tests passed after restricting the extra guards. Long tests now run in timed groups with the same parent selection.

Full rose from 171,781 to 242,831 triangles on the loader and 117,110 to 227,416 on the dozer. Normal is 29,378 and 29,864 respectively. The measurements page records elapsed and CPU times and the lighter levels.

## What remains unproved

- The reference index links 30 loader and 40 dozer photographs, including other models. Most show closed machines. Maker service descriptions and drawings informed the openings. The exact open bays, brackets, line routes, mass centres and ripper cylinder design are estimates. The load examples are static calculations on level ground. They give no operating ratings.
- The loader rear axle still stops at ±8° in Parts. The tyre would enter this hood at the other reference's 13°. Far was not timed separately.
- The clearance sweep samples 25 stations per selected pair. Only cylinder length got the full 25 × 25 grids. Every combination of seat adjustments, flexible line slack and clamp spacing, and clearance under load remain unverified. Redraw from the saved opening percentages for the stays and leads. A rigid Parts rotation alone cannot extend a gas spring.
- The independent inspection was by eyes. The requested model was GPT-6.3 Astra at High. This session identifies itself as GPT-6 Codex and does not expose a selectable effort. The requested setting could not be verified. Local geometry and tests were useful for the mechanical work. The owner's visual decision is still needed.

The local precheck passed in 94 seconds. The GitHub release list was unavailable through the proxy. The links to local pictures and notes resolve in both review formats.

## Handoff

Zero GitHub runs requested. Each push used `[skip ci]`. No queue entry, merge to main, release or version change. Stop here for the owner's look. First address feedback on these two, then continue with the other sizes and excavator attachment changeover after approval.

READY FOR THE LEAD: 1042e
