# 0899 – Vehicle lifts and what else a garage has (0899a, b)

**Started by:** owner, 25 Dec 2026: "And for garage shops there should be different kinds of vehicle lifts, for all sizes of cars and trucks." (Spelling put right by the lead.)
**Order:** **a** now · **b** after a, 0860d and 0860e, 0895a's note

# 0899a – The lifts

**Who:** worker · **Model:** Opus · effort Medium · **Status:** running (25 Dec, `claude/vibrant-hypatia-fxhkdy`) · **Starts from:** `main`
**Area:** new `core/lifts/` (one file per kind, found by itself), `core/lifts/_kit.py`, tests, `tasks/0899/REF-lifts.md`, **`tasks/0899/LIFTS-API.md`** (early on `main`, `[skip ci]`), `tasks/0899_page/a/`. No app code yet; shapes by `core/vehicles/kit.py` as it is on `main`, not changed

1. **Look first:** two or three real ones per kind with the maker's sheet: size, load, height, stroke, posts, arms, drive. Numbers marked opened / from a search / estimate; links, no pictures in the repository, no make's badge or name.
2. **Kinds, each in its real sizes:** two posts, with a bar above or a plate on the floor (2.5 – 8 t) · four posts with tracks (3.5 – 20 t), with a second small lift between them · scissor: low, middle, full height, let into the floor · rams in the floor, one to three, for cars, vans, buses and trucks · **mobile columns, 4 – 8 of them, for trucks and buses** · heavy platform lift for trucks and trailers · **pit** with its edge, lamps, steps, cover and a jack that runs along it · motorcycle and quad · parking lift for two or three cars · car lift between floors.
   **Beside them:** trolley jack, bottle jack, stands, gearbox jack, engine hoist and stand, tyre changer and balancer, brake tester in the floor, wheel aligner, ramps, oil drain, tool trolley, exhaust hose on its rail. What the workshop's things of 0860d already have is not made twice (`tasks/0860/THINGS-API.md` on `claude/charming-keller-8yllx6`).
3. **They move by one number, the height:** arms swing and pull out, pads turn up, chains, screws, cylinders, scissors and locks follow; hoses and cables stay whole.
4. **Where it may take a vehicle** is data: pads or tracks, their reach, load, clear width and height; the slot form of 0895a (`tasks/0895/SLOTS-API.md`) when it is there.
5. Depth rule and levels of 0885 (≤ 40,000 Close-up, 8,000 Normal, 800 Traffic); used, greasy, marked: a workshop, no catalogue.

**Page for his OK ("WAITING FOR YOU:"):** each kind down and up with a vehicle of the app on it (vans and trucks of `main`, plain ones will do), close at a post, an arm and a scissor, the grey picture, all options, a person for scale. After his OK: `[full run]`, `--queue --no-version`.

# 0899b – In the app: a vehicle on the lift, a garage in one click

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for his OK on a, 0860d and 0860e on `main`, 0895a's note · **Area:** new `blender/lifts.py`, `ops_lifts.py`; entries in the Workshop tab's things; two kinds in the workshop generator; tour, PC check, guide

1. **"Put on a lift…":** click a vehicle (the app's or the user's own), choose a lift; those that fit stand first, the others with their sentence. Arms go under the lifting points, the vehicle goes up, **its wheels hang down on their springs**; doors, bonnet, a wheel or the engine (0896a) can come off beside it. It drives onto tracks or over the pit by 0895 when b is there.
2. Height, arms and locks as a slider and as steps.
3. **Garage for cars** and **garage for trucks and buses** as kinds of Generate… (0860), with pits, doors of the right size, benches, tyres, office.

**Clip for his OK:** a van drives in and goes up; a truck on six columns.
