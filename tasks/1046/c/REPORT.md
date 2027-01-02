# 1046c · My own window in a style

**Meant to reach** · Use something you made on one opening or repeat it on this building. Other buildings keep their style.

**Reached** · All five are here on four buildings. Look at each from across the street, then close up. The green window has a cream frame, the red door has a brass handle and the balconies have rails that return to the wall.

**Not part of it** · These are exterior fittings. A copied gate or door stays shut and a lamp is a shape. The same pale reflections repeat and the edges are very clean.

**Next** · After your OK the lead can start the full test run. If a join looks wrong, give the building number and the part.

[Eight views for approval](../../1046_page/c/README.md) · [Progress](PROGRESS.md) · [Photos, drawings and film](REF.md) · [Controls](controls.jpg)

## Using a fitting

In **Surroundings maker… → Outdoor → More**, use **Pick side** on an opening of a building made from a shape. In **Workshop → Doors and windows**, pick an opening on a Full detail building. Both show **My own window or door**. Choose a project mesh, including a part from the existing STEP importer, or a saved part. Check **Read size and front**, choose the scope and press **Fit here**. **Reset** clears personal choices at that scope.

* Auto takes the thinner horizontal dimension for depth. It assumes −Y or +X faces out. The owner can choose any of the four horizontal directions. Use one upright, axis-aligned mesh with thickness, up to 30 m and 20,000 triangles. The measurement is the bounding box, including handles and other projections. The displayed depth is the part's depth. Workshop also reads the actual wall thickness to place it.
* Fixed changes the hole. Width, height or both can follow the existing opening. The marked edges keep their size. Narrow glazing beads and bars stay rigid when there are wide clear spans. On dense curves without enough clear space the whole middle scales. A block gets a 100 mm reveal, a head and a sill or threshold. Workshop uses its solid wall returns. A lamp sits beside an opening. A balcony requires an upper opening.
* On a block the opening takes priority over its storey, side and building style, in that order. The recipe survives a rebuild. A bay with insufficient space keeps its original and gives a warning. A completely refused fit leaves the live object untouched.
* In Workshop, style covers matching openings in the connected building. A storey means openings on the same wall with sills less than 1.6 m apart vertically. Workshop stores copies on the existing openings. A fit refused on one of them stops that change. A map house needs Workshop openings at Full detail or **Replace map house** on an empty shell first. No street download is needed for the test.
* **Save as mine** writes a separate JSON file under Blender's user configuration in **Fresing fittings**. The project keeps its own geometry and face colours. Removing the source or shelf file leaves a fitted copy in place. Transparent viewport colours flag glass. Texture images, material node trees, animation and light sources do not transfer. An open door or one used by a film is protected. Reset restores the working Workshop leaf.
* A shared geometry node group removes the extra faces over 65 m from the active camera. It keeps front faces and broad returns. The test camera came back to the original face count when moved close. This reduces drawn geometry. Full detail is still stored. Blocks also use the reduced pieces when built at Light detail.

## Evidence for the lead

Before drawing I checked the sources in [REF.md](REF.md). The five designs are original examples. An independent reviewer compared the four pairs against the references twice. The first pass picked out flat blue panes, gaps at the door bars and framing that hid the gate or lamp. I used the building renderer's room glass, seated the panes, joined the bars and moved the cameras. The second pass found the joints readable, the returns and their shadows convincing and no apparent floating pieces. The repeated reflections and clean edges remain visible.

The [eight views](../../1046_page/c/README.md) use the same block drawer as the app and purpose-made triangle snapshots. They show four block buildings. The separate tests below cover a map site, Workshop and the STEP importer. To reproduce the views, run `~/venv/bin/python tools/own_pictures.py OUTPUT_FOLDER`. Use `--measure` in place of the folder for the timing table.

### Measurements

Linux cloud worker, Intel Xeon Platinum 8573C, four CPU cores of quota, 16 GiB memory limit, Python 3.13 and Blender 5.2.3 LTS via bpy. Each time is the median of five warm local draws after discarding the first. It includes joining the geometry and excludes Blender material creation and rendering. Values this small vary between runs. Light can take as long to build as Full.

