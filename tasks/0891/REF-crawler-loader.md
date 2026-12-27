# 0891f – The real loaders on steel tracks we looked at

Links and numbers only; no picture or drawing of a maker is in this repository. S = the maker's sheet, R = read from its drawing with a scale.

Both sizes: the [17 and 22 t crawler loaders of one brochure](https://assets-cdn.liebherr.com/assets/api/e86369bc-8c65-4ddb-b454-251e93f860e9/Original) (S), [the 22 t one's page](https://www.liebherr.com/en-gb/earthmoving/products/crawler-dozers-and-loaders/crawler-loaders/lr-636-4206826).

| mm | 17 t (`17`) | 22 t (`22`) |
| --- | --- | --- |
| Weight | 16,589 kg | 21,870 kg |
| Idler to drive wheel | 2,450 | 2,580 |
| Track's middle to middle | 1,740 | 1,830 |
| Width over the shoes | 2,197 / 2,248 / 2,300 (457 / 508 / 560) | 2,338 / 2,390 / 2,440 / 2,680 (508 / 560 / 610 / 710) |
| Height over the cab | 3,160 | 3,330 |
| Top of the exhaust | 2,590 | 2,715 |
| Rear to the front of the tracks | 4,610 | 4,930 |
| Length with the bucket down | 6,523 | 7,130 |
| Ground clearance | 420 | 483 |
| Bucket's pin, driving / most | 541 / 3,663 | 576 / 4,051 |
| Tipped out: height / reach | 2,849 / 1,051 | 3,059 / 1,244 |
| Digs below the ground | 136 | 151 |
| Bucket | 1.8 m³, 2,482 wide | 2.4 m³, 2,571 wide |
| Tipping load | 11,519 kg | 14,950 kg |

Per side 6 rollers and one carrier roller, shoes with two bars. The ripper (not drawn yet): 3 shanks 900 apart on a beam of 2,100, 604 to 715 longer.

**The outline** (22 t, side view, mm, 0 = the front idler, forward +, R): the cab's front (-1150, 2500) (-1330, 3150) (-1480, 3230), its rear (-2720, 2700) (-2580, 2450) (-2070, 2230); the hood (-2150, 2100) (-2900, 2260) (-3200, 2500) (-4250, 2290)
(-4310, 1000) (-3250, 430); the arm's upper edge (-930, 2000) (0, 1880) (560, 1620), its front (1050, 700) (1270, 420); the rocker's upper pin (760, 2000). The side view in the brochure is a small picture: one of its points is about 25 mm wide.
**Drawn beside the sheet** (60 places, 22 t): the cab's frame, the hood and the arm's upper edge within 21 mm, the tracks 31, the towers 36, the arm's lower edge 37; the glass is up to 90 mm larger than drawn, as the photos show it; two places lie behind other parts and were not counted.
Tables: `crawler_bodies.py`, `crawler_cabs.py`, `crawler_arms.py`, `crawler_runs.py`.

**The arms** move as the real ones do: one tipping cylinder over the middle pushes a rocker on the arms, its lower end turns the bucket by a link ("Z"). Worked out: with the arms from -6° to 82° and the bucket from -45° to 40° the cylinder needs 1.43 to 1.73 m, no dead point.

**Where ours differs and it is known:** the lifting cylinder's plates stand on both sides of the arm; the front window's post is narrower (about 70 mm at its lower end); vents, name plates, lamps and colours are our own.
