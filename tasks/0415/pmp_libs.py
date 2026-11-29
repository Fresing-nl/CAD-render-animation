"""Classify each main-thread sample by the library of its innermost frames (stripped Blender: addresses only)."""
import re, sys, collections, bisect
maps = []
for ln in open(sys.argv[1] + '.maps'):
    p = ln.split()
    a, b = (int(x, 16) for x in p[0].split('-'))
    maps.append((a, b, p[5] if len(p) > 5 else '[anon]'))
maps.sort()
starts = [m[0] for m in maps]
def lib(addr):
    i = bisect.bisect_right(starts, addr) - 1
    if i >= 0 and maps[i][0] <= addr < maps[i][1]:
        return maps[i][2].split('/')[-1]
    return '[?]'
txt = open(sys.argv[1] + '.stacks').read()
inner = collections.Counter(); path = collections.Counter(); anyc = collections.Counter()
N = 0
for s in txt.split('=====SAMPLE'):
    fr = re.findall(r'#\d+\s+(0x[0-9a-f]+) in (\S+)', s)
    f0 = re.findall(r'#0\s+(?:(0x[0-9a-f]+) in )?(\S+)', s)
    if not f0: continue
    N += 1
    libs = []
    if f0[0][0]:
        libs.append(lib(int(f0[0][0], 16)))
    else:
        libs.append(f0[0][1])
    libs += [lib(int(a, 16)) if n == '??' else n for a, n in fr]
    inner[libs[0]] += 1
    # first non-blender lib reached from blender: the chain of libraries
    chain = []
    for l in libs:
        if not chain or chain[-1] != l: chain.append(l)
    path[' < '.join(chain[:5])] += 1
    for l in set(libs): anyc[l] += 1
print('samples', N)
print('--- innermost library'); [print(v, k) for k, v in inner.most_common(12)]
print('--- library chains'); [print(v, k) for k, v in path.most_common(15)]
print('--- library anywhere on the stack'); [print(v, k) for k, v in anyc.most_common(15)]
