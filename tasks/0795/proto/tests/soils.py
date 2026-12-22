import sys,os; sys.path.insert(0,'rel'); import bpy, soil_live as SL, demo_scene as D
kind=sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
d=D.set_up(sc,"trencher",kind,use_app=False,frames=170,speed=0.75); D.key_plain(sc,d); sc.frame_set(1)
lv=SL.start(sc,d['tools'],kind=kind,base=D.hills,press=d['press'],rect=(-12,-12,17,12),material=SL.sand_material(kind)); lv.read_path(sc); D.light(sc); x=d['length']*.6
D.camera(sc,(x-1.0,-0.1,0.0),(x-4.0,-2.2,1.9),40); r=sc.render; r.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.use_denoising=True; sc.cycles.max_bounces=4; r.resolution_x,r.resolution_y=640,360; r.image_settings.file_format='JPEG'; r.image_settings.quality=88; r.threads_mode='FIXED'; r.threads=2
sc.frame_set(135); r.filepath=os.getcwd()+'/page/soil-'+kind.lower().replace(' ','-')+'.jpg'; bpy.ops.render.render(write_still=True)
