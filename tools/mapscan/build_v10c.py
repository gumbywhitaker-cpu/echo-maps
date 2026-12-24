"""Cayleon v10 -> v10c TEST copy (never live). Every change is logged to <DST>.changes.json so it can be undone.
 A. Villa trims: each test_cliff_1 sliver in both villa copies becomes a black_cube of the estimated same size
    (test_cliff_1 read as ~24 m wide x 15 m tall with a centred pivot, from the villa's own window frames;
    thickness 0.05 m). Size and colour are a GUESS.
 B. Villa ground: terrain raised, never lowered, to 0.3 m under the lowest foundation/floor over each spot,
    with a 10 m smooth edge; the pool box in Raven's villa is left alone. A GUESS: the pack's terrain file is missing.
 C. Villa pool plants are set onto the pool floor.
 D. Beach club: ground lowered where it pokes through the club's floor.
 F. Cliff rocks: a rock is moved down to sit at its type's usual depth only when it is over 6 m higher than that
    usual depth AND over 4 m above all ground within 8 m (so slope, edge and stacked rocks are left alone).
 G. Villa roof end caps: every roof slot carried BOTH end-cap models, so caps showed in the middle of the roof
    (likely the "square" roof ends). Caps are kept only at the two ends of each roof side: the end that already had
    a single cap keeps it, the far end keeps the opposite cap, middle slots lose both. A reasoned GUESS.
 H. Beach club: the 10 pieces of Katalaner's Beach Club v1.0.0 that the map's copy left out (3 palms, 4 grass decals,
    a hay stack, 2 junk piles) are put back at the pack's own spots, set on the ground. Needs the pack file as 3rd argument.
 E. Cabin village: the room left floating ~30 m up at (502, 44, 682) is removed (134 pieces, the 2 plant
    pieces under it and its 7 RustEdit entities); the monument records are renumbered to match.
Everything else (Outpost overlay, all other prefabs, RustEdit entities, paths, other layers) is byte-identical."""
import sys,os,json,math,struct,time,numpy as np
from scipy import ndimage
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import rmap
SRC,DST=sys.argv[1:3]
PACK=sys.argv[3] if len(sys.argv)>3 else None   # Katalaner Beach Club v1.0.0 .prefab (not in the repo: its licence forbids redistribution)
NAMES={int(k):v for k,v in json.load(open(os.path.join(HERE,'allnames.json'))).items()}
base=lambda i: NAMES.get(i,'').rsplit('/',1)[-1]
TEST_CLIFF,BLACK_CUBE=2397519126,504351302; PLANTS={1754472703,1972776055}
FX,FY,THICK=24.0,15.0,0.05
VILLAS=['Monument|130032|v10_villa_clean.asset','Monument|131983|v10_villa_clean.asset']
POOL=None  # pool boxes are found per villa from its four wall_300x300 pool walls
CLUB='Monument|133934|BeachClub_v10.asset'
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
LAY={n:np.frombuffer(bytes(m['data']),'<u2').reshape(4097,4097).astype(np.float64)/32766*1000-500 for m in M['maps'] for n in [m['name']] if n in('terrain','height')}
T=LAY['terrain'].copy(); T0=LAY['terrain']
gi=lambda v:(v+2500)/5000*4096; cell=5000/4096
X,Z=np.meshgrid(np.arange(4097)*cell-2500,np.arange(4097)*cell-2500)  # T[i,j]: i<-z, j<-x
log={'trims':[],'plants':[],'terrain':[]}; newp={}
# A
for k,p in zip(pidx,M['prefabs']):
    if p['category'] in VILLAS and p['id']==TEST_CLIFF:
        q=dict(p,id=BLACK_CUBE,scale=(p['scale'][0]*FX,p['scale'][1]*FY,THICK)); newp[k]=q; log['trims'].append({'old':p,'new':q})
