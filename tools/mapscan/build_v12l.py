import sys, struct, time, math, hashlib, json, numpy as np
from scipy import ndimage
sys.path.insert(0,'/home/claude/scan'); import rmap
SRC=sys.argv[1]; DST=sys.argv[2]
raw=open(SRC,'rb').read(); ver=struct.unpack('<I',raw[:4])[0]; data=rmap.lz4net_decode(raw,12)
def wv(v):
    o=bytearray()
    while True:
        c=v&0x7f; v>>=7
        if v: o.append(c|0x80)
        else: o.append(c); return bytes(o)
def fld(f,b): return wv((f<<3)|2)+wv(len(b))+b
def fvec(f,v): return fld(f, b''.join(wv((k<<3)|5)+struct.pack('<f',x) for k,x in zip((1,2,3),v)))
top=[]  # (field, wt, value raw)
for f,wt,v in rmap.fields(data): top.append((f,wt,bytes(v) if wt==2 else v))
log=[]
# ---- decode pieces we need
maps={}; prefabs=[]; paths=[]
for k,(f,wt,v) in enumerate(top):
    if f==2:
        m={}
        for g,_,x in rmap.fields(v):
            if g==1: m['name']=bytes(x).decode()
        maps[m['name']]=k
    elif f==3:
        p={'k':k,'category':'','id':0,'pos':(0,0,0),'rot':(0,0,0),'scale':(1,1,1)}
        for g,_,x in rmap.fields(v):
            if g==1: p['category']=bytes(x).decode(errors='replace')
            elif g==2: p['id']=x
            elif g==3: p['pos']=rmap.vec(x)
            elif g==4: p['rot']=rmap.vec(x)
            elif g==5: p['scale']=rmap.vec(x)
        prefabs.append(p)
    elif f==4:
        nm=None; nodes=[]
        for g,_,x in rmap.fields(v):
            if g==1: nm=bytes(x).decode()
            elif g==15: nodes.append(rmap.vec(x))
        paths.append({'k':k,'name':nm,'nodes':nodes})
def mapdata(name):
    for g,_,x in rmap.fields(top[maps[name]][2]):
        if g==2: return bytes(x)
def setmap(name, b):
    top[maps[name]]=(2,2,fld(1,name.encode())+fld(2,b))
S=None
for f,wt,v in top:
    if f==1: S=v
r=2049; cs=S/(r-1)
Hs=np.frombuffer(mapdata('height'),'<u2').reshape(r,r).astype(np.float64)
H=-500+Hs/32766*1000; H0=H.copy()
def enc(Hm): return np.clip(np.round((Hm+500)/1000*32766),0,65535).astype('<u2')
kill=set(); edits={}
# 1. exact duplicate prefabs
seen={}
for p in prefabs:
    key=(p['id'],p['category'])+tuple(round(x,3) for x in p['pos'])+tuple(round(x,2)%360 for x in p['rot'])+tuple(round(x,4) for x in p['scale'])
    if key in seen: kill.add(p['k'])
    else: seen[key]=p['k']
log.append(f'removed {len(kill)} stacked duplicate prefabs')
# 2. inland pools to fill (centre x,z ; threshold)
def wxz(i,j): return j*cs-S/2, i*cs-S/2
lab,n=ndimage.label(H<0.5)
edge=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))-{0}
def comp_at(x,z):
    i=int(round((z+S/2)/cs)); j=int(round((x+S/2)/cs))
    best=None
    for di in range(-15,16):
        for dj in range(-15,16):
            L=lab[i+di,j+dj]
            if L and L not in edge:
                d=di*di+dj*dj
                if best is None or d<best[0]: best=(d,L)
    return best[1]
