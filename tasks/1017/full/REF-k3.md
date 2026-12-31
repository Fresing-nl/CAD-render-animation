# 1017k3 – What holds the cab together?

31 Dec 2026 · Engineering reading for 1017q · Full detail · findings only

**Give the door a fixed half of the hinge before adding more detail.** The two visible pins need to share the axis that actually swings the door. A close view of the shut door hides the difference.

## First break in the load path

In c2, follow `cab_behind/_mounts.py` lines 11–32. The door already knows its pivot. In door coordinates its x is zero. Now follow `cab_behind/door.py` lines 13–16 and 77–84. Both pins are placed 40 mm back from a horizontal slice of the outline, independently of that pivot. The skin fit (fittings.py 31–50) even shifts their y with height. Both leaves, ears and pins go round with the door (cab_room.py 822–840). There is no matching stationary ear in this assembly. A pin that orbits the supposed hinge cannot join the moving leaf to a fixed pillar.

For q, start from the actual door axis. Put rigid, coaxial barrels there and form the offset **leaves** to reach the door reinforcement and the pillar nut plate. Leave a path to insert and retain each pin. Measure the pin centres relative to the cab at shut, half and full travel.

Read at c1 `ba983da08`, c2 `a4e2e932b`, shared 1017a `ff759d29f`. File paths under `fresing_render/core/vehicles/`. This is a geometry review. No strength or approval claim.
