import sys, os
sys.path.insert(0, os.path.abspath("../../0589/proto"))
sys.path.insert(0, os.path.abspath("../../.."))
import bpy
from plc_client_bpy import set_up_model
sc, ob = set_up_model(bpy)
for j in sc.fresing.joints:
    print("JOINT", j.name, j.kind, "frame", j.frame.name, "parent", j.frame.parent.name if j.frame.parent else None,
          "motion", j.motion.name, "mparent", j.motion.parent.name if j.motion.parent else None,
          "members", [m.ob.name if hasattr(m,'ob') else m for m in j.members][:3])
    print("  frame mw", [round(x,3) for x in j.frame.matrix_world.col[3]], "z", [round(x,3) for x in j.frame.matrix_world.col[2]])
def walk(o, d=0):
    print("  "*d + o.name, o.type, o.get("fr_uid"), [c.name for c in o.children][:0])
    for c in o.children: 
        if d < 6: walk(c, d+1)
for o in sc.objects:
    if o.parent is None: walk(o)