# B
FPALL=np.zeros((4097,4097),bool)
def footprint_raise(cat,skip_box=None,rad=1.6,clear=0.3,edge=10.0):
    P=[p for p in M['prefabs'] if p['category']==cat and base(p['id']).startswith(('foundation','floor.'))]
    lo=min(p['pos'][1] for p in P); P=[p for p in P if p['pos'][1]<=lo+1.6]
    tgt=np.full(T.shape,np.nan)
    for p in P:
        x,y,z=p['pos']; j0,j1=int(gi(x-rad)),int(gi(x+rad))+1; i0,i1=int(gi(z-rad)),int(gi(z+rad))+1
        sub=tgt[i0:i1+1,j0:j1+1]; m=(X[i0:i1+1,j0:j1+1]-x)**2+(Z[i0:i1+1,j0:j1+1]-z)**2<=rad*rad
        sub[m]=lo-clear   # one level pad at the lowest floor, so there are no pits between floor levels
    fp=~np.isnan(tgt)
    if skip_box:
        _,x0,x1,z0,z1=skip_box; box=(X>=x0)&(X<=x1)&(Z>=z0)&(Z<=z1); fp&=~box
    dist,(ii,jj)=ndimage.distance_transform_edt(~fp,return_indices=True); dist*=cell
    near=tgt[ii,jj]; w=np.clip(1-dist/edge,0,1); w=w*w*(3-2*w)
    lift=np.where(np.isnan(near),0,np.maximum(0,near-T0))*w
    if skip_box: lift[box]=0
    before=(T0[fp]<tgt[fp]-0.01).sum(); FPALL[fp]=True
    np.maximum(T,T0+lift,out=T)
    log['terrain'].append({'what':'raise under '+cat,'cells_raised':int((lift>0.01).sum()),'gap_cells_before':int(before),'max_raise_m':round(float(lift.max()),2)})
def poolbox(v):
    W=[p['pos'] for p in M['prefabs'] if p['category']==v and base(p['id'])=='wall_300x300.prefab']
    lo=min(w[1] for w in W); W=[w for w in W if w[1]<lo+0.2]
    return (v,min(w[0] for w in W)-0.6,max(w[0] for w in W)+0.6,min(w[2] for w in W)-0.6,max(w[2] for w in W)+0.6)
POOLS={v:poolbox(v) for v in VILLAS}; log['pool_boxes']=POOLS
for v in VILLAS: footprint_raise(v,POOLS[v])
# B2 smooth the fill so it has no sheer steps, then keep every walkable villa piece clear of the ground
d=T-T0; ds=ndimage.gaussian_filter(d,2.5); out=~ndimage.binary_dilation(FPALL,iterations=1)
T[:]=T0+np.where((d>0)&out,np.maximum(ds,0),d)
# no sheer edges outside the walls: raised ground may not stand more than 40 degrees above its lowest neighbour
win=np.nonzero(np.abs(T-T0)>0.01); i0,i1,j0,j1=win[0].min()-15,win[0].max()+16,win[1].min()-15,win[1].max()+16
for lo_i,hi_i,lo_j,hi_j in [(i0,i1,j0,j1)]:
    pass
for region in ndimage.find_objects(ndimage.label(ndimage.binary_dilation(np.abs(T-T0)>0.01,iterations=12))[0]):
    sl=region; t=T[sl]; t0=T0[sl]; o=out[sl]; lim=math.tan(math.radians(40))*cell
    for _ in range(60):
        p=np.pad(t,1,mode='edge'); nmin=np.minimum.reduce([p[:-2,1:-1],p[2:,1:-1],p[1:-1,:-2],p[1:-1,2:]])
        new=np.where(o&(t>t0),np.maximum(t0,np.minimum(t,nmin+lim)),t)
        if np.allclose(new,t): break
        t=new
    T[sl]=t
WALK=('foundation','floor','steps','stair','ramp','cabin_floor')
capped=0
for v in VILLAS:
    for p in M['prefabs']:
        if p['category']!=v or not any(w in base(p['id']) for w in WALK): continue
        x,y,z=p['pos']; r=1.7; i0,i1=int(gi(z-r)),int(gi(z+r))+1; j0,j1=int(gi(x-r)),int(gi(x+r))+1
        sub=T[i0:i1+1,j0:j1+1]; m=sub>y-0.3; capped+=int(m.sum()); sub[m]=y-0.3
    if True:
        _,x0,x1,z0,z1=POOLS[v]; box=(X>=x0-0.5)&(X<=x1+0.5)&(Z>=z0-0.5)&(Z<=z1+0.5); T[box]=np.minimum(T[box],T0[box])
