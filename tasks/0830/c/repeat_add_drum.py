"""Task 0830c: how the whole winch drum turns with a hand-drawn hoist wire (A: a rotate joint on drum + wire first;
B: Add drum afterwards). cd <the tag's worktree>; ~/venv/bin/python <this> <Workboat.step> <out folder>"""
src=open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'control.py')).read().split("Y = 3700.0")[0]
src=src.replace('print(bpy.ops.fresing.import_step','0 and print(bpy.ops.fresing.import_step')
exec(src)
import math,os,traceback
Y=3700.
def ang(t):
    bpy.context.view_layer.update(); bpy.context.view_layer.update()
    print("ANG",t,[(o.name,round(math.degrees(o.matrix_world.to_euler().y),1),o.parent.name) for o in sc.objects if o.name.startswith(("WINCH DRUM","WIRE ON DRUM"))],"spools",[s.name for s in sc.fresing.spools],"cables",[(c.name,c.problem) for c in sc.fresing.cables])
idn=[k for k in dir(bpy.ops.fresing) if "spool" in k]; print("OPS",idn)
def load(v):
    j=next(j for j in sc.fresing.joints if j.name=="Load"); joints.set_value(j,v)
def shown(): 
    dg=bpy.context.evaluated_depsgraph_get(); return [(o.name,len(o.evaluated_get(dg).data.vertices)) for o in sc.objects if o.name.startswith("WIRE ON DRUM")]
def fresh():
    global sc
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True); sc=bpy.context.scene; bpy.ops.fresing.import_step(filepath=sys.argv[1], quality="draft")
def route(ray,wind=True):
    g=[cast(*ray),cast((6500.,Y,2700.),(0,0,1)),cast((3500.,Y,7150.),(0,0,-1))]; e=drawn.spot(*cast((3250.,Y,5000.),(0,0,-1)))
    it,notes=paths.draw_cable(sc,drawn.spot(*g[0]),[(x[0],np.array(x[2]),False) for x in g[1:]],e,name="H",look="ROPE",diameter=.02,wind=wind); print("NOTES",notes)
    pump=next(o for o in sc.objects if o.name.startswith("PUMP UNIT")); joints.create(sc,"SLIDE",[pump],Vector((3.25,3.7,3.4)),Vector((0,0,1)),name="Load")
    paths.set_keep_tight(sc,paths.find(sc,"H"),True)
def flange():
    d=next(o for o in sc.objects if o.name.startswith("WINCH DRUM")); b=[1000*(d.matrix_world@Vector(k)) for k in d.bound_box]
    c=[sum(v[i] for v in b)/8 for i in range(3)]
    r=cast((c[0]-190,c[1]-2000,c[2]+190),(0,1,0)); return r,joints.axis_from_hit(r[0],*r[1:4])
print("===== A joint on both parts first, then the route")
fresh(); ps=[o for o in sc.objects if o.name.startswith(("WINCH DRUM","WIRE ON DRUM"))]
joints.create(sc,"ROTATE",ps,Vector((12.5,3.7,3.2)),Vector((0,1,0)),name="Winch")
route(((12500.,Y,4000.),(0,0,-1))); load(1.5); ang("lift 1.5"); load(0.)
print("===== B route, then Add drum: is the CAD wire still drawn?")
fresh(); route(((12500.,Y,4000.),(0,0,-1))); print("ANG wire pts",shown()); r,ax=flange()
print("OPERATOR",bpy.ops.fresing.spool_add("EXEC_DEFAULT",kind="DRUM",part=r[0].name,has_axis=True,axis_o=ax[0],axis_d=ax[1])); print("ANG wire pts",shown()); load(1.5); ang("1.5")
