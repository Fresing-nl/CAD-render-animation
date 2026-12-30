# 0899 – Vehicle lifts and what else a garage has (0899a, b)

**Started by:** owner, 25 Dec 2026: "And for garage shops there should be different kinds of vehicle lifts, for all sizes of cars and trucks." (Spelling put right by the lead.)
**Order:** **a** now · **b** after a, 0860d and 0860e, 0895a's note

# 0899a – The lifts

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done 29 Dec, no version (`claude/0899a-run`, started by the lead; his OK: `tasks/answers/2026-12-29.md`) · **Starts from:** `main`
**Area:** new `core/lifts/` (one file per kind, found by itself), `core/lifts/_kit.py`, tests, `tasks/0899/REF-lifts.md`, **`tasks/0899/LIFTS-API.md`** (early on `main`, `[skip ci]`), `tasks/0899_page/a/`. No app code yet; shapes by `core/vehicles/kit.py` as it is on `main`, not changed

1. **Look first:** two or three real ones per kind with the maker's sheet: size, load, height, stroke, posts, arms, drive. Numbers marked opened / from a search / estimate; links, no pictures in the repository, no make's badge or name.
2. **Kinds, each in its real sizes:** two posts, with a bar above or a plate on the floor (2.5 – 8 t) · four posts with tracks (3.5 – 20 t), with a second small lift between them · scissor: low, middle, full height, let into the floor · rams in the floor, one to three, for cars, vans, buses and trucks · **mobile columns, 4 – 8 of them, for trucks and buses** · heavy platform lift for trucks and trailers · **pit** with its edge, lamps, steps, cover and a jack that runs along it · motorcycle and quad · parking lift for two or three cars · car lift between floors.
   **Beside them:** trolley jack, bottle jack, stands, gearbox jack, engine hoist and stand, tyre changer and balancer, brake tester in the floor, wheel aligner, ramps, oil drain, tool trolley, exhaust hose on its rail. What the workshop's things of 0860d already have is not made twice (`tasks/0860/THINGS-API.md` on `claude/charming-keller-8yllx6`).
3. **They move by one number, the height:** arms swing and pull out, pads turn up, chains, screws, cylinders, scissors and locks follow; hoses and cables stay whole.
4. **Where it may take a vehicle** is data: pads or tracks, their reach, load, clear width and height; the slot form of 0895a (`tasks/0895/SLOTS-API.md`) when it is there.
5. Depth rule and levels of 0885 (≤ 40,000 Close-up, 8,000 Normal, 800 Traffic); used, greasy, marked: a workshop, no catalogue.

**Page for his OK ("WAITING FOR YOU:"):** each kind down and up with a vehicle of the app on it (vans and trucks of `main`, plain ones will do), close at a post, an arm and a scissor, the grey picture, all options, a person for scale. After his OK: `[full run]`, `--queue --no-version`.

## Report (0899a)

**What there is:** `core/lifts/`: 10 kinds of lifts in 43 sizes and 13 garage things, each a file found by itself, drawn with `core/vehicles/kit.py` as it is. One number, the height, moves
everything: arms, locks, ropes, chains, screws, cylinders, scissors, ramps; every hose and rope keeps its length (only the exhaust hose's balancer rope winds up). Where a lift takes a vehicle is
data, also in the words of 0895's planner (`lifts.places`). Hand-over note `LIFTS-API.md` (on `main` since 25 Dec), sizes with their sources `REF-lifts.md`, pictures `tasks/0899_page/a/`.

**Checked** (`tests/test_lifts.py`, every kind, size and option by itself): triangle limits at the three levels, same size at every level, nothing jumps or bends that is stiff, hoses keep their length, rods stay
in their barrels, the number is the measured height, nothing through the floor but in its own opening, arms hold together at full reach, nothing drawn twice, both sides there, the note's example runs, no make's
name. The tests found: rods that left their barrels, hoses through the floor, the right post without its carriage (drawn on the left one), arms too short for their reach.

**Sizes:** 17 of the makers' sheets opened after the owner allowed five sites, the rest from search extracts or estimates; every number is marked. Estimates: two posts of 6.5 and 8 t, posts and tracks of the four-post lifts from
7 t, low scissors, platform tracks, car pit, bottle jack, stands, gearbox jack, engine stand, balancer.

**Limits:** more than four mobile columns are more machines and may have the limits × columns / 4. The app has no car, motorcycle or quad: the page draws plain stand-ins of its own (`tasks/0899_page/make.py`). The tool trolley and
workbench are 0860d's. The upper floor of the lift between floors is the building's, not the lift's.

**After his OK (29 Dec, a run started by the lead, branch `claude/0899a-run`):** `main` merged in without a conflict.
- A wrong number of axles is refused with a sentence when it is chosen: "8 columns stand at 4 axles, not 2"; three rams with one axle stopped with an error before. `takes()` counts the load from the columns that stand there.
- The same fault at the two-post lift: lifting points or arms that do not go are refused when chosen, no longer first when it is built.
- For 0899b, in `LIFTS-API.md`: another size of a lift with its own axles = `L.change(sp, size=…, axles=None)`; the rams' `axles` are metres from the first ram.
- Not changed: a ram asked for beyond its slot still stops at the slot's end without a word.

**Tests:** 9 new ones in `tests/test_lifts.py`, all failed before the mend; 146 pass (71 s on the 2-core cloud machine). One full run, green at the first go: 178 jobs, none red (run 52598005205).
**Model:** Opus 5.6; right for this. No message with the task's number reached the run: it took 0899a because that was the only row on `main` that said "started by the lead" and it had no run branch yet.

READY FOR THE LEAD: 0899a

# 0899b – In the app: a vehicle on the lift, a garage in one click

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for his OK on a, 0860d and 0860e on `main`, 0895a's note · **Area:** new `blender/lifts.py`, `ops_lifts.py`; entries in the Workshop tab's things; two kinds in the workshop generator; tour, PC check, guide

1. **"Put on a lift…":** click a vehicle (the app's or the user's own), choose a lift; those that fit stand first, the others with their sentence. Arms go under the lifting points, the vehicle goes up, **its wheels hang down on their springs**; doors, bonnet, a wheel or the engine (0896a) can come off beside it. It drives onto tracks or over the pit by 0895 when b is there.
2. Height, arms and locks as a slider and as steps.
3. **Garage for cars** and **garage for trucks and buses** as kinds of Generate… (0860), with pits, doors of the right size, benches, tyres, office.

**Clip for his OK:** a van drives in and goes up; a truck on six columns.