log['terrain'].append({'what':'smoothed fill, then kept walkable villa pieces 0.3 m clear','cells_capped':capped})
# C
th=lambda x,z:T[int(round(gi(z))),int(round(gi(x)))]
for k,p in zip(pidx,M['prefabs']):
    if p['category'] in VILLAS and p['id'] in PLANTS:
        q=dict(newp.get(k,p)); q['pos']=(p['pos'][0],th(p['pos'][0],p['pos'][2])+0.05,p['pos'][2]); newp[k]=q; log['plants'].append({'old':p,'new':q})
# D
F=[p for p in M['prefabs'] if p['category']==CLUB and ('floor' in base(p['id']) or 'walkway_surface' in base(p['id']))]
n=0
for p in F:
    x,y,z=p['pos']; i,j=int(round(gi(z))),int(round(gi(x)))
    for a in range(i-1,i+2):
        for b in range(j-1,j+2):
            if T[a,b]>y-0.2: T[a,b]=y-0.4; n+=1
log['terrain'].append({'what':'lower under beach club floor','cells_lowered':n})
# F clear floating cliff rocks
import collections
CL=[(k,p) for k,p in zip(pidx,M['prefabs']) if p['category']=='Decor' and '/cliff' in NAMES.get(p['id'],'')]
gi2=lambda v:int(round(gi(v)))
typ=collections.defaultdict(list)
for k,p in CL: typ[p['id']].append(p['pos'][1]-T[gi2(p['pos'][2]),gi2(p['pos'][0])])
med={t:float(np.median(v)) for t,v in typ.items()}
def gmax(x,z,r):
    i,j=gi2(z),gi2(x); kk=max(1,int(r/cell)); return T[max(0,i-kk):i+kk+1,max(0,j-kk):j+kk+1].max()
log['cliffs']=[]
for k,p in CL:
    x,y,z=p['pos']; g=T[gi2(z),gi2(x)]; s=max(abs(v) for v in p['scale'])
    if (y-g)-med[p['id']]>6 and y-med[p['id']]-gmax(x,z,8*s)>4:
        q=dict(newp.get(k,p)); q['pos']=(x,g+med[p['id']],z); newp[k]=q; log['cliffs'].append({'old':p,'new':q})
# G villa roof end caps
log['roof_caps_removed']=[]; gone=set()
for cat in VILLAS:
    caps=[(k,p) for k,p in zip(pidx,M['prefabs']) if p['category']==cat and base(p['id']) in('roof.wood.top.line.end.left.prefab','roof.wood.top.line.end.right.prefab')]
    sides=collections.defaultdict(list)
    for k,p in caps: sides[(round(p['rot'][1])%360,round(p['pos'][1],1))].append((k,p))
    for key,L in sides.items():
        yaw=math.radians(key[0]); ax=(math.cos(yaw),-math.sin(yaw))   # ridge runs along the piece's local x
        t=lambda p: p['pos'][0]*ax[0]+p['pos'][2]*ax[1]
        rows=collections.defaultdict(list)
        for k,p in L: rows[round(t(p),1)].append((k,p))
        ts=sorted(rows)
        if len(ts)<2: continue
        a,b=rows[ts[0]],rows[ts[-1]]
        single=[r for r in (a,b) if len({base(p['id']) for _,p in r})==1]
        if len(single)!=1: continue
        keep_single=base(single[0][0][1]['id']); other=[r for r in (a,b) if r is not single[0]][0]
        opp='roof.wood.top.line.end.right.prefab' if 'left' in keep_single else 'roof.wood.top.line.end.left.prefab'
        for tt in ts:
            for k,p in rows[tt]:
                n=base(p['id']); end_single=rows[tt] is single[0]; end_other=rows[tt] is other
                if (end_single and n==keep_single) or (end_other and n==opp): continue
                gone.add(k); log['roof_caps_removed'].append(p)
# E floating room in the cabin village
VIL='Monument|67511|v7_clean/v7_village_clean.prefab'
gone|=set(k for k,p in zip(pidx,M['prefabs']) if p['category']==VIL and math.hypot(p['pos'][0]-502,p['pos'][2]-682)<15 and (p['pos'][1]>30 or base(p['id']).startswith('creeping_plants_tank')))
log['removed_prefabs']=[p for k,p in zip(pidx,M['prefabs']) if k in gone and p['category']==VIL]
old2new={}; n_new=0
for n_old,k in enumerate(pidx):
    if k not in gone: old2new[n_old]=n_new; n_new+=1
