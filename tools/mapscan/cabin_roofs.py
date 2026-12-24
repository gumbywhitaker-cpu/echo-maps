"""Cabin village (WheatleyMF Small Village, around (470, 694)): the 8 cabins' roofs were stored as twig-grade
building meshes (the stick-frame look). Each roof.twig.* piece becomes the matching roof.wood.* piece at exactly the
same position, angle and scale, so the set of roof pieces stays the same; no cabin moves. Exact duplicates (same piece,
same spot, same angle) are dropped and every roof slot is checked to carry at most one end cap.
Usage: cabin_roofs.py SRC DST"""
import sys,os,json,math,struct,time,collections
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import rmap
SRC,DST=sys.argv[1:3]
NAMES={int(k):v for k,v in json.load(open(os.path.join(HERE,'allnames.json'))).items()}; BYNAME={v:k for k,v in NAMES.items()}
VIL='Monument|67511|v7_clean/v7_village_clean.prefab'
def wv(v):
    o=bytearray()
    while True:
        c=v&0x7f; v>>=7
        if v: o.append(c|0x80)
        else: o.append(c); return bytes(o)
def fld(f,b): return wv((f<<3)|2)+wv(len(b))+b
def fvec(f,v): return fld(f,b''.join(wv((k<<3)|5)+struct.pack('<f',float(x)) for k,x in zip((1,2,3),v)))
def enc_prefab(p): return fld(1,p['category'].encode())+wv(2<<3)+wv(p['id'])+fvec(3,p['pos'])+fvec(4,p['rot'])+fvec(5,p['scale'])
ver,ts,d=rmap.load(SRC); M=rmap.parse(d)
top=[(f,wt,bytes(v) if wt==2 else v) for f,wt,v in rmap.fields(d)]
pidx=[k for k,(f,_,_) in enumerate(top) if f==3]; assert len(pidx)==len(M['prefabs'])
log={'swapped':[],'duplicates_found':0,'slots_with_both_end_caps':0}
seen=set(); slots=collections.defaultdict(set)
for k,p in zip(pidx,M['prefabs']):
    nm=NAMES.get(p['id'],'')
    if p['category']!=VIL or '/roof/roof.twig.' not in nm: continue
    key=(p['id'],)+tuple(round(v,2) for v in p['pos'])+tuple(round(v,1) for v in p['rot'])
    if key in seen: log['duplicates_found']+=1
    seen.add(key)
    slots[tuple(round(v,1) for v in p['pos'])+(round(p['rot'][1]),)].add(nm.rsplit('/',1)[-1])
    new=BYNAME[nm.replace('roof.twig.','roof.wood.')]
    top[k]=(3,2,enc_prefab(dict(p,id=new))); log['swapped'].append({'from':nm.rsplit('/',1)[-1],'to':NAMES[new].rsplit('/',1)[-1],'pos':p['pos']})
log['slots_with_both_end_caps']=sum(1 for v in slots.values() if {'roof.twig.top.line.end.left.prefab','roof.twig.top.line.end.right.prefab'}<=v)
assert log['duplicates_found']==0 and log['slots_with_both_end_caps']==0, log
body=bytearray()
for f,wt,v in top:
    if wt==2: body+=fld(f,v)
    elif wt==0: body+=wv(f<<3)+wv(v)
    else: body+=wv((f<<3)|wt)+bytes(v)
open(DST,'wb').write(struct.pack('<I',ver)+struct.pack('<q',int(time.time()*1000))+rmap.lz4net_encode(bytes(body)))
json.dump(log,open(DST+'.changes.json','w'),indent=1)
print(json.dumps({'swapped':len(log['swapped']),'by_type':collections.Counter(s['to'] for s in log['swapped']),'duplicates':log['duplicates_found'],'slots_with_both_caps':log['slots_with_both_end_caps']}))
