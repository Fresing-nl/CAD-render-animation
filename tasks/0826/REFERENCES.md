# 0826 – References for the delivery van and the truck tractor

All read on 22 Dec 2026. **No photo or drawing from these sources is in a repository**; they stay on the work machine. Taken over: sizes, proportions, where things sit. Not taken over: badge, name, grille pattern, lamp signature.

## The vehicles

| Class | Real one | What was used | Link |
| --- | --- | --- | --- |
| Van | Volkswagen Crafter 35, medium, high roof | sheet with front, side, rear and top drawing and sizes (p. 19); two photos (p. 17, 18) | [vw.co.za, Crafter brochure](https://www.vw.co.za/) (PDF, "Crafter", July 2023) |
| Van | Ford Transit L2H2 | sizes only | [vanreviewer.co.uk](https://vanreviewer.co.uk/ford/transit/dimensions/1801/), [Ford Middle East](https://www.me.ford.com/en/omn/vans/transit-range/specifications) (through the web search, page not opened) |
| Van | Mercedes-Benz Sprinter L2 | sizes only | [parkers.co.uk](https://parkers.co.uk/vans-pickups/mercedes-benz/sprinter/2018-dimensions), [carexpert.com.au](https://www.carexpert.com.au/mercedes-benz/sprinter/2022/dimensions) (through the web search) |
| Van | Fiat Ducato L2 – L4 | sizes only | through the web search |
| Tractor | Volvo FH 4×2 T | data sheet: side and front drawing, all chassis sizes | [stpi.it.volvo.com](https://stpi.it.volvo.com/) (PDF "FH 42T") |
| Tractor | DAF XF, Space Cab and Super Space Cab | cab sheet: side and top view with sizes (p. 2), three-quarter photo (p. 1) | [daf.co.uk](https://www.daf.co.uk/) (PDF "XF series cabs") |
| Tractor | Scania S / R / G / P | cab table of 24 cabs (p. 23), square-on side, front and rear photos (p. 10, 12) | [scania.com](https://www.scania.com/) (PDF "The new generation Scania") |

**Short of the brief:** the van has full drawings of one real van and sizes of three more. Wikimedia Commons refused downloads (too many requests from this shared address), so square-on photos of a second and third van are missing. 0836e starts with those.

## Sizes, in mm

| Van | Crafter | Transit L2H2 | Sprinter L2 | Ours |
| --- | --- | --- | --- | --- |
| Length | 5,986 | 5,531 | 5,932 | **5,995** |
| Wheelbase | 3,640 | 3,300 | 3,665 | **3,640** |
| Front / rear overhang | 1,000 / 1,346 | 1,023 / 1,208 | – | **1,011 / 1,344** |
| Width, without / with mirrors | 2,040 / 2,427 | – | 2,020 / 2,345 | **2,034 / 2,416** |
| Height | 2,590 printed, 2,490 drawn | 2,490 | – | **2,505** |
| Tyre Ø | 712 drawn | – | – | **710** |
| Screen and bonnet slope, x = 0.2 to −0.8 m | 40° drawn | – | – | **40°** |

The Crafter sheet prints 2,590 mm but draws the van 100 mm lower. The side photo with a fitted camera agrees with the drawing, so the drawing was followed.

| Tractor 4×2 | Volvo FH | DAF XF | Scania | Ours |
| --- | --- | --- | --- | --- |
| Wheelbase | 3,500 – 3,800 | – | – | **3,700** |
| Front overhang | 1,365 | 1,382 drawn | – | **1,365** (sill), 1,450 with grab bar |
| Cab length, sleeper | – | 2,250 | 2,280 | **2,240** |
| Cab length, day | – | – | 2,010 (short 1,730) | **1,730** |
| Cab width | 2,500 | 2,490 | – | **2,500** |
| Height, sleeper | 3,505 (low −285, high +305, XL +450) | – | – | **3,420** (day 3,240, high 3,850) |
| Frame height | 1,047 | – | – | **1,050** |
| Rear overhang | 825 – 1,015 | – | – | **980** |
| Tyre Ø | 1,026 drawn | 1,026 drawn | – | **1,012** |
| Steps | – | 3 × 360 | – | **3 × 330** |

## Scale: set from the wheelbase, checked on the length

`proto/scale.py` reads the dimension lines themselves.

| Drawing | mm per pixel | Check | Error |
| --- | --- | --- | --- |
| Crafter | 2.866 from 3,640 | overall length 5,999 for 5,986 | **+0.22 %** |
| | | front / rear overhang | +8 / +5 mm |
| Volvo FH | 2.028 from 3,500 | overall length 5,875 for 5,880 | **−0.08 %** |
| | | front / rear overhang | −2 / −3 mm |

The Volvo sheet does not say which of its four wheelbases is drawn. With 3,500 all three other sizes fit within 5 mm; with any other they do not.

## Photos: a camera fitted to each

`proto/camera_fit.py`: some points place the camera, others only check it. The checks are the honest number.

| Photo | Points set / check | Check points off, middle / largest | Good enough? |
| --- | --- | --- | --- |
| Van, three-quarter front | 10 / 5 | 30 / 46 mm | yes |
| Van, from the side | 12 / 4 | 38 / 59 mm | yes |
| Tractor, three-quarter front | 9 / 3 | 29 / 68 mm | yes, after four tries |
| Scania side photo, scaled from two near points, no camera | 2 / 1 | cab length 6 % short | no |

What the fitted photos showed and the square views had not:
- **Van:** 30 mm too broad on each side from the window line up, and too square at the rear corners.
- **Tractor:** the front corners were rounded off by up to 170 mm; a real cab is nearly flat across.

What went wrong, so 0836 does not repeat it:
1. **A square-on photo with all points on one side of the vehicle** put the camera 92 m away and still fitted its own points to 3 pixels. Take points at different depths.
2. **A cut-out picture on a page:** the lens's middle is the middle of the original picture, not of the page. Crop to the vehicle first.
3. **A panel seam taken for the end of the cab.** The fit said so (its points disagreed). Leave a doubtful coordinate open: the tool works it out.

## Our outline against the drawings

| Where | Before | Now, largest | Aim 30 mm |
| --- | --- | --- | --- |
| Van, roof, screen and bonnet line (17 places) | 480 mm | **26 mm**; 28 mm at the bonnet's front edge | met |
| Van, front, 0.6 – 1.1 m high | 150 mm | **17 mm** | met |
| Van, front, below 0.55 m and at 1.2 m | – | **114 mm** (our intake is a hole there), 49 mm | no |
| Van, half width by height (front view) | 45 mm | **about 10 mm** | met |
| Tractor sleeper, roof line from x = 1.15 m back | 230 mm | **34 mm**, at the rear edge 61 | nearly |
| Tractor, roof's front edge (x = 1.2 m) | over 1,000 mm (a gap) | **109 mm** | no: rounder than the Volvo |
| Tractor, front, 0.4 – 2.6 m high | 200 mm | **22 mm** at nine of twelve heights; 39 – 47 at 0.4, 0.8 and 2.2 m | nearly |

Main sizes: all within 2 % of the drawn vehicle except the sleeper cab's height (−2.4 %) and the day cab's length (ours is as long as Scania's short cab).

## What makes the class recognisable

- **Van:** short nose at about a fifth of the length, bonnet and screen almost one slope; the screen's foot stands above the front wheel; tall flat sides with a pressed-in field per panel; dark strip at bumper height; tail lamps upright in the rear corners; two rear doors with outside hinges.
- **Tractor:** a box on wheels: nearly flat, upright front; the axle under the door's rear half; three open steps in front of the wheel; screen as wide as the cab; sun visor; a big grille below the screen and lamps in the bumper; gap behind the cab, tank between the axles, low frame with the fifth wheel ahead of the rear axle.

## Could a stranger name the maker?

Ours: the owner's own Fr badge (his wish, 22 Dec), straight slats, round lamps behind one plain cover, invented plate. The real ones have a badge circle in the grille, a slanted bar across it, a stepped bright band or slats that run into the lamps. None of those is on ours. **This was judged by the session that made them; the owner's own look is the real test** (question on the pick page's first picture).
