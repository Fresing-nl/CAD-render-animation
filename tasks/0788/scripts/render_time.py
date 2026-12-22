import subprocess,os,sys,time,tempfile,resource
from concurrent.futures import ThreadPoolExecutor
S='/tmp/claude-0/s/130333279597/scratchpad/rend/'; os.chdir('/home/user/CAD-render-animation')
F=[l.strip() for l in open(S+'list.txt')][2::4]
def one(t):
    w=tempfile.mkdtemp(prefix='rr_'); e=dict(os.environ,FR_DEPS='0',FR_REND_OUT=S+'out',FR_DEPS_TEST=t,HOME=w,TMPDIR=w,BLENDER_USER_RESOURCES=w+'/b'); t0=time.time()
    p=subprocess.Popen(['/root/venv/bin/python','-m','pytest',t,'-q','-p','no:cacheprovider','--disable-warnings'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=e)
    _,st,ru=os.wait4(p.pid,0); print(t,os.waitstatus_to_exitcode(st),round(time.time()-t0,1),round(ru.ru_utime+ru.ru_stime,1),flush=True); subprocess.run(['rm','-rf',w])
with ThreadPoolExecutor(2) as x: list(x.map(one,F))
print('END',flush=True)
