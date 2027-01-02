# 1050a · The whole world judged and measured

[Pictures](PAGE.md) · [Sources](REF.md) · [Findings before changes](FINDINGS.md) · [Eight joins](SEAMS.md) · [Time, size and contacts](MEASURED.md) · [CSV](results.csv) · [Progress](PROGRESS.md)

## What shows first

A goods yard without rails, an apron without work and a street of blind shop walls still give the place away at a glance. Turning on all details adds trees and parked cars but does little for the purpose of the buildings. In the suburb the domestic doors and windows are much more convincing. Both reviewers could follow the beach path across the dune with all details. The river now has its bridge but still stops in grass.

Two independent agents, `first_look` and `second_look`, compared the views with photographs and drawings. Neither built or edited the work. The page gives the leading clues in order. The first look found the band across the deck and the tree over a driveway. Both reviewers also spotted the woodland trail extending into the lane. The repairs were checked from the same cameras after the changes. The second look also called out the post in a red footway. No outside photographs are stored here.

**Measured results.** All 24 survey projects and six matched scale projects completed. The checker counted 697,329 solid entries across the survey, two vegetation overlap warnings, zero above or below the 25 cm standing limit and one seeded warehouse obstruction seen twice. The fitted checks have blind spots at mesh edges. On defaults Make took 33.4, 65.8 and 91.3 s for 1, 4 and 25 km² of the airfield. At 25 km² the ground took 47.2 s, over half of Make. These are single CPU measurements of a sparse site.

## Ten local repairs

| # | Reproduction and change | Check |
|---|---|---|
| 1 | Turning on detailed paths stopped Make after a clipped path re-entered the square or a street split. Keep separate section names. | Two stretches and four pavement arms survive. Town and suburb each finish with 12 sections. |
| 2 | The long footbridge refusal used the wrong reason field. Keep its painted fallback and restore the ground beneath other, successful paths. | A 94 m span and a sand path on the same square finish with a readable 60 m limit. |
| 3 | Lifting a painted path erased the driveway or rail gravel beneath it. Preserve other painted strips. | Both perpendicular crossings retain full gravel weight. The railway note now counts lines. |
| 4 | An ordinary dead-end footway continued through the pavement into a traffic lane. Trim a simple perpendicular end. | [Measured plan](footway.jpg), both directions. A marked crossing and a through path remain. On the unkerbed wood road the extra 2.75 m of path is also gone. |
| 5 | The garden stored a different door from the front walk after fitting the entrance. Move the threshold with the path. | The original 1.5 m discrepancy is gone in the house control. |
| 6 | Growth returned on drives and gravel shoulders. Reserve full paving including the last cells, and apply the approach exclusion to the late street trees. | Grass and nearby verge controls, plus [the drive after the repair](after-suburb-1-all-drone.jpg). |
| 7 | The airport perimeter looked like a wooden garden fence. Use the existing mesh style for untyped fencing in mapped airfield areas. | Keep tagged wood and a fence outside the airfield. |
| 8 | Three identical bare strips hid the runway. With wear on, estimate edge paint and centre dashes on long near-rectangular paved runway polygons only. | Four orientations and clipped strips. No numbers, thresholds, grass stripes or paint over an explicit refusal. |
| 9 | Make called a finished truss an open gap. Resolve the matching original pieces and count the deck once. | The simple deck alone still reports a gap. A namesake and a half-built pair still warn. |
| 10 | Ground pierced both lanes where two separate surfaces met. Hide whole cells under straight matched deck ends with detailed joins. | Both approaches, side banks and river bed checked. Small defects remain at the outside edges. |

## Against [1020p](../../1020/REF-judged.md)

Different maps, heights and framing. These are judgements of the visible examples, not a new frequency estimate for the older 120 views. The part numbers suggest where to take the remaining work.

