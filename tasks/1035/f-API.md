# 1035f · From the street to the wall

Call `fresing_render.core.place_forecourt.build` once per fitted parcel. East, north, up in local metres. Plain data in and out. No changes to the place.

```python
lot = dict(id="way/1", plot=[(0,0),(20,0),(20,25),(0,25)],
           street=[(0,0),(20,0)], building=[(5,10),(16,10),(16,19),(5,19)],
           tags={"building":"house"}, door=(8,10), garage=(13,10),
           street_z=1., level=1.35)
out = build(lot, country="NL", seed=4, detail="normal", edits={})
```

- Supply a simple plot outline including the crossover, a building outline and one straight street **edge**, in either direction. Split at corners. Use one level across the street end and one finished level at the building, defaulting to street level then zero. The maker grades the ground between them with eased changes of slope. No car surface over 15%. Impossible fits are reported. This is a scenery allowance for ordinary vehicles.
- Optional `blocked` is a list of exclusion rings (water, neighbours, other buildings including outbuildings, through roads, trees). Give `door`, `garage`, `shed` and `docks` (list) as xy threshold points. Supply fitted points on the outside of walls. Without a door use the street-facing wall. Optional `kind` refines building or amenity tags. Use house, villa, farm, hall, shop, school, church, office, hospital or fuel. Optional `layout` is single, double, side, shared, farm, u or walk. A shared court uses **one** common parcel with a list of `shared` extra threshold points.
- `drives` is a list of dicts with lasting `id`, street-to-site `line` of xy pairs (reverse accepted), optional width and tags including surface, width, highway. Give mapped ways first, cut at street and threshold. `surface` on lot overrides regional defaults. Supported finishes include clinker, slabs, gravel, asphalt, printed, strips and sand. Supply `year` for the regional house period. 1020d supplies paving, driving side, kerb, house style and bin. Missing there are private drive layouts, construction dates of paving, local falls, dock clearances and parking rules. These are guesses.
- `detail` is near (3 m), normal or far. Reserve near for short camera plots. Retain the user layer `edits` across remakes, keyed by output id, with `delete=True`, xy `move` delta or `surface`. Change a route by replacing its `line` or `width`. Moves must stay on the plot and clear. The edited route owns its contacts.
- `pieces` gives id, kind, surface, guess, rings (xy, outer counterclockwise, holes clockwise), mesh (verts xyz, faces, materials per face). Paving can be trimmed at shared contacts. `ends` gives id, line, level, width, signed cross_fall, outwards xy unit direction and surface for 1020i. `marks` gives id, kind, line (xyz) and width for 1020e. `left_out` names unsafe fits. Keep the plot id across a remake.

## For z

1. From 1031c supply the parcel, fitted building and frontage, known path and garage access, walls, gate gaps and unmovable footprints **before** filling the garden or working yard. Include mapped service drives and footways with their source ids. Resolve common land once. Keep the plot off the neighbours, water and carriageway. Trim terrain to the finished surfaces and cut back duplicate drive paint and fences. Give 1020i and 1035c the street openings and levels.
2. Reserve the returned surfaces and manoeuvring space in garden_life, yard_life and street planning. Keep earlier garage, bin and bike models only where they have room. Pass wear to 1020e. Place the meshes by finish, replacing coarse planting with the local species. Use the same user edits and seed on every rebuild. Show guesses and omissions, including a dock that has no safe approach.
3. No button or saved fields here. The app wiring, camera selection, guide and user controls belong to 1035z.
