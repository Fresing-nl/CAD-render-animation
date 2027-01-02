# 1050c · People close by

[Owner review and both films](REVIEW.md) · [Progress](PROGRESS.md) · [References and estimated dimensions](REF.md)

## Scope and hand-off

Built on `task/1050c-people` from `origin/lead/join-c` at a77a7f9c6. Main was 0.2.758 at the start. Rechecked main at 3c63a3075, still 0.2.758, with no overlapping changes to the code or field inventory. The start branch lacked the 1050c task row. I left the shared task board and main alone. Every push carries `[skip ci]`. No full run, queue or merge. Awaiting the owner's eye and then the lead.

The brief specified GPT-6.3 Astra · High. The runtime identifies itself as Codex in the GPT-6 family and does not expose a more precise model or effort setting to me. High is appropriate here because the surface of a glove or trouser leg can be in the wrong place while all joint checks pass.

## What changed

* The two workers came first. All geometry is original, drawn in code after studying the references. No third-party body, scan, textures, motion capture or likeness. Two US Navy photographs appear with credits in the references and notices.
* Twenty looks combine body and head proportions, age, skin and hair. Three heights and eight outfits work in both People and Props for scale. Look numbers 0–3 remain valid. Existing enum entries retain their order. The new outfits and static seats are appended. No new panel, window or saved setting.
* The 0157 skeleton and its six hand keys stay in service. The face, hands and boots have explicit binding points. Folds, tapes and seams follow the garment. The jacket and trouser legs replace the surfaces under them. There is no full skin inside the clothes. The middle level keeps the opening and closing grip and the pointing finger. Faraway hands have a silhouette only.
* A new person's mesh contains all three levels. Auto changes after 7 m and after the existing far distance (default 30 m). Old two-level data and other props retain the old group. Still figures with identical settings can share one mesh. A settings change or rig rebuild gives the changed figure its own geometry. Use the person settings to change a copy. Editing a shared mesh directly in Blender changes all its users.
* Bus and metro passengers and bus and truck drivers are poses under Props for scale. Turn the person to face forward and place at the seat origin as described in the guide. The poses use the standard unadjusted seats, with the regular bus passenger cushion raised 45 mm. A raised deck, changed steering column or seat adjustment needs a placement check. This does not populate vehicles, change an existing train crowd, add an animated sit-down step or automatically link a driver to steering.

## Two independent comparisons

The read-only agent `eyes` did both comparisons against the photographs and drawings. It made no files or code. First came peg-like thumbs, the jaw and neck, stiff clothing and blocky toes. I changed the thumb joints, jaw and collar, shoulder tape, sleeve gathers, toe and laces. On the second look the biggest loss was at ten metres. I restored brows, eyes, mouth, thumb, index finger, placket and pocket flaps there. I also brought the jacket hem down over the hips, toned down the dark shirt seam and added a floor to the seat check. The heads are still stylised, hair shapes repeat and the bus driver leans towards the wheel.

## What the pictures check

The two standing figures are 1.65 and 1.85 m tall. The Cycles camera was at y = −2 and −10 m with the pair centred on y = 0. The 32 and 166 mm lenses give similar framing. The evaluated modifiers reported Detailed and Normal respectively. The group uses detailed figures in two rows so the faces stay visible.

The two silent MP4s are motion studies, 720 × 480 at 15 fps. A CPU preview rasteriser drew the app's posed geometry with simple colours. The walk uses the 0157 walk and operate plan with an original sample button panel. The steering study uses the app's truck seat and wheel, with a matching turn of up to 0.29 rad supplied to the seated pose. Both use the rig arrays, hand keys and skin weights. These are geometry checks, not exported customer projects. I decoded the files and inspected sampled frames.

For seat contact I projected the underside of the rigged trouser mesh over triangles of the actual cushions. The sample strip was 43 mm each side of the left thigh centre line at y = 85 mm in vehicle coordinates. The table gives the smallest vertical gap in millimetres. Minus means the cloth went into the cushion. This checks contact in that strip, not every possible collision.

