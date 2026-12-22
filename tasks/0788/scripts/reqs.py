# the requests of 11-21 Dec as lists of (work, threads) in the order the new way runs them + which are really red
import pickle,json,collections,sys; import numpy as np
S='/tmp/claude-0/s/130333279597/scratchpad/'; sys.path.insert(0,S); from cls import kind
d=pickle.load(open(S+'r3-owng.pkl','rb')); runs=json.load(open(S+'runs2.json')); P=pickle.load(open(S+'prep50930147770.pkl','rb')); cpu=P['cpu']; trees=pickle.load(open(S+'trees.pkl','rb')); secs=pickle.load(open(S+'rec50930147770.pkl','rb'))['secs']
def shape(u):
    if u[0]=='Q': w=cpu[u]/3.0
    else: w=max(1,sum(x[2] for x in secs.get(u,[(0,0,cpu[u]/1.3)])))
    p=min(4,max(1,round(cpu[u]/w))); w=cpu[u]/p; k=max(1,int(np.ceil(w/300))); return [(w/k,p)]*k
SH={u:shape(u) for u in cpu}; ALL=sorted(cpu,key=lambda u:-SH[u][0][0])
red=collections.defaultdict(set)
for m in d['caught']+d['miss']:
    if kind(m)=='REAL': red[m[0]].add(m[8])
hist=collections.Counter(); prev={}; lastred={}; out=[]; tasks=collections.defaultdict(list)
for at,i,m,s,n in d['perrun']:
    b=runs[i]['head_branch']; T=trees[runs[i]['head_sha']]; pt=prev.get(b) or prev.get('main') or T
    def score(u):
        fl='tests/'+u[8:] if u[0]=='T' else 'tools/ui_test_%s.py'%u[2:]
        return (u in lastred.get(b,()), T.get(fl)!=pt.get(fl), (hist[u]+.02)/(cpu[u]+5))
    if m=='full': out.append(dict(at=at,branch=b,todo=sorted(d['todo'].get(i,[]),key=score,reverse=True),red=red.get(i,set()))); tasks[b].append(bool(red.get(i)))
    for u in red.get(i,()): hist[u]+=1
    lastred[b]=red.get(i,set()); prev[b]=T
tb={b:v for b,v in tasks.items() if b!='main'}
print('full runs',len(out),'branches',len(tb),'runs a branch',round(np.mean([len(v) for v in tb.values()]),2),'branches ever really red',sum(any(v) for v in tb.values()),'runs really red',sum(bool(o['red']) for o in out))
pickle.dump(dict(req=out[20:],SH=SH,ALL=ALL),open(S+'reqs.pkl','wb'))
