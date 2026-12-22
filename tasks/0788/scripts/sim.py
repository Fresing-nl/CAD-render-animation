import pickle,heapq,random,sys,collections; import numpy as np
S='/tmp/claude-0/s/130333279597/scratchpad/'; D=pickle.load(open(S+'reqs.pkl','rb')); SH,ALL,REQ=D['SH'],D['ALL'],D['req']
HOUR=[43,29,22,16,11,14,10,7,9,8,16,8,14,15,26,38,39,31,21,22,46,44,40,47]
# machine: cores, cost of a processor-second with one thread a core (f1) and with every thread busy (f2), against GitHub's average runner
M={'PC 9900X 12c':(12,.75,1.10),'fast 16c (9950X)':(16,.75,1.10),'EPYC 16c':(16,1.4,2.3),'EPYC 24c':(24,1.35,2.25),'EPYC 2x24c':(48,1.35,2.25),'EPYC 32c':(32,1.4,2.3),'EPYC 48c':(48,1.45,2.4),'EPYC 64c':(64,1.5,2.5),'EPYC 64c low':(64,1.33,1.9),'EPYC 64c high':(64,1.9,3.3),'EPYC 7002 64c':(64,1.8,3.0),'EPYC 2x32c':(64,1.4,2.3),'EPYC 2x64c':(128,1.5,2.5)}
SMART=False; FIRST=60
def sim(m,reqs,over=20.):
    """reqs = [(t, prio, [units], red set)] -> per request (start, first red, last), busy share"""
    C,f1,f2=M[m]; K=2*C; rate=lambda b: 1/(f1 if b<=C else f1+(f2-f1)*(b-C)/C)
    reqs=sorted(reqs,key=lambda r:r[0]); q=[]; run=[]; V=0.;t=0.;busy=0; res=[dict(at=r[0],first=None,left=0,end=None) for r in reqs]; ptr=0; use=0.; work=0.
    pend=[]  # heap (prio, i, iterator idx)
    items=[[ (w*1.15+2,p,u) for u in r[2] for w,p in SH[u]] for r in reqs]
    for i,x in enumerate(items): res[i]['left']=len(x)
    pos=[0]*len(reqs); n=0
    while ptr<len(reqs) or pend or run:
        # start what fits
        while pend:
            pr,i=pend[0]; w,p,u=items[i][pos[i]]
            if busy+p>K: break
            busy+=p; n+=1; heapq.heappush(run,(V+w,n,p,i,u)); pos[i]+=1
            if len(reqs[i])>4 and reqs[i][4]=='ask' and SMART and pr==.5 and pos[i]==FIRST and pos[i]<len(items[i]): heapq.heapreplace(pend,(1,i)); continue
            if pos[i]>=len(items[i]): heapq.heappop(pend)
        r=rate(busy); tn=t+(run[0][0]-V)/r if run else 1e18; ta=reqs[ptr][0] if ptr<len(reqs) else 1e18
        tx=min(tn,ta); use+=busy*(tx-t); V+=(tx-t)*r if run else 0; t=tx
        if ta<=tn: heapq.heappush(pend,(.5 if SMART and len(reqs[ptr])>4 and reqs[ptr][4]=='ask' else reqs[ptr][1],ptr)) if items[ptr] else res[ptr].update(end=t); ptr+=1; continue
        _,_,p,i,u=heapq.heappop(run); busy-=p; x=res[i]; x['left']-=1
        if u in reqs[i][3] and x['first'] is None:
            x['first']=t
            if SMART:
                for j,(pr,k_) in enumerate(pend):
                    if k_==i and pr==1: pend[j]=(2,i); heapq.heapify(pend); break
        if not x['left']: x['end']=t+over
    return res,use/(K*t) if t else 0,t
def day(N,days,rng):
    H=np.array(HOUR)/sum(HOUR); out=[]
    for d in range(days):
        for h in range(24): out+=[(d*24+h)*3600+3600*rng.random() for _ in range(rng.poisson(N*H[h]))]
    return sorted(out)
def policy(k,N,days,seed=7):
    rng=np.random.default_rng(seed); at=day(N,days,rng); R=[]
    pick=lambda: REQ[rng.integers(len(REQ))]
    per=2.4; pred=.27          # full runs a task today; share of really red ones
    for t in at:
        r=pick()
        if k=='new': R.append((t,1,r['todo'],r['red'],'ask')); 
        elif k=='today': R.append((t,1,ALL,r['red'],'ask'))
        elif k=='B' and rng.random()<1/per*(1+pred): R.append((t,1,ALL,r['red'],'ask'))
        # the train: one run per ~2.5 tasks (batches), full; a red one is run again
        if rng.random()<1/per/2.5*(1+(pred*2 if k=='A' else .1)): R.append((t+600*rng.random(),0,ALL,set(),'train'))
    R.sort(key=lambda r:r[0]); return R
if __name__=='__main__':
    # one request on an idle machine
    print('ALONE: full run / median / mean of the new way (minutes)')
    rng=np.random.default_rng(1); smp=[REQ[i] for i in rng.choice(len(REQ),60,replace=False)]
    for m in M:
        full,_u,_=sim(m,[(0,1,ALL,set())]); a=[]; fr=[]
        for r in smp:
            x,_u2,_=sim(m,[(0,1,r['todo'],r['red'])]); a.append(x[0]['end']/60); 
            if r['red'] and x[0]['first']: fr.append(x[0]['first']/60)
        print(f"{m:18s} full {full[0]['end']/60:5.1f}  busy {_u:.0%} | new median {np.median(a):5.1f} mean {np.mean(a):5.1f} p90 {np.percentile(a,90):5.1f} | first real red after {np.median(fr):.1f} (p75 {np.percentile(fr,75):.1f})")
