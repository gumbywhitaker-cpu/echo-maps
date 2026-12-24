# Cayleon v10 -> v10b: put back the doors and window bars that the "clean" villa copies dropped (taken from v12l's Villa)
import json,collections,sys,math,struct,hashlib,time,numpy as np
sys.path.insert(0,'/home/claude/echo-maps/tools/mapscan'); import rmap
SRC,OLD,DST=sys.argv[1:4]
names={int(k):v for k,v in json.load(open('/home/claude/work/allnames.json')).items()}
nm=lambda i: names.get(i,str(i)).rsplit('/',1)[-1]
KEEP={'door.hinged.industrial_a_g.prefab','door.hinged.wood.static.prefab','door.hinged.security.blue.prefab','wall.window.bars.metal.prefab'}
def wv(v):
    o=bytearray()
    while True:
        c=v&0x7f; v>>=7
        if v: o.append(c|0x80)
        else: o.append(c); return bytes(o)
def fld(f,b): return wv((f<<3)|2)+wv(len(b))+b
def fvec(f,v): return fld(f,b''.join(wv((k<<3)|5)+struct.pack('<f',x) for k,x in zip((1,2,3),v)))
ver,ts,d=rmap.load(SRC); C=rmap.parse(d)
_,_,d2=rmap.load(OLD); L=rmap.parse(d2)
A=[p for p in L['prefabs'] if p['category']==':Villa::']
ca=collections.Counter(p['id'] for p in A)
added=[];report=[]
for cat in ['Monument|130032|v10_villa_clean.asset','Monument|131983|v10_villa_clean.asset']:
    B=[p for p in C['prefabs'] if p['category']==cat]; cb=collections.Counter(p['id'] for p in B)
    u=[i for i in ca if ca[i]==1 and cb.get(i)==1]
    PA=[next(p for p in A if p['id']==i) for i in u]; PB=[next(p for p in B if p['id']==i) for i in u]
    a2=np.array([[p['pos'][0],p['pos'][2]] for p in PA]); b2=np.array([[p['pos'][0],p['pos'][2]] for p in PB])
    ma,mb=a2.mean(0),b2.mean(0); U,S,Vt=np.linalg.svd((a2-ma).T@(b2-mb)); R=(U@Vt).T
    assert np.linalg.det(R)>0
    mis=np.abs((a2-ma)@R.T+mb-b2).max(); dy=np.array([q['pos'][1]-p['pos'][1] for p,q in zip(PA,PB)])
    dyaw=np.array([((q['rot'][1]-p['rot'][1])%360) for p,q in zip(PA,PB) if abs(p['rot'][0])<1 and abs(p['rot'][2])<1])
    yaw=float(np.median(dyaw)); assert mis<0.01 and np.ptp(dy)<0.01 and np.ptp(dyaw)<0.5, (mis,np.ptp(dy),np.ptp(dyaw))
    n=0
    for p in A:
        if nm(p['id']) not in KEEP: continue
        xy=(np.array([p['pos'][0],p['pos'][2]])-ma)@R.T+mb
        pos=(float(xy[0]),float(p['pos'][1]+dy[0]),float(xy[1])); rot=(p['rot'][0],(p['rot'][1]+yaw)%360,p['rot'][2])
        # skip if something of same id already there
        if any(q['id']==p['id'] and math.dist(q['pos'],pos)<0.3 for q in B): continue
        added.append((3,2,fld(1,cat.encode())+wv((2<<3)|0)+wv(p['id'])+fvec(3,pos)+fvec(4,rot)+fvec(5,p['scale']))); n+=1
    report.append((cat,round(float(mis),4),round(float(dy[0]),2),round(yaw,1),n))
top=[(f,wt,bytes(v) if wt==2 else v) for f,wt,v in rmap.fields(d)]
last=max(k for k,(f,_,_) in enumerate(top) if f==3)
top=top[:last+1]+added+top[last+1:]
body=bytearray()
for f,wt,v in top:
    if wt==2: body+=fld(f,v)
    elif wt==0: body+=wv(f<<3)+wv(v)
    else: body+=wv((f<<3)|wt)+bytes(v)
open(DST,'wb').write(struct.pack('<I',ver)+struct.pack('<q',int(time.time()*1000))+rmap.lz4net_encode(bytes(body)))
print(report,'added',len(added))
