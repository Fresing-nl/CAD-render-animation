# 1007f – A place from the map, all of it together (second AI, GPT-6, 30 Dec 2026)

**In progress.** 0863c f3de48ce5, 0863d 9d21d357b, 1015a eda81465c, 0820c 9b691c157. Invented places only. No 0863f.

## Joining the work

- **Keep both choices.** Run `git merge-tree --write-tree 9d21d357b eda81465c`. At `blender/make_place.py` 103–104 (0863d) against 102 (1015a), taking the first side silently switches gardens **on** even when unticked (`core/place_fit.py:174` defaults to True). Taking the second skips the far land. The gardens argument and the following far call are both needed. Try Village with gardens off and far land on. Keep both page rows too (`ui_real_place.py:58`), both tour shots, functions and PC checks. There are 13 conflicting files including the guide, lists, brief and UI test. 0863d with 0820c alone conflicts only in TASKS.md.

## What is in the pictures (1015a)

- **Straight patches on the pale strip.** Open `tasks/1015_page/a/quay-after.jpg` at full size and follow the pale top beside the yellow kerb. `core/area_shapes.py:364–373` gives the long top face the slot **cope**. `blender/maker_extras.py:267–273` sends that to the road kerbstone look. `blender/maker_roads.py:343–369` takes the red channel of a world-position Voronoi colour at scale 1, mixes in two noises, then maps it to 62–122% brightness. The jumps at cell boundaries survive both mixes. These are colour changes within one face. The darker apron inland is a different surface.
- **Heap at the end, already noted by 1015a.** The input has no sand pile. In `tools/make_test_places.py:219–225,412–413` the land jumps 4.2 m at y = −110 m, while the waterline turns at −120 and goes up to +60 and +130. The quay builder samples behind the wall, splits runs by height and gives each a level top (`core/place_extras.py:906–955`). At an open end the bed rises back to that top over twice the depth and wraps round the end (`core/area_pieces.py:447,487–489,529–557`). This puts a sloping bank beside the end of the wall.

## Credits

- **A project note can still cut the satellite credit off in a render.** In 0863d repeat `tests/test_place_far_scene.py:154–162` with the user's own line first, as `blender/make_place.py:847–859` does. I used “Project review 2026” followed by three spaces, nine times. Render the resulting stamp at 1920 × 1080 in Blender 5.2.3, Cycles, one sample. The PNG ends at “Land cover and satellite photo: © ESA WorldCover project”. The whole Sentinel attribution and consortium are lost. I read the rendered letters. The plain 410-byte and a 506-byte control both drew to “consortium”. The 606-byte case fits the field. `note` (757–767) drops URLs once, with no second check on the combined length. Rendered film frames use that same render handler.
- The 3D page helper (`blender/web3d.py:2701`, `core/web3d_env.py:908–928`) returned a linked map credit and all four other links under “more sources”. Quick Look passes the sources separately (`blender/quick_look.py:425–427`). The stamp failure above was seen in a Cycles still.
