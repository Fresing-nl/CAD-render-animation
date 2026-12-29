# 0997c · Joints, drag chains, hoses and cables · 29 Dec 2026

**Follow-up needed.** At 25,000 parts even a one-second Build with ten joints took 3.93 s. Playing it took 111 ms per sampled frame against 40 ms for 25 fps.

eafc50d44, Linux, AMD EPYC 9V74, four CPUs allowed, 16 GiB. Blender 5.2.3 bpy, Fresing registered, 0997a cube files. Five-run medians in ms. Add independent Z rotations in joints._batch, one cube per joint. One simultaneous linear one-radian step per joint over one second at 25 fps. Time five 0.05 rad increments of the first joint with view_layer.update, one animation.bake and four repeat Builds, then frame_set at 2, 7, 12, 17 and 22. Check the last joint moves. Clear keys between counts.

| Motion · ms | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| 10 drag | – | – | 116.1 | – |
| 10 play | – | – | 110.6 | – |
| 10 build | – | – | 3,928.8 | – |
| 100 drag | – | – | 196.6 | – |
