| action | stress 0552 → today | 25k 0552 → today | 100k 0552 → today |
| --- | --- | --- | --- |
| make the sheet's joints (once) | 1.13 → 1.14 | 2.67 → 2.64 | 10.9 → 12.0 |
| drag a joint: one step (value + scene update) | 0.013 → 0.021 (1.6×) | 0.059 → 0.095 (1.6×) | 0.249 → 0.307 |
| drag a joint: one step drawn (the view redraws each step) | 0.373 → 0.409 | 0.422 → 0.390 | 0.839 → 0.937 |
| Undo after a drag | 0.683 → 0.865 | 1.61 → 1.79 | 6.48 → 10.2 (1.6×) |
| a new rotate joint on the crane boom (create) | 0.553 → 0.698 | 1.30 → 1.26 | 4.92 → 5.93 |
| a new slide joint on the crane boom (create) | 0.536 → 0.768 (1.4×) | 1.20 → 1.28 | 4.96 → 5.65 |
| joint edit: move its axis | 0.025 → 0.049 (2.0×) | 0.063 → 0.069 | 0.252 → 0.330 (1.3×) |
| joint edit: turn <-> slide | 0.522 → 0.696 (1.3×) | 1.22 → 1.18 | 4.80 → 5.83 |
| Build: one joint step (3 s) | 0.823 → 0.824 | 1.66 → 1.62 | 6.56 → 9.20 (1.4×) |
| Build: 30 joint steps (12 s) | 0.747 → 0.818 | 1.60 → 1.63 | 6.90 → 8.47 |
| Stop animation (clear the keys) | 0.651 → 0.707 | 1.48 → 1.37 | 5.72 → 5.88 |
| playing: one frame (frame_set, no draw) | 0.013 → 0.028 (2.2×) | 0.068 → 0.080 | 0.223 → 0.335 (1.5×) |
| playing: one frame drawn | 0.386 → 0.454 | 0.407 → 0.395 | 0.730 → 0.972 (1.3×) |
| click a row in 2 Structure | 0.045 → 0.002 (0.0×) | 0.115 → 0.004 (0.0×) | 0.413 → 0.015 (0.0×) |
| click a part in the 3D view (window back) | 0.442 → 0.382 | 1.42 → 0.998 | 2.80 → 3.00 |
| hover: one mouse move's look (ray + face) | 0.013 → 0.001 (0.1×) | 0.030 → 0.001 (0.0×) | 0.115 → 0.003 (0.0×) |
| click a joint's row (arrow + what it moves shown) | 0.006 → 0.023 (3.8×) | 0.014 → 0.019 (1.4×) | 0.043 → 0.069 (1.6×) |
| 3D-view redraw while the joint is shown | 0.000 → 0.000 | 0.000 → 0.000 | 0.000 → 0.000 |
| Exploded views: open the window | 1.83 → 2.48 (1.4×) | 6.29 → 4.63 | 13.0 → 13.0 |
| Exploded views: Explode whole | 0.501 → 0.263 (0.5×) | 1.54 → 0.690 (0.4×) | 5.12 → 2.17 (0.4×) |
| Exploded views: one drag step of a piece | 0.034 → 0.049 (1.4×) | 0.090 → 0.102 | 0.330 → 0.439 (1.3×) |
| Exploded views: the Shown slider, one step (pieces placed) | 0.069 → 0.081 | 0.160 → 0.157 | 0.558 → 0.648 |
| Exploded views: the Shown slider as the window sets it (stand-in) | 0.006 → 0.007 | 0.002 → 0.004 | 0.009 → 0.013 (1.4×) |
| Add model from project (bring) | 29.3 → 10.8 (0.4×) | 92.2 → 14.1 (0.2×) | 341.1 → 48.2 (0.1×) |
| hand key: I on a joint (built animation) | 0.015 → 0.041 (2.7×) | 0.054 → 0.101 (1.9×) | 0.235 → 0.317 (1.3×) |
| Build again keeping the hand keys (30 steps) | 1.24 → 1.22 | 2.72 → 2.02 | 11.1 → 8.26 |
| Show its keys (joint_keys: the Graph Editor maximised) | 0.074 → 0.144 (1.9×) | 0.167 → 0.238 (1.4×) | 0.748 → 1.12 (1.5×) |
| Build: one joint + one camera orbit | 2.03 → 2.03 | 4.39 → 3.27 | 18.9 → 15.8 |
| camera path: Make curve | 0.685 → 0.696 | 1.41 → 1.55 | 5.66 → 6.25 |
| sea: background Sea + North Sea | 9.48 → 13.1 (1.4×) | 12.6 → 14.5 | 34.2 → 41.4 |
| sea: type Hs (rebuilds the sea) | 3.05 → 0.976 (0.3×) | 4.20 → 1.43 (0.3×) | 14.1 → 2.99 (0.2×) |
| sea: type Tp (rebuilds the sea) | 3.04 → 1.09 (0.4×) | 4.74 → 1.64 (0.3×) | 14.2 → 2.92 (0.2×) |
| playing with a moving sea: one frame (no draw) | 0.014 → 0.032 (2.3×) | 0.056 → 0.074 (1.3×) | 0.236 → 0.345 (1.5×) |
| Settings: open the window (until shown) | 1.41 → 1.75 | 5.50 → 1.75 (0.3×) | 3.16 → 4.28 (1.4×) |
| save (copy, in the window) | 5.12 → 4.75 | 7.04 → 6.63 | 22.8 → 28.5 |
| night queue: add a job (3 jobs) | 0.001 → 0.003 | 0.001 → – | 0.002 → 0.003 |
| night queue: Start later (with 3 jobs) | 0.000 → 0.003 | 0.000 → – | 0.000 → 0.000 |
| night queue: Start now (copy saved + renderer started) | 5.17 → 0.375 (0.1×) | 6.51 → – | 22.8 → – |

