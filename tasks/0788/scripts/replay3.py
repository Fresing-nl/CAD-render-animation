"""python3 replay3.py <rec id> <level> : keep a test's green result while its key is the same; every full / catch-up run 11-21 Dec."""
import json,pickle,sys,collections,time
sys.path.insert(0,'/home/user/CAD-render-animation/tools/testsel'); import pick
import numpy as np
S='/tmp/claude-0/s/130333279597/scratchpad/'; rid,level=sys.argv[1:3]; DIAG=len(sys.argv)>3
runs=json.load(open(S+'runs2.json')); trees=pickle.load(open(S+'trees.pkl','rb')); blobs=pickle.load(open(S+'blobs3.pkl','rb'))
import os; pf=S+f'prep{rid}-{level}.pkl'; P=pickle.load(open(pf if os.path.exists(pf) else S+f'prep{rid}.pkl','rb')); units,cpu=P['units'],P['cpu']; VF=pickle.load(open(S+'verfree.pkl','rb')); refsha=open(S+'refsha.txt').read().strip()
use=P['use'].get(level) or P['use']['refs']; TAB=P['tab']; del P
fails=json.load(open(S+'fails.json')); fr=collections.defaultdict(lambda:collections.defaultdict(list))
for x in fails: fr[x['run']][x['unit']].append(x)
order=sorted((r['created_at'],i) for i,r in runs.items() if r.get('mode') in('full','catchup') and r['head_sha'] in trees)
col={k:i for i,k in enumerate(TAB)}; bycol=collections.defaultdict(list)
for (f,p),i in col.items(): bycol[f].append((p,i))
def c_(k): return col.setdefault(k,len(col))
SKIPF={'tests/conftest.py','tools/ci_real_app.py','fresing_render/pccheck/runner.py'}   # changed by the prototype itself
NAMED=collections.defaultdict(set)
for t in trees.values():
    for f in t:
        if not f.endswith('.py'): NAMED[f.rpartition('/')[2]].add(f)
SEL={}
for u,d in units.items():
    a,b,w=use[u]; ex=set(); full=[]
    for f in list(pick.ALWAYS)+list(d['whole']): 
        if f not in SKIPF: ex.add((f,'#whole'))
    for f in d['mods']:
        if f not in SKIPF and (not f.startswith(pick.APP) or level=='file'): ex.add((f,'#whole'))
    for x in d['dirs']: ex.add((x,'#dir'))
    for y in w:
        for f in NAMED.get(y,()): ex.add((f,'#whole'))
    if level not in('decl','own'):
        for f in d['seen']: ex.add((f,'#names'))
        for x in d['find']: ex.add((x,'#dir'))
    a=[i for i in a if TAB[i][0].startswith(pick.APP) and TAB[i][0] not in SKIPF and TAB[i]!=('fresing_render/__init__.py','=__version__')] if level!='file' else []
    SEL[u]=(np.array(sorted(set(a)|{c_(k) for k in ex})),np.array(sorted(i for i in b if TAB[i][0].startswith(pick.APP))) if level!='file' else np.zeros(0,int))
SEL={u:(a.astype(np.int64),b.astype(np.int64)) for u,(a,b) in SEL.items()}
W=[(f,i) for (f,p),i in col.items() if p=='#whole']; D=[(f,i) for (f,p),i in col.items() if p=='#dir']; NM=[(f,i) for (f,p),i in col.items() if p=='#names']
hv=lambda s:int(pick.h(s)[:15],16); fc={}; nc={}
def vec(sha):
    v=np.zeros(len(col),np.int64); T=trees[sha]; s=pick.State(T,None)
    for f,L in bycol.items():
        x=T.get(f)
        if x is None: continue
        if (f,x) not in fc:
            h=blobs.get(x,({},))[0]; g=[(i,hv(h[p])) for p,i in L if p in h]; fc[(f,x)]=(np.array([i for i,_ in g],int),np.array([y for _,y in g],np.int64))
        i,y=fc[(f,x)]; v[i]=y
    for f,i in W:
        if f in T: v[i]=hv(VF.get(T[f],T[f]))
    for f,i in D: v[i]=hv(s.listing(f))
    for f,i in NM:
        x=T.get(f)
        if x in blobs:
            if x not in nc: nc[x]=hv('|'.join(sorted(blobs[x][0])))
            v[i]=nc[x]
        elif x: v[i]=hv(x)
    return v
