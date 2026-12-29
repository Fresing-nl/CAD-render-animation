# 0993h · Machines at height for 0891d

[Machine study opened](../../0891/REF-machines.md#L205-L248). O means that study opened the sheet, S its search extract, E an estimate. Links cover row figures. Manufacturer sites blocked here. Metres, tonnes. Each maximum stands alone. These sums position a model only. They cannot establish a permissible lift.

## Telehandlers

|Type|Length to carriage × width × height|Own mass / nominal load|Top / forward reach|Turning radius|Basis|
|---|---|---|---|---|---|
|Fixed farm|4.99 × 2.23 × 2.49|6.9 / 3.1|7 / 3.7|3.70|[O](https://l-lynch.com/uploads/Product%20Specification%20Sheets/Lynch_Telehandlers-JCB-531-70.pdf)|
|Fixed site|5.84 × 2.35 × 2.59|9.4 / 3.5|12.3 / —|4|[O](https://l-lynch.com/uploads/Product%20Specification%20Sheets/Lynch_Telehandlers-JCB-535-125.pdf)|
|Fixed high|6.36 × 2.44 × 2.69|12.06 / 4|16.7 / 12.5|4.10|[O](../../0891/REF-machines.md#L79-L100)|
|Rotating short|6.485 × 2.49 × 3.05|17.9 / 5|20.9 / 17.9|4.88|[O](https://www.colle.eu/media/8161/manitou-mrt2150-en.pdf)|
|Rotating middle|7.45 × 2.49 × 3.05|18.9 / 5|24.7 / 21.4|4.88|[O](../../0891/REF-machines.md#L217)|
|Rotating long|7.8 × 2.53 × 3.12|21.8 / 6|29.8 / 26|4.63|[O](https://www.colle.eu/media/11661/rth-630_en.pdf)|

[Fixed high O](../../0891/REF-machines.md#L84-L100) has only 2.5 t at the top. Raising and extending together takes 41.8 s. [Rotating group E](../../0891/REF-machines.md#L217-L225) road speed 40 km/h, tail radius 3.1. Long supports add (6 − 2.53)/2 = 1.735 each side if centred. Allow separately for pads and swept tail.

## Platforms

Floor height H, horizontal reach R. W marks working height instead of floor. E sizes fill drawing gaps only. Slide is extra deck travel.

|Kind|Stowed L × B × H|Mass|H / R|Basis|
|---|---|---|---|---|
|Scissor slab|1.88 × .81 × 2|1.54|5.64 / slide .91|[O](../../0891/REF-machines.md#L232)|
|Scissor rough|3.98 × 2.36 × 2.71|5.4|10.06 / slides 1.52 and 1.22|[O](../../0891/REF-machines.md#L233)|
|Scissor tall|3.98 × 2.36 × 3.15|7.5|16.15 / same|[O](../../0891/REF-machines.md#L233)|
|Articulated compact|5.1 × 1.2 × 2|5|9 / 6|[E scaled from middle](../../0891/REF-machines.md#L234)|
|Articulated middle|6.58 × 2.35 × 2.27|6.5|13.8 / 8.27|[O](https://www.zeppelin.cz/fileadmin/helios_files/PDF/RENT/450AJ.pdf)|
|Articulated large|11 × 2.5 × 3|17|24 / 16|[E layout](../../0891/REF-machines.md#L234-L245)|
|Straight short|8 × 2.3 × 2.5|7|12 / 10|[E](../../0891/REF-machines.md#L236)|
|Straight middle|9.5 E × 2.49 × 2.7 E|10–12 E|W 21.8 / 16.5|[O/E](../../0891/REF-machines.md#L236)|
|Straight long|13 E × 2.49 × —|25 E|W 56.9 / 24.4|[O/E, confirm axle spread](../../0891/REF-machines.md#L237)|
|Tracked small|4 × .8 × 1.95|1.6|12 / 6|[E](../../0891/REF-machines.md#L239)|
|Tracked middle|6.2 × .98 × 1.97|2.99|21 / 11.2|[O](../../0891/REF-machines.md#L239)|
|Tracked large|7.2 × 1.58 × 1.98|4.2|28 / 15.7|[S](../../0891/REF-machines.md#L240)|
|Mast low|1.35 × .75 × 1.8|.75|3.6 / vertical|[E](../../0891/REF-machines.md#L238)|
|Mast middle|1.35 × .75 × 1.8|1|4.5 / vertical|[E](../../0891/REF-machines.md#L238)|
|Mast high|1.35 × .8 × 1.98|1.14|6.02 / slide .51|[O, slide 1.40 − .89](../../0891/REF-machines.md#L238)|

## Plotting reach for animation

- Fixed or turning telescope. In side view start at pivot (p,h) relative to the chart datum. Add pin-to-pin length L at elevation a and the level attachment offset (u,v). Thus x = p + L cos a + u and z = h + L sin a + v. For a target subtract offsets, then use hypot and atan2 for length and angle. Reject outside stroke or angle. Rotate the result about the ring only on a turning machine.
- [Fixed high E worked sample](../../0891/REF-machines.md#L84-L100). For a hypothetical 10 m pin span, relative to the pin before tool offset, 0°, 30°, 60°, 73° give (10,0), (8.66,5), (5,8.66), (2.92,9.56). The last angle is the sheet limit. A chart referenced to the front tyre needs the rear pivot offset first.
- [Articulated, straight and tracked E](../../0891/REF-machines.md#L234-L248). Sum (length × cosine, length × sine) for lower link, extending upper and jib at their absolute angles. Count the parallel lift pair once. Example with 5 m at 60°, 4 m at 30° and 1 m level gives (2.50 + 3.46 + 1, 4.33 + 2 + 0) = (6.96,6.33) from pivot. Check elbow clearance separately. For straight omit lower link. On tracks set leg height first and use the deployed footprint (middle 5.98 × 4.33 O).
- [Scissor E](../../0891/REF-machines.md#L232-L244). Floor = fixed offsets + tiers × pin span × sin a. Slider spacing = span × cos a. Example .60 + 4 × 1.50 × .84 = 5.64, slider spacing .814. Deck length with slide = 1.88 + .91 = 2.79. Study suggests 33 s up, larger 45–55 s. Mast floor = lowered floor + sum of relative stage strokes, preserving overlap. A slide moves the edge horizontally only.
- Sample allowed joints and retain the outside points by height. Keep holes and separate support settings. For load charts use only published boundaries for that attachment, load centre and support state. No interpolation across missing bands.

|Type|30 m|5 m|2 m|Needed photo view|
|---|---|---|---|---|
|Fixed|rear boom|side cab, carriage|tilt pins|right profile|
|Turning|spread feet|slew ring, tail|pad joints|rear quarter|
|Scissor|crosses|slide, pothole plates|rollers|side raised|
|Articulated|elbow|parallel links|levelling hoses|side folded|
|Straight|long nested arm|jib|wear pads|basket end|
|Tracked|splayed legs|raised tracks|jack shoes|high quarter|
|Mast|vertical stack|chain runs|toe board|rear|

No verified photo sides, complete chart contours, platform turning radii or travel speeds. Several sizes are sketch targets only.
