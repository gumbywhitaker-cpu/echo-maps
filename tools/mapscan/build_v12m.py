# v12m = v12l + a wooden chapel in Haven town (E11), built from vanilla Rust prefabs.
import sys, struct, time, math, hashlib, json, numpy as np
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
def hid(s): return struct.unpack('<I',hashlib.md5(s.encode()).digest()[:4])[0]
top=[(f,wt,bytes(v) if wt==2 else v) for f,wt,v in rmap.fields(data)]
maps={}
for k,(f,wt,v) in enumerate(top):
    if f==2:
        for g,_,x in rmap.fields(v):
            if g==1: maps[bytes(x).decode()]=k
S=[v for f,wt,v in top if f==1][0]
def mapdata(name):
    for g,_,x in rmap.fields(top[maps[name]][2]):
        if g==2: return bytes(x)
def setmap(name,b): top[maps[name]]=(2,2,fld(1,name.encode())+fld(2,b))
r=2049; cs=S/(r-1)
H=-500+np.frombuffer(mapdata('height'),'<u2').reshape(r,r).astype(np.float64)/32766*1000; H0=H.copy()
def enc(Hm): return np.clip(np.round((Hm+500)/1000*32766),0,65535).astype('<u2')
log=[]
# ---------------- site
B=41.9; t=math.radians(B)
ux=np.array([math.cos(t),-math.sin(t)]); uz=np.array([math.sin(t),math.cos(t)])
C=np.array([-1213.3,119.0]); Y0=14.05
HALF_X,HALF_Z,SKIRT=9.0,20.5,6.0
jj,ii=np.meshgrid(np.arange(r),np.arange(r))
i0,i1=int((C[1]-40+S/2)/cs),int((C[1]+40+S/2)/cs); j0,j1=int((C[0]-40+S/2)/cs),int((C[0]+40+S/2)/cs)
X=jj[i0:i1,j0:j1]*cs-S/2-C[0]; Z=ii[i0:i1,j0:j1]*cs-S/2-C[1]
LA=np.abs(X*ux[0]+Z*ux[1]); LB=np.abs(X*uz[0]+Z*uz[1])
d=np.hypot(np.maximum(LA-HALF_X,0),np.maximum(LB-HALF_Z,0))
w=np.clip(1-d/SKIRT,0,1); w=w*w*(3-2*w)
sub=H[i0:i1,j0:j1]; before=(sub[d==0].min(),sub[d==0].max())
H[i0:i1,j0:j1]=sub*(1-w)+Y0*w
log.append(f'chapel pad: ground under the chapel set to {Y0} m (was {before[0]:.2f}..{before[1]:.2f} m), blended out over {SKIRT:.0f} m')
# ---------------- prefabs
CAT='Haven:Church'
P='assets/bundled/prefabs/'; Cn='assets/content/'
ids={
 'barn':Cn+'structures/wooden_buildings/wooden_building_f.prefab',
 'barn_int':Cn+'structures/wooden_buildings/wooden_building_f_int.prefab',
 'doors':Cn+'structures/wooden_buildings/wooden_building_f_barn_doors.prefab',
 'chair':Cn+'props/wooden_furniture/chair_b.prefab',
 'table':Cn+'props/wooden_furniture/tabledoor.prefab',
 'candle1':Cn+'props/candles/candlegroup1_lit.prefab',
 'candle2':Cn+'props/candles/candlegroup2_lit.prefab',
 'candleset':Cn+'props/light_fixtures/v2/largecandleset_static.prefab',
 'pillar':Cn+'building/parts/static/pillar.wood.prefab',
 'rug':Cn+'props/misc_dressing_props/rug.prefab',
 'lantern_pillar':Cn+'props/light_fixtures/v2/plight.lantern.pillar.prefab',
}
known=set(l.strip() for l in open('/home/claude/scan/allprefabs.txt'))
for k,v in ids.items(): assert v in known, v
items=[]
def put(name,lx,ly,lz,yaw=0.0,rx=0.0,rz=0.0,sc=(1,1,1)):
    w2=C+lx*ux+lz*uz
    items.append((name,(float(w2[0]),Y0+ly,float(w2[1])),(rx,(B+yaw)%360,rz),sc))
put('barn',0,0,0); put('barn_int',0,0,0)
put('doors',0,0,18); put('doors',0,0,-18,180)
# pews: two blocks of chairs either side of a centre aisle, facing the altar (-z)
for row,lz in enumerate(np.arange(-8.5,10.6,1.6)):
    for lx in (-4.4,-3.6,-2.8,-2.0, 2.0,2.8,3.6,4.4):
        put('chair',lx,0,float(lz),180)
# aisle runner
for lz in (-6,-2,2,6,10): put('rug',0,0.01,lz,90)
# altar
put('table',0,0,-13.0,90)
put('candleset',0,0.85,-13.0,0)
put('candle1',-0.7,0.85,-13.0,0); put('candle2',0.7,0.85,-13.0,0)
put('candle2',-2.2,0,-14.5,0); put('candle1',2.2,0,-14.5,0)
# wooden cross behind the altar
put('pillar',0,0,-16.3,0,sc=(0.8,1.1,0.8))
put('pillar',0.75,2.15,-16.3,0,rz=90,sc=(0.8,0.5,0.8))
# lantern posts at the front door
put('lantern_pillar',-3.0,0,20.5,0); put('lantern_pillar',3.0,0,20.5,0)
# a big cross out front, so it reads as a church from the street
put('pillar',0,0,23.0,0,sc=(1.0,1.6,1.0))
put('pillar',1.1,3.2,23.0,0,rz=90,sc=(1.0,0.73,1.0))
for name,pos,rot,sc in items:
    b=fld(1,CAT.encode())+wv((2<<3)|0)+wv(hid(ids[name]))+fvec(3,pos)+fvec(4,rot)+fvec(5,sc)
    top.append((3,2,b))
log.append(f'chapel: {len(items)} vanilla prefabs added under {CAT} at ({C[0]}, {Y0}, {C[1]}) facing yaw {B}')
hb=enc(H).tobytes(); setmap('height',hb); setmap('terrain',hb)
log.append(f'height cells changed: {(enc(H)!=enc(H0)).sum()}')
# keep field order: prefabs (3) must sit with the other prefabs? protobuf repeated fields may interleave; keep ours after the last 3
order=[]; extra=[x for x in top if False]
body=bytearray()
last3=max(k for k,(f,_,_) in enumerate(top[:len(top)-len(items)]) if f==3)
newp=top[len(top)-len(items):]; base=top[:len(top)-len(items)]
seq=base[:last3+1]+newp+base[last3+1:]
for f,wt,v in seq:
    if wt==2: body+=fld(f,v)
    elif wt==0: body+=wv(f<<3)+wv(v)
    else: body+=wv((f<<3)|wt)+bytes(v)
open(DST,'wb').write(struct.pack('<I',ver)+struct.pack('<q',int(time.time()*1000))+rmap.lz4net_encode(bytes(body)))
json.dump({'log':log,'items':[(n,p,r,s) for n,p,r,s in items]},open(DST+'.log.json','w'),indent=1)
print('\n'.join(log))
