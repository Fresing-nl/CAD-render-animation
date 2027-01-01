# Sizes of the lifting hardware and where they come from (task 0825a)

**How the sources were read.** The web machine cannot open maker or shop pages (blocked). Every number marked *read* was
quoted word for word in a search result of the page named; the page itself was not opened. *Fits* = checked against a
read number. *Proportion* = drawn by eye, no source found: change it when somebody has a table.

## Eye bolts – DIN 580 (read)
Source: Elesa+Ganter, DIN 580 data sheet (`elesa-ganter.com/siteassets/PDF/EN/DIN 580.pdf`; also ganternorm.com). mm.
Which letter is which size is taken from the usual drawing (the table's drawing could not be seen); McMaster's M20 eye
bolt (eye 40, shank 30, overall 101) agrees.

| Thread | Collar Ø | Ring outside Ø | Ring inside Ø | Foot | Height | Bar | Thread length |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M8 | 20 | 36 | 20 | 6 | 36 | 8 | 13 |
| M10 | 25 | 45 | 25 | 8 | 45 | 10 | 17 |
| M12 | 30 | 54 | 30 | 10 | 53 | 12 | 20.5 |
| M16 | 35 | 63 | 35 | 12 | 62 | 14 | 27 |
| M20 | 40 | 72 | 40 | 14 | 71 | 16 | 30 |
| M24 | 50 | 90 | 50 | 18 | 90 | 20 | 36 |
| M30 | 65 | 108 | 60 | 22 | 109 | 24 | 45 |
| M36 | 75 | 126 | 70 | 26 | 128 | 28 | 54 |

Between two threads: in line between the rows. Below M8 and above M36 (no row found): the nearest row, scaled.
**Reported, not changed:** the library's own eye bolts (`core/lifting_gear.py`) say ring inside 1.75 x thread and bar
0.64 x thread; DIN 580 is 2.0 x and 0.8 x at M20. Nothing in the app reads these two numbers today, so correcting them
moves no sum; it belongs to a task that shows them.

## Shackles
The app's own rule (`shackle_numbers`: pin 9.8 x √WLL) is followed, as the brief says. Against the Green Pin G-4163
tables (greenpin.co.uk product pages, canflexinc.com PDF; bow, pin and eye Ø read – inside width and length were not
found, so not compared):

| WLL | Pin: app / table | Bow bar: app / table | Eye Ø: drawn / table |
| --- | --- | --- | --- |
| 4.75 t | 21.4 / 22 | 18.2 / 19 | 45 / 46 |
| 8.5 t | 28.6 / 28 | 24.3 / 25 | 60 / 59 |
| 55 t | 72.7 / 70 | 61.8 / 65 | 153 / 145 |

Eye Ø drawn = 2.1 x pin. The bow is wider than the jaw by a proportion. Nut, split pin, collar: proportion.

## Hooks for grade 8 chain
Source: Hi-Sea clevis self-locking hook, EN 1677-3 (chinahisea.com; read). Its length R (pin to seat): 95 mm for 7 / 8 mm
chain, 125 for 10, 157 for 13, 189 for 16. `hook_for(chain)` = 3.8 x chain gives 94 (8 mm: 99), 124, 161, 198 mm: within 5 %.
The ready-made chain sets drew hooks of 2.2 x chain (72 mm for 10 mm chain): corrected, only a picture, no sum reads it.
The choke hook round a part stays 3.6 x chain (117 mm for 10 mm; 6 % short): changing it would move the path (0825b looked at it: left, the sums stay).
Section and tip: proportion.

## Master links
Lengths and widths come from the app (10 x and 5.6 x bar), as before. Real ones, grade 8, EN 1677-4 (read;
theliftingstore.co.uk, bwlifting.co.uk, certsassuredtechnology.com):

| Link | Bar | Inside | Inside ÷ bar |
| --- | --- | --- | --- |
| 10 mm, 4.2 t | 16 | 140 x 70 | 8.8 x 4.4 |
| 13 mm, 6.7 t | 20 | 160 x 90 | 8.0 x 4.5 |
| 16 mm, 11.8 t | 25.5 | 200 x 110 | 7.8 x 4.3 |

**Reported, not changed:** the app's links are 14 – 28 % longer and wider for their bar. Making them real would let
fewer links go round a big hook and hang loads up to a few centimetres higher: every hang and its heights move. A task of its own.

## Padeyes and the lug on a box
Rules read (mermaid-consultants.com "Padeye design and calculation", ook-calculator.com/PadEye): hole = pin + 2 mm or 3 %
(at most 6 mm); plate at least 75 % of the shackle's inside width; round top at least one hole Ø in radius; cheek plates above 2 t, none thicker
than the plate. The **lug** follows them: 78 % of the jaw, bore = pin + 3 % (2 – 6 mm), radius 1.15 x pin; its hole
1.35 x pin over the face so that the shackle's eyes turn free. Weld size: no rule found, proportion (0.25 x pin high on the lug).

## In-line swivel, swivel lift point
Overall sizes from the app, as before. The form is a proportion; no table read.

## Bolt, nut, washer (kit)
Hexagon bolts ISO 4014: head M8 5.3, M12 7.5, M16 10, M20 12.5, M24 15; across flats 13, 18, 24, 30, 36 (read;
boellhoff data sheets, wermac.org) → drawn 0.62 x and 1.5 x thread. Nut height 0.85 x, washer 2 x Ø and 0.16 x thick: proportion.

## What moved: a box load hangs lower by its lug
Measured on the web machine, box loads on 3 m chain legs, "Hang on the hook". Why: the leg ended in the box's face, now it
ends at the shackle's pin in the lug, `1.35 x pin` over the face. Loads made of model parts, and points in a real hole, do not move.

| Lift | Force per leg, old = new | Angle, old = new | Box top under the hook, old | new | Lower by |
| --- | --- | --- | --- | --- | --- |
| AT-40, 1 leg, 4 t | 3.999 t | 0.0° | 3206 mm | 3235 mm | 29 mm |
| AT-40, 2 legs, 4 t | 2.218 t | 25.7° | 2881 mm | 2905 mm | 24 mm |
| AT-40, 4 legs, 4 t | 1.161 t | 30.6° | 2861 mm | 2884 mm | 24 mm |
| CC-300, 4 legs, 4 t | 1.122 t | 27.0° | 2990 mm | 3014 mm | 24 mm |
| KB-20, 2 legs, 1 t | 0.555 t | 25.7° | 2863 mm | 2882 mm | 19 mm |

# Slings, chains and wire ropes (task 0825b)

Read the same way: quoted in search results, the pages not opened. Diameters and WLLs come from the app's own list
(`core/lifting_gear.py`: chain 10 – 32 mm, wire rope 12 – 52 mm, round and web slings 1 – 10 t), nothing in it was changed.

| Piece | Read (mm) | Drawn, x rope or chain Ø | For that size (mm) |
| --- | --- | --- | --- |
| Thimble, 16 mm rope – DIN 6899 B (reca.co.at, biat.de) | groove 18, 24 wide over all, 40 inside wide, 64 inside long, wall 4.7 | groove 1.04, 1.5, 2.5, wall 0.27 | 17, 24, 40, wall 4.3 |
| Pressed aluminium ferrule no. 16 – EN 13411-3 (gotec-shop.de, WIROP) | Ø 32 pressed, 56 long before pressing (it gets longer) | Ø 2.1, 4.0 long | Ø 34, 64 |
| Lay of the strands | one turn in 6 x Ø (industry.gov.au, Nobles); right-hand ordinary lay, EN 12385-4 (pfeifer.info) | 6.5 | 104 |
| Coupling link, 10 mm chain, 3.15 t | 62 – 77 long inside, 25 – 26 wide, 12 thick (globus-hebetechnik.de, techniektotaal.com and others) | 6.1 or more long, 2.1 or more wide, 1.2 thick; 5.5 over its hubs (CM Hammerlok 3/8": 2.09 – 2.2" = 53 – 56 mm, read in search results as its largest width); 4.0 on a set whose legs hang close | 61 long, 21 wide, 12 thick, 55 over the hubs |
| Shortening claw, 10 mm chain | 72 bearing to bearing (cgahrens.de, shz-gmbh.de), 88 long (hebezone.de) | 9.0 = three links, so that the chain's length stays | 90 |
| Tag | no size found: proportion | 3.6 x the link's bar, 48 – 110 mm | |

The thimble's length follows from its point (50°): proportion. A thimble goes round steel up to 2.6 x the rope in radius; over thicker
steel the rope has a soft eye. Round and web slings: the lay widths and thicknesses are the app's (task 0603), the sewn joint 1.12 x as thick: proportion.

**Sums:** nothing moved. Leg lengths, angles, forces, heights and masses are worked out as before; only the shapes changed.

# Beams, frames, clamps and hoists (task 0825c)

Read the same way: quoted in search results, the pages not opened.

## Rolled sections – HE-B (EN 10365, DIN 1025-2)
Sources: engineeringtoolbox.com (HE-B table), blog.projectmaterials.com (HEB chart), wermac.org (masses a little different). *Read*
in full: HEB 100 (6 / 10 mm, 20.4 kg/m), 120 (6.5 / 11, r 12, 26.7), 160 (8 / 13, r 15, I 2,490 cm4, 42.6), 200 (9 / 15, 61.3),
240 (10 / 17, r 21, I 11,260 cm4, 83.2); of 180 the flange and radius (14, r 15); of 140 and 600 the mass (33.7, 212 kg/m). The other sizes were not
read; their mass worked out from the numbers used runs evenly between these. Drawn and worked out: 20.4, 26.7, 33.7, 42.6, 61.3, 83.2, 211.9 kg/m.

## How thick a spreader is
Three times safe on yield, S355: 118 N/mm2. The factor 3 is ASME B30.20's (read in a published analysis and in a spreader-bar work
sheet). The load hangs at the bottom holes, the crane pulls at the top ones; top slings at 30 degrees press it together (0.29 x WLL).
Too high for the room between the holes: three plates welded. A welded one gets thicker plates
first, then a wider flange, then – where the holes leave room – more height, up to a sixth of the span. At least span / 50 wide, at most
200 mm for that reason alone, so that it does not look like a strip (*proportion*). Holes so close that no beam strong enough fits
between them: the strongest that fits is drawn (the plan's checks never use the drawn beam).

| Built-in | Drawn as | Drawn mass | The library says |
| --- | --- | --- | --- |
| SB-10, 4 m | HEB 220 | 361 kg | 350 kg |
| SB-25, 6 m | HEB 360 | 1,072 kg | 1,100 kg |
| SB-50, 8 m | welded 579 x 300 | 2,446 kg | 2,600 kg |
| LF-20, 5.85 x 2.26 m | welded 279 x 173, cross beams 279 x 266 | about 2,040 kg | 1,400 kg |

**Reported, not changed:** the LF-20's 1,400 kg is light for 30 t held at two points 2.4 m apart. The plan uses the library's
number (it is a SAMPLE); a heavier one would add 0.6 t to every lift with it.

Rated-load plate and letters: EN 13155 asks for the WLL (read in LEEA's guidance). Stripes, stiffeners, end plates, bolts: *proportion*.

## Beam clamp
Yale YC data sheets (copies at dealers; read). mm.

| WLL | Jaws across | Between the plates | Plate | Handle | Bar | Weight | Drawn (library) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 t | 186 – 350 | 50 | 3 – 4 | 215 | 20 | 3.8 kg | 2.1 – 2.6 kg (3) |
| 5 t | 242 – 445 | 70 | 10 | 255 | 28 | 11 kg | 6.5 – 8.4 kg (11) |
| 10 t | 268 – 480 | 70 | 14 | 275 | 38 | 17.2 kg | 13.6 – 17.1 kg (22) |

## Chain and lever hoists
- Hook opening of a lever hoist: 26 / 31 / 40 mm, bowl Ø 37 at 750 / 1,500 / 3,000 kg (Bravo; read). Drawn: hook size 0.035 x WLL^0.31.
- Housing across: 147 / 178 / 203 mm for a lever hoist of those sizes (Bravo; read), 147 mm (1 t) and 190 mm (5 t, 10 t) for a chain
  hoist (A21; read). Drawn: 0.158 x q^0.25 and 0.145 x q^0.30 m, q = the WLL per fall.
- Lever: 268 / 368 / 348 mm (Bravo), 12.2 / 16.3 in (OZ industrial) (read). Drawn: 0.29 m at 0.75 t, 0.38 m from 1.5 t. It was 0.67 m at 3 t.
- Chain: 6 x 18, 8 x 24, 10 x 30 mm (read). The library's chains are followed.
- Closest headroom: 285 mm (0.5 t), 332 (1 t), 455 (2 t), 530 (3 t), 620 (5 t), 737 – 760 (10 t) (Pullmaster, Hadef; read). The library's
  0.27 / 0.32 / 0.38 / 0.47 / 0.60 / 0.70 m follow these.
- Hood, bag, guides, bolts, knob: *proportion*.

## Hook block
No table read: sheaves, plates, trunnion and nut in proportion to the hook, as the shape was before.
