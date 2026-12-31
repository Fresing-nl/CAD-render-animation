# 1018g4 · Handover to 1018t

**Connected in a3bca6a93.** The three registered `building/<style>` pieces work through the new drawing call. On the earlier 1018q + c base the page calls `g4_parts.draw`. The two paths are tested separately.

## Open points in the core

- **Open bays.** A clear floor of 6,500 mm behind 180 mm posts needs an open frame with solid end and rear walls. The ordinary O stops at 1,100 mm. We share 1,545 mm across the openings and keep the corners, pad and 750 mm knees. The 1018c judge reports any unobstructed ray past 1,600 mm as a missing wall. A true through bay needs the check to expect the inner rear face.
- **Landing lights.** On this base five faces are “back”. One back rule would make a row of five. We use 480 × 900 mm slits above the door at storeys 2 and 6. With the new layout vocabulary put a cut at 180° on storey 4, then 90° and 270° on intervening landings. Split the daymark around cuts between 11,200 and 17,920 mm. On the earlier base an unknown layout word fails style validation.
- **Small or mapped cells.** A 6,000 mm cell has only 1,090 mm between margins, below the 1,200 mm bay threshold. The usual range starts at 7,000 mm. Keep a 600 × 1,500 mm hatch per cell by angle even where no bay fits. A supplied outline becomes walls. A wide mapped front gets a 1,600 mm high service leaf because the check requires that for a door in walls.
- **Banks.** A copy of the main cylinder has the same diameter. Allow a 6,000–8,000 mm later bin alongside an 8,000 mm one with a 600 mm clear aisle. Recompute the bridge supports after a height change. The current example varies diameter between banks.
- **Roof and growth choices.** Pair 13° with mono and 32° with gable (today mono caps at 15°). Reserve the full silo and lantern roofs and the shed's open front for their fittings when growing. Use `H.grow(b, forbid=g4_parts.ROOF_EXCLUSIONS)` for these buildings. Without that option the 500 examples get 214 silo chimneys and 317 shed chimneys. A fit-specific list in the data would survive all callers. For tiled shed eaves a red flat tile stands in for the wavy pan whose exposed back the judge found.
- **Approach.** The yard needs 18 m of hardstanding and a shared aisle across the bank. Leave out domestic paths and bells on service hatches and keep field boundaries separate from the building. A lamp's optic needs transmissive panes without the room shader. No light signal is guessed.

## Wider drawing sample

Adding styles changes the test numbers of the original styles because the judge enumerates sorted ids. These two examples also fail directly on the untouched q + c base b36b9ed75 and on 1018t a3bca6a93 **before** installing the g4 files. Please keep sample numbers stable across style additions and repair the source pieces.

- `judge(G.make("shop", 7003, "it_old_town"), "full", 7003, 150)` finds 0.042 m² of the rear surround in the same plane at [1.25, 10.47, 1.0].
- `judge(G.make("row", 2002, "gb_thirties"), "light", 2002, 150)` finds an antenna inside chimney 0 at [3.17, 3.85].
