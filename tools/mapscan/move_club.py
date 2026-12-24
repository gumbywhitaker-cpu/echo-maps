"""v10c -> v10d TEST copy (never live): the beach club is lowered to the water, as Nick chose on 24 Dec.
Katalaner's Beach Club v1.0.0 is built for sea level (its rowboat floats at the water line, its boardwalk meets the
shore at height 0), but the map had it on the island top ~9.7 m up, with its beach side facing inland (east).
 I. Every club piece (prefabs, RustEdit entities, monument record) is turned 180 deg about (183.8, 2193.7), moved
    DZ m north and lowered 9.67 m, so the pack's own sea level sits on the map's sea level and its beach faces the
    west bay. Ground props are set on the new ground.
 J. Ground: within CORE m of a club piece, and on the pack's beach and sea, the ground follows the pack's own height
    file (its deep sea becomes at least 3.5 m deep; the existing sea floor is never dug deeper or raised), so the club sits in a cove cut into the island's west side. Around it the island is cut into a slope of at most SLOPE deg; nothing within KEEP m of Raven's villa
    changes, so every villa door keeps its ground. Ground is only ever lowered outside the club square.
 K. Paint and flags in the changed ground: pack splat inside the square, sand below 1.5 m and rock on steep cut
    faces outside it; topology gets Beach (0..2 m) or Ocean (<0 m) and loses Field/Forest there.
 L. Rocks and walkway pieces outside the club whose ground moved keep the same height above the new ground.
 M. Pack pieces the club still lacks are put back (the tall palm skipped in v10c because its spot was sea).
Usage: move_club.py SRC DST PACK_DIR   (PACK_DIR holds the pack's .prefab and its .heights/.splat0/.splat1 files;
the pack is not in the repo: its licence forbids redistribution)."""
import sys,os,json,math,struct,time,glob,numpy as np
from scipy import ndimage
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import rmap
SRC,DST,PACKDIR=sys.argv[1:4]
DZ=float(os.environ.get('DZ',16)); SLOPE=float(os.environ.get('SLOPE',28)); KEEP=4.0; CORE=10.0
PIV=np.array([183.8,2193.7]); DY=9.67
NAMES={int(k):v for k,v in json.load(open(os.path.join(HERE,'allnames.json'))).items()}
base=lambda i: NAMES.get(i,'').rsplit('/',1)[-1]
CLUB='Monument|133934|BeachClub_v10.asset'; VILLA='Monument|130032|v10_villa_clean.asset'
GROUNDPROP=('cracks','palm','junkpile','hay','grass','bush','decal','sand_','rock','driftwood','seaweed')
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
midx={}
for k,(f,wt,v) in enumerate(top):
    if f==2:
        for g,_,x in rmap.fields(v):
            if g==1: midx[bytes(x).decode()]=k
