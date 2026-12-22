import sys,time,os,numpy as np; sys.path[:0]=['dev','dev/grains']; import soil,tools_shapes as TS, client
import json
v,t=TS.plough(); LUMP=float(sys.argv[1]); N=int(sys.argv[2]); 
c=client.Client(os.path.abspath('nv/bin/python'),'cpu','helperf.log'); T=time.time(); print(c.ask('hello',api=1,app='x'), '%.1fs'%(time.time()-T)); print(c.ask('dance'))
hills=lambda x,y:0.05*np.sin(x*0.9+0.4)+0.035*np.sin(y*1.3+x*0.5)+0.02*np.sin(x*2.3-y*1.7)
f=soil.Field(hills,soil='Dry sand'); nx,ny=135,150; cell=f.cell; BL=18
def corner(x): return [int(round((x-1.75)/cell/6))*6,-ny//2]
co=corner(0); A,a=c.arrays(ground=((ny,nx),'f4')); A['ground'][:]=f.read(co[0],co[1],co[0]+nx,co[1]+ny)[0]
mx=460000; S=[c.arrays(points=((mx,3),'f4'),speed=((mx,3),'f4'),top=((ny,nx),'f4'),out=((ny,nx),'f4')) for _ in range(3)]
print(c.ask('open',world='w',solver='sand',settings=dict(cell=cell,box=[nx,ny],corner=co,depth=0.95,lump=LUMP,kind=0),arrays=a,slots=[s[1] for s in S]))
print(c.ask('body',world='w',body='plough',mesh=dict(points=v.tolist(),faces=t.tolist())))
yy,xx=np.mgrid[0:ny,0:nx]; e=np.minimum(np.minimum(xx,nx-1-xx),np.minimum(yy,ny-1-yy)); w=np.clip(e/BL,0,1); w=w*w*(3-2*w)
frames=[]; ms=[]; v0=None
def path(k): 
    q=min(k/25,1); return [0.02*k if k<25 else 0.5+0.03*(k-25),0,(1-q)*1.0]
for k in range(N):
    p=path(k); co2=corner(p[0]); under=f.read(co2[0],co2[1],co2[0]+nx,co2[1]+ny)[0]; A['ground'][:]=under
    r=c.ask('run',world='w',mode='bake',frame=k,dt=.04,steps=1,places={'plough':[*p,0,0,0,1]},corner=co2,slot=k%3)
    if not r['ok']: print(r); break
    ms.append(r['ms']); sh=max(r['short'],globals().get('sh',0)); top=S[k%3][0]['top']; 
    new=under*(1-w)+top*w; L=np.where(np.abs(new-under)>1e-4,0.05,0)+f.read(co2[0],co2[1],co2[0]+nx,co2[1]+ny)[1]
    f.write(co2[0],co2[1],new.astype(np.float32),np.minimum(L,1).astype(np.float32),np.abs(new-under)>1e-5)
    q=S[k%3][0]['points'][:r['count']]; u=S[k%3][0]['speed'][:r['count']]; m=np.linalg.norm(u,axis=1)>.06; frames.append((k,p,q[m].copy(),u[m].copy(),dict(f.tiles))) if k>=48 else None; print(k,r['count'],round(r['ms']),flush=True)
print('short',sh,'lumps',r.get('count'),'ms/step median',np.median(ms),'volume',f.volume(),'top',[float(x) for x in (top.min(),top.max())])
print(c.ask('keep',world='w',mark='m'),c.ask('back',world='w',mark='no'))
import pickle; pickle.dump(frames,open('fine.pkl','wb')); c.close(); np.save('dev/out_hy.npy',f.read(-80,-80,240,80)[0])
