<a id="lifting-equipment"></a>
## Own lifting equipment (file format)

The cranes of this library are placed in 8 Lifting plan ([above](#lifting)); the files for your own cranes,
forklifts, hoists and rigging gear are written by hand. **One item = one folder** in a **Lifting equipment** folder of
[Locations](#locations) (your own one is `Documents\Fresing Render\Library\Lifting equipment` from the start):

- `My crane/My crane.json` – the data below,
- the model and, if you like, a picture (`.png` or `.jpg`) with the same name.

**Place** needs a STEP model with the extension `.step` or `.stp`. The library also lists items with `.glb`, `.obj` or `.fbx`
models, but you cannot place a crane from those files.

To share an item, copy its folder. The cranes that come with the app are **samples**: invented values to show how
the app works, marked "SAMPLE DATA – NOT FOR REAL LIFTS". A copy of a sample stays a sample until you have entered
the chart of your real equipment. If a single chart is marked SAMPLE, entering the same radii and capacities
again for that set-up keeps the mark, even when you change another chart. For an [A-frame](#a-frame) the SAMPLE mark stays until you change the loads
in **Load per tilt**.

The `.json` file holds these fields (masses and lengths in the file's `units`):

| Field | What |
| --- | --- |
| `format`, `format_version` | always `"fresing-lifting-equipment"`; `"1.0"`, or `"1.1"` for the kinds format 1.1 added (`rigging_set`, `lever_hoist`, `beam_clamp`, `eye_bolt`, `swivel_point`, `hook`, `master_link`, `quad_set`, `a_frame`, `heave_unit`, `sling_standard`) |
| `kind`, `class`, `name` | what it is (`mobile_crane`, `crawler_crane`, `forklift`, `sling`, `shackle` …), its size class, its name |
| `units` | `{"mass": "t", "length": "m"}` – masses t, kg or lb; lengths m, mm or ft |
| `mass`, `cog` | mass and centre of gravity `[x, y, z]` per moving group (`{"carrier": 30.0, "upper": 8.0}`) |
| `charts` | the load charts, one per configuration: `config` (`boom`, `jib`, `counterweight`, `outriggers`, `hs` – the wave height, always in m), `radius` and `capacity` lists (`null` = not allowed there), `wind_max` (m/s), `includes_hook_block` |
| `hook_blocks` | `[{"name": "main", "mass": 0.85}]` |
| `outriggers`, `tracks`, `axles` | the footprint for the ground-pressure checks |
| `wll` | rigging gear: the working load limit, or one per way of use (`{"straight": 8.0, "choke": 6.4}`) |
| `rigging` | rigging gear's own numbers; a `rigging_set` keeps its whole set here as `graph` – nodes (crane hook, master link, legs, shackles, lift points …) and the links between them; the Lifting gear window writes it |
| `rig`, `limits` | the joints of the model (each with its `role`: `slew`, `luff`, `telescope`, `jib`, `knuckle`, `extension`, `hoist`, `swing`, `outrigger`, `jack`, `track`, `travel`, `tilt`, `payout` – [Set up your own crane](#lifting-own-crane) writes it), the hook point and its falls; slew range and angles |
| `winch` | a deck crane's hoist winch: `speed` (m/s), `accel` (m/s²), `delay` (s), `modes` (`passive`, `active`, `tension`), for an A-frame `lead` (the drum, mm) and `hold`; a number that is not known is left out |
| `stands_on` | `"vessel"`: made for a ship's deck, without outriggers or tracks |
| `tilt_charts` | an A-frame's (`kind` `a_frame`) loads: `tilt` (degrees), `still` and `moving` lists, `hs` when for a wave height |
| `footprint` | an own crane without outriggers or tracks: the corners of the area it stands on (m) |
| `sample`, `derived_from` | set by the app for samples and their copies |
| `source` | where the values come from ("maker chart no. …, entered by …, date") |

A chart can also be read from CSV: one line per row, `radius;capacity` (decimal comma allowed) or
`radius,capacity`, a header line such as `radius (ft);capacity (lb)` for the units, and a line such as
`boom 30.4 m; counterweight 40 t` before each configuration. The app refuses a chart whose radii do not rise, a
capacity of 0 or less, a capacity that rises with the radius, or a wave-height column holding more than a calmer one;
it names the line. The capacity is always taken at the next longer radius of the chart, never in between.

**The cranes that come with the app** (twelve invented size classes, each with its model, its joints and its sample
charts; 8 Lifting plan > Equipment places them):

- **Mobile telescopic cranes (all-terrain)** AT-40, AT-100, AT-250, AT-500 – the number is the t at the shortest
  radius. Charts per boom length, counterweight and outrigger spread.
- **Crawler cranes with a lattice boom** CC-100, CC-300, CC-750, CC-1600 – CC-750 and CC-1600 also with a luffing jib.
  Charts per boom length (and jib length) and counterweight.
- **Knuckle-boom cranes on a truck** KB-20, KB-50, KB-100, KB-200 – the number is the lifting
  moment in t·m. Charts per outreach (how many extensions are out) and stabiliser spread.
  As you fold the arm, the cylinder above the main boom extends to a raised pin behind the elbow.
  It pulls the outer arm straight again when you unfold it.

None of them is a real crane, and every chart says "SAMPLE": the shape of each chart is plausible, the numbers are not
a maker's. Before you plan a real lift, copy the class nearest your crane and enter its real chart.

