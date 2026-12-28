# 0896 – Engines, gearboxes, axles, springs, off-road (0896a – d)

**Started by:** owner, 25 Dec 2026, his answer to 0883e's page ("looks good so far") · **Goes on from:** 0883e, which lands as it is
**Order:** **a, b** when 0883e is green, side by side · **c** after b and his OK on 0883b · **d** after his OK on 0887b
**Not:** how the vehicle rides (0847) · how the cab moves (0886) · working inside an engine

## What the owner said

> "We should also add good-looking motors and gearboxes for the different vehicles, in their best quality, and with different quality levels when further away. There should also be off-road configurations. And a hub reduction gearbox for the trucks, and other configurations like that. And the different suspension types. […] There should also be truck configurations for off-road and such."

(Spelling put right by the lead.)

## Rules for every part

"Rules for every part" of 0883, the depth rule and levels of 0885. **Decided by the lead on 0883e's question:** its raised limits stand (wheel 15,000 / 3,100, axle 25,000 / 3,300, frame 30,000 / 2,700); a whole truck may have 60,000 at Normal up to three axles and 4,000 more for each further one. An engine: ≤ 60,000 Close-up, 4,000 Normal, 150 Traffic, nothing at Far; what cannot be seen is not drawn (engine under a closed cab: only what shows from below and through the grille).
Hub reduction and springs change what fits (height, weight, clearance): sizes from makers' sheets with links; proportions and build are the real ones', badge and name our own.

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **a** | Engines, gearboxes, electric drives | Opus · High | 0883e green | pictures |
| **b** | Axles with hub reduction, all-wheel drive, kinds of springs | Opus · High | 0883e green | pictures |
| **c** | Off-road trucks | Opus · Medium | b, his OK on 0883b | pictures |
| **d** | The same for vans, cars, buses and machines | Opus · High | a, b, his OK on 0887b | pictures |

---

# 0896a – Engines, gearboxes, electric drives

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for 0883e's green run
**Starts from:** `claude/nice-davinci-nob6wi` · **Area:** new folder `core/vehicles/drivelines/`; in `chassis/rails.py` only the engine and gearbox drawn there today go out; tests; `tasks/0896/DRIVE-API.md`, `REF-engines.md`; `tasks/0896_page/a/`

1. **Engines:** in-line six of 9, 11, 13 and 16 l, **V8 of 16 l**, four cylinders of 5 l; gas version; an older one. Block with ribs, head cover, oil pan, filters, fuel rail and pipes, turbo and manifold, belts with pulleys, fan with its ring, starter, alternator, compressor, wiring in its clips, mounts. In front cooler, charge-air cooler and hoses; behind exhaust treatment and silencer.
2. **Gearboxes:** automated twelve-speed with its retarder, automatic, manual with its lever; clutch housing, power take-off with a pump (tippers, cranes), transfer box; **propeller shafts** with joints and centre bearing to every driven axle of every length.
3. **Electric:** motors with a gearbox in the frame, driven axle with its motors, inverters, orange cables, cooling pipes; fuel cell.
4. **It turns:** fan, belts, shafts by name, for 0847's rig and 0884j.
5. **On its own as well:** an engine or gearbox can be placed alone: on a stand, a pallet, in the hook, for a workshop picture. Clean, used, oily.
6. Which one belongs in which truck is a rule with a standard; the user may choose another that fits.

**Way:** 0883b points 1 and 6. **Page for his OK:** the six on stands; one in the truck with the cab tilted, from below, through the wheel arch; the grey picture; one engine at all four levels from the distance it is meant for; all options.

# 0896b – Hub reduction, all-wheel drive, kinds of springs

**Who:** worker · **Model:** Opus · effort High · **Status:** built, waits for the owner's OK on the pictures
**Starts from:** `main` (0883e is in; not from its old branch) · **Area:** `chassis/axle.py`, `axle_sets.py`, new `chassis/springs.py`, `truck_rig.py`; facts in `truck_frame.py`, `truck_space.py`; `tasks/0896/REF-axles.md`

1. **Driven axles:** single reduction (large housing) · **hub reduction** (small housing, planet gears in the hub with its bulging cover) · tandem with through drive · driven steered front axle with its joints · hydraulic front wheel motors · electric axle. Locks for the differentials as choices.
2. **Axle sets that are missing:** 4 × 4, 6 × 6, 8 × 6, 8 × 8, 10 × 8, **8 × 4 with a fifth wheel** (0883l needs it for heavy haulage). Wheelbases, own weights and loads from sheets.
3. **Springs, front and rear apart:** leaves, parabolic and in packs · tandem on a pivot · air with two, four, eight bellows · independent front wheels with double arms · rubber blocks · hydraulic with levelling. **They follow the load:** leaves flatten, bellows and dampers get shorter with the axle's travel (open in 0883e); the fifth wheel's plate rocks.
4. What each brings: height of the frame, clearance under the axle, travel for 0847's rig, weight. What does not go together is refused with a sentence.

