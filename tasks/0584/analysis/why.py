import re,glob,collections,os,json
S=__import__('os').environ.get('RAW', '/tmp/0584-raw')
cat=collections.Counter(); files=collections.Counter(); per={}
for f in glob.glob(S+'/prelog/*.txt'):
    rid=os.path.basename(f)[:-4]
    L=[l for l in open(f) if '**Mode:' in l]
    if not L: continue
    l=L[0]
    m=re.search(r'Mode: (\w+)',l).group(1)
    if m!='full': c=m
    elif "'[full run]' in the commit" in l: c='[full run] in message'
    elif 'ran green, but main brought' in l:
        c='main brought a core shared file'
        for x in re.findall(r'main brought ([^–]*)',l):
            for y in re.findall(r'([\w/\.]+) is shared',x): files['core:'+y]+=1
    elif 'no green commit of this branch' in l:
        inner=re.search(r'version \((.*)\) – not a lane',l)
        inner=inner.group(1) if inner else ''
        first=inner.split('; ')[0]
        if 'conflict in' in first:
            c='conflict settled by hand'
            for y in re.findall(r'conflict in (.*?) with main',first)[0].split(', '): files['conf:'+y.strip()]+=1
        elif 'changes' in first: c='code beyond the merge'
        elif 'no run' in first: c='G had no run'
        else: c='other'
    else: c='other'
    cat[c]+=1; per[rid]=c
print(cat); 
for k,v in files.most_common(25): print(v,k)
json.dump(per,open(S+'/why.json','w'))
