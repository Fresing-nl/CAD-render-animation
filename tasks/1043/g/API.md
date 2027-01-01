# 1043g – Great bridges close by

Keep [1035e's plan, units and handover](../../1035/e-API.md). The same key, seed and edits give the same bridge.
The road remains x along, y left and z up, in metres. Ship clearance and the motion of the four opening kinds stay with the existing plan.
Use the bridge country, construction year and local edits for fittings and finish. The map beats defaults and explicit choices beat both.
Condition (age from 0 to 1) can change independently of construction date, as can rust and paint.

Draw small fittings on their parent mesh, in its closed position, so they share its lasting name, edits, removal and motion.
Near gets the fittings for 1–3 m. Normal keeps the structural parts and far keeps the outline. No new saved fields.
The same materials serve all twelve kinds. These are visual approximations, never load or inspection data.

Real place uses near for Long bridges unless the plan supplies `edits["detail"]` (near, normal or far).
`edits["paint"]` takes a palette name or RGB triple, ahead of the recognised palette names in `bridge:colour` and `colour`.
An unrecognised map colour falls back to the period and region. `age` and `rust` are fractions. Construction year still decides if a joint has rivets.
