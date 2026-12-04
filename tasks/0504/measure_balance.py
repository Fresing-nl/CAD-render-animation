"""Task 0504: how far off the balance line the second choke spot on the spool may go (tilt in degrees). Run from the repo root."""
import sys,numpy as np
sys.path.insert(0,'tasks/0504')
import models as M, rig as R
V,T,info=M.spool(); print(info['cog'], info['mass'])
for y in (0.55,0.6,0.617,0.64,0.68):
    ends=[]
    for nm,(x,yy) in zip("AB",((-1.7,0.0),(2.5,y))):
        top=np.array([x,yy,3.0]); ends.append(R.End(nm,V,T,np.array([x,yy,0.503]),"choke",R.round_sling(4.0,3.0),top=top))
    try:
        res=R.solve(ends,info['mass'],info['cog'],np.array([0.4,0.8,5.5]))
        print(y, round(res.hang.tilts[0],2), res.rounds, [round(r[5],1) for r in res.ratings], [round(r[2]) for r in res.ratings])
    except Exception as ex: print(y, ex)
