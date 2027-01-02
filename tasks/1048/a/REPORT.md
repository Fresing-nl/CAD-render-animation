# 1048a · The level for far away

Based on `origin/lead/join-c` at a77a7f9c6. Main was 0.2.758. [Progress](PROGRESS.md) · [Designs measured so far](table.md) · [References](REF.md)

**What changed.** Build uses one level per vehicle for the whole film. A close pass or a zoom keeps the near shape even on the first frame. The distance test allows for the size of the vehicle. It starts at 70 m at 35 mm and full HD. A longer lens or more pixels move that limit outwards. A truck set to Full keeps it. Clear returns to live distance selection. The film holds Distant even beyond 250 m to preserve the outline. In the unbuilt view the original Far shape still takes over there.

**How.** Adapted the connected pieces, 27 mm limit and extra camera switch from 0885a (5cb1887e8). Apply them to Near after the current sharing, triangle limits and splits, alongside the separate Light bake. The distant copy keeps the original corners it uses, the paint zones, lamp faces and moving pivots. A ship uses the same module budget as Near, including repeated parts. No new shape was drawn by hand. This favours fidelity over the small triangle counts in the earlier proposal.

**What to look at.** Same 35 mm perspective on both sides, from the baked van meshes. Both levels forced for comparison. An independent agent compared the earlier pairs with the reference photo and drawing, spotted the old angular tyres and then found a triangle of shade in the distant side panel. Keeping long panels intact removed it. The agent checked the corrected strip. Wheel heights come from the meshes.

![Van at five distances, Near on the left and Distant on the right](strip.jpg)

**Scope.** The checkout has 160 land and rail designs and 28 boats. It reserves a Cars category but has no passenger car design to measure. A car transporter is a trailer. The table covers default choices and measures changes in the geometry before rendering. It does not sample every option or prove temporal antialiasing on a graphics card.

The same framing within each pair, using the catalogue renderer on the actual placed pieces.

![Near and Distant for five assembled vehicles](fleet.jpg)

**Road contact.** The modular transporter had 5.72 mm of daylight under its tyres at both levels. The original 18 sides left a flat chord above the ground. Using 16 puts a corner at the bottom. The failing test now passes and all 16 sampled axle ends reach the road at both levels. Enlarged section below.

![Modular transporter tyre, original and repaired meshes](transporter.jpg)

## Checks in progress

The original cache test failed with a missing Distant key. The new one passed on the first version. Three existing Blender checks passed for the live switch, shared paint and working lamps. The film test also checked the actual displayed instances on three frames. The remaining catalogue checks and the second parking scene are running.
