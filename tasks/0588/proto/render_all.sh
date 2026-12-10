#!/bin/bash
# renders the last frames of the runs into tasks/0588/img (2560 px), one at a time
B=~/blender-5.2.3/blender-5.2.3-linux-x64/blender
r() { $B -b --factory-startup --python render.py -- "$@" > /dev/null 2>&1; echo "done $3"; }
r out_driven_sharp_2t.npz 0.002 ../img/a_own_xpbd_sharp_edge.png
r out_blender_driven_sharp_2t.npz 0.002 ../img/e_blender_cloth_sharp_edge.png
r out_driven_round_2t.npz 0.015 ../img/b_own_xpbd_round_edge.png
r out_driven_sharp_2t_slant30.npz 0.002 ../img/c_own_xpbd_slant30.png
r out_vbd_driven_sharp_2t.npz 0.0 ../img/d_newton_vbd_sharp_edge.png
r out_driven_sharp_2t_cell2.5.npz 0.002 ../img/f_own_xpbd_sharp_edge_2.5mm.png
r out_driven_sharp_2t_slant30.npz 0.002 ../img/g_own_xpbd_slant30_wide.png wide
