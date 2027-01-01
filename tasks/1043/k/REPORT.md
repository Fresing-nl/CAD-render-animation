# 1043k · Real outlines and churches combined

[Pictures for the owner](../../1043_page/k/README.md) · [Progress](PROGRESS.md) · [Measurements and references](REF.md) · [How to call it](API.md)

Built from `origin/task/1035z-whole-world` at `9f42aee40` on `task/1043k-buildings-one-knows`. Invented sites only. No version, new button, queue, merge or full run. Every commit carries `[skip ci]`. The task list on main was left to the lead because the start message authorised the task branch only.

## What changed

* The two existing map choices now share the wall rows, exposed spans, street door and measured roof. A lower aisle can cover the bottom of a nave while the upper windows remain visible. A clock needs a clear tower stage. Bell louvres, buttresses, crosses, crescents, galleries, drum openings and ribs follow their support. Signs use part of the stated height.
* The app can take a supplied open record. Tag edits override map tags, which override record defaults. Materials and colours can be supplied separately. Year and architecture help choose a local type. Estimates are listed on the drawing. A plain rectangular outline takes a fitted composition. A measured roof or irregular outline uses the mapped shell.
* There are 44 worship types, including 21 new regional variants sharing the same builders. The variants change proportions, local finishes, forms of tower, roof and openings. The proportions are estimates. The country and period tables still lack local worship construction dates, denominations and tower forms.
* Ten invented multipart examples show bare shapes, dressed and detailed. Civic buildings keep the existing core windows. Additions include platforms and canopy supports, gallery rails, stone and metal courses, entrance fittings, chimney caps and tower conductors. The stands face an empty court with space at the corners. The yard and gate need checked land and remain optional.
* [32 photographs from 15 countries and four drawings](REF.md) informed the work. An independent agent compared ten old views with photographs, ranked twenty faults and looked again twice. The first corrections raised the windows above the aisle, removed stacks of small transept windows, reduced repeated clocks and thickened the minaret galleries. The second added slim bars and reveals to the drum, red lattice doors to the temple and joints to the sample forecourt. The paving is in the demonstration scene only.

## What I checked

* `~/venv/bin/python -m pytest -q tests/test_real_parts.py tests/test_building_worship.py tests/test_joined_place.py --tb=short --disable-warnings` — 128 passed in 72.58 s, 102 warnings. Includes all worship types at three levels, height and roof direction, materials, edit precedence, one clock per tower, clear joints, seats and a joined street. The roof-rise, incompatible style, seat-backing and false-courtyard checks each failed before the corresponding fix. No new test file.
* [Repeat the world checks](../../1043_page/k/measure.py) with the project Python. All ten 0863a maps and twenty seeded streets had the same 1020a results before and after. Five difficult maps and all twenty streets retained only the warnings about empty street edges and too few street items. Only the houses example in the ten exercised a building replacement. The twenty streets exercised sixty buildings. Mesh coordinates were finite and within the road, river, width and ground limits. This is a bounds check plus the existing footprint checks. It does not prove that every projecting fitting clears every possible neighbour.
* Rebuilt the user guide and checked the two map choices in its HTML. [Picture script](../../1043_page/k/render.py) uses the app's Blender world and Cycles, noon at 56°, morning at 17° and overcast. The four older views use the original builders. The paired cameras match. The sample paving was raised just above the field and the three worship forecourts now have slab joints.

### Edges near the camera

The table gives the longest segment in metres and the sharpest angle in degrees around each supplied site ring. Extra entries follow ring order. Each name opens the view along that building. These are survey lines in invented examples. Straight walls and square corners are intentional. This part creates no terrain boundaries.

