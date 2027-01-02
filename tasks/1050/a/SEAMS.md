# Where the pieces touch

[All counts by place](MEASURED.md#what-the-checker-found) · [Early findings](FINDINGS.md) · [Small repeatable controls](seams.py)

Run `~/venv/bin/python tasks/1050/a/seams.py` from the repository root for the small controls. Coordinates are local metres. They isolate one join at a time on the same kind of invented map. The larger pictures show what survives the full Make.

| Join | What I could reproduce | What remains |
|---|---|---|
| Road and path | A footway reaching the road centre overlapped its pavement and ended in traffic. On a straight street with a 2.75 m half width and a 1.80 m walk, 32 vertices inside the lanes fell to zero. The end is 4.55 m from the centre. | Only a nearly square plain dead end at a kerbed street qualifies. Keep crossings, shared ends, bridges and through paths. A skew junction still needs a fitted cut, 1035c. |
| Path and yard | Two stretches bearing one map ID stopped Make. Both now draw. At a path crossing a painted service drive the drive's gravel share used to drop to zero. It stays at 100%. The wider drive at the house now excludes grass through its middle. | Fitting the last few metres at a restricted plot can still refuse a full-width approach. Keep the warning. 1035f. |
| Garden and fence | At the isolated house, an updated path left the stored door 1.5 m aside. The path and door now agree. Adding a fence at x = −7 and a hedge at y = 8 leaves the fence in place, with zero second garden edges and no second garden path in that control. | The guessed garden can lose its whole boundary beside other pieces. Check whether a useful length could survive. 1015a. |
| Hedge and drive | A 36 m hedge crosses the mapped drive at x = 4. There is one 4.5 m sliding gate centred 22 m from its west end. The drive stays painted. Make reports no clear full-width approach. | Door path spans x = 0.55–1.45 at this hedge, outside the opening at 1.75–6.25. It meets a closed hedge. Fit the gate and the door path together, 1015a and 1035f. |
| Wood and field | An 80 m sample parallel to a straight wood edge gives 0 trees and 0 other detail plants in the field 2–10 m out, 0 and 352 within 2 m of the edge, 20 and 1,277 in the next 8 m of wood. | The low cover begins before the trees. The field beyond is a hard stop for the extra undergrowth in this control. Check for an occasional outlier where land use allows, 1020c. |
| House and slope | At grades of 0%, 30% and 54% the house stayed. Finished floor minus terrain was +0.15 m at all four corners each time. | The step is consistent with a plinth. A level pad does not establish a safe approach up a steep grade. 1035f. |
| Rail and road | Eight mapped tracks produce one gravel yard, no raised rails or level crossing. The checker caught the planted fault in both settings, a road through the warehouse at (0, 92). | A missing rail cannot register a collision. Check the road surface and flangeways again when 0906b and 1045 are connected. |
| Water and quay | [Harbour](port-1-defaults-drone.jpg) water meets the basin wall. In the small basin test, the jetty reaches within 1 cm vertically of the quay top. The open landing has neither a kerb nor a mooring fitting across it. | The dark service strip still ends high on the tank apron. No ramp is visible to the lower walk. 1020i and 1043d. |

![A measured path and its street](footway.jpg)

## Reading some surprising results

* **Grass on a bridge.** A truss can stand even when the simpler bridge reports a gap. The count now follows the built span. On the [repeat](after-bridge-1-defaults-eye.jpg), complete cells under the straight joint no longer show through both lanes. A dark joint and two small green flecks remain near the white lines. The four walk skirts reach 12 cm into the ground. Their tops rise by up to 18 cm. These are separate from the crossing road.
* **A parked car is expected in a street.** In the estate, all 272 street hits with details on have parking IDs. They correspond to 246 cars, 22 vans and 4 skips. The fitted-piece check keeps these in the table because it lacks the planning reason. The two apparent overlaps are small verge plants with street trees on Bridge Road. Neither is evidence of a building collision. In the summary, “plant” means a loose planted object, “street” can be a piece of street furniture, “car” includes vans.
* **Sand on sand.** The beach track ends at (−210, −40) in the source. It fades into sand with defaults. The all-detail run makes one continuous tread to the mapped end, with mesh vertices between 15 cm below and 11 cm above terrain. The 25 street contacts all have parking IDs.
