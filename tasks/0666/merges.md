# 0666 – the merges reviewed (0.2.390 – 0.2.523, surroundings / looks / backgrounds / sea / vessel lanes)

Diff = what the task brought to `main` (version tags `v0.2.N`; a task without a version: from its "no version" claim
commit to the commit before its "free again"). Task file = where its report is. Reviewer = the independent agent (A, B,
C) or the worker (W) who read it.

| Version | Task | What | Diff | Task file | Reviewer |
| --- | --- | --- | --- | --- | --- |
| 0.2.395 | 0350c | Old projects: the sea's old view cut no longer converted | `v0.2.394..v0.2.395` | tasks/0350c-old-cleanup-sea.md | C |
| 0.2.397 | 0404 | Fine sea: Quality Medium / High, wavelets, white water | `v0.2.396..v0.2.397` | tasks/0404-sea-detail-tiles.md | C |
| 0.2.412 | 0554 | Sea: Hs / Tp up front, typing instant on big projects | `v0.2.411..v0.2.412` | tasks/0554-sea-hs-tp-fast-and-up-front.md | C |
| 0.2.434 | 0405 | Sea follows the camera; curved horizon | `v0.2.433..v0.2.434` | tasks/0405-sea-follows-camera-curved-horizon.md | C |
| 0.2.457 | 0618 | Workshop core (pure Python) | `v0.2.456..v0.2.457` | tasks/0618-workshop-core.md | A |
| 0.2.458 | 0619 | Surroundings maker window + floor plan (photo / PDF / DXF) | `v0.2.457..v0.2.458` | tasks/0619-maker-window-plan.md | A |
| – (in 0.2.464) | 0620a | Workshop in the scene: settings ↔ objects, rebuild in place | `f118654c9..89a99d2c2^` | tasks/0620-workshop-tab.md | A |
| – (in 0.2.464) | 0627a | Terrain core (pure Python) | `503938244..64522fab8^` | tasks/0627-terrain.md | C |
| 0.2.462 | 0578 | Foam only round what floats | `v0.2.461..v0.2.462` | tasks/0578-hull-foam-per-floating-model.md | C |
| 0.2.465 | 0617 | Overhead crane made by the app | `v0.2.464..v0.2.465` | tasks/0617-workshop-crane.md | A |
| – (in 0.2.468) | 0620d | Simple page, Place the machine | `1673e44e6..c1508f284^` | tasks/0620-workshop-tab.md | A |
| – (in 0.2.469) | 0620b | Workshop tools in the maker's view | `6cf1dae52..b198b1f8e^` | tasks/0620-workshop-tab.md | A |
| – (in 0.2.469) | 0620c | Workshop page, steps 2–7 | `273634d81..1b95258e1^` | tasks/0620-workshop-tab.md | A |
| 0.2.473 | 0621a | Workshop looks: the API / groundwork | `v0.2.472..v0.2.473` | tasks/0621-workshop-looks.md | B |
| 0.2.474 | 0627b | The ground round the machine: Outdoor tab | `v0.2.473..v0.2.474` | tasks/0627-terrain.md | C |
| 0.2.475 | 0637 | Halls: floor Used / Clean, racks that differ | `v0.2.474..v0.2.475` | tasks/0637-backgrounds-fix-pack-halls.md | B |
| 0.2.479 | 0403 | Vessel, wake, sea cables follow the ocean type | `v0.2.478..v0.2.479` | tasks/0403-sea-s3-vessel-cables.md | C |
| 0.2.485 | 0622a | Workshop doors that open | `v0.2.484..v0.2.485` | tasks/0622-doors-that-open.md | B |
| 0.2.486 | 0620e | Workshop: tour, PC check, guide, real-app test | `v0.2.485..v0.2.486` | tasks/0620-workshop-tab.md | A |
| 0.2.491 | 0622c | Open the doors: one lead motion | `v0.2.490..v0.2.491` | tasks/0622-doors-that-open.md | B |
| 0.2.492 | 0622b | A door's own settings on the page | `v0.2.491..v0.2.492` | tasks/0622-doors-that-open.md | B |
| 0.2.493 | 0621d | Looks: doors, windows, columns, lamps | `v0.2.492..v0.2.493` | tasks/0621-workshop-looks.md | B |
| 0.2.494 | 0621c | Looks: roofs | `v0.2.493..v0.2.494` | tasks/0621-workshop-looks.md | B |
| 0.2.495 | 0621e | Looks: floors worn where people and trucks go | `v0.2.494..v0.2.495` | tasks/0621-workshop-looks.md | B |
| 0.2.499 | 0622d | Doors: tour, PC check, guide | `v0.2.498..v0.2.499` | tasks/0622-doors-that-open.md | B |
| 0.2.514 | 0621b | Looks: walls | `v0.2.513..v0.2.514` | tasks/0621-workshop-looks.md | B |

Not in this review (other lanes, or out of range): 0402 (0.2.360, before the range), 0536f (units lane: sea / weather
texts in units – read only where it touches the sea panel), 0623 (not built yet), 0621f (running).
Shared checks over all of them (worker W): function list, PC-check lines, tour stops, guide anchors, `fields.json`,
the Client view list, render cost per look vs ≤ 1.3 x, a workshop round a big ship.
