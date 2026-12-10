import drive, time, subprocess, json
S=drive.S
GRIP={"Home":800,"Lifted":821,"Reached":842,"Low reach":863,"Iso front-right":906,"3/4 hero, high":927}
def view(end=300):
    return drive.bl(f"""
sc=bpy.context.scene; sc.frame_end={end}
win=bpy.context.window_manager.windows[0]
ar=next(a for a in win.screen.areas if a.type=='DOPESHEET_EDITOR'); reg=next(r for r in ar.regions if r.type=='WINDOW')
with bpy.context.temp_override(window=win,screen=win.screen,area=ar,region=reg):
    try: bpy.ops.action.view_all()
    except Exception as e: print(e)
result='ok'
""")
def xy(sec):
    r=drive.bl(f"""
sc=bpy.context.scene
win=bpy.context.window_manager.windows[0]
ar=next(a for a in win.screen.areas if a.type=='DOPESHEET_EDITOR'); reg=next(r for r in ar.regions if r.type=='WINDOW')
x=reg.view2d.view_to_region({sec}*sc.render.fps+sc.frame_start,0,clip=False)[0]
result=(reg.x+x, win.height-(reg.y+reg.height//2), reg.y, reg.height)
""")
    return eval(r)
def drag(name, sec, hold=None, shift=False):
    x,y,_,_=xy(sec); gy=GRIP[name]
    drive.move(28,gy); time.sleep(0.25)
    drive.press(); time.sleep(0.25)
    drive.glide(28,gy,400,1000,n=10); drive.glide(400,1000,x,y,n=20); time.sleep(0.3)
    if hold: hold()
    drive.release(); time.sleep(0.6)
    drive.move(1200,600); time.sleep(0.3)
def state():
    return drive.bl("""
P=sys.modules['proto0601']; K=sys.modules['keystates0601']
sc=bpy.context.scene; A=mod('blender.animation'); a=A.active(sc)
result=(P.ST['dropped'][-3:], K.table(a), [m.bl_idname for m in bpy.context.window_manager.windows[0].modal_operators])
""")
