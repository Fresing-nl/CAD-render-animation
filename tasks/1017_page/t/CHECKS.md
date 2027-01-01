# 1017t · Close-up checks

**Meant to reach** — Keep the surfaces clear in a close shot, including while moving the camera.

**Reached** — The reviewer identified all six revised woods and picked two fabrics as possible photos.

**Not part of it** — These are lit samples. A wooden sample at 10 cm still looks rendered to the reviewer.

**Next** — The lead will compare these pictures with the references and check the cab parts when they use them.

## Blind review

Two fresh reviewers got lettered pictures with the material names removed. Each pair showed the new surface at 30 and 10 cm. They saw neither the comparison page nor a reference picture. There were no real photographs hidden in the set.

In the first round, oak, cherry and maple were identified. The reviewer took the ash for pine and confused both darker woods. The grip and velour could pass for photos. I changed the slope, colour variation, growth boundaries and open grain. I also varied the brushed patches and the orientation of the tufts.

| Second set | A | B | C | D | E | F |
|---|---|---|---|---|---|---|
| First impression | Maple or birch | Golden oak | Ebony | Ash | Walnut | Cherry or red cedar |
| Pick from six names | Maple | Oak | Ebony | Ash | Walnut | Cherry |
| Actual | Maple | Oak | Ebony | Ash | Walnut | Cherry |

The second reviewer picked G (microfibre) and I (velour) as possible photographs. The close wood still gave itself away through interrupted arches in oak and ash, dark streaks in cherry and a similar crown shape across some species. The highlight on the rounded edge has some sample noise. After a further change to the orientation of individual tufts, the same reviewer saw no grid in H (felt), J (cut pile) or L (plush). Short parallel marks remain, most visible on plush at 10 cm.

## Render time

The comparison uses Blender 5.2.3 and Cycles on a four-core Linux cloud machine (AMD EPYC 9V74). All 19 finishes occupy equal areas in a 5 × 4 rack with one empty slot. The camera looks straight at it from 30 cm. A border keeps 800 × 288 pixels of a 1600 × 900 frame. Ten samples, two lights, no denoiser. After one warm-up each, four new–old–old–new rounds gave eight timings per version. This times rendering and saving the frame, including scene updates. Building the node trees happens before timing starts.

| Median seconds | 1017l | 1017t | Ratio |
|---|---:|---:|---:|
| Wall clock | 2.304 | 2.634 | 1.143× |
| Total CPU | 8.850 | 9.892 | 1.118× |

Part of the first measurement overlapped the gallery check. I repeated the same sequence after the other local jobs stopped. The isolated wall times were **1.979 s and 2.000 s (1.011×)**. CPU times were 7.815 and 7.869 s (1.007×).

An early version missed the limit. The current version computes bump from the fine grain and varies its strength with the pores. Cycles no longer has to differentiate the entire log to find the height. The benchmark measures all 19 together. A single finish, an assembled truck and a GPU can give different ratios.

## Camera check

The paired pictures on the page use a 54 mm lens, a 36 mm sensor and a curved sample with a 9 mm radius. The 10 mm bar on the flat part spans 80 pixels at 30 cm and 240 at 10 cm. The pictures are crops at native resolution. The rig uses the developed length over the return. Supply an unrolled cut on a real piece for this continuity. The default box projection changes axes at a return.

For the motion check I used orthographic projection so a sideways move of 1 mm is an exact translation, even on a sloping plane. The field width is 200 mm at 30 cm and 66.67 mm at 10 cm for 1600. For 3840 it is 192 and 64 mm. Each frame keeps the central 800 × 288 pixels at the native sampling rate. Every pair contains all 19 finishes. Eight Cycles samples, no denoising. The angles are from straight on. The 70° view also covers 20° above the surface.

After shifting the second frame back and trimming the boundaries, I compared the overlapping pixels per finish. **Mean** is the mean absolute difference per RGB channel out of 255 across the set. **Worst** is the largest of the 19 mean differences. **Tint** is the largest change of any sample’s mean red, green or blue value. These include rendering noise.

| Range | Frame width | Angle | Shift in pixels | Mean | Worst | Tint |
|---|---:|---:|---:|---:|---:|---:|
| 30 cm | 1600 | 0° | 8 | 1.826 | 4.073 | 0.050 |
| 30 cm | 1600 | 20° | 8 | 2.098 | 4.320 | 0.067 |
| 30 cm | 1600 | 70° | 8 | 0.998 | 1.626 | 0.032 |
| 30 cm | 3840 | 0° | 20 | 1.382 | 2.548 | 0.073 |
| 30 cm | 3840 | 20° | 20 | 1.946 | 3.171 | 0.060 |
| 30 cm | 3840 | 70° | 20 | 1.336 | 2.365 | 0.065 |
| 10 cm | 1600 | 0° | 24 | 1.282 | 2.223 | 0.066 |
| 10 cm | 1600 | 20° | 24 | 1.897 | 3.177 | 0.078 |
| 10 cm | 1600 | 70° | 24 | 1.333 | 2.300 | 0.059 |
| 10 cm | 3840 | 0° | 60 | 0.983 | 1.294 | 0.033 |
| 10 cm | 3840 | 20° | 60 | 1.769 | 2.803 | 0.044 |
| 10 cm | 3840 | 70° | 60 | 1.090 | 1.636 | 0.034 |

The largest shift of a sample’s mean colour was 0.078/255. I saw no jumping pattern in the registered pairs. These steps test for swimming grain and sudden changes of brightness. They cannot rule out every kind of flicker on a long move or a different lens. The fine detail softens first when the surface turns away. Use the actual pixel footprint for a preview. Without one the shader estimates it for a 50 mm lens at 1800 pixels.

At **3 m**, the clean dye returns to the 1017l area averages. The emitted colour test checks all 19 independently of lighting. In the lit rack, comparing old to new, the largest difference in a sample’s mean colour channel was 2.55/255 at 1600 and 4.13/255 at 3840. Averaging the dye does not reproduce every highlight. For the other 25, the old and new node types, selected properties, inputs and links matched.

## Repeat the checks

From the repository root, with Blender 5.2.3 as a Python module, Pillow and NumPy installed, use an empty folder in place of WORK. The original source comes from the 1017l commit 71b8e7fe8 in local Git history.

```sh
python tasks/1017_page/t/render.py WORK before
python tasks/1017_page/t/render.py WORK after
python tasks/1017_page/t/checks.py WORK --bench
python tasks/1017_page/t/checks.py WORK
```

The last command prints the mean, worst, minimum brightness standard deviation and tint, in that order. The first two cases compare 3 m views of the original and revised versions. The following twelve compare the new version before and after the camera move.
