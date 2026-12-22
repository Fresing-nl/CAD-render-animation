# hyclip.py <first> <last> <out> <samples>: the Live + grains run (hyb_final.pkl) in Cycles
import sys,os,time; sys.path.insert(0,'rel'); import bpy,numpy as np,pickle, soil_live as SL, demo_scene as D, tools_shapes as TS, soil
a,b,out,sam=sys.argv[1:5]; a,b,sam=int(a),int(b),int(sam); os.makedirs(out,exist_ok=True)
fr=pickle.load(open('hyb_final.pkl','rb')); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
D.light(sc); mat=SL.sand_material("Dry sand"); v,t=TS.plough(); m=bpy.data.meshes.new('P'); m.from_pydata(v.tolist(),[],t.tolist()); P=bpy.data.objects.new('PLOUGH',m); sc.collection.objects.link(P)
pm=bpy.data.materials.new('Steel'); pm.use_nodes=True; q=pm.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value=(.75,.32,.04,1); q.inputs['Roughness'].default_value=.45; q.inputs['Metallic'].default_value=.2; m.materials.append(pm)
I0,J0,I1,J1=-240,-200,400,200; c=.025; nx,ny=I1-I0,J1-J0
f=soil.Field(D.hills,soil='Dry sand')
x=(I0+np.arange(nx)+.5)*c; y=(J0+np.arange(ny)+.5)*c; X,Y=np.meshgrid(x,y)
g=bpy.data.meshes.new('G'); idx=np.arange(nx*ny).reshape(ny,nx); F=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
g.vertices.add(nx*ny); g.loops.add(F.size); g.polygons.add(len(F)); g.loops.foreach_set('vertex_index',F.ravel().astype(np.int32)); g.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32)); g.update(calc_edges=True); g.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
la=g.attributes.new('fr_loose','FLOAT','POINT'); g.materials.append(mat); G=bpy.data.objects.new('GROUND',g); sc.collection.objects.link(G)
p=(1+5**.5)/2; IV=np.array([(-1,p,0),(1,p,0),(-1,-p,0),(1,-p,0),(0,-1,p),(0,1,p),(0,-1,-p),(0,1,-p),(p,0,-1),(p,0,1),(-p,0,-1),(-p,0,1)],float)/1.9
IF=np.array([(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)])
K=10; rng=np.random.default_rng(3); off=rng.normal(size=(4096,K,3))*.021; size=0.75*(.003+.012*rng.random((4096,K))**4); shape=IV[None]*(1+.45*rng.normal(size=(64,12,1)))
soil_smooth=lambda q: sum(np.roll(q,(a_,b_),(0,1)) for a_ in range(-6,7,2) for b_ in range(-6,7,2))/49
gm=None; f.tiles={}; H0=f.read(I0,J0,I1,J1)[0].copy()
D.camera(sc,(2.35,-.1,.05),(-.6,-3.3,1.9),40)
r=sc.render; r.engine='CYCLES'; sc.cycles.samples=sam; sc.cycles.use_denoising=True; sc.cycles.device='CPU'; sc.cycles.max_bounces=4; r.resolution_x,r.resolution_y=960,540; r.image_settings.file_format='PNG'; r.threads_mode='FIXED'; r.threads=int(os.environ.get('THR','2'))
for k,pl,Q,V,tiles in fr:
    if k<a or k>b: continue
    pth=out+'/%04d.png'%k
    if os.path.exists(pth): continue
    f.tiles=tiles; H,L=f.read(I0,J0,I1,J1)[:2]; e_=np.clip((np.abs(Y)-.95)/.8,0,1); H=H0+(H-H0)*(1-e_*e_*(3-2*e_)); co=np.stack([X,Y,H],-1).astype(np.float32); g.vertices.foreach_set('co',co.ravel()); w_=np.abs(H-H0); w_=np.max([np.roll(w_,(a_,b_),(0,1)) for a_ in (-10,-5,0,5,10) for b_ in (-10,-5,0,5,10)],0); w_=soil_smooth(w_); w_=np.clip((w_-.02)/.04,0,1); la.data.foreach_set('value',(w_*w_*(3-2*w_)).astype(np.float32).ravel()); g.update()
    P.location=pl; i=np.clip(((Q[:,0]/c)-I0).astype(int),0,nx-1); j=np.clip(((Q[:,1]/c)-J0).astype(int),0,ny-1)
    s=(np.linalg.norm(V,axis=1)>.06)&(Q[:,2]>H[j,i]-.075); id_=np.nonzero(s)[0]; h=(id_*7919)%4096
    pts=(Q[id_][:,None]+off[h]).reshape(-1,3); sz=size[h].reshape(-1); ii=np.clip((pts[:,0]/c-I0).astype(int),0,nx-1); jj=np.clip((pts[:,1]/c-J0).astype(int),0,ny-1); d=pts[:,2]-H[jj,ii]; ok=(d>-.012)&(d<.09); pts,sz=pts[ok],sz[ok]
    n=len(pts); vv=(pts[:,None]+shape[np.arange(n)%64]*sz[:,None,None]).reshape(-1,3); ff=(IF[None]+12*np.arange(n)[:,None,None]).reshape(-1,3)
    if gm is None: gm=bpy.data.meshes.new('L'); gm.materials.append(mat); sc.collection.objects.link(bpy.data.objects.new('LUMPS',gm))
    gm.clear_geometry(); gm.vertices.add(len(vv)); gm.vertices.foreach_set('co',vv.astype(np.float32).ravel()); gm.loops.add(ff.size); gm.polygons.add(len(ff)); gm.loops.foreach_set('vertex_index',ff.ravel().astype(np.int32)); gm.polygons.foreach_set('loop_start',np.arange(0,ff.size,3,dtype=np.int32)); at=gm.attributes.new('fr_loose','FLOAT','POINT'); at.data.foreach_set('value',np.ones(len(vv),np.float32)); gm.update(calc_edges=True)
    t0=time.time(); r.filepath=pth; bpy.ops.render.render(write_still=True); print(k,'pieces',n,'render %.1f'%(time.time()-t0),flush=True)