| Building | Original Full / Light (ms) | Fitted Full / Light (ms) | Original triangles Full / Light | Fitted triangles Full / Light |
| --- | ---: | ---: | ---: | ---: |
| 1 Brick house | 18.1 / 11.7 | 16.3 / 17.4 | 7,013 / 903 | 8,092 / 3,610 |
| 2 Flats | 18.8 / 17.3 | 26.3 / 19.8 | 6,974 / 1,264 | 10,124 / 2,064 |
| 3 Hall | 6.8 / 7.0 | 14.4 / 13.1 | 648 / 286 | 1,438 / 542 |
| 4 Small house | 10.6 / 16.0 | 17.4 / 12.6 | 4,897 / 589 | 4,850 / 978 |

| Copied part | Width × height × depth (mm, rounded) | Full / distant triangles without surround | JSON bytes with kind as name |
| --- | ---: | ---: | ---: |
| Casement | 1,360 × 1,600 × 120 | 252 / 66 | 16,390 |
| Entrance | 1,050 × 2,250 × 209 | 264 / 60 | 18,068 |
| Balcony | 2,080 × 1,220 × 1,050 | 504 / 96 | 48,731 |
| Gate | 3,000 × 2,600 × 145 | 432 / 112 | 40,122 |
| Lamp | 296 × 460 × 378 | 188 / 44 | 20,858 |

A second measurement used a live Full building. The flats had 7,212 evaluated polygons at about 26 m and 3,744 at 78 m with the active camera. The longer lens below keeps the rails readable. These are Blender polygons, distinct from the triangulated counts above.

![Automatic detail reduction on the flats](distance.jpg)

### Local checks

* Started with a failing import test. The final fitting and block suites passed all 29 cases. They include stretching a mullion, preserving thin bars, rejecting a narrow bay, isolated styles, saving and reopening after deleting the personal file, pulling a wall, reducing and restoring detail, replacing a working door and restoring its rig. An actual generated STEP door read back as 1,000 × 2,100 × 90 mm. The site check used a 21° turn, a 1.5 m rise and a second building that kept its windows.
* The wider local selection covered Workshop, doors, far detail, undo, client view, properties, compatibility, functions and guide sources. 225 passed initially. The one failure was the function list snapshot. I ran `tests/test_functions_split.py --write` as directed by that test for the inherited 1046a entry and this entry. All three split tests then passed. Saved fields were recorded with `tools/compat_fields.py --record` and classified. The controls use a fold and a menu on existing panels.
* Two tour checks passed. The new PC check next to its Scene neighbours passed in 9.1 s on the public test crane. The tooltip scan found 936 controls, zero missing and 14 weak descriptions elsewhere. Blender warned about the existing use of Material.use_nodes.
* The 37.5 MB guide built. The Scene contents initially exceeded a 1080p screen by 11 pixels. Nesting this entry under Building from a shape fixed it. Chromium blocks file URLs here. I used an isolated Playwright localhost fixture with the generated page and the repository's browser assertions at 1920 × 1080. The browser check passed. The other 33 guide and guide source tests passed. The guide exceeded the advisory size threshold. The pinned MiniSearch package ranked some questions higher, with our answers still in the top three. A further 41 guide search and building drawing checks passed. I left the four exhaustive style cases for the full run.
* The [control picture](controls.jpg) shows the registered panel controls in an isolated 380 px test layout under Linux Blender 4.3.2, with a test-only adjustment to an unrelated newer property flag. Blender 5.2.3 ran the logic, geometry and renders. I did not test the installed Windows interface or download a live map.

### Handoff

Branch `task/1046c-my-own-window` starts at `f9cc69bab` on `origin/task/1046a-block-to-building`. The brief is the 1046c section of the 1050 week file on main. The task row specifies GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose a more precise model or effort setting. High was appropriate for the geometry and integration checks.

All pushes are marked `[skip ci]`. I left the shared task list on main unchanged because the start message authorised the task branch only. No full CI run, queue or merge. The owner's picture decision comes first.
