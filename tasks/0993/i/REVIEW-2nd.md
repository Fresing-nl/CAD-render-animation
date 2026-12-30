# 0993i · Graving dock and fabrication quay

[Background brief opened](../../../TASKS.md#L493-L494). O = read in linked repository source, E = drawing estimate or calculation. Original sites blocked here. Dimensions in metres, masses in tonnes. Scene layout only.

## Drydock

|Basin length × width|Depth or draught|Reference|
|---|---|---|
|175 × 21.3|6 reported|[O Chile](../../0635/SOURCES.md#L110)|
|252 × 39|unknown|[O Falmouth](../../0635/SOURCES.md#L109)|
|335 × 50.3|12.2 draught|[O Belfast](../../0635/SOURCES.md#L108)|

[Middle layout E](../../0635-study-workshop-generator.md#L189-L199) with 200 × 32 hull and 37 entrance leaves 2.5 each side through the gate, 3.5 each side on the floor before access equipment and 52 total fore and aft. With 144 of straight keel, [1.8 spacing O](../../0635/SOURCES.md#L114) gives 80 intervals or 81 blocks including both ends. Stop before the keel rises. Fit bilge supports to each section.

[O equipment](../../0635/SOURCES.md#L111-L120) includes capped blocks 1.2–1.8 high, bollards about 15 apart, capstans, stairs, pump house and a caisson. Rail crane gauge 5–18, outreach up to 80, capacity up to 300 t independently. Pump-down 1.5–2.75 hours. Keep the gate recess free. A bottom-hinged gate needs a clear sweep underwater.

For the deck view set machine ground at block top plus keel-to-deck depth. For the floor view use the slab and keep a clear patch beside or beyond the vessel. Leave coping and rails at the same elevation in both.

[Opened prototype views](../../0635_page/img/dock_views.jpg) show the low bow and block line at left, high bow quarter and rails at right. [Recorded example O](../../0635/data/dock.json#L1-L26) has a 215 × 29.5 × 9 basin, stepped sides, flap gate, 163.2 × 18.5 vessel and 77 keel blocks.

## Fabrication quay

|Zone|Scale|What goes there|
|---|---|---|
|Water edge|[O](../../0635/SOURCES.md#L126-L132) crest 1 above highest water, bollard spacing 5–30|fenders on face, recessed ladders, bollards along top|
|Working strip|[E layout based on dock and crane widths](../../0635/SOURCES.md#L107-L132) 180 frontage × 60 inland. Across it allow 5 edge + 20 crane + 10 through lane + 25 assembly|crawler on mats, loose rigging, truck lane clear, fabrication bays long side parallel to water|
|Back edge|[O](../../0635/SOURCES.md#L129) light poles 12–40 high, yard 20–50 lux, quay 50–100 lux|shop doors, plate racks, welding screens, power cabinets, fence|

### Crawler choices for scenery

[Opened library dimensions](../../../fresing_render/lifting_model/classes.py#L153-L163). Outside track width = gauge plus shoe. Mass sums use the linked default parts including hook, excluding optional jib. Last column uses a separate sample configuration with lighter ballast. These are invented machines for scale.

|Use and opened file|Track width|Default parts t|Sample boom / ballast t / radius range|
|---|---|---|---|
|[Small fittings](../../../fresing_render/data/lifting/CC-100/CC-100.json)|5.1|112.3|18 / 20 / 4–16|
|[General assembly](../../../fresing_render/data/lifting/CC-300/CC-300.json)|6.9|262.5|24 / 60 / 4–22|
|[Large yard](../../../fresing_render/data/lifting/CC-750/CC-750.json)|8.5|599|36 / 160 / 6–32|

Use the middle machine beside a section, hook empty. Check tail corners through the full swing, including parked vehicles. The ballast centre alone understates the sweep. [Rear view](../../0807/c/rear_CC-300.jpg) and [hook detail](../../0807/c/hook_CC-300.jpg) are model renders.

### Steel sections and stands

|Piece|Size or mass|Support and visible construction|
|---|---|---|
|Hull block|[O study](../../0889/REF-heavy.md#L358) 300–400 t, [E](../../0889/REF-heavy.md#L157-L176) sketch 20 × 12 × 6|curved outside plate, open end with frames and lightening holes. Two rows of stools under deep webs leave a drive-through gap|
|Bridge section|[O study](../../0889/REF-heavy.md#L370) 66 × 15, 750 t|cross-braced towers near ends, timber between beam and tower|
|Cylinder|[S in study](../../0889/REF-heavy.md#L369) 70 long, diameter 5, 300 t|paired curved saddles on box bases with lining, clear of nozzles|

[Stand estimates](../../0889/REF-heavy.md#L310-L319) tube diameter .4–.8, height .3–1.5 with cap and foot plates. Towers 1–2.5 square. Saddle length .6–1.5, contact arc 90–120°. Keep short shop stools separate from drive-under stands.

[Pickup check E using sheet and extract](../../0889/REF-heavy.md#L157-L176). A 6 wide bed in an 8 clear gap leaves 1 either side when centred. Bed 1.6 low plus [.3 beam and .1 timber](../../0889/REF-heavy.md#L310-L311) reaches 2.0. Set the section underside at 2.2 on tall stands. At 1.9 bed height it clears by .1. Show clearance before travel. No structural rating implied.

|View|30 m|5 m|2 m|
|---|---|---|---|
|Dock|gate, cranes, stepped cut|block rows, stairs, pump doors|cap grain, drain grates, depth marks|
|Quay|boom, bays, hull blocks|track mats, braces, welding screens|pad edges, seams, lifting eyes|

Missing real yard photo sides, confirmed crane deployments, crawler travel and hoist speeds, actual apron widths, quay bearing limits and engineered stand drawings.
