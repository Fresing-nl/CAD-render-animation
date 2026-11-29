"""Per thread: busy (not waiting) samples and the library its innermost busy frame is in."""
import re, sys, collections, bisect
maps = []
for ln in open(sys.argv[1] + '.maps'):
    p = ln.split(); a, b = (int(x, 16) for x in p[0].split('-')); maps.append((a, b, p[5].split('/')[-1] if len(p) > 5 else '[anon]'))
maps.sort(); starts = [m[0] for m in maps]
def lib(addr):
    i = bisect.bisect_right(starts, addr) - 1
    return maps[i][2] if i >= 0 and maps[i][0] <= addr < maps[i][1] else '[?]'
WAIT = ('futex', 'pthread_cond', 'poll', 'sem_wait', 'nanosleep', 'epoll', 'select', 'sigsuspend', 'syscall')
busy = collections.Counter(); per = collections.Counter(); N = 0
for s in open(sys.argv[1] + '.stacks').read().split('=====SAMPLE'):
    parts = re.split(r'\nThread (\d+) \(', '\n' + s)
    if len(parts) < 3: continue
    N += 1
    for i in range(1, len(parts) - 1, 2):
        tid, body = parts[i], parts[i + 1]
        fr = re.findall(r'#\d+\s+(?:(0x[0-9a-f]+) in )?(\S+)', body)
        if not fr: continue
        names = [n for _, n in fr[:3]]
        if any(any(w in n for w in WAIT) for n in names): continue
        a0, n0 = fr[0]
        l = lib(int(a0, 16)) if (n0 == '??' and a0) else n0
        th = 'main' if tid == '1' else 'other'
        busy[(th, l)] += 1; per[th] += 1
print('samples', N)
for k, v in busy.most_common(20): print(v, k)
print(per)