| Site | Longest, m | Sharpest, degrees |
|---|---:|---:|
| [Cathedral](../../1043_page/k/cathedral-eye.jpg) | 28 | 75 |
| [Mosque](../../1043_page/k/mosque-eye.jpg) | 28 / 0.93 / 0.93 | 27 / 150 / 150 |
| [Castle](../../1043_page/k/castle-eye.jpg) | 15.6 / 16 | 90 / 90 |
| [Station](../../1043_page/k/station-eye.jpg) | 30 | 90 |
| [Town hall](../../1043_page/k/town-hall-eye.jpg) | 20 | 90 |
| [Stadium](../../1043_page/k/stadium-eye.jpg) | 51 / 75 | 90 / 90 |
| [Weaving mill](../../1043_page/k/weaving-mill-eye.jpg) | 0.7 / 36 | 157.5 / 90 |
| [Temple](../../1043_page/k/temple-eye.jpg) | 22 | 90 |
| [Water tower](../../1043_page/k/water-tower-eye.jpg) | 4 | 90 |
| [Museum](../../1043_page/k/museum-eye.jpg) | 40 | 90 |

## 1 km² check

Ran `~/venv/bin/python tasks/1043_page/k/render.py cost <existing-output-directory>` from each tree with the same script and separate Blender processes. The [1035z whole square](../../1035/z/views.py) includes one church with a mapped nave and tower among streets, water, trees, a bridge and a tunnel. Both choices are on. Cycles CPU, 640 × 360, three samples, denoising and persistent data. Build time includes the square. Picture time is the median of three frames. Memory is process high-water RSS. I discarded both first trial pictures after seeing the camera below ground. The repeat uses the terrain height plus 1.70 m.

| Measure | 1035z | 1043k | Ratio |
|---|---:|---:|---:|
| Build, seconds | 44.51 | 41.63 | 0.9351 × |
| Peak through build, MiB | 2787.86 | 2728.14 | 0.9786 × |
| Peak through rendering, MiB | 4629.99 | 4570.03 | 0.9870 × |
| Median picture, seconds | 6.68 | 6.92 | 1.0364 × |

All four measurements stayed within 1.2 ×. These are sample times on a shared machine. This mixed square has one dressed church and does not measure a district full of large stadiums or churches.

The corrected view also exposed a wall just across the tower front. On the invented square, projecting the straight front shifted one end of a shared edge by less than a millimetre. That made a false courtyard around the tower. The map pass now aligns a sub-edge when both ends are within 1 mm of the same outer segment, cuts the original part from the site and gives the only exposed tower side the dial. Above 50,000 segment pairs per ring it skips the extra alignment. The site ring is unchanged. The next picture showed a middle buttress running through the dial between paired bell openings. Towers now use only the two outer piers on each exposed face. The joined regression checks both the free face and the pier count.

## For the world

I fetched main again at the end. At `1a0f69da1` both 1041f and 1036g were still running. Neither joined change was available there. This is a no-version picture review. The Real place guide paragraph is updated. A release note for the eventual joined version could read “Select Mapped building parts and Places of worship together to fit windows, towers and domes to mapped walls and roofs.”

* Keep the existing two switches. Use the same projected site and street entrance for both. Feed open records through the optional source dictionary when available. This branch adds no download. Preserve the visible guesses when connecting another source.
* Give a yard only to a site with known clear ground. Let the street and plot passes join the gate, pavement and planting. Allow room for the canopies, steps and buttresses at tight boundaries. The joined pass currently leaves the yard off. The ten demonstration sites are clear plots.
* Check the civic openings against 1036g when it lands. They go through the core once. The mapped worship pass uses its own single set of bays. Leave the cap and wall on the same origin when bringing these changes into the joined world.
* Some towers still share the same dial and repeated upper windows can make the stadium look residential. A clear clock face is chosen geometrically and can face away from the street. The model cannot infer an absent survey. Complex compounds, close neighbours and local proportions need a photograph or a correction. The twelve individual landmarks are 1035n.

## Model and effort

The brief names **GPT-6.3 Astra · High**. The session identifies **Codex, GPT-6**. It does not expose a verifiable picker variant or effort. High is appropriate for the geometry, height and precedence errors that could otherwise look plausible.