| new feature (0669) | stress | 25k | 100k | peak MB (100k) |
| --- | --- | --- | --- | --- |
| make the sheet's joints (once) | 1.22 (d 0.42) | 2.82 (d 0.43) | 14.6 (d 1.20) | 7105 |
| click at pick level PART | 0.082 (d 0.36) | 0.196 (d 0.35) | 0.932 (d 0.70) | 7047 |
| click at pick level SUB | 0.077 (d 0.34) | 0.229 (d 0.33) | 0.788 (d 0.64) | 7047 |
| click at pick level L1 | 0.088 (d 0.36) | 0.224 (d 0.36) | 0.826 (d 0.63) | 7052 |
| click at pick level L2 | 0.081 (d 0.34) | 0.216 (d 0.35) | 0.878 (d 0.72) | 7044 |
| click at pick level L3 | 0.082 (d 0.36) | 0.208 (d 0.36) | 0.861 (d 0.63) | 7040 |
| click at pick level TOP | 0.107 (d 0.46) | 0.330 (d 0.45) | 1.12 (d 0.82) | 7060 |
| Show the whole model (fresing.view_whole) | 0.309 (d 0.75) | 0.644 (d 1.06) | 2.95 (d 2.84) | 7060 |
| guide search: the index made (first search of a session) | 0.271 | 0.288 | 0.187 | 7049 |
| guide search: ten questions | 0.051 | 0.039 | 0.065 | 7049 |
| lead motion: make it (a row per joint) | 0.083 (d 0.88) | 0.192 (d 1.16) | 0.823 (d 3.36) | 7049 |
| lead motion: one slider step (position + scene update) | 0.020 | 0.078 | 0.326 | – |
| lead motion: one slider step drawn | 0.865 (d 0.82) | 1.22 (d 1.11) | 3.94 (d 3.49) | – |
| multi-crane: two cranes + the beam placed, the lift made | 30.7 (d 0.57) | 73.0 (d 1.49) | 348.3 (d 4.42) | 7761 |
| multi-crane: remove one crane | 4.74 (d 0.51) | 11.3 (d 1.48) | 44.5 (d 3.82) | 7659 |
| multi-crane: Propose | 3.03 (d 0.49) | 7.13 (d 1.47) | 22.0 (d 4.19) | 7639 |
| multi-crane: master slider, one step (position + update) | 0.024 | 0.087 | 0.346 | – |
| multi-crane: master slider, one step drawn | 0.442 (d 0.39) | 1.22 (d 1.14) | 3.47 (d 3.17) | – |
| multi-crane: Delete the lift | 1.53 (d 0.47) | 3.40 (d 1.11) | 14.0 (d 3.63) | 7638 |
| sling: the part made a load + the card '2 slings round a part' | 0.731 (d 0.52) | 1.48 (d 1.30) | 6.58 (d 4.19) | 7627 |
| sling: one spot picked by a ray (a click on the part) | 0.112 (d 0.46) | 0.202 (d 0.51) | 1.16 (d 3.90) | 8310 |
| sling: Put on the load | 0.652 (d 1.27) | 0.622 (d 2.05) | 0.977 (d 10.73) | 8315 |
| screens: a monitor + a 2x2 video wall added, video set | 3.34 (d 0.93) | 4.64 (d 1.23) | 17.7 (d 3.62) | 8561 |
| screens: playing, one frame (frame_set, no draw) | 0.031 | 0.131 | 0.529 | – |
| screens: playing, one frame drawn | 0.844 | 0.492 | 3.33 | – |
| workshop: Make (Simple page, round the model) | 2.82 (d 0.90) | 5.54 (d 1.37) | 17.4 (d 3.57) | 8541 |
| workshop: move a corner (rebuild what it touches) | 0.794 (d 0.92) | 2.01 (d 1.21) | 6.36 (d 3.54) | 8545 |
| workshop: change the eaves (room setting) | 0.244 (d 0.92) | 0.878 (d 1.36) | 1.79 (d 3.47) | 8532 |
| workshop: Rebuild all | 0.255 (d 0.84) | 0.699 (d 1.33) | 1.74 (d 3.43) | 8536 |
| workshop: detail FULL | 0.222 (d 0.77) | 0.795 (d 1.24) | 1.76 (d 3.47) | 8532 |
| workshop: detail SHELL | 0.885 (d 0.88) | 2.55 (d 1.11) | 8.56 (d 3.45) | 8550 |
| workshop: Place the machine (in the room's middle) | 0.001 (d 0.88) | 0.002 (d 1.34) | 0.010 (d 3.96) | 8512 |
| terrain: make (round the model, 0.5 m) | 1.21 (d 0.89) | 2.88 (d 1.43) | 9.74 (d 3.79) | 8576 |
| terrain: a ground layer's kind changed | 0.000 (d 0.77) | 0.000 (d 1.29) | 0.000 (d 3.65) | 8604 |
| terrain: paint stroke, one mouse point | 0.105 | 0.287 | 0.942 | – |
| terrain: raise stroke, one mouse point | 0.110 | 0.269 | 0.946 | – |
| terrain: the window drawn with terrain + workshop | 0.000 (d 0.91) | 0.000 (d 1.25) | 0.000 (d 2.77) | 8590 |
| screens: playing, one frame, the screens hidden | – | 0.130 | – | – |
