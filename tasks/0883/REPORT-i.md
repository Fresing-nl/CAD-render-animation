# Report 0883i – special truck bodies, a start (25 Dec 2026)

**The owner's answer to the pictures (25 Dec):** all 18 types stay, the looks are made again in task 0894. So they land with `weight=0`: there for who asks for them by name, never picked by Random.

**What there is.** 18 bodies for trucks put together from parts (`core/vehicles/bodies/`): tank for fuel, milk, water · silo · concrete mixer (the drum turns) · concrete pump · refuse collector · vacuum
and sewer · sweeper · road works with arrow board · gritter · sliding bed · heavy recovery · car transporter · cherry picker · workshop · cable drums · mobile winch. Each has its lengths, looks, lamps, moving
parts and most of them a state open or at work. Things that go with them: crash cushion, plough, side locker, fuel valve cabinet, silo blower, sweeping gear. `FLOORS` = the loading floor as data
(cable_drums, car_transporter, recovery's slide_bed, road_works, winch, workshop); 0883h's `floor(v)` on `Body` is the better place, 0894 should use that one.

**Changed in 0883a's frame (small, additive).** `Body.hangs` = metres at its rear end where a body hangs down beside the frame. The last axle keeps that much clear and nothing hangs on the frame's sides
there. Used by refuse (1.45), concrete pump (1.15), sliding bed (0.50). Note in `TRUCK-API.md`.

**Found by 0883a's own test of random trucks, after the merge** (23 of 500 trucks): the refuse hopper in the last wheel on a short frame, the cherry picker's legs in the tank and the front wheel, the winch's
anchor plate in a locker, the sweeper's wide brush in the nozzle, an open door in the cab, silo cones in the spare wheel; a loader crane was offered with a concrete pump. All mended: now 0 of 500, and 5 of 6,000
(three with the sliding bed, one with a winch and a crane between two beds, one with road works). In that test a wheel against a body is now judged by the drawn surface where the
boxes meet (a bed at a slope has a box that says nothing); it still finds the refuse fault when the mending is taken out.
**Found while making the owner's page:** the 12 m³ mixer was 1 cm too high by its own formula and quietly became a flat bed; my test let the mixer off. Both mended: every length fits (at most 3.98 m).

**Sizes** (`REF-i.md`): from what web searches showed of the makers' sheets; no sheet could be opened from here. No real numbers for the water tank and the workshop. 0894p reads them again.

**Triangles:** within 80,000 / 9,000 / 900 / 44; the mixer, vacuum, cable drums and pump are a little over at Normal before the frame thins them.

**Pictures:** `tasks/0883_page/i/` (126), made by `tools/truck_special_sheet.py` + `make_page_i.py`; they show the bodies before the last mending (legs, doors, cones).

**Tests:** `tests/test_truck_bodies_special.py` (70, ~17 s on 4 workers). No PC-check line, tour stop or function entry: nothing the user can see yet (0836g / 0883m bring the page).

**GitHub:** one `[full run]` (51825598373): every test piece green. "Real app r18" was stopped at 15 min while GitHub's own checkout hung, before any test ran; that one job was run again, green.

**Open, for 0894 and the lead**
- Side things (sweeping gear, fuel cabinet, locker, blower) have their own state, apart from the body's: a sweeper set to "sweeping" does not lower its brushes by itself.
- `crash_cushion` and `side_locker` are things, not bodies, and keep weight 1 (not among the 18). In 300 random trucks neither came up.
- `size()` gives the size on the road, not at work; 0883h's `standing` / `reach` do that better.

**Model and effort:** Opus · Medium as briefed. For 18 bodies in one session that was too little for looks that please him: 0894 with High on two bodies first is the better way.
