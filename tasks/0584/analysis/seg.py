import json, datetime as dt, statistics as st
S=__import__('os').environ.get('RAW', '/tmp/0584-raw')
def T(s): return dt.datetime.fromisoformat(str(s).replace('Z','+00:00'))
M=json.load(open(S+'/merges.json'))
rows=[]
for m in M:
    if not m['main_runs'] or not m['branch_runs'] or not m['rel']: continue
    cl,fr=T(m['claim']),T(m['free'])
    br=sorted(m['branch_runs'],key=lambda x:x[1]); b=br[-1]
    b0=br[0]
    mr=sorted(m['main_runs'],key=lambda x:x[1])[-1]
    rel_pub=T(m['rel'][1]) if m['rel'][1] else None
    d=lambda a,b:(T(b)-T(a)).total_seconds()/60 if not isinstance(a,dt.datetime) else (b-a).total_seconds()/60
    r=dict(ver=m['ver'],task=m['task'],hold=d(cl,fr),
      to_push=d(cl,T(b0[1])),                # claim -> first catch-up push (merge main + version edits)
      cu_queue=d(T(b[1]),T(b[2])),            # created -> started
      cu_run=d(T(b[2]),T(b[3])),              # run length (incl job waits)
      cu_total=d(T(b0[1]),T(b[3])),           # first push -> last green
      to_ff=d(T(b[3]),T(mr[1])),              # green -> fast-forward push
      main_run=d(T(mr[1]),T(mr[3])),          # main run (reuse + release jobs)
      to_rel=d(T(mr[1]),rel_pub) if rel_pub else None,
      to_free=d(T(mr[3]),fr),                 # main run end -> unclaim
      nbr=len(m['branch_runs']), concl=[x[4] for x in br], cu_id=b[0], cu_ids=[x[0] for x in br], main_id=sorted(m['main_runs'],key=lambda x:x[1])[-1][0])
    rows.append(r)
json.dump(rows,open(S+'/segments.json','w'),indent=1)
keys=['hold','to_push','cu_total','cu_run','to_ff','main_run','to_free']
print('n',len(rows))
for k in keys:
    v=sorted(r[k] for r in rows); q=lambda p:v[int(p*(len(v)-1))]
    print(f"{k:9s} med {st.median(v):5.1f}  p25 {q(.25):5.1f}  p75 {q(.75):5.1f}  max {v[-1]:6.1f}  sum {sum(v):6.0f}")
one=[r for r in rows if r['nbr']==1]
print('single-run merges',len(one), 'median hold',st.median(r['hold'] for r in one), 'median cu_total',st.median(r['cu_total'] for r in one))
multi=[r for r in rows if r['nbr']>1]
for r in multi: print(r['ver'],r['task'],round(r['hold']),r['concl'])