rk=midx['rustedit']; rv=top[rk][2]
rfields=[(g,w,bytes(x) if w==2 else x) for g,w,x in rmap.fields(rv)]
for g,_,x in rmap.fields(rv):
    if g==2: rdata=bytes(x)
inner=[(g,w,bytes(x) if w==2 else x) for g,w,x in rmap.fields(rdata)]
def sub_get(b,key):
    f=dict((g,bytes(x)) for g,w,x in rmap.fields(b) if w==2); return f.get(1)==key.encode(),f
newinner=bytearray(); goneE=set()
for g,w,x in inner:
    if w==2 and g==4:
        ok,f=sub_get(x,'entities')
        if ok:
            Ent=json.loads(f[2].decode())
            keep=[]
            for e in Ent:
                P=e['Position']
                if e['Category']==VIL and math.hypot(P['x']-502,P['z']-682)<15 and P['y']>30: goneE.add(e['UniqueId']); log.setdefault('removed_entities',[]).append(e)
                else: keep.append(e)
            x=fld(1,b'entities')+fld(2,json.dumps(keep,separators=(',',':')).encode())
        newinner+=fld(g,x)
    elif w==2: newinner+=fld(g,x)
    else: newinner+=wv(g<<3)+wv(x)
top[rk]=(2,2,fld(1,b'rustedit')+fld(2,bytes(newinner)))
J=json.loads(bytes([m for m in M['maps'] if m['name']=='monumentrecords'][0]['data']).decode())
for r in J:
    r['Prefabs']=[old2new[i] for i in r['Prefabs'] if i in old2new]
    r['Entities']=[u for u in r.get('Entities',[]) if u not in goneE]
