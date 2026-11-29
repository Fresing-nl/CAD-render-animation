import re, collections, sys
txt = open(sys.argv[1]).read()
samples = txt.split('=====SAMPLE')
main = collections.Counter(); top = collections.Counter(); busy = collections.Counter()
def frames_of(body):
    return re.findall(r'#\d+\s+(?:0x[0-9a-f]+ in )?([^\s(]+)', body)
n = 0
for s in samples:
    ths = re.split(r'\nThread (\d+) \(', '\n' + s)
    # ths: ['', id, body, id, body...]
    for i in range(1, len(ths) - 1, 2):
        tid, body = ths[i], ths[i + 1]
        fr = frames_of(body)
        if not fr: continue
        name = re.match(r'[^)]*\)', body)
        if tid == '1':
            n += 1
            main[' < '.join(fr[:7])] += 1
            for f in set(fr): top[f] += 1
        else:
            if not any(w in fr[0] for w in ('futex', 'pthread_cond', 'poll', 'epoll', 'nanosleep', 'sigtimed', 'clock_nanosleep', 'sem_', 'select', 'read')):
                busy[(name.group(0)[:60] if name else '?') + ' :: ' + ' < '.join(fr[:3])] += 1
print('main thread samples', n)
for k, v in main.most_common(int(sys.argv[2]) if len(sys.argv) > 2 else 30): print(v, k[:300])
print('--- functions on the main thread (inclusive)')
for k, v in top.most_common(60): print(v, k[:150])
print('--- busy other threads')
for k, v in busy.most_common(15): print(v, k[:250])
