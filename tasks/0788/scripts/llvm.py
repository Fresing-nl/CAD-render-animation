"""cpu of every process below a command, split by thread name (llvmpipe = drawing without a graphics card)"""
import subprocess,sys,time,os,collections
T={}; HZ=os.sysconf('SC_CLK_TCK'); p=subprocess.Popen(sys.argv[1:],start_new_session=True)
def tree(root):
    par={}
    for d in os.listdir('/proc'):
        if d.isdigit():
            try: s=open(f'/proc/{d}/stat').read(); par[int(d)]=int(s.rsplit(')',1)[1].split()[1])
            except OSError: pass
    ok={root}; ch=True
    while ch:
        ch=False
        for a,b in par.items():
            if b in ok and a not in ok: ok.add(a); ch=True
    return ok
while p.poll() is None:
    for pid in tree(p.pid):
        try:
            for t in os.listdir(f'/proc/{pid}/task'):
                s=open(f'/proc/{pid}/task/{t}/stat').read(); c=s[s.index('(')+1:s.rindex(')')]; x=s.rsplit(')',1)[1].split()
                T[(pid,t)]=(c,(int(x[11])+int(x[12]))/HZ)
        except OSError: pass
    time.sleep(.4)
c=collections.Counter()
for n,v in T.values(): c[n.split('-')[0].split(':')[0]]+=v
print('LLVM total',round(sum(c.values()),1),[(k,round(v,1)) for k,v in c.most_common(9)],flush=True)