LB={m['name']:bytes(m['data']) for m in M['maps']}
dec=lambda b:np.frombuffer(b,'<u2').reshape(4097,4097).astype(np.float64)/32766*1000-500
T0=dec(LB['terrain']); cell=5000/4096
gi=lambda v:(v+2500)/5000*4096
X,Z=np.meshgrid(np.arange(4097)*cell-2500,np.arange(4097)*cell-2500)
# --- pack
pk=glob.glob(os.path.join(PACKDIR,'*.prefab'))[0]
hp=np.array(Image.open(pk+'.heights')).astype(np.int32)
HP=((hp[...,2]<<8)|hp[...,0]).astype(np.int16).astype(np.float64)*1000/32766
SP=np.concatenate([np.array(Image.open(pk+'.splat0')),np.array(Image.open(pk+'.splat1'))],-1).astype(float)  # 8 channels
n=HP.shape[0]; HALF,CX,CZ=53.0,-6.0,2.0; PC=2*HALF/n   # fitted on the pack's ground props (orientation: rows flipped)
XF=json.load(open(os.path.join(os.path.dirname(pk),'..','..','xf.json'))) if os.path.exists(os.path.join(os.path.dirname(pk),'..','..','xf.json')) else None
PP=rmap.parse(rmap.lz4net_decode(open(pk,'rb').read(),4))['prefabs']
CB=[p for p in M['prefabs'] if p['category']==CLUB]
# pack local -> current world: rigid fit on ids unique in both
from collections import Counter
ca=Counter(p['id'] for p in PP); cb=Counter(p['id'] for p in CB)
uu=[i for i in ca if ca[i]==1 and cb.get(i)==1]
a2=np.array([[next(p for p in PP if p['id']==i)['pos'][k] for k in (0,2)] for i in uu]); b2=np.array([[next(p for p in CB if p['id']==i)['pos'][k] for k in (0,2)] for i in uu])
ma,mb=a2.mean(0),b2.mean(0); U_,S_,Vt_=np.linalg.svd((a2-ma).T@(b2-mb)); R=(U_@Vt_).T
assert np.linalg.det(R)>0 and np.abs((a2-ma)@R.T+mb-b2).max()<0.01
dyp=float(np.median([next(p for p in CB if p['id']==i)['pos'][1]-next(p for p in PP if p['id']==i)['pos'][1] for i in uu])); assert abs(dyp-DY)<0.05,dyp
mv=lambda W: 2*PIV-W+np.array([0,DZ])                 # current world xz -> new world xz (self-inverse turn + shift)
inv=lambda N: 2*PIV-(N-np.array([0,DZ]))
log={'pivot':PIV.tolist(),'dz':DZ,'dy':-DY,'slope_deg':SLOPE}
# --- J ground
NW=np.stack([X.ravel(),Z.ravel()],1)
box=(X>60)&(X<330)&(Z>2100)&(Z<2340); bi=np.where(box.ravel())[0]
L=(inv(NW[bi])-mb)@R+ma                                # pack local xz
col=(L[:,0]-CX+HALF)/PC-0.5; row=(n-1)-((L[:,1]-CZ+HALF)/PC-0.5)
ins=(col>=0)&(col<=n-1)&(row>=0)&(row<=n-1)
S=np.zeros(T0.shape,bool); S.ravel()[bi[ins]]=True
tgt=np.full(T0.shape,np.nan); tgt.ravel()[bi[ins]]=ndimage.map_coordinates(HP,[row[ins],col[ins]],order=1)
deep=S&(tgt<-3.5); tgt[deep]=np.minimum(T0[deep],np.maximum(tgt[deep],-3.5))   # the pack's deep sea: never dug below 3.5 m, existing sea floor kept
VP=np.array([p['pos'] for p in M['prefabs'] if p['category']==VILLA])
K=np.zeros(T0.shape,bool)
for x,_,z in VP: K[int(round(gi(z))),int(round(gi(x)))]=True
K=ndimage.binary_dilation(K,iterations=int(math.ceil(KEEP/cell))+1)
K=ndimage.binary_fill_holes(K); K[~box]=False
# the pack's ground is used where it matters: within CORE m of a club piece, and its beach and sea (below 0.3 m).
# Elsewhere in its square the island rises back at SLOPE, so the club sits in a cove cut into the island's west side
# instead of a flat plain with thin ridges left along the shore.
CP_new=np.array([mv(np.array([p['pos'][0],p['pos'][2]])) for p in M['prefabs'] if p['category']==CLUB])
near=np.zeros(T0.shape,bool)
for x,z in CP_new: near[int(round(gi(z))),int(round(gi(x)))]=True
near=ndimage.binary_dilation(near,iterations=int(CORE/cell))
S=S&(near|(tgt<0.3)); tgt[~S]=np.nan
s=math.tan(math.radians(SLOPE))*cell                   # metres per cell
dS,iS=ndimage.distance_transform_edt(~S,return_indices=True); RS=np.where(S,tgt,0); RS=RS[iS[0],iS[1]]+s*dS
dK,iK=ndimage.distance_transform_edt(~K,return_indices=True); RK=T0[iK[0],iK[1]]-s*dK
T=T0.copy()
out=box&~S&~K
T[out]=np.minimum(T0[out],np.maximum(RS[out],RK[out]))
T[S]=np.maximum(tgt[S],np.where(RK[S]<T0[S],RK[S],-1e9))   # pack ground, raised only where it would undercut the villa slope
T[K]=T0[K]
# soften steps left under water at the edge of the cut (no club piece needs a sea floor shape)
chg=ndimage.binary_dilation(np.abs(T-T0)>0.05,iterations=4)&box&~K&(T<-1)
T[chg]=np.clip(ndimage.gaussian_filter(T,2.0)[chg],T[chg]-1.5,T[chg]+1.5)
# --- I move the club
newp={}; ground=lambda x,z:float(ndimage.map_coordinates(T,[[gi(z)],[gi(x)]],order=1)[0])
oground=lambda x,z:float(ndimage.map_coordinates(T0,[[gi(z)],[gi(x)]],order=1)[0])
def move(pos,rot,pid):
    x,y,z=pos; nx,nz=mv(np.array([x,z])); ny=y-DY
    if any(g in base(pid) for g in GROUNDPROP):
        gn=ground(nx,nz)
        if abs(ny-gn)>0.5: ny=gn+max(-0.3,min(0.3,y-oground(x,z)))
    return (float(nx),float(ny),float(nz)),(rot[0],(rot[1]+180)%360,rot[2])