| Seat | 1.65 m | 1.75 m | 1.85 m |
| --- | ---: | ---: | ---: |
| Bus passenger | −1.0 | −2.5 | −4.0 |
| Metro passenger | −5.0 | −5.5 | −6.3 |
| Bus driver | −2.0 | −3.8 | −5.5 |
| Truck driver | −6.0 | −2.7 | +0.3 |

The short passenger initially cut through the cushion with flat feet. The seated solve now allows heels to lift. The bus driver leans 16° to reach the rim. Passenger palms rest above the thighs and both driver palm targets lie on the standard wheel circles, within 1 mm in the neutral pose. I did not check every possible frame, grip, seat adjustment or outfit against every other object.

## Cost and checks

Linux cloud CPU, Intel Xeon Platinum 8573C with a four-core quota, Python 3.13, bpy 5.2.3, Cycles CPU. For the woman in Workshop clothes, helmet and gloves I counted triangles in the mesh builder.

| Level | a77a7f9c6 | 1050c |
| --- | ---: | ---: |
| Near | 6,380 | 19,696 |
| Middle | — | 5,044 |
| Far | 2,040 | 848 |

[Repeat the street measurement](bench.py) from each checkout in a fresh bpy process. The scene uses 25 × 20 stationary figures at 0.85 × 1.10 m spacing, four looks alternating between Workshop and Offshore, camera 34 m from the front row, Auto, all evaluated at Light. Timed mesh creation, linking, modifiers and the first update, then the mean of twelve camera updates, then one 640 × 360 two-sample denoised frame including JPEG output. Peak is process RSS through the render including Blender. I ran the old and new scenes consecutively with other tests and renders stopped.

| 500 figures | a77a7f9c6 | 1050c |
| --- | ---: | ---: |
| Build | 33.34 s | 2.26 s |
| Camera update | 83.94 ms | 54.05 ms |
| Render | 5.02 s | 3.94 s |
| Peak RSS | 1,249,132 KiB | 913,896 KiB |

![Old crowd](benchBefore.jpg) ![New crowd](benchAfter.jpg)

The same number of distant figures uses 424,000 triangles, down from 1,020,000. These are single runs on a shared cloud host. Early development runs with competing work had slower camera updates and renders on the new version. The final comparison uses the simpler far boots and a single face comparison. Mesh sharing explains much of the build and memory win. This gives no guarantee for 500 independent animated rigs, 500 unique meshes or a close view of an entire crowd.

## Motion and regression checks

The independent tool-change test caught the wider cuff at the sample mill's sliding door and the glove against a tool cradle. Increasing the general hand offset spoiled the grip test, so I kept the original grip. The operator now approaches the handle more squarely and the path taking the new tool out of its cradle passes 25 mm higher at the intermediate point. At close detail I checked the previously affected frames separately. Door contact was limited to the hand on the handle and the raised glove cleared the supports.

![Sample mill, frames 233 and 335](mill.jpg)

* 253 passed in 161.99 s across `test_people_close.py`, `test_props_scale.py`, `test_people.py`, `test_people_independent.py` and `test_people_blender_independent.py`. Includes the six original standing and kneeling poses, seat contacts at three heights, the distance switches, shared-mesh separation, all six finger keys, motion, carrying, preview and baked playback.
* `tools/compat_fields.py --record` recorded the appended clothes for people and CNC operators and the four seated poses for people. The check then returned OK with no guesses. The guide built successfully (38.6 MB). No new guide sections or search rows.
* After the two changes to the operator's path, 110 passed in 289.25 s across all four `test_tc_person*.py` files, including the independent hand, collision, operator-height and save/reopen checks. No change to those tests. Across the two runs 363 tests passed. Blender reported deprecation warnings. The local tests used bpy on Linux. No Windows, GPU or full GitHub run before approval.
