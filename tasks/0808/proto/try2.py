from app import *
sc,w,links=swashplate()
print(w.times)
g=GEO['swash']
true=[np.array(p)*1e-3 for k in('act_a','act_b','link_a','link_b') for p in g[k]]
print('balls: worst centre error mm', max(min(np.linalg.norm(c-t) for t in true)*1000 for _n,es in w.found for c,_r,_o in es), [(n,[(round(r*1000,2),o.name if o else None) for _c,r,o in es]) for n,es in w.found][:6])
js=sc.fresing.joints
def places(names):
    update(); update(); return {n:np.array(ob(sc,n).matrix_world) for n in names}
names=['BLADE.%d'%k for k in range(1,5)]+['SWASH.TURNING RING','SCISSOR.LOWER','PITCH LINK.1','PITCH LINK.3','SWASH.FIXED RING']
P0=places(names)
def check():
    P=places(names); lp=w.lp; Q=lp.places(); e=0
    m={'BLADE.%d'%k:'Blade %d'%k for k in range(1,5)}; m.update({'SWASH.TURNING RING':'Ring turn','SCISSOR.LOWER':'Scissor lower','SWASH.FIXED RING':'Ring twist'})
    for n,j in m.items():
        R,t=Q[j]; M=np.eye(4); M[:3,:3]=R; M[:3,3]=t; e=max(e,np.abs(M@P0[n]-P[n]).max())
    r=0
    for k in(1,3):
        M=P['PITCH LINK.%d'%k]@np.linalg.inv(P0['PITCH LINK.%d'%k]); a,b=(np.r_[np.array(g[x][k-1])*1e-3,1] for x in('link_a','link_b'))
        T=P['SWASH.TURNING RING']@np.linalg.inv(P0['SWASH.TURNING RING']); B=P['BLADE.%d'%k]@np.linalg.inv(P0['BLADE.%d'%k])
        r=max(r,np.linalg.norm((M@a-T@a)[:3]),np.linalg.norm((M@b-B@b)[:3]))
    return e*1000,r*1000
print('CAD',check())
for v in({'Height':.03},{'Height':.02,'Tilt X':.12},{'Rotor':2.0,'Tilt Y':-.1},{'Rotor':30.0},{'Height':.3}):
    for n,x in v.items(): joints.set_value(js[n],x)
    msg=w.live(); print(v,msg or 'ok','app vs solver mm %.5f, rod ends open mm %.5f'%check())
