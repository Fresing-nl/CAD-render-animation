cd /home/user/w
R=scripts/run_app.sh
$R u_tag tag_normal.blend b1_base.json orbitpy
$R u_tag tag_normal.blend b1_base2.json orbitpy
$R u_tag v_boxes.blend b1_boxes.json orbitpy
$R u_tag v_rigid_joined.blend b1_joined.json orbitpy
$R u_tag v_fasteners_off.blend b1_fastoff.json orbitpy
$R u_tag v_fasteners_gn.blend b1_fastgn.json orbitpy
$R u_tag v_repeated_gn.blend b1_repgn.json orbitpy
$R u_tag v_lod25.blend b1_lod25.json orbitpy
$R u_tag tag_normal.blend b1_outline0.json orbitpy outline=0
$R u_tag tag_normal.blend b1_overlays0.json orbitpy overlays=0
$R u_tag tag_normal.blend b1_halfeye.json orbitpy half_eye=1
$R u_tag tag_normal.blend b1_halfoff.json orbitpy half_off=1
$R u_tag tag_normal.blend b1_bounds.json orbitpy bounds=1
$R u_tag tag_normal.blend b1_sb50.json orbitpy small_bounds=50
$R u_tag tag_normal.blend b1_so50.json orbitpy small_off=50
echo BATCH1DONE > b1_done
