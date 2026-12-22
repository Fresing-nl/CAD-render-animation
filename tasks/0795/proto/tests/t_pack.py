# does the sand pack together? push the plough 1.2 m in a closed still box; lumps' own volume (Jp) and heights
import sys,numpy as np; sys.path[:0]=['dev','dev/grains']; import sand, tools_shapes as TS
v,t=TS.plough(); a=.0625; c=.025; nx,ny=110,110; A=dict(ground=np.zeros((ny,nx),np.float32))
def go(tag,**k):
    s=sand.Sand(dict(cell=c,box=[nx,ny],corner=[-30,-55],depth=.95,lump=a,kind=0,solver=k),A,'cpu'); s.body('p',v,t); P=lambda i:{'p':[.03*max(0,i-20),0,max(0,1-i/20),0,0,0,1]}
    s._build(P(0)); 
    import time; T=time.time()
    for i in range(50): s.run(.04,1,P(i))
    h=s._columns(s.s0.particle_q.numpy()[s.on])-s.h0; e=np.linalg.det(s.s0.mpm.particle_elastic_strain.numpy()[s.on]); J=s.s0.mpm.particle_Jp.numpy()[s.on]
    q=s.s0.particle_q.numpy()[s.on]
    print(tag,'%.0f ms'%((time.time()-T)*20),'surface change %.3f m3 (the tool itself takes ~0.1)'%(h.sum()*c*c),'elastic volume min %.3f mean %.4f'%(e.min(),e.mean()),'Jp %.3f..%.3f'%(J.min(),J.max()),'lumps deeper than the floor',(q[:,2]<s.low).sum(),'closest pairs crowd: max lumps in a 12.5 cm cube',np.unique(np.floor(q/(2*a)).astype(int),axis=0,return_counts=True)[1].max(),flush=True)
go(sys.argv[1],**eval(sys.argv[2]))
