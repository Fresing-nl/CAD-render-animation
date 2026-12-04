"""Study 0503 – copy a driver run's pictures to tasks/0503_page/img (2560 px screens as JPG, window and 100 % crops as PNG).

    python3 collect.py <run folder>
"""
import os
import shutil
import subprocess
import sys

RUN = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "0503_page", "img")
WANT = ["a_4leg_master_link", "b_hoist_2legs_tall", "c_0478b_set", "c_0478b_set_compact_look",
        "c_0478b_set_tall_look", "c_0478b_set_wide_look", "c_0478b_set_blender_icons", "b_hoist_2legs_tall_look", "s_spreader_on_2legs",
        "u_spreader_under_spreader", "g_group_node", "h_tandem", "d0_before_drop", "d1_shift_a_search",
        "d2_drop_in_progress", "d3_after_snap", "e_in_between_1_drop_in_progress", "e_in_between_2_after",
        "f_refused_1_drop_in_progress", "f_refused_2_after", "m1_refused_move_1_mid_drag", "m1_refused_move_2_after",
        "m2_move_branch_1_mid_drag", "m2_move_branch_2_after", "j_gear_strip_after_add", "x1_after_delete_in_chain",
        "k_client_view", "l_own_item_in_a_set", "t_41_nodes", "t_190_nodes", "t_190_compact_look"]
WIDE = {"a_4leg_master_link", "b_hoist_2legs_tall", "c_0478b_set", "c_0478b_set_compact_look", "d2_drop_in_progress",
        "d3_after_snap", "e_in_between_1_drop_in_progress", "e_in_between_2_after", "f_refused_1_drop_in_progress",
        "f_refused_2_after", "g_group_node", "h_tandem"}
os.makedirs(OUT, exist_ok=True)
src = os.path.join(RUN, "img")
for w in WANT:
    s = os.path.join(src, w + "_screen.png")
    if os.path.exists(s) and w in WIDE:
        subprocess.run(["convert", s, "-quality", "84", os.path.join(OUT, w + "_2560.jpg")], check=True)
    for part in ("_100",):
        p = os.path.join(src, w + part + ".png")
        if os.path.exists(p):
            subprocess.run(["convert", p, "-strip", "-define", "png:compression-level=9",
                            os.path.join(OUT, w + part + ".png")], check=True)
for f in os.listdir(src):
    if f.startswith("i_pictures_"):
        shutil.copy(os.path.join(src, f), os.path.join(OUT, f))
print(len(os.listdir(OUT)), "files,", sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) // 1024, "kB")
