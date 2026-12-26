import drive, time
def go(extra_env=None):
    drive.stop(); time.sleep(1.5)
    assert drive.start(simulate=False, extra_env=extra_env)
    drive.crane()
    print(drive.bl(open(drive.S + "/proto/p4.py").read()))
    print(drive.bl("""
sc=bpy.context.scene; s=sc.fresing
J=mod('blender.joints'); S=mod('blender.states'); A=mod('blender.animation')
boom=s.joints['Boom']; tro=s.joints['Trolley']
for name,(bv,tv) in {"Home":(0,0),"Lifted":(0.5,0.0),"Reached":(0.5,0.25),"Low reach":(0.15,0.25)}.items():
    J.set_value(boom,bv); J.set_value(tro,tv); bpy.context.view_layer.update(); S.save_pose(sc,name)
J.set_value(boom,0); J.set_value(tro,0)
with override():
    bpy.ops.fresing.anim_add()
a=A.active(sc); a.name="Key states"
win=bpy.context.window_manager.windows[0]
result=[(ar.type, ar.x, ar.y, ar.width, ar.height, [(r.type,r.x,r.y,r.width,r.height) for r in ar.regions if r.width>1]) for ar in win.screen.areas]
"""))
if __name__ == "__main__":
    go()