| Code | Verdict | What is left and where |
|---|---|---|
| B | Gone here | Both the polder span and the long truss stand. Check unmapped approaches separately, 1015a and 1035e. |
| A | Better | Terrain continues. Watercourses and roads can end square in it. Carry the main lines into the distance, 0863d. |
| G | Better | Fewer tufts on fitted drives and gravel shoulders. Check mixed verge cells and the last edge of the deck, 1020e and 1020i. |
| P | Better | The beach trail survives in detail. Connect the door approach through an actual gate, 1035c and 1035f. |
| S | Better | Furniture and cars arrive, sometimes in implausibly long queues. The square stays empty. Cluster by destination, 1020b. |
| F | Better | Front doors on houses and openings on the church. Blank shop corners and loading walls need frontage work, 1018e and 1046e. |
| N | Better | Fenders, a ladder gap and water texture help at the port. Shallow green fringes are sparse in the polder, 1020c and 1043a. |
| L | Better | More field edges and tree rows, still no working direction across the blotchy fields, 1020c. |
| E | Still there | Gaps at front steps, hard tank apron step, fragments at both deck edges. Fit access surfaces to neighbours, 1035f and 1020i. |
| H | Still there | Repeated U-shaped hedges, 1015a. |
| R | Still there | Repeated detached gables, hangars and sheds, 1018e and 1046e. |
| Y, W | Still there | Paving with no stock, turning wear or visible loading routes. Tie 0860h yard contents to 1020c and 1020e. |
| K | Still there | Gravel in place of rails and switches. Connect tracks and crossings, 0906b and 1045. |
| M | Local improvement only | Local dashes, give-way lines and crossings read. No comparable motorway close-up, keep 1020d open. |
| U | Still open | Quiet industrial ground is a similar symptom. The old construction-site crane case was not repeated, 0860h. |
| T | Better at ground level | Edge plants arrive before tree trunks. The compact woods still read as blocks from above, 1020c. |
| New | Seen in this survey | Split-path failures, misleading span counts, a tree across a drive and a band of grass across the bridge are covered above. A bollard in the walk, trees coming out of concrete and a tight hairpin still need 1020b and 1035b. The hillside screens 23 road samples from the drone. The centre line continues behind the slope. Missing taxiway links and the railway warehouse clash are in the test inputs. The alpine polder skyline comes from the invented horizon. |

## Run record

The required world was absent from main at the start. Used `origin/lead/join-b` at `3c7e87b13` on `task/1050a-twelve-places`. Main brought the brief and later task rows into this branch. Its final update at `a2eab64d1` brought only the lead’s train records. The settlement tool handled the adjacent running rows. No release edits, queue or merge into main.

* Real place ran through the add-on’s Make job on invented inputs. The [method and limits](MEASURED.md) distinguish the 12-place survey from the same airfield at three sizes. Playback measures animated scene updates without a viewport.
* The initial failure controls preceded the changes. Targeted results include 250 passing path, part, ground, forecourt and seam tests in the first batch, 98 map tests and 39 extras tests. The later batch passed 21 repair controls and six selected street and land tests. After settling main, 153 tests passed, including all 24 final repair controls, the walking and cycling tests and the forecourt tests. These batches overlap.
* Joined place had 14 passes and one failure. In `test_bridge_is_not_a_machine_and_remake_cleans_up` the second Make refuses two edited pieces at line 68. Repeating against unmodified join-b raised the same `PlaceRefused` at the same line in `world_ai.Make`. The brief gives these remake conflicts to 1041f. No assertion weakened.
* The guide built again after settling main and the new text is present. The local CI precheck passed. GitHub release lookup was unavailable. One full run was requested. Its result is below.
* The brief specifies GPT-6.3 Astra · High. The session identifies itself as Codex in the GPT-6 family and does not expose a verifiable picker label or effort setting. High was appropriate for tracing scene assembly, mixed fallbacks and the geometry checks.

## GitHub full run

[Run 53334253000](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53334253000) started on [41642c2f8](https://github.com/Fresing-nl/CAD-render-animation/commit/41642c2f88006598229393515c02492bd222a374). The precheck passed. The following failures belong to [1041f, round 3](../../1041-his-yes-of-1-january.md). No change to those tests or to how user edits are approved.

| Linux suite | Failure | Independent check |
|---|---|---|
| [52](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53334253000/job/165172422502) | World handoff looked for a brown brick house and found none. | Same test and IndexError in [the lead’s run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53311730463/job/165100975713). |
| [80](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53334253000/job/165172426136) | The second Make asks for review of two changed parts. | The earlier lead run stopped sooner on a missing bridge material. The current unmodified join-b reproduces this refusal locally, as recorded above. |
| [81](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53334253000/job/165172426094) | Making a place over itself looks up a room named r9. | Same KeyError in [the lead’s run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53311730463/job/165100981064). |
| [88](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53334253000/job/165172426001) | Both world AI checks for accepted cards and reopening disagree about house values. | Same two assertions in [the lead’s run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53311730463/job/165100981132). |

**Final verdict · red after 41 minutes.** The four suites above reported five named test failures. A fifth job, [Linux test suite rest 1](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53334253000/job/165178935068), returned exit 1 after 19 min 58 s in its pytest step. Its summary step succeeded and GitHub supplied no test name or failing assertion. The job log download was forbidden and the request to rerun that job alone returned HTTP 403. The cause remains unverified. The lead should inspect this job alongside 1041f. No new full run, no queue, no merge into main.