for k,p in zip(pidx,M['prefabs']):
    if p['category']==CLUB:
        ps,rt=move(p['pos'],p['rot'],p['id']); newp[k]=dict(p,pos=ps,rot=rt)
rk=midx['rustedit']
def get_entities():
    for g,_,x in rmap.fields(top[rk][2]):
        if g==2:
            for h,_,y in rmap.fields(bytes(x)):
                if h==4:
                    f={kk:bytes(v) for kk,_,v in rmap.fields(bytes(y))}
                    if f.get(1)==b'entities': return json.loads(f[2])
EN=get_entities(); n_ent_moved=0
for e in EN:
    if e['Category']==CLUB:
        P,Rt=e['Position'],e['Rotation']
        ps,rt=move((P['x'],P['y'],P['z']),(Rt['x'],Rt['y'],Rt['z']),e['PrefabID'])
        e['Position']=dict(zip('xyz',ps)); e['Rotation']=dict(zip('xyz',rt)); n_ent_moved+=1
# --- L other pieces whose ground moved
delta=T-T0; moved_other=[]
for k,p in zip(pidx,M['prefabs']):
    if p['category'] in (CLUB,VILLA): continue
    x,y,z=p['pos']
    if not(60<x<330 and 2100<z<2340): continue
    dd=float(ndimage.map_coordinates(delta,[[gi(z)],[gi(x)]],order=1)[0])
    if abs(dd)>0.3 and 'monument_marker' not in base(p['id']):
        q=dict(p,pos=(x,y+dd,z)); newp[k]=q; moved_other.append({'name':base(p['id']),'old':p['pos'],'new':q['pos']})
for e in EN:
    if e['Category'] in (CLUB,VILLA): continue
    P=e['Position']
    if 60<P['x']<330 and 2100<P['z']<2340:
        dd=float(ndimage.map_coordinates(delta,[[gi(P['z'])],[gi(P['x'])]],order=1)[0])
        if abs(dd)>0.3: P['y']+=dd; moved_other.append({'entity':e['UniqueId'],'dy':dd})
log['moved_other']=moved_other
# --- M missing pack pieces
CBn=[newp[k] for k,p in zip(pidx,M['prefabs']) if p['category']==CLUB]; CEn=[e for e in EN if e['Category']==CLUB]
dyaw=float(np.median([(next(p for p in CB if p['id']==i)['rot'][1]-next(p for p in PP if p['id']==i)['rot'][1])%360 for i in uu]))
ADD=[]; ADDE=[]
for p in PP:
    W=(np.array([p['pos'][0],p['pos'][2]])-ma)@R.T+mb; nx,nz=mv(W)
    if any(q['id']==p['id'] and math.hypot(q['pos'][0]-nx,q['pos'][2]-nz)<0.3 for q in CBn): continue
    if any(math.hypot(e['Position']['x']-nx,e['Position']['z']-nz)<0.5 for e in CEn): continue
    q={'category':CLUB,'id':p['id'],'pos':(float(nx),float(p['pos'][1]),float(nz)),'rot':(p['rot'][0],(p['rot'][1]+dyaw+180)%360,p['rot'][2]),'scale':p['scale']}
    (ADDE if base(p['id']).endswith('_entity.prefab') else ADD).append(q)
log['added_prefabs']=ADD; log['added_entities']=ADDE
tmpl=next(e for e in CEn if base(e['PrefabID']).endswith('_entity.prefab'))
uid=max(e['UniqueId'] for e in EN)+1; sib=max(e.get('SiblingIndex',0) for e in EN)+1; new_uids=[]
for q in ADDE:
    e=json.loads(json.dumps(tmpl)); e.update({'PrefabID':q['id'],'UniqueId':uid,'SiblingIndex':sib,'Position':dict(zip('xyz',q['pos'])),'Rotation':dict(zip('xyz',q['rot'])),'Scale':dict(zip('xyz',q['scale']))})
    EN.append(e); new_uids.append(uid); uid+=1; sib+=1
rv=top[rk][2]; outer=bytearray()
for g,w_,x in rmap.fields(rv):
    if g==2:
        inner=bytearray()
        for h,ww,y in rmap.fields(bytes(x)):
            if ww==2 and h==4 and dict((kk,bytes(v)) for kk,_,v in rmap.fields(bytes(y))).get(1)==b'entities':
                y=fld(1,b'entities')+fld(2,json.dumps(EN,separators=(',',':')).encode())
            inner+=fld(h,bytes(y)) if ww==2 else wv(h<<3)+wv(y)
        outer+=fld(g,bytes(inner))
    else: outer+=fld(g,bytes(x)) if w_==2 else wv(g<<3)+wv(x)
