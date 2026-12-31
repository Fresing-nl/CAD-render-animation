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

The comparison uses Blender 5.2.3 and Cycles on a four-core Linux cloud machine. The 19 finishes fill 19 equal rectangles in a 5 × 4 rack. The camera looks straight at it from 30 cm. A border keeps 800 × 288 pixels of a 1600 × 900 frame. Ten samples, two lights, no denoiser. After one warm-up each, four new–old–old–new rounds gave eight timings per version. The median wall times were 2.039 s for 1017l and 2.114 s here (1.037×). CPU time was 7.941 and 8.338 s (1.050×). This measures the materials together, without a truck around them. GPU times depend on the machine.

The 25 accepted node graphs matched 1017l. These were the first passing timings. The revised set is being measured again.
