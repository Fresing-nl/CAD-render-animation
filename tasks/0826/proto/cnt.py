import bpy, sys, importlib, kit, time
for m in ('van','truck'):
    mod=importlib.import_module(m)
    for near in (True,False):
        t=time.time(); p,S=mod.build(near); by={}
        for q in p: by[q.name]=by.get(q.name,0)+len(q.T)
        print(m,near,kit.triangles(p),round(time.time()-t,1),sorted(by.items(),key=lambda x:-x[1])[:26])
