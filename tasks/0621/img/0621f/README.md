# 0621f – pictures for the owner's OK (13 Dec 2026)

Test model: the invented workshop of the maker's test set-up (no real building). Made with
`tasks/0621/look_sheet.py` on the branch `task/0621f-looks-tab`, on the 4-core web machine (Intel Xeon 2.1 GHz,
**processor only, no graphics card**). Yard: a 1.75 m person, an IBC, two pallets, a container (van-size block).

| Picture | Quality | Size | Render time (web machine) |
| --- | --- | --- | --- |
| hall_out_2560_final.jpg – sandwich panels, used | Final, 512 samples | 2560 x 1440 | 569 s |
| brick_out_2560_final.jpg – brick | Final | 2560 x 1440 | 512 s |
| metal_out_2560_final.jpg – trapezoid sheet | Final | 2560 x 1440 | 566 s |
| concrete_out_2560_final.jpg – concrete panels | Final | 2560 x 1440 | 535 s |
| shed_out_2560_final.jpg – corrugated sheet + timber side room | Final | 2560 x 1440 | 614 s |
| hall_corner_2560_preview.jpg – corner close-up | Preview, 128 samples | 2560 x 1440 | 277 s |
| brick_corner_2560_preview.jpg – brick corner | Preview | 2560 x 1440 | 196 s |
| hall_in_2560_preview.jpg – inside, empty | Preview | 2560 x 1440 | 776 s |
| hall_in_shop_2560_preview.jpg – inside, the shop | Preview | 2560 x 1440 | 910 s |
| brick_in_2560_preview.jpg – inside the brick hall | Preview | 2560 x 1440 | 807 s |
| crop100_*.jpg – 100 % crops of the pictures above | – | 900 px | – |

Expected on the owner's RTX 3090 (an expectation, not measured): a Final 2560 picture in about 30–60 s.

What still does not look fully real:
- ~~The dirt streaks under the sandwich-panel joints repeat too evenly~~ – retaken 14 Dec (below).
- The trapezoid and corrugated sheets read well at a distance; close up their ribs look a bit flat in hazy light.
- The yard's asphalt is even – no patches, lines or kerbs.
- Door models (roller doors, side doors) keep their own look; they do not get older with the Weather setting yet.

## Retake 14 Dec 2026 (owner: brick, concrete, metal sheet, shed and the floor inside OK; vary the panel streaks)

`main` merged first. The sandwich panels' streaks are now laid out per 0.42 m place along each panel row, shifted per
row: about half hold a streak, each at its own place, width, length (15–95 % of the panel), strength and breaks.

| Picture | Quality | Render time (web machine, 4 cores, no graphics card) |
| --- | --- | --- |
| hall_out_2560_final.jpg (retaken) | Final, 512 samples | 557 s |
| crop100_hall_wall_streaks.jpg (from it) | – | – |
| crop100_hall_corner_flashing.jpg (from the corner, Preview) | Preview, 128 samples | 200 s |

Close up the streaks narrow towards their foot, a little like icicles.

## Second retake (owner 14 Dec 13:4x: "fainter and softer and far fewer … no pointed ends, a gentle fade at the foot")

`main` merged first. The streaks of the sandwich panels now come from four places only: under about one 0.42 m place
of a seam in fourteen; under about one screw in three on the column lines (narrow, 15–55 cm); from the wall's top under
the eaves and their flashing (about one place in four, 0.4–2.2 m long); and more often near a wall's ends by the corner
flashings. Each keeps its width all the way down (a flat core with soft edges), starts softly, fades out over the
lower three quarters of its length, and is at most about half as dark as before. Each wall gets its own layout.

| Picture | Quality | Render time (web machine, 4 cores, no graphics card) |
| --- | --- | --- |
| hall_out_2560_final.jpg (retaken again) | Final, 512 samples | 571 s |
| crop100_hall_wall_streaks.jpg (from it) | – | – |
| crop100_hall_corner_flashing.jpg (from the corner, Preview) | Preview, 128 samples | 241 s |
