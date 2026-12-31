# 1017t · Close-up checks

The comparison uses Blender 5.2.3 and Cycles on a four-core Linux cloud machine. The 19 finishes fill 19 equal rectangles in a 5 × 4 rack. The camera looks straight at it from 30 cm. A border keeps 800 × 288 pixels of a 1600 × 900 frame. Ten samples, two lights, no denoiser. After one warm-up each, four new–old–old–new rounds gave eight timings per version. The median wall times were 2.039 s for 1017l and 2.114 s here (1.037×). CPU time was 7.941 and 8.338 s (1.050×). This measures the materials together, without a truck around them. GPU times depend on the machine.

The 25 accepted node graphs matched 1017l. Camera movement and the blind check are in progress.
