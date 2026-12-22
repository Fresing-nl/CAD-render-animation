"""r3-owng.pkl (replay3.py) + cls.kind -> REPLAY.md: every red the skipping would not have run again, by name"""
import collections,pickle,re,sys
sys.path.insert(0,sys.argv[1]); import cls
d=pickle.load(open(sys.argv[1]+'/r3-owng.pkl','rb')); G=collections.OrderedDict()
for m in sorted(d['miss'],key=lambda m:m[6]):
    t=m[1].replace('T:tests/','').replace('R:','real app: ').replace('Q:Linux - ','')
    w=m[4][0] if m[4] else ''; test=w.split(' ')[0].split('[')[0] if w.startswith('test_') else ''
    k=cls.kind(m); k='chance' if k.startswith('chance') else k
    x=G.setdefault((k,t,test),[0,0,m[6][:10],'',w]); x[0]+=1; x[1]+=m[2]=='green later'; x[3]=m[6][:10]
o=[]
for k,h in (('REAL','Real faults'),('speed limit','Speed limits'),('chance','Chance'),('calendar date','Calendar date')):
    r=[(a,b) for a,b in G.items() if a[0]==k]; n=sum(b[0] for a,b in r); o.append(f'\n## {h} – {n} red results\n\n| Test | Check | Times red | Of those green on a re-run | Days | What it said (one of them) |\n| --- | --- | ---: | ---: | --- | --- |')
    for (_,t,c),b in sorted(r,key=lambda x:-x[1][0]):
        s=re.sub(r'[|`]','/',b[4].replace(c,'',1).strip())[:110]; o.append(f"| `{t}` | {'`'+c+'`' if c else ''} | {b[0]} | {b[1]} | {b[2][8:]}{'' if b[2]==b[3] else ' – '+b[3][8:]} Dec | {'`'+s+'`' if s else ''} |")
open(sys.argv[2],'w').write('\n'.join(o)+'\n'); print(len(o))
