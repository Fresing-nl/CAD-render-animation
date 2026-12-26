# Task 0536d – which settings show in the user's units

Each row: a setting that is stored as before (`fields.json` unchanged for it) and drawn through a **shown field** –
an unsaved twin with get / set (`blender/units_fields.py`), its label "Name (unit)". Metric (and any set whose unit for
the kind is Metric's standard) keeps the stored unit: what Metric users saw before is unchanged.

| Class | Settings | Kind | Stored in | Imperial shows |
| --- | --- | --- | --- | --- |
| FRCable | a_free, b_free, sea_layback, sea_depth, sea_laid, mbr | distance | m | ft |
| FRCable | back_tension | force | kN | kip |
| FRCableRider | at | distance | m | ft |
| FRSpool | wound | distance | m | ft |
| FRVessel | length, beam | distance | m | ft |
| FRLiftPoint | length | distance | m | ft |
| FRLiftLoad | clearance, leg_length, top_length | distance | m | ft |
| FRLiftLoad, FRCraneGroup | mass_t | mass | t | lb |
| FRCraneSetup | hook_block_t | mass | t | lb |
| FRLifting | path_clearance, clearance_m, clear_machine_m, clear_structure_m, zone_margin | distance | m | ft |
| FRSceneSettings | sea_depth, sea_clarity, water_level, props_far | distance | m | ft |
| FRSceneSettings | small_part_mm, out_bleed_mm | size | mm | in |
| FRSceneSettings | light_rotation, sun_elevation | angle | ° | ° |
| FRSea | hs, swell_hs, swell2_hs | distance | m | ft |
| FRSea | from_deg | angle | ° | ° |
| FRWeb3D | env_sun_height | angle | ° | ° |
| FRMakerOutdoor | width, depth, radius, flatten_height | distance | m | ft |
| FRMakerSimple | width, depth, eaves / pitch | distance / angle | m / ° | ft / ° |
| FRPlaceSettings | by_distance | distance | m | ft |
| FRAnimBlock | speed_rpm | turning | rpm | rpm |
| FRAnimBlock | speed_mms | feed | mm/s | in/min |
| FRAnimBlock | speed_mmin | speed | m/min | mph |
| FRAnimBlock, FRWeather | wx_drop_size, drop_size | size | mm | in |
| FRAnimBlock, FRWeather | vw_speed, vessel_speed | sea_speed | knots | kn |
| FRCnc | rapid_x/y/z | feed | mm/min | in/min |
| FRCnc | x/y/z_travel_from/to | size | mm | in |
| FRCnc | accel_x/y/z | acceleration | mm/s² | in/s² |
| FRToolpath | rough_rpm, finish_rpm | turning | rpm | rpm |
| FRToolpath | rough_feed, finish_feed | feed | mm/min | in/min |
| FRXVWindow (Exploded views window) | x_mm, y_mm, z_mm | size | mm | in |

Typed numbers in the modals: **Place** (Move: the user's size unit, Turn: °) and **Exploded views** (drag: size unit)
read "2,5" and "2.5" alike (`units_fields.typed_number`).

## Stay as they are (on purpose or open)

- **Lens (mm)** – a lens is named in mm everywhere (the brief).
- Blender's own part-scale length fields (Location, sizes): they already follow the scene's units (0536b).
- CNC angular rapids / accelerations of A/B/C (°/min, °/s²) – no kind for them; the same in both systems.
- The sea cable's weight (kg/m) – no kind for a weight per length (0536f's texts show it).
- Dialog fields of the lifting operators and the terrain operators (form windows) – **open point**: a twin on an
  operator's properties needs its own path (form_window's group).
- The workshop maker's fields (`FRMaker`, lanes 0621 / 0622) – **open point**, for that lane.
- Not drawn as a field anywhere (nothing to show): FRFlex length, FRCraneSetup.stroke, the welds' angle, `unit_m`,
  the `quiet_*` minutes, vector settings (FRLiftPoint.co …), `min_mm`, `sea_cut_*`, `apart_m`.
- The PC check, the test tour and the self-test stay metric (the owner's checks).
