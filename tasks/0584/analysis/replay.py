import os
import json, sys, subprocess, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
import ci_precheck as P, ci_groups as G
import os
S=os.environ.get('RAW', '/tmp/0584-raw')
COUNTERS={'fresing_render/__init__.py','fresing_render/blender_manifest.toml','tools/ci_check_pccheck.py','tools/ci_real_app.py','CHANGELOG.md','tests/data/tour_versions.json'}
def git(*a): return subprocess.run(['git',*a],capture_output=True,text=True).stdout.strip()
def anc(a,b): return subprocess.run(['git','merge-base','--is-ancestor',a,b]).returncode==0
IN=json.load(open(S+'/replay_in.json'))
def one(x):
    g,fc=x['G'],x['first_cu']
    merges=git('rev-list','--merges',f'{g}..{fc}').split()
    mm=None
    for X in merges:
        for p in git('rev-list','--parents','-n1',X).split()[1:]:
            if not anc(g,p): mm=p; break
        if mm: break
    if not mm: return dict(x,err='no merge')
    tree,conf=P.merge_tree(g,mm)
    code=[f for f in conf if not (P.is_doc_path(f) or f in P.PRECHECKED)]
    base=git('merge-base',g,mm)
    main_files=P.beyond_merge(base,mm,P.version_at(mm),keep_docs=True)
    own=P.changed_files(base,g)
    plan=G.catchup_plan(main_files,own,P.ROOT)
    n_main_commits=len(git('rev-list','--first-parent',f'{base}..{mm}').split())
    r=dict(x,main=mm,conf=code,conf_other=[f for f in code if f not in COUNTERS],n_main_files=len(main_files),main_commits=n_main_commits,
           full=plan['full'],why=plan['why'][:4] if plan['full'] else [],
           jobs=0 if plan['full'] else len(plan['pytest'])+len(plan['demo'])+len(plan['realapp'])+len(plan['windows'])+1,
           realapp=[] if plan['full'] else [g_['name'] for g_ in plan['realapp']],
           pytest_files=0 if plan['full'] else sum(len(p['files'].split()) for p in plan['pytest']+plan['demo']),
           pmin=0 if plan['full'] else max([p['minutes'] for p in plan['pytest']+plan['demo']]+[0]))
    r['plan_tests']=[] if plan['full'] else sorted(set(f for p in plan['pytest']+plan['demo'] for f in p['files'].split()))
    return r
if __name__=='__main__':
    import multiprocessing as mp
    res=[]
    with mp.Pool(4) as pool:
        for r in pool.imap_unordered(one, IN):
            res.append(r); print(r['ver'],r['task'],r.get('full'),r.get('jobs'),flush=True)
            json.dump(res,open(S+'/replay_part.json','w'))
    json.dump(res,open(S+'/replay.json','w'),indent=1)
