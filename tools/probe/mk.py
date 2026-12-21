import os, sys
sys.path.insert(0,os.getcwd())
os.environ["FRESING_WORKSPACE_START"]="All functions"
import bpy, addon_utils
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True)
import fresing_render; fresing_render.register()
from fresing_render.blender import web3d, web3d_env, world
bpy.ops.fresing.import_step(filepath="tests/data/test_crane_a.step" if os.path.exists("tests/data/test_crane_a.step") else "fresing_render/data/test_crane_a.step", quality="draft")
scene=bpy.context.scene; s=scene.fresing
s.background="DECK"; s.sea_state="ROUGH"; s.vessel.enabled=True; world.apply(scene,s)
w=s.web3d; w.env_mode="PROJECT"; web3d_env.fill_from_project(scene)
w.env_clouds="SOME"; w.env_haze=w.env_rain=w.env_shadows=True
out=web3d.export(scene,"/tmp/page.glb",size=512,surroundings=web3d_env.choice(scene),light="LIVE")
print(out["html"])