**Page for his OK:** each axle from the rear corner and from below, each kind of spring empty and loaded, one truck over a kerb with crossed axles, all options.

## Report (0896b, 28 Dec 2026)

**Built.** Driven axles, locks, five axle sets that were missing, the 8 x 4 with a fifth wheel, springs front and rear apart, and all of it moves on the app's own vehicle joints. Notes: `tasks/0896/AXLE-API.md`; sources: `tasks/0896/REF-axles.md`;
page: `tasks/0896_page/b/index.html` (made by `tools/truck_axles_sheet.py`).

- **Choices** (new or longer): springs (six kinds), springs in front (six), last reduction (four), locks (three), front wheels with oil motors (two). What does not go together is said in a sentence; `tests/test_truck_axles.py` tries seven of them.
- **Measured on our shapes:** free under a driven axle 260 mm with a single reduction, 290 mm with hub reduction (then the U-bolts are the lowest, not the housing), 330 mm on all-wheel drive. Frame 1015 mm on air, 1055 mm on
  leaves empty and about 1025 mm loaded, 1135 mm with a driven front axle.
- **Movement:** at 80 mm of travel, both wheels up, down and crossed, every arm, leaf, rod and shaft ends within 12 mm in height of its place on the axle, and within 50 mm along (the axle goes straight up, an arm's end goes round its pin). In
  Blender the parts stand within 2 mm of the plan. The fifth wheel's plate rocks up to 7 degrees each way (then its ramp meets the mounting plate) and follows the trailer over a crest in a film.
- **Triangles:** every axle under 25,000 Close-up and 3,300 Normal.
- **Estimates, not sheets:** the weights of springs, locks and oil motors, how far a loaded leaf sinks, the 120 mm a driven front axle lifts the frame. The 8 x 8's numbers are from search summaries; there is no sheet of a 10 x 8.
- **Open:** a leaf half turns stiff at its eye, it does not bend while the truck drives (the shape does flatten with the load). A truck driven live keeps the plate as it stands; the film moves it. 0896a's shafts, transfer box and electric axle
  overlap with this task's: whoever lands second keeps one of each (`AXLE-API.md`).
- **Tests:** 43 new ones in `tests/test_truck_axles.py`, one for the plate in `tests/test_vehicle_combos.py`. One `[full run]`, green on 5cd886d (run 52331739179); an earlier push of the same work was replaced after two minutes, for a column of the
  page. No independent check was made: the brief asks for none, the second AI's review comes after the merge.
- **Sites that stayed closed** (the environment could not be changed): Mercedes, Tatra, Rheinmetall and two Australian dealers. The 8 x 8's numbers want a look at a real sheet.
- **Model:** Opus · High; right for the springs and the rig, the page and the texts would have done with less.
- **Found on the way:** arms pinned close under the rail pulled 60 mm at their axle: they are pinned deeper now, as the real ones are (a small change to 0883e's air springs).

# 0896c – Off-road trucks

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for b and his OK on 0883b · **Area:** `extras/offroad_<name>.py`, `bodies/expedition.py`, rows in `truck_uses.py`, `tasks/0896/REF-offroad.md`

1. **A choice "Road · Site · Off-road"** that sets what belongs together, each still to be changed: all-wheel drive, hub reduction, large single tyres with coarse tread, high frame, short overhangs, steel bumper with a skid plate, lamps behind bars, raised air intake, winch, stone guards, spare wheel with its small crane, sand plates, jerry cans, roof rack, work lights, tyre pressure hoses.
2. **Shown as numbers:** clearance, front and rear angle, angle over the belly, depth of water it may go through.
3. **Bodies and uses:** expedition truck with a living box · quarry and mine tipper · timber in the wood · desert and pipeline · tank fire engine (0894d) · rally service · farm and forestry · expedition and rescue 4 × 4 on a van (d).
4. Mud and dust from below upwards by 0883k; on terrain, ruts and through water by 0847d, 0861 and 0862 as they are.

**Page for his OK:** four trucks, one of them on rough terrain, one through water, all options.

# 0896d – The same for vans, cars, buses and machines

**Who:** worker · **Model:** Opus · effort High · **Status:** later – after a, b and his OK on 0887b; the lead sharpens it then
Small diesels and petrol engines lying across or along, electric drives of vans and cars, a bus's engine at the rear, a machine's under its hood · struts, arms, twist beam, leaf springs · all-wheel vans with a higher body, pickups and off-roaders.