import re,glob
GR=re.compile(r'\b(FUNCTIONS|ALLOWED|ALLOWED_PREFIXES|LESSONS|SETS|STOPS|read_repo|get_rna_type|bl_rna|dir\(bpy\.(types|ops))\b')
G={'T:'+f for f in glob.glob('tests/test_*.py') if GR.search(open(f).read()) and cpu.get('T:'+f,999)<120} if 'g' in sys.argv[3:4] else set()
DIAG=DIAG and 'g' not in sys.argv[3:4]; print(len(G),'guards',round(sum(cpu[u] for u in G)/3600,2),'h')
vecs={}; U=list(units); C=np.array([cpu[u] for u in U])
if DIAG:
    name={i:k for k,i in col.items()}; M=np.zeros((len(U),len(col)),bool); TH=M.copy()
    for a,u in enumerate(U): M[a,SEL[u][0]]=1; TH[a,SEL[u][1]]=1
    R=[x for x in order if runs[x[1]]['mode']=='full']; idx=list(range(60,len(R),max(1,len(R)//45))); alls=collections.Counter(); one=collections.Counter(); ns=[]
    def gv(i):
        h=runs[i]['head_sha']
        if h not in vecs: vecs[h]=vec(h)
        return vecs[h]
    for j in idx:
        v=gv(R[j][1]); best=None
        for q in range(max(0,j-40),j):
            o=gv(R[q][1]); dc=np.flatnonzero(v!=o); ec=np.flatnonzero((v!=0)!=(o!=0)); cnt=M[:,dc].sum(1)+TH[:,ec].sum(1); h=C[cnt>0].sum()/3600
            if best is None or h<best[0]: best=(h,dc,cnt)
        h,dc,cnt=best; ns.append(h)
        for c in dc:
            m=M[:,c]; w=C[m].sum()/3600
            if w: alls[name[c]]+=w
            w=C[m&(cnt==1)].sum()/3600
            if w: one[name[c]]+=w
    print('hours against the best earlier run',np.round(np.sort(ns),1))
    print('ALL'); [print(round(x/len(idx),2),k) for k,x in alls.most_common(40)]
    print('ALONE'); [print(round(x/len(idx),2),k) for k,x in one.most_common(25)]; sys.exit()
TODO={}; pool=collections.defaultdict(list); perrun=[]; miss=[]; caught=[]; byunit=collections.Counter(); t0=time.time()
for at,i in order:
    r=runs[i]; sha=r['head_sha']; T=trees[sha]
    if sha not in vecs: vecs[sha]=vec(sha)
    v=vecs[sha]; b=v!=0; s=n=0; reds=fr.get(i,{}); ks={}
    for u in U:
        if u[0]=='T' and u[2:] not in T: continue
        f,t=SEL[u]; k=hash((v[f].tobytes(),b[t].tobytes())); n+=cpu[u]
        ok=any(x<=at for x in pool.get((u,k),())) and not units[u]['git'] and 'test_demo_' not in u and u not in G
        if not ok: s+=cpu[u]; byunit[u]+=1; TODO.setdefault(i,[]).append(u)
        red=[z for z in reds if z==u or (u[0]=='Q' and z in units[u].get('ids',()))]
        for z in red: (miss if ok else caught).append((i,z,reds[z][0]['state'],r['head_branch'],[q for x in reds[z] for q in x['what']][:2],r['head_sha'][:9],at,cpu[u],u))
        ks[u]=None if red else k
    perrun.append((at,i,r['mode'],s/3600,n/3600))
    if r['conclusion'] in('success','failure'):
        for u,k in ks.items():
            if k is not None: pool[(u,k)].append(r['updated_at'])
w=np.array([(s,n) for at,i,m,s,n in perrun if m=='full'][20:]); s=w[:,0]
print(f"== {level}: {len(order)} runs; hours left per full run median {np.median(s):.2f} mean {s.mean():.2f} p25 {np.percentile(s,25):.2f} p75 {np.percentile(s,75):.2f} p90 {np.percentile(s,90):.2f} of {np.median(w[:,1]):.1f}; share {s.sum()/w[:,1].sum():.0%}; caught {len(caught)}, missed {len(miss)} ({time.time()-t0:.0f} s)")
print(collections.Counter(z[2] for z in miss)); print(collections.Counter((z[1],z[2]) for z in miss).most_common(60))
pickle.dump(dict(todo=TODO,guards=G,perrun=perrun,miss=miss,caught=caught,byunit=dict(byunit)),open(S+f'r3-{level}{"g" if G else ""}.pkl','wb'))
