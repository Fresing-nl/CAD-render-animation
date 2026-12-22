import sys,pickle,numpy as np; sys.path.insert(0,'dev'); import soil
hills=lambda x,y:0.05*np.sin(x*0.9+0.4)+0.035*np.sin(y*1.3+x*0.5)+0.02*np.sin(x*2.3-y*1.7)
for n in sys.argv[1:]:
    fr=pickle.load(open(n,'rb')); f=soil.Field(hills,soil='Dry sand'); k,p,q,v,tl=fr[-1]; f.tiles=tl; H=f.read(-80,-80,240,80)[0]; f.tiles={}; G=f.read(-80,-80,240,80)[0]; d=H-G; c=.025
    print(n,'total %.2f m3'%(d.sum()*c*c),'down %.2f up %.2f'%(d[d<0].sum()*c*c,d[d>0].sum()*c*c),'touched to y %.2f..%.2f'%tuple((np.nonzero(np.abs(d).max(1)>.003)[0][[0,-1]]-80)*c))
    s=d[:,80+40:80+60].mean(1); print(' profile across at x 1.0-1.5 (cm):',np.round(s[::8]*100,1).tolist())
