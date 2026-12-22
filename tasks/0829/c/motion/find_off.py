"""Find joints: the same mill, its model moved 30 m (2 Structure > Place): fixed way covers join the Y joint; the slider-crank turned."""
from common import *
def moving(sc, name): 
    return next({o.get(build.PROP_NAME)+"/"+o.name for o in auto_joints._objects(auto_joints._S["finding"].get(r.id).moving)} for r in auto_joints.rows() if r.name == name)
sc = fresh("test_mill.step"); root = build.model_roots(sc)[0]
base = None
for x in (0, 2, 5, 10, 20, 30, 50):
    root.location = (x, x*0.66, 0); up(); auto_joints.look(sc); m = moving(sc, "Y.ASM"); base = base or m
    row = next(r for r in auto_joints.rows() if r.name == "Y.ASM")
    print(x, "m: Y moves", len(m), "extra", sorted(m-base), "missing", sorted(base-m), "ticked", row.ticked, "doubt:", row.doubts)
sc = fresh("test_linkage_a.step"); root = build.model_roots(sc)[0]
for a in (0, 1, 10, 33, 90, 120):
    root.matrix_basis = Matrix.Rotation(math.radians(a), 4, "Z"); up(); auto_joints.look(sc)
    print("linkage turned", a, "deg:", len(auto_joints.rows()), [f"{r.id} {r.kind} {r.name} {r.count}" for r in auto_joints.rows()])