T_FILL=0.6
topo=np.frombuffer(mapdata('topology'),'<i4').reshape(2048,2048).copy()
for nm,(x,z) in {'I18 puddle':(-620,-985),'Q8 hole':(588,623)}.items():
    L=comp_at(x,z); m=lab==L
    ring=ndimage.binary_dilation(m,iterations=4)&~m
    before=H[m].min()
    H[m]=np.maximum(H[m],T_FILL)
    # soften the edge ring a little
    H[ring]=np.maximum(H[ring],(H[ring]+T_FILL)/2)
    # clear ocean/oceanside topology flags on those cells (topology grid 2048)
    ii,jj=np.where(ndimage.binary_dilation(m,iterations=2))
    ti=np.clip((ii*2048//2049),0,2047); tj=np.clip((jj*2048//2049),0,2047)
    topo[ti,tj]&=~(128|256)
    log.append(f'{nm}: filled {m.sum()*cs*cs:.0f} m2 of ground that sat below sea level (lowest {before:.1f} m) up to {T_FILL} m')
# 3. Road 14 dip near the inlet at I6
rd=[p for p in paths if p['name']=='Road 14'][0]; N=np.array(rd['nodes'])
def sampleH(Hm,x,z):
    j=(x+S/2)/cs; i=(z+S/2)/cs; j0=int(j); i0=int(i); fj=j-j0; fi=i-i0
    return Hm[i0,j0]*(1-fj)*(1-fi)+Hm[i0,j0+1]*fj*(1-fi)+Hm[i0+1,j0]*(1-fj)*fi+Hm[i0+1,j0+1]*fj*fi
g0=np.array([sampleH(H,n[0],n[2]) for n in N]); low=np.where(g0<1.0)[0]
lo,hi=max(low.min()-3,0),min(low.max()+3,len(N)-1)
seg=N[lo:hi+1]
TARGET=1.2
jj,ii=np.meshgrid(np.arange(r),np.arange(r))
bx0,bx1=seg[:,0].min()-30,seg[:,0].max()+30; bz0,bz1=seg[:,2].min()-30,seg[:,2].max()+30
i0,i1=int((bz0+S/2)/cs),int((bz1+S/2)/cs)+1; j0,j1=int((bx0+S/2)/cs),int((bx1+S/2)/cs)+1
X=jj[i0:i1,j0:j1]*cs-S/2; Z=ii[i0:i1,j0:j1]*cs-S/2
D=np.full(X.shape,1e9)
for a,b in zip(seg[:-1],seg[1:]):
    ax,az,bx,bz=a[0],a[2],b[0],b[2]; dx,dz=bx-ax,bz-az; L2=dx*dx+dz*dz
    t=np.clip(((X-ax)*dx+(Z-az)*dz)/L2,0,1); D=np.minimum(D,np.hypot(X-(ax+t*dx),Z-(az+t*dz)))
wgt=np.clip((22-D)/10,0,1)   # full lift within 12 m of road centre, fading to nothing at 22 m
sub=H[i0:i1,j0:j1]
H[i0:i1,j0:j1]=np.maximum(sub, sub+(np.maximum(TARGET,sub)-sub)*wgt)
newN=N.copy()
for k in range(lo,hi+1):
    gnew=sampleH(H,N[k,0],N[k,2]); newN[k,1]=max(N[k,1], gnew+0.1)
log.append(f'Road 14: lifted {hi-lo+1} nodes ({lo}..{hi}) and the ground under them out of the sea; road was {g0[low].min():.1f}..{g0[low].max():.1f} m, now {newN[lo:hi+1,1].min():.1f}..{newN[lo:hi+1,1].max():.1f} m')
# rewrite Road 14 path: replace node fields (15) keeping every other field as-is
out=bytearray()
for g,gwt,x in rmap.fields(top[rd['k']][2]):
    if g==15: continue
    if gwt==2: out+=fld(g,bytes(x))
    elif gwt==0: out+=wv((g<<3)|0)+wv(x)
    elif gwt==5: out+=wv((g<<3)|5)+bytes(x)
    elif gwt==1: out+=wv((g<<3)|1)+bytes(x)
# nodes must come in order; protobuf allows interleaving but keep them where field 15 sits: append then re-add later fields? simpler: rebuild in field order
fields=[(g,gwt,bytes(x) if gwt in (1,2,5) else x) for g,gwt,x in rmap.fields(top[rd['k']][2])]
out=bytearray(); nodes_done=False
for g,gwt,x in fields:
    if g==15:
        if not nodes_done:
            for n in newN: out+=fvec(15,n)
            nodes_done=True
        continue
    if gwt==2: out+=fld(g,x)
    elif gwt==0: out+=wv((g<<3)|0)+wv(x)
    else: out+=wv((g<<3)|gwt)+x
top[rd['k']]=(4,2,bytes(out))
# 4. negative scale on symmetric box prefabs (cube_tiled_wood_*, ladder_trigger)
def hid(s): return struct.unpack('<I',hashlib.md5(s.encode()).digest()[:4])[0]
boxy={hid(f'assets/bundled/prefabs/modding/cubes/tiled/cube_tiled_wood_0{i}.prefab') for i in range(1,6)}|{hid('assets/bundled/prefabs/modding/volumes_and_triggers/ladder_trigger.prefab')}
nfix=0
for p in prefabs:
    if p['id'] in boxy and min(p['scale'])<0 and p['k'] not in kill:
        sc=tuple(abs(s) for s in p['scale'])
        b=fld(1,p['category'].encode())+wv((2<<3)|0)+wv(p['id'])+fvec(3,p['pos'])+fvec(4,p['rot'])+fvec(5,sc)
        top[p['k']]=(3,2,b); nfix+=1
log.append(f'flipped {nfix} mirrored box pieces to plain scale (clears the BoxCollider negative-scale warnings)')
# write terrain layers back
hb=enc(H).tobytes(); setmap('height',hb); setmap('terrain',hb); setmap('topology',topo.astype('<i4').tobytes())
changed=(np.abs(enc(H).astype(int)-enc(H0).astype(int))>0).sum(); log.append(f'height cells changed: {changed}')
# serialise
body=bytearray()
for k,(f,wt,v) in enumerate(top):
    if k in kill: continue
    if wt==2: body+=fld(f,v)
    elif wt==0: body+=wv((f<<3))+wv(v)
    else: body+=wv((f<<3)|wt)+bytes(v)
ts=int(time.time()*1000)
open(DST,'wb').write(struct.pack('<I',ver)+struct.pack('<q',ts)+rmap.lz4net_encode(bytes(body)))
json.dump(log,open(DST+'.log.json','w'),indent=1)
print('\n'.join(log))
