import pickle,json,collections,sys,random; import numpy as np
S='/tmp/claude-0/s/130333279597/scratchpad/'; sys.path.insert(0,S); from cls import kind
d=pickle.load(open(S+'r3-owng.pkl','rb')); runs=json.load(open(S+'runs2.json')); P=pickle.load(open(S+'prep50930147770.pkl','rb')); cpu,units=P['cpu'],P['units']; trees=pickle.load(open(S+'trees.pkl','rb')); f=json.load(open(S+'fails.json'))
print('fail rows',len({(x['run'],x['unit']) for x in f}),'without a unit today',len({(x['run'],x['unit']) for x in f if x['unit'] not in units and not any(x['unit'] in units[u].get('ids',()) for u in units if u[0]=='Q')}), collections.Counter(x['unit'] for x in f if x['unit'] not in units and not any(x['unit'] in units[u].get('ids',()) for u in units if u[0]=='Q')).most_common(12))
first=set(); sp=collections.defaultdict(list)
for at,i,m,s,n in d['perrun']:
    if m!='full' : continue
    b=runs[i]['head_branch']; k='main' if b=='main' else 'first of its branch' if b not in first else 'later on the same branch'; first.add(b); sp[k].append(s)
for k,v in sp.items(): v=v[20:] if k!='main' else v; print(k,len(v),'median',round(np.median(v),1),'mean',round(np.mean(v),1),'p25/75',np.round(np.percentile(v,[25,75]),1))
# order
red=collections.defaultdict(set)
for m in d['caught']:
    if kind(m)=='REAL': red[m[0]].add(m[8])
hist=collections.Counter(); prev={}; res=collections.defaultdict(list); lastred={}
for at,i,m,s,n in d['perrun']:
    b=runs[i]['head_branch']; todo=d['todo'].get(i,[]); T=trees[runs[i]['head_sha']]
    pt=prev.get(b) or prev.get('main') or T
    if i in red:
        def score(u):
            fl='tests/'+u[8:] if u[0]=='T' else 'tools/ui_test_%s.py'%u[2:]
            return (u in lastred.get(b,()), T.get(fl)!=pt.get(fl), (hist[u]+.02)/(cpu[u]+5))
        def upto(o):
            c=0
            for u in o:
                c+=cpu[u]
                if u in red[i]: return c/3600
        res['all'].append(sum(cpu[u] for u in todo)/3600)
        res['likely first'].append(upto(sorted(todo,key=score,reverse=True)))
        res['long first (today)'].append(upto(sorted(todo,key=lambda u:-cpu[u])))
        random.seed(1); res['random'].append(np.mean([upto(random.sample(todo,len(todo))) for _ in range(5)]))
        o=sorted(todo,key=score,reverse=True); last=0;c=0
        for u in o:
            c+=cpu[u]
            if u in red[i]: last=c/3600
        res['likely first: ALL reds known'].append(last)
    for u in red.get(i,()): hist[u]+=1
    lastred[b]=red.get(i,set()); prev[b]=T
for k,v in res.items(): print(k,'runs',len(v),'processor-hours median',round(np.median(v),2),'mean',round(np.mean(v),2),'p75',round(np.percentile(v,75),2),'p90',round(np.percentile(v,90),2))