top[midx['monumentrecords']]=(2,2,fld(1,b'monumentrecords')+fld(2,json.dumps(J,separators=(',',':')).encode()))
# H beach club pieces from the pack (pieces the map holds as RustEdit entities count as present)
CLUB_ADD=[]; CLUB_ENT_ADD=[]
if PACK:
    from collections import Counter
    PP=rmap.parse(rmap.lz4net_decode(open(PACK,'rb').read(),4))['prefabs']
    CB=[p for p in M['prefabs'] if p['category']==CLUB]
    ca=Counter(p['id'] for p in PP); cb=Counter(p['id'] for p in CB)
    uu=[i for i in ca if ca[i]==1 and cb.get(i)==1]
    PA=[next(p for p in PP if p['id']==i) for i in uu]; PB=[next(p for p in CB if p['id']==i) for i in uu]
    a2=np.array([[p['pos'][0],p['pos'][2]] for p in PA]); b2=np.array([[p['pos'][0],p['pos'][2]] for p in PB])
    pma,pmb=a2.mean(0),b2.mean(0); U_,S_,Vt_=np.linalg.svd((a2-pma).T@(b2-pmb)); RR=(U_@Vt_).T
    assert np.linalg.det(RR)>0 and np.abs((a2-pma)@RR.T+pmb-b2).max()<0.01
    dyaw=float(np.median([(q['rot'][1]-p['rot'][1])%360 for p,q in zip(PA,PB)]))
    rk_=midx['rustedit']; EN=None
    for g,_,x in rmap.fields(top[rk_][2]):
        if g==2:
            for h,_,y in rmap.fields(bytes(x)):
                if h==4:
                    f={k:bytes(v) for k,_,v in rmap.fields(bytes(y))}
                    if f.get(1)==b'entities': EN=json.loads(f[2])
    CE=[e for e in EN if e['Category']==CLUB]
    for p in PP:
        xz=(np.array([p['pos'][0],p['pos'][2]])-pma)@RR.T+pmb; x,z=float(xz[0]),float(xz[1])
        if any(q['id']==p['id'] and math.hypot(q['pos'][0]-x,q['pos'][2]-z)<0.3 for q in CB): continue
        if any(math.hypot(e['Position']['x']-x,e['Position']['z']-z)<0.5 for e in CE): continue
        y=float(T[int(round(gi(z))),int(round(gi(x)))]); rot=(p['rot'][0],(p['rot'][1]+dyaw)%360,p['rot'][2])
        want=p['pos'][1]+float(np.median([q_['pos'][1]-p_['pos'][1] for p_,q_ in zip(PA,PB)]))
        if abs(y-want)>2.5:   # the map's ground here is not what the pack expects (e.g. sea where the pack has beach)
            log.setdefault('club_skipped',[]).append({'id':p['id'],'pos':(x,y,z),'pack_height':want}); continue
        q={'category':CLUB,'id':p['id'],'pos':(x,y,z),'rot':rot,'scale':p['scale']}
        if base(p['id']).endswith('_entity.prefab'): CLUB_ENT_ADD.append(q)
        else: CLUB_ADD.append(q)
    log['club_added_prefabs']=CLUB_ADD; log['club_added_entities']=CLUB_ENT_ADD
    tmpl=next(e for e in CE if base(e['PrefabID']).endswith('_entity.prefab'))
    uid=max(e['UniqueId'] for e in EN)+1; sib=max(e.get('SiblingIndex',0) for e in EN)+1; new_uids=[]
    for q in CLUB_ENT_ADD:
        e=json.loads(json.dumps(tmpl)); e.update({'PrefabID':q['id'],'UniqueId':uid,'SiblingIndex':sib,
            'Position':dict(zip('xyz',q['pos'])),'Rotation':dict(zip('xyz',q['rot'])),'Scale':dict(zip('xyz',q['scale']))})
        EN.append(e); new_uids.append(uid); uid+=1; sib+=1
    # rewrite the RustEdit entity list
    rv=top[rk_][2]; outer=bytearray()
    for g,w_,x in rmap.fields(rv):
        if g==2:
            inner=bytearray()
            for h,ww,y in rmap.fields(bytes(x)):
                if ww==2 and h==4 and dict((k,bytes(v)) for k,_,v in rmap.fields(bytes(y))).get(1)==b'entities':
                    y=fld(1,b'entities')+fld(2,json.dumps(EN,separators=(',',':')).encode())
                inner+=fld(h,bytes(y)) if ww==2 else wv(h<<3)+wv(y)
            outer+=fld(g,bytes(inner))
        else: outer+=fld(g,bytes(x)) if w_==2 else wv(g<<3)+wv(x)
    top[rk_]=(2,2,bytes(outer))
    # monument record: new prefabs go at the end of the prefab list (the club is the last group)
    for g,_,x in rmap.fields(top[midx['monumentrecords']][2]):
        if g==2: J2=json.loads(bytes(x))
    rec=next(r for r in J2 if ('|%d|'%r['Uid']) in CLUB)
    assert max(rec['Prefabs'])==n_new-1, 'club is not the last group'
    rec['Prefabs']+=list(range(n_new,n_new+len(CLUB_ADD))); rec['Entities']+=new_uids
    top[midx['monumentrecords']]=(2,2,fld(1,b'monumentrecords')+fld(2,json.dumps(J2,separators=(',',':')).encode()))
# write layers: apply same change to terrain and height
delta=T-T0
def enc(H): return np.clip(np.round((H+500)/1000*32766),0,65535).astype('<u2').tobytes()
for name in('terrain','height'):
    H=LAY[name]+delta; top[midx[name]]=(2,2,fld(1,name.encode())+fld(2,enc(H)))
for k,q in newp.items(): top[k]=(3,2,enc_prefab(q))
lastp=max(k for k,t in enumerate(top) if t[0]==3)
top=top[:lastp+1]+[(3,2,enc_prefab(q)) for q in CLUB_ADD]+top[lastp+1:]   # indices of 'gone' are all before lastp+1
top=[t for k,t in enumerate(top) if k not in gone]
body=bytearray()
for f,wt,v in top:
    if wt==2: body+=fld(f,v)
    elif wt==0: body+=wv(f<<3)+wv(v)
    else: body+=wv((f<<3)|wt)+bytes(v)
open(DST,'wb').write(struct.pack('<I',ver)+struct.pack('<q',int(time.time()*1000))+rmap.lz4net_encode(bytes(body)))
json.dump(log,open(DST+'.changes.json','w'),indent=1)
print(json.dumps({k:(len(v) if k!='terrain' else v) for k,v in log.items()}))
