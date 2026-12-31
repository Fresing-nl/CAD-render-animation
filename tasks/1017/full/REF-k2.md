# 1017k2 – Under the front hatch, as it really is

**First decision for the lead.** Separate what the driver reaches from what holds the fluid. Keep the short washer neck and the feed to both jets. Make room behind or below for the actual tank. Give a pressurised coolant header its own closure and plumbing. Decide what moves with the cab before drawing the hoses.

## What the present front can hold

Read [1017c1 at ba983da08](https://github.com/Fresing-nl/CAD-render-animation/tree/ba983da085f003aa1b545f4ccfc286243f49d1c4/fresing_render/core/vehicles/cab_behind) against [its own 40 rows](https://github.com/Fresing-nl/CAD-render-animation/blob/ba983da085f003aa1b545f4ccfc286243f49d1c4/tasks/1017/full/REF-c1.md). Dimensions below in mm. Code sizes are external envelopes, converted from metres.

- **Both bottles are very shallow.** In [service.py lines 10–40](https://github.com/Fresing-nl/CAD-render-animation/blob/ba983da085f003aa1b545f4ccfc286243f49d1c4/fresing_render/core/vehicles/cab_behind/service.py#L10-L40), multiply 174 × 132 × 28. Each outer box gives only 643,104 mm³, or **0.643 L** before walls, rounded corners and headspace. Both have a Ø64 thumb lid swinging 108°. The coolant side has one Ø12 return to a wall elbow. There is no lower connection to the cooling circuit or separate vent from its high point.
- **The cab side drives too many choices.** Follow the signs in lines 11, 86, 95 and 126–130. Changing the steering side exchanges the washer and coolant, filter and electrics, and the first horn. The shared layout also fixes both lower centres at one height and puts both upper boxes exactly 156 above them. Change pedal-dependent hardware with the driver. Place the other parts by the ducts and pipe runs they serve.
