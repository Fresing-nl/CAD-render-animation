# 0992f · Pickups, cars and vans · 29 Dec 2026

**Photo comparison blocked.** Wikimedia Commons, its image host and two makers' sites returned proxy 403. No real photos opened. The ten ranked differences and verdict for each type remain open. These are checks on the supplied pictures alone. Page means the whole vehicle, 5 m is an estimated viewing distance, close means a detail view. GPT-6, exact variant and effort unavailable. Access limited the review.

## 0836e2 · 91395a211 · tasks/0836_page/e2

- Old pickup, `pickup_old_colour_rear`, 5 m. The plate straddles the bottom seam of the drop gate and projects below the rear sill. Show the gate down from the same corner to check which part carries the plate and whether it clears the sill. The still cannot establish interference.
- Page, compare the four `pickup_*_colour_side` frames. Old and work have long open beds, leisure and electric have two rows of doors. The crops hide the size spread. Put them on one ground line at one scale. [Branch sizes](https://github.com/Fresing-nl/CAD-render-animation/blob/91395a211/tasks/0836/REFERENCES-e2.md) at 91395a211 give 4,725 to 5,911 mm, a quarter more length.
- Page, compare `suv_*_colour_side`. Keep the small and large at the same scale to show the roughly 750 mm length step. For the electric mark the rear glass edge against the black roof trim. For the square separate rack height from roof height when comparing the 2,180 mm total with the 2,021 mm reference.

## 0836e3 · 2c79e5e4b · tasks/0836_page/e3

The eight cars already have a common view in `line_up`. For a repeat check use each named `*_colour_front` or `*_colour_side` with the adjacent `measures.json`. These and the van figures below are the largest absolute mm differences in the page tables, reported there, not independently measured or necessarily outside the reference uncertainty. Check close with outlines overlaid before moving a panel.

| Car | Where to check | Target → page model, mm |
|---|---|---|
| Estate | Top of windscreen | 1,215.6 → 1,188.7 |
| People carrier | Same edge | 1,221.4 → 1,195.7 |
| Large electric | Same edge | 1,273.2 → 1,248.9 |
| Saloon | Largest side glass outline gap | 0 → 24.0 |
| Small electric | Bottom of windscreen | 1,426.4 → 1,403.6 |
| Small three-door | Largest side glass outline gap | 0 → 21.2 |
| Hatchback | Largest side glass outline gap | 0 → 20.9 |
| Older car | Front door glass height | 406.1 → 426.6 |

The three upper edges all come out narrow by about 2%. Check where the black border starts in all three before widening the roof pillars' opening. The outline gaps alone give no direction.

## 0887b2 · 21e4a8b2b · 0887_page/b

- City van, 5 m. In `city_builds_rear` the nearest and middle vehicles carry the same registration. Give the vehicles in a group distinct plates. Close, compare the middle screen width in `city_front` with `city_measures.json`, 1,459 → 1,446.1 mm.

## 0887d · 15e67e319 · 0887_page/d

- Older working van, close. In `o_screen` check the screen in plan at 780 mm off centre. The glass bends back only 28.3 mm against 52.3 in `old_measures.json`. Check the corners first.
- Earlier large van, close. Check both flanks in `c_front` without mirrors. Width is 2,017.1 against 1,993 mm in `large_old_measures.json`. Establish whether the strips count on both sides of the comparison.

## 0887i · 0a04604df · 0887_page/i

- Curved screen, close. In `side_curved` check the sill and top seal. Door glass is 396.6 against 372 mm in `classic_measures.json`. Split screen, `side_split`, the front pane post is 259.7 against 238.5 mm ahead of the front axle.
- Camper, page. `camper` and `camper_down` change the screen, side glazing and paint along with the roof. Pair the same body raised and shut to judge folded height.
- Open bed, page. `pickup` and `pickup_crew` change the nose as well as cab length. Show both broadside with the rear axle aligned to see the lost deck length. `pickup_canvas` shows the cover from behind only.

## Follow-up

| Work | Files | Size |
|---|---|---|
| Open real photos and rank differences per type | This review, using the branch reference lists | Large |
| Pair body variants at fixed scale and vary group plates | 0836_page/e2, 0887_page/b and i | Small |
| Check screen curvature and glass edge definitions | Above measurement tables and matching views | Small |
