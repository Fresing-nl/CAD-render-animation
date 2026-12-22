import sys; sys.path.insert(0,'/tmp/claude-0/s/130333279597/scratchpad'); from sim import *
from multiprocessing import Pool
def go(a):
    m,k,N,days=a; import sim as X; X.SMART=k=='new'; R=X.policy(k,N,days); res,use,T=X.sim(m,R); A=[(x['end']-x['at'])/60 for x,r in zip(res,R) if r[4]=='ask']; F=[(x['first']-x['at'])/60 for x,r in zip(res,R) if r[4]=='ask' and x['first']]; Tn=[(x['end']-x['at'])/60 for x,r in zip(res,R) if r[4]=='train']
    q=lambda v,p: float(np.percentile(v,p)) if v else float('nan')
    return a,len(R)/days,q(A,50),q(A,90),q(Tn,50),q(Tn,90),q(F,50),q(F,90),use*24*T/86400/days*1.0
if __name__=='__main__':
    ms=sys.argv[1].split(','); J=[(m,k,N,3) for m in ms for N in (20,50,90) for k in sys.argv[2].split(',')]
    print('machine | requests/day | way | answer median / p90 min | train median / p90 | first real red median / p90 | busy hours a day')
    with Pool(2) as p:
        for a,n,a5,a9,t5,t9,f5,f9,h in p.imap(go,J): print(f"{a[0]:16s} {a[2]:3d} {a[1]:6s} {a5:7.0f} {a9:7.0f} | {t5:5.0f} {t9:5.0f} | {f5:6.1f} {f9:6.1f} | {h:5.1f}",flush=True)
