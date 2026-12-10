import json, sys, subprocess, collections
sys.path.insert(0,'tools')
import ci_precheck as P, ci_groups as G
S=__import__('os').environ.get('RAW', '/tmp/0584-raw')
COUNTERS={'fresing_render/__init__.py','fresing_render/blender_manifest.toml','tools/ci_check_pccheck.py','tools/ci_real_app.py','CHANGELOG.md','tests/data/tour_versions.json'}
def git(*a): return subprocess.run(['git',*a],capture_output=True,text=True).stdout.strip()
def anc(a,b): return subprocess.run(['git','merge-base','--is-ancestor',a,b]).returncode==0
IN=json.load(open(S+'/replay_in.json'))
res=[]
for x in IN:
    g,fc=x['G'],x['first_cu']
    merges=git('rev-list','--merges',f'{g}..{fc}').split()
    mm=None
    for X in merges:
        for p in git('rev-list','--parents','-n1',X).split()[1:]:
            if not anc(g,p): mm=p; break
        if mm: break
    if not mm: res.append(dict(x,err='no merge')); continue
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
    res.append(r); print(x['ver'],x['task'],'conf',code,'full' if plan['full'] else f"jobs {r['jobs']} pytest files {r['pytest_files']} real {r['realapp']}",flush=True)
json.dump(res,open(S+'/replay.json','w'),indent=1)
