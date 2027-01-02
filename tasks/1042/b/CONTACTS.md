# 1042b · Replacement parts

The test fits each option to its own mount on the standard build of the design, then checks whether the configurator accepts the two choices together. The triangle test compares the mounted Close-up meshes. Changing the body length, fitting a third part or moving a door can change the result.

| Design | Pairs checked | Refused by the configurator | Pairs with mesh contact |
|---|---:|---:|---:|
| City | 45 | 0 | 0 |
| Classic | 25 | 0 | 0 |
| Electric | 81 | 0 | 0 |
| Large | 662 | 0 | 63 |
| Large old | 57 | 0 | 4 |
| Medium | 120 | 3 | 15 |
| Old | 47 | 0 | 0 |
| Total | 1,037 | 3 | 82 |

The three refusals are the medium skid bumper with the blank, round or corner fog lights. The bumper has no opening for them.

## Contact list

Each row lists the first surface pair to inspect and the number of part pairs touching for those two choices. The design includes returns, bezels and retaining lips. The test does not distinguish an intentional seat from an interference fit. These 82 pairs remain open for inspection before the full family is signed off. Reproduce with `PYTHONPATH=. ~/venv/bin/python tools/van_pairs.py` or append a design name to check just one van.

| Design | First option | Second option | Mesh pairs | First location |
|---|---|---|---:|---|
| large | bumper_four | arches_black | 4 | bumper lower / arch trim |
| large | bumper_four | arches_painted | 4 | bumper lower / arch trim |
| large | bumper_four | arches_wide | 4 | bumper lower / arch trim |
| large | bumper_four | fog_blank | 8 | bumper vent / fog lamp blank |
| large | bumper_four | fog_corner | 18 | bumper vent / fog lamp plate |
| large | bumper_four | fog_round | 22 | bumper vent / fog lamp plate |
| large | bumper_four | grille_bars | 1 | bumper / grille frame |
| large | bumper_four | grille_chrome | 1 | bumper / grille frame |
| large | bumper_four | grille_plain | 2 | bumper / grille frame |
| large | bumper_four | lamps_halogen | 2 | bumper / head lamp |
| large | bumper_four | lamps_led | 2 | bumper / head lamp |
| large | bumper_four | lamps_strip | 2 | bumper / head lamp |
| large | bumper_grey | arches_black | 4 | bumper lower / arch trim |
| large | bumper_grey | arches_painted | 4 | bumper lower / arch trim |
| large | bumper_grey | arches_wide | 4 | bumper lower / arch trim |
| large | bumper_grey | fog_blank | 8 | bumper vent / fog lamp blank |
| large | bumper_grey | fog_corner | 18 | bumper vent / fog lamp plate |
| large | bumper_grey | fog_round | 22 | bumper vent / fog lamp plate |
| large | bumper_grey | grille_bars | 2 | bumper / grille frame |
| large | bumper_grey | grille_chrome | 2 | bumper / grille frame |
| large | bumper_grey | grille_plain | 3 | bumper / grille frame |
| large | bumper_grey | lamps_halogen | 2 | bumper / head lamp |
| large | bumper_grey | lamps_led | 2 | bumper / head lamp |
| large | bumper_grey | lamps_strip | 2 | bumper / head lamp |
| large | bumper_painted | arches_black | 4 | bumper lower / arch trim |
| large | bumper_painted | arches_painted | 4 | bumper lower / arch trim |
| large | bumper_painted | arches_wide | 4 | bumper lower / arch trim |
| large | bumper_painted | fog_blank | 8 | bumper vent / fog lamp blank |
| large | bumper_painted | fog_corner | 18 | bumper vent / fog lamp plate |
| large | bumper_painted | fog_round | 22 | bumper vent / fog lamp plate |
| large | bumper_painted | grille_bars | 1 | bumper / grille frame |
| large | bumper_painted | grille_chrome | 1 | bumper / grille frame |
| large | bumper_painted | grille_plain | 2 | bumper / grille frame |
| large | bumper_painted | lamps_halogen | 2 | bumper / head lamp |
| large | bumper_painted | lamps_led | 2 | bumper / head lamp |
| large | bumper_painted | lamps_strip | 2 | bumper / head lamp |
| large | bumper_step | arches_black | 4 | bumper lower / arch trim |
| large | bumper_step | arches_painted | 4 | bumper lower / arch trim |
| large | bumper_step | arches_wide | 4 | bumper lower / arch trim |
| large | bumper_step | fog_blank | 8 | bumper vent / fog lamp blank |
| large | bumper_step | fog_corner | 18 | bumper vent / fog lamp plate |
| large | bumper_step | fog_round | 22 | bumper vent / fog lamp plate |
| large | bumper_step | grille_bars | 1 | bumper / grille frame |
| large | bumper_step | grille_chrome | 1 | bumper / grille frame |
| large | bumper_step | grille_plain | 2 | bumper / grille frame |
| large | bumper_step | lamps_halogen | 2 | bumper / head lamp |
| large | bumper_step | lamps_led | 2 | bumper / head lamp |
| large | bumper_step | lamps_strip | 2 | bumper / head lamp |
| large | lamps_halogen | grille_bars | 8 | head lamp trim / grille |
| large | lamps_halogen | grille_chrome | 14 | head lamp trim / grille |
| large | lamps_halogen | grille_plain | 8 | head lamp trim / grille |
| large | lamps_led | grille_bars | 8 | head lamp trim / grille |
| large | lamps_led | grille_chrome | 14 | head lamp trim / grille |
| large | lamps_led | grille_plain | 8 | head lamp trim / grille |
| large | lamps_strip | grille_bars | 18 | head lamp trim / grille |
| large | lamps_strip | grille_chrome | 22 | head lamp trim / grille |
| large | lamps_strip | grille_plain | 24 | head lamp trim / grille |
| large | strips_narrow | arches_black | 6 | side guard / arch trim |
| large | strips_narrow | arches_painted | 6 | side guard / arch trim |
| large | strips_narrow | arches_wide | 6 | side guard / arch trim |
| large | strips_none | arches_black | 6 | side guard / arch trim |
| large | strips_none | arches_painted | 6 | side guard / arch trim |
| large | strips_none | arches_wide | 6 | side guard / arch trim |
| large_old | lold_lamps_dark | lold_grille_blades | 6 | head lamp / grille |
| large_old | lold_lamps_dark | lold_grille_chrome | 6 | head lamp / grille |
| large_old | lold_lamps_first | lold_grille_blades | 6 | head lamp / grille |
| large_old | lold_lamps_first | lold_grille_chrome | 6 | head lamp / grille |
| medium | medium_bumper_painted | fog_blank | 10 | bumper lower / fog lamp blank |
| medium | medium_bumper_painted | fog_corner | 26 | bumper lower / fog lamp plate |
| medium | medium_bumper_painted | fog_round | 18 | bumper lower / fog lamp plate |
| medium | medium_bumper_painted | medium_grille_bright | 4 | bumper / badge |
| medium | medium_bumper_painted | medium_grille_plain | 4 | bumper / badge |
| medium | medium_bumper_painted | medium_lamps_halogen | 10 | bumper / head lamp |
| medium | medium_bumper_painted | medium_lamps_line | 10 | bumper / head lamp |
| medium | medium_bumper_skid | medium_grille_bright | 4 | bumper / badge |
| medium | medium_bumper_skid | medium_grille_plain | 4 | bumper / badge |
| medium | medium_bumper_skid | medium_lamps_halogen | 10 | bumper / head lamp |
| medium | medium_bumper_skid | medium_lamps_line | 10 | bumper / head lamp |
| medium | medium_lamps_halogen | medium_grille_bright | 2 | head lamp trim / grille |
| medium | medium_lamps_halogen | medium_grille_plain | 2 | head lamp trim / grille |
| medium | medium_lamps_line | medium_grille_bright | 2 | head lamp trim / grille |
| medium | medium_lamps_line | medium_grille_plain | 2 | head lamp trim / grille |