top[rk]=(2,2,bytes(outer))
for g,_,x in rmap.fields(top[midx['monumentrecords']][2]):
    if g==2: J=json.loads(bytes(x))
rec=next(r for r in J if ('|%d|'%r['Uid']) in CLUB)
npf=len(M['prefabs']); assert max(rec['Prefabs'])==npf-1,'club is not the last group'
nx,nz=mv(np.array([rec['Position']['x'],rec['Position']['z']]))
rec['Position']={'x':float(nx),'y':rec['Position']['y']-DY,'z':float(nz)}; rec['Rotation']['y']=(rec['Rotation']['y']+180)%360
rec['Prefabs']+=list(range(npf,npf+len(ADD))); rec['Entities']+=new_uids
top[midx['monumentrecords']]=(2,2,fld(1,b'monumentrecords')+fld(2,json.dumps(J,separators=(',',':')).encode()))
# --- K paint and flags
ch=np.abs(delta)>0.05; sres=2048
SPL=np.frombuffer(LB['splat'],'u1').reshape(8,sres,sres).copy()
TOP=np.frombuffer(LB['topology'],'<i4').reshape(sres,sres).copy()
Ts=T[::2,::2][:sres,:sres]; chs=ch[::2,::2][:sres,:sres]; Ss=S[::2,::2][:sres,:sres]
gy,gx=np.gradient(T,cell); slope=np.degrees(np.arctan(np.hypot(gx,gy)))[::2,::2][:sres,:sres]
Xs,Zs=X[::2,::2][:sres,:sres],Z[::2,::2][:sres,:sres]
ii=np.where(Ss&chs)
if len(ii[0]):
    L2=(inv(np.stack([Xs[ii],Zs[ii]],1))-mb)@R+ma
    c2=np.clip(np.round((L2[:,0]-CX+HALF)/PC-0.5),0,n-1).astype(int); r2=np.clip(np.round((n-1)-((L2[:,1]-CZ+HALF)/PC-0.5)),0,n-1).astype(int)
    v=SP[r2,c2,:].T; sm=v.sum(0); ok=sm>0
    v[:,ok]=v[:,ok]*255/sm[ok]; v=np.round(v).astype('u1')
    for c in range(8): SPL[c][ii[0][ok],ii[1][ok]]=v[c,ok]
oo=chs&~Ss
for msk,chn in ((oo&(Ts<1.5),2),(oo&(Ts>=1.5)&(slope>35),3)):
    SPL[:,msk]=0; SPL[chn][msk]=255
FIELD,BEACH,FOREST,FORESTSIDE,OCEAN=1,16,32,64,128
cm=chs
TOP[cm&(Ts<2)]&=~(FIELD|FOREST|FORESTSIDE)
TOP[cm&(Ts>=0)&(Ts<2)]|=BEACH
TOP[cm&(Ts<0)]|=OCEAN; TOP[cm&(Ts<0)]&=~BEACH
for name,arr in (('splat',SPL.tobytes()),('topology',TOP.astype('<i4').tobytes())):
    top[midx[name]]=(2,2,fld(1,name.encode())+fld(2,arr))
enc=lambda H: np.clip(np.round((H+500)/1000*32766),0,65535).astype('<u2').tobytes()
for name in('terrain','height'):
    H=dec(LB[name])+delta; top[midx[name]]=(2,2,fld(1,name.encode())+fld(2,enc(H)))
for k,q in newp.items(): top[k]=(3,2,enc_prefab(q))
lastp=max(k for k,t in enumerate(top) if t[0]==3)
top=top[:lastp+1]+[(3,2,enc_prefab(q)) for q in ADD]+top[lastp+1:]
body=bytearray()
for f,wt,v in top:
    if wt==2: body+=fld(f,v)
    elif wt==0: body+=wv(f<<3)+wv(v)
    else: body+=wv((f<<3)|wt)+bytes(v)
open(DST,'wb').write(struct.pack('<I',ver)+struct.pack('<q',int(time.time()*1000))+rmap.lz4net_encode(bytes(body)))
log['terrain']={'cells_lowered_1m':int((delta<-1).sum()),'cells_raised_1m':int((delta>1).sum()),'max_cut':float(-delta.min()),'max_raise':float(delta.max()),'villa_keep_cells_changed':int((np.abs(delta[K])>1e-9).sum())}
log['club_entities_moved']=n_ent_moved
json.dump(log,open(DST+'.changes.json','w'),indent=1)
np.save(DST+'.terrain_delta.npy',delta.astype(np.float32)[1600:2000,2000:2400]) if False else None
print(json.dumps({k:(v if not isinstance(v,list) else len(v)) for k,v in log.items()}))
