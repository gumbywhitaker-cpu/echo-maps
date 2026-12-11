import sys, pickle, copy, math, json, numpy as np
sys.path.insert(0,'/home/claude/tools')
import rmap, terr, roadlib as RL, audit
from scipy import ndimage
from scipy.spatial import cKDTree

v, w = pickle.load(open('/home/claude/work13.pkl','rb'))
w = copy.deepcopy(w)
v_raw_paths = list(w['paths'])
ctx = RL.Ctx(w); S = ctx.S; n = ctx.n
log = []
def L(*a):
    s=' '.join(str(x) for x in a); print(s); log.append(s)

paths = [rmap.path(p) for p in w['paths']]
byname = {p['name']: p for p in paths}
P = [rmap.prefab(p) for p in w['prefabs']]
rails = {nm: np.array(byname[nm]['nodes']) for nm in byname if nm.startswith('Rail')}

# ---------------- masks ----------------
def disk_mask(points, radius):
    m = np.zeros((n,n), bool)
    if len(points)==0: return m
    pts=np.asarray(points)
    r=np.clip(np.round((pts[:,2]+S/2)/ctx.cell).astype(int),0,n-1); c=np.clip(np.round((pts[:,0]+S/2)/ctx.cell).astype(int),0,n-1)
    m[r,c]=True
    k=int(math.ceil(radius/ctx.cell)); yy,xx=np.mgrid[-k:k+1,-k:k+1]
    return ndimage.binary_dilation(m, structure=(xx*xx+yy*yy)<=k*k)
T2 = ctx.T
monT = (T2 & RL.TOPO_MON)!=0
# topology grid 2048 -> height grid 2049
idx = np.clip((np.arange(n)*2048/(n-1)).astype(int),0,2047)
mon = monT[np.ix_(idx,idx)]
stuff_pts=[p['pos'] for p in P if p['category'] not in ('Decor','Dungeon','DungeonBase') and p['pos'][1] > ctx.h0(p['pos'][0],p['pos'][2])-6]
stuff = disk_mask(stuff_pts, 9.0)
railpts = np.concatenate([RL.densify(N,2.0) for N in rails.values()])
railcorr7 = disk_mask(railpts, 7.0)
railcorr16 = disk_mask(railpts, 16.0)
ctx.protect = mon | stuff | railcorr7
water = ctx.H0 < 2.0
sea = ctx.H0 < 1.0
block = water | mon | stuff | railcorr16
router = RL.Router(ctx, block, f=2)

new_prefabs = []
removed_road_polys = []   # for unpainting
touched_road_polys = []   # for decor clearing / painting
def yaw_of(d): return math.degrees(math.atan2(d[0], d[1])) % 360
def add_box(cat, pid, pos, yaw, scale, pitch=0.0):
    new_prefabs.append({'category':cat,'id':pid,'pos':tuple(float(x) for x in pos),'rot':(float(pitch),float(yaw),0.0),'scale':tuple(float(x) for x in scale)})
BOX, SLAB = 4160346842, 1901839558   # centred unit cubes used by Maya's rail bridges

def rail_dist(pt):
    return min(np.min(np.linalg.norm(N[:,[0,2]]-np.asarray(pt)[[0,2]],axis=1)) for N in rails.values())

def make_road(template, name, nodes):
    q = {k: v_ for k, v_ in template.items() if k not in ('_raw',)}
    q['name']=name; q['nodes']=[tuple(map(float,x)) for x in nodes]
    return q

def profile_nodes(pts, gmax=0.11, win=5):
    """pts Nx2 (x,z) -> Nx3 resampled 7.5 m with terrain-following smoothed heights"""
    P3=np.c_[pts[:,0], np.zeros(len(pts)), pts[:,1]]
    P3=RL.resample(RL.chaikin(P3,3),7.5)
    y=ctx.h(P3[:,0],P3[:,2]).astype(float)
    y=RL.smooth_heights(y,win,fix_ends=True); y=RL.grade_limit(y,7.5,gmax)
    y=np.clip(y, ctx.h(P3[:,0],P3[:,2])-3.0, ctx.h(P3[:,0],P3[:,2])+3.0)
    P3[:,1]=y
    return P3

def connector(a_xz, b_xz, label):
    pts = router.route(tuple(a_xz), tuple(b_xz))
    if pts is None: L('  route FAILED', label); return None
    straight=np.linalg.norm(np.asarray(b_xz)-np.asarray(a_xz)); Lp=np.sum(np.linalg.norm(np.diff(pts,axis=0),axis=1))
    L(f'  route {label}: {Lp:.0f} m (straight {straight:.0f} m)')
    return pts

# ---------------- 1. rail: uncover buried track ----------------
prot_save = ctx.protect.copy(); ctx.protect = mon | stuff
for nm, N in rails.items():
    t = ctx.h(N[:,0],N[:,2]); bur = (N[:,1]-0.125) < t-0.05
    if not bur.any(): continue
    idxs=np.where(bur)[0]; runs=np.split(idxs, np.where(np.diff(idxs)>3)[0]+1)
    for rr in runs:
        a_=max(0,rr[0]-2); b_=min(len(N)-1,rr[-1]+2)
        RL.apply_profile(ctx, N[a_:b_+1], hw=3.0, fade_min=4.0, offset=-0.125, only_down=True, fade_k=0.4)
    t2 = ctx.h(N[:,0],N[:,2])
    L(f'rail {nm}: lowered ground at {int(bur.sum())} buried nodes in {len(runs)} stretches (worst was {float((t-N[:,1]).max()):.2f} m above the rail, now {float((t2-N[:,1]).max()):.2f})')
ctx.protect = prot_save

# ---------------- 2. overpass builder ----------------
def overpass(road, seg, label, rail_name):
    N = np.array(road['nodes']); D = RL.densify(N, 0.5)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(D[:,[0,2]],axis=0),axis=1))]
    R = rails[rail_name]
    # crossing point
    best=None
    for i in range(len(D)-1):
        for j in range(len(R)-1):
            r = audit.segint(D[i,[0,2]],D[i+1,[0,2]],R[j,[0,2]],R[j+1,[0,2]])
            if r: best=(i,j,r); break
        if best: break
    i,j,(tt,uu)=best
    sc = s[i]+tt*(s[i+1]-s[i]); C = D[i]+tt*(D[i+1]-D[i])
    rail_y = R[j,1]+uu*(R[j+1,1]-R[j,1])
    dr = (D[min(i+20,len(D)-1)]-D[max(i-20,0)])[[0,2]]; dr/=np.linalg.norm(dr)
    rt = (R[j+1]-R[j])[[0,2]]; rt/=np.linalg.norm(rt)
    sinang = abs(dr[0]*rt[1]-dr[1]*rt[0]); ang=math.degrees(math.asin(min(1,sinang)))
    g = 7.5/sinang + 1.0
    Htop = rail_y + 8.6
    # height profile
    y0 = ctx.h(D[:,0],D[:,2])
    ds = np.abs(s-sc)
    y = np.where(ds<=g+2, Htop, np.maximum(y0, Htop-0.09*(ds-(g+2))))
    ramp_end = (Htop - y0.min())/0.09 + g + 2
    D2 = D.copy(); D2[:,1]=y
    A = D2[s <= sc-g]; B = D2[s >= sc+g]
    A = RL.resample(A,7.5); B = RL.resample(B,7.5)
    # re-pin deck ends exactly
    A[-1,1]=Htop; B[0,1]=Htop
    # protect the gap under the deck
    rel = np.stack([ctx.gx-C[0], ctx.gz-C[2]], -1)
    along = rel@dr; lat = rel@np.array([-dr[1],dr[0]])
    gap = (np.abs(along) < g) & (np.abs(lat) < 60)
    for part in (A,B):
        RL.apply_profile(ctx, part, hw=7.0, fade_min=8.0, mask_extra=gap|sea)
    # structure
    cat = f':Echo Road Bridge {label}::'
    yaw = yaw_of(dr); Lsp = 2*g+4
    add_box(cat, SLAB, (C[0], Htop-0.55, C[2]), yaw, (13.0, 1.0, Lsp))           # deck
    for sgn in (-1,1):
        off = np.array([-dr[1],dr[0]])*6.25*sgn
        add_box(cat, BOX, (C[0]+off[0], Htop+0.5, C[2]+off[1]), yaw, (0.5, 1.1, Lsp))   # parapets
        ctr = np.array([C[0],C[2]]) + dr*(g+0.5)*sgn
        bot = rail_y-2.5; top = Htop-1.05
        add_box(cat, BOX, (ctr[0], (top+bot)/2, ctr[1]), yaw, (18.0, top-bot, 3.0))     # abutments
        for side in (-1,1):   # wing walls along the bank, angled back
            woff = np.array([-dr[1],dr[0]])*(9.0)*side + dr*(g+3.5)*sgn
            add_box(cat, BOX, (C[0]+woff[0], (top+bot)/2, C[2]+woff[1]), yaw, (0.8, top-bot, 9.0))
    L(f'overpass {label}: {road["name"]} over {rail_name} at ({C[0]:.0f},{C[2]:.0f}) angle {ang:.0f} deg, deck {Htop:.1f} m = rail+8.6, span {Lsp:.0f} m, ramps about {ramp_end-g-2:.0f} m each side')
    return A, B, C

# ---------------- 3. road edits ----------------
out_roads = {}   # name -> path dict
orig = {nm: np.array(byname[nm]['nodes']) for nm in byname if nm.startswith('Road')}
keep = set(orig)

# 3a. stub on an islet
keep.discard('Road 0_5'); removed_road_polys.append(orig['Road 0_5']); L('removed Road 0_5 (30 m stub on a tiny islet)')

# 3b. Road 14 dips under the sea: split and drop wet nodes
N=orig['Road 14']; t=ctx.h0(N[:,0],N[:,2]); dry=t>1.0
segs=[]; cur=[]
for i in range(len(N)):
    if dry[i]: cur.append(i)
    else:
        if len(cur)>=3: segs.append(cur)
        cur=[]
if len(cur)>=3: segs.append(cur)
# back off 1 node from the shore on each cut
segs=[s_[:-1] if s_[-1]!=len(N)-1 else s_ for s_ in segs]; segs=[s_[1:] if s_[0]!=0 else s_ for s_ in segs]
removed_road_polys.append(N[segs[0][-1]:segs[1][0]+1])
out_roads['Road 14']=make_road(byname['Road 14'],'Road 14',N[segs[0]])
out_roads['Road 14_1']=make_road(byname['Road 14'],'Road 14_1',N[segs[1]])
keep.discard('Road 14'); L(f'Road 14: removed {segs[1][0]-segs[0][-1]-1} nodes that ran under the sea, split into two')

# 3c. Road 0_1 ends in the sea
N=orig['Road 0_1']; t=ctx.h0(N[:,0],N[:,2]); last=np.where(t>1.5)[0].max()-1
removed_road_polys.append(N[last:]); out_roads['Road 0_1']=make_road(byname['Road 0_1'],'Road 0_1',N[:last+1]); keep.discard('Road 0_1')
L(f'Road 0_1: trimmed {len(N)-last-1} nodes running into the sea')

# 3d. North: Road 9 and Road 0_6 cross the rail at ~30 deg and hug it -> cut those stretches
N9=orig['Road 9']; d9=[rail_dist(p) for p in N9]
k9 = next(i for i in range(13,len(N9)) if d9[i]>=28)
N06=orig['Road 0_6']; d06=[rail_dist(p) for p in N06]
kt = next(i for i in range(168,len(N06)) if d06[i]>=28)
removed_road_polys += [N9[:k9+1], N06[131:kt+1]]
L(f'Road 9: removed nodes 0-{k9-1} (inside start + shallow 31 deg rail crossing)')
L(f'Road 0_6: removed nodes 132-{kt-1} (ran alongside the rail and crossed it at 30 deg)')

# 3e. West overpass on Road 0_6 (seg 58) using nodes 0..131
main06 = dict(byname['Road 0_6']); main06['nodes']=[tuple(x) for x in N06[:132]]
A,B,Cw = overpass(main06, 58, 'W', 'Rail 0')
out_roads['Road 0_6']=make_road(byname['Road 0_6'],'Road 0_6',A)
out_roads['Road 0_6_2']=make_road(byname['Road 0_6'],'Road 0_6_2',B)
out_roads['Road 0_6_3']=make_road(byname['Road 0_6'],'Road 0_6_3',N06[kt:])
keep.discard('Road 0_6')
touched_road_polys += [A,B]

# 3f. North-west overpass on Road 6 (seg 34)
A6,B6,Cnw = overpass(byname['Road 6'], 34, 'NW', 'Rail 0')
out_roads['Road 6']=make_road(byname['Road 6'],'Road 6',A6)
out_roads['Road 6_2']=make_road(byname['Road 6'],'Road 6_2',B6)
keep.discard('Road 6'); touched_road_polys += [A6,B6]

def extend_end(name, nodes, target_xz, label, at_start=False):
    """route from road end (or start) to target point, return new node array"""
    e = nodes[0] if at_start else nodes[-1]
    pts = connector(e[[0,2]], target_xz, label)
    if pts is None: return nodes, None
    C3 = profile_nodes(pts)
    # blend heights at joins to existing road heights
    C3[0,1] = ctx.h(e[0],e[2])
    tgt_h = ctx.h(target_xz[0], target_xz[1]); C3[-1,1]=tgt_h
    tt=ctx.h(C3[:,0],C3[:,2]); C3[:,1]=np.clip(RL.grade_limit(RL.smooth_heights(C3[:,1],3),7.5,0.11),tt-3.0,tt+3.0); C3[0,1]=ctx.h(e[0],e[2])
    RL.apply_profile(ctx, C3, hw=6.0, fade_min=8.0, fade_k=1.2, fade_max=12.0, mask_extra=sea, max_change=4.0)
    touched_road_polys.append(C3)
    if at_start: return np.vstack([C3[::-1][:-1], nodes]), C3
    return np.vstack([nodes, C3[1:]]), C3

def near_point_on(nodes, pt, back=4.0):
    """point on road nodes nearest pt, pulled back toward pt by `back` m (Rust-style junction gap)"""
    d=np.linalg.norm(nodes[:,[0,2]]-np.asarray(pt)[[0,2]] if len(pt)==3 else nodes[:,[0,2]]-np.asarray(pt),axis=1); i=d.argmin()
    q=nodes[i,[0,2]]; v_=np.asarray(pt)[[0,2]] if len(pt)==3 else np.asarray(pt); dv=v_-q; dl=np.linalg.norm(dv)
    return q + (dv/dl*min(back,dl*0.5) if dl>1e-3 else 0)

# 3g. connectors
def cur(nm):
    return np.array(out_roads[nm]['nodes']) if nm in out_roads else orig[nm]
def setr(nm, nodes):
    tmpl = byname.get(nm) or byname['Road 1']
    out_roads[nm]=make_road(out_roads.get(nm, tmpl), nm, nodes); keep.discard(nm)

L('connectors:')
# Road 9 (north) start -> Road 6_2 (north side of NW overpass)
n9 = N9[k9:]
_r62=cur('Road 6_2'); _k=next(i for i in range(len(_r62)) if math.hypot(_r62[i,0]-Cnw[0],_r62[i,2]-Cnw[2])>=85)
tgt = near_point_on(_r62[_k:_k+1], n9[0])
n9, _ = extend_end('Road 9', n9, tgt, 'Road 9 start -> Road 6 north', at_start=True)
_ref=_r62[_k:]
_d=np.array([np.min(np.linalg.norm(_ref[:,[0,2]]-p[[0,2]],axis=1)) for p in n9])
_j=0
while _j<len(n9)-3 and _d[_j]<30: _j+=1
if _j>0:
    _jp=near_point_on(_ref, n9[_j]); _jy=float(_ref[np.argmin(np.linalg.norm(_ref[:,[0,2]]-_jp,axis=1)),1])
    _mid=(np.array([_jp[0],_jy,_jp[1]])+n9[_j])/2
    _jj=np.vstack([[_jp[0],_jy,_jp[1]],_mid]); RL.apply_profile(ctx,_jj,hw=5.5,fade_min=6.0,fade_k=1.2,fade_max=10.0,mask_extra=sea,max_change=4.0)
    n9=np.vstack([_jj, n9[_j:]]); L(f'  Road 9: dropped {_j} nodes that ran beside Road 6, joined it head-on')
setr('Road 9', n9)
# Road 0_6_3 (arctic base tail) start -> Road 9
t3 = cur('Road 0_6_3'); tgt = near_point_on(cur('Road 9'), t3[0])
t3, _ = extend_end('Road 0_6_3', t3, tgt, 'arctic base road -> Road 9', at_start=True); setr('Road 0_6_3', t3)
# Road 6 end -> Road 6_1 start (gap 23 m)
r6 = cur('Road 6_2'); r61 = orig['Road 6_1']
r6, _ = extend_end('Road 6_2', r6, r61[0][[0,2]], 'Road 6 -> Road 6_1'); setr('Road 6_2', r6)
# Road 18 start -> Road 0_6 west start
r18=orig['Road 18'][2:]; tgt=near_point_on(cur('Road 0_6'), r18[0])
r18,_=extend_end('Road 18', r18, tgt, 'Road 18 -> Road 0_6', at_start=True); setr('Road 18', r18)
# Road 0_3 end -> Road 2 start
r03=orig['Road 0_3']; r03,_=extend_end('Road 0_3', r03, orig['Road 2'][0][[0,2]], 'Road 0_3 -> Road 2'); setr('Road 0_3', r03)
# NE island: Road 0 end -> Road 10 start
r0=orig['Road 0']; r0,_=extend_end('Road 0', r0, orig['Road 10'][0][[0,2]], 'Road 0 -> Road 10'); setr('Road 0', r0)
# SE island: Road 12 start -> Road 0_2
r12=orig['Road 12']; tgt=near_point_on(orig['Road 0_2'], r12[0])
r12,_=extend_end('Road 12', r12, tgt, 'Road 12 -> Road 0_2', at_start=True); setr('Road 12', r12)
# NW island: Road 7 start -> Road 14 start
r7=orig['Road 7']; r7,_=extend_end('Road 7', r7, cur('Road 14')[0][[0,2]], 'Road 7 -> Road 14', at_start=True); setr('Road 7', r7)
# Road 14 halves -> join around the inlet if the detour is reasonable
a14=cur('Road 14'); b14=cur('Road 14_1')
pts=router.route(tuple(a14[-1][[0,2]]), tuple(b14[0][[0,2]]))
if pts is not None and np.sum(np.linalg.norm(np.diff(pts,axis=0),axis=1)) < 4*np.linalg.norm(a14[-1][[0,2]]-b14[0][[0,2]])+80:
    a14,_=extend_end('Road 14', a14, b14[0][[0,2]], 'Road 14 around the inlet')
    setr('Road 14', np.vstack([a14, b14[1:]])); out_roads.pop('Road 14_1'); L('  Road 14 rejoined around the inlet')

# ---------------- 3h. re-drape every road on the reshaped terrain ----------------
deck_pts=[Cw,Cnw]
def near_deck(p, r): return min(math.hypot(p[0]-c[0],p[2]-c[2]) for c in deck_pts) < r
def prot_at(p):
    rr=int(round((p[2]+S/2)/ctx.cell)); cc=int(round((p[0]+S/2)/ctx.cell)); return bool((mon|stuff)[min(max(rr,0),n-1),min(max(cc,0),n-1)])
names_all=[nm for nm in list(keep)+list(out_roads) if nm.startswith('Road') and nm!='Road 0_5']
fixed=0
for nm in sorted(set(names_all)):
    N=cur(nm).astype(float).copy()
    locked=np.array([near_deck(p,135.0) or prot_at(p) for p in N])
    t=ctx.h(N[:,0],N[:,2]).astype(float)
    y=RL.smooth_heights(t,3,fix_ends=False)
    y=np.clip(y,t-2.0,t+2.0)
    y=np.where(locked,N[:,1],y)
    N[:,1]=y
    free=~locked
    if free.sum()>=2:
        fi=np.where(free)[0]; runs=np.split(fi, np.where(np.diff(fi)!=1)[0]+1)
        for rr in runs:
            if len(rr)>=2: RL.apply_profile(ctx, N[rr], hw=5.5, fade_min=6.0, fade_k=1.2, fade_max=10.0, mask_extra=sea, max_change=3.0)
    setr(nm, N); fixed+=1
# final settle: snap unlocked node heights onto the finished ground
for nm in list(out_roads):
    N=np.array(out_roads[nm]['nodes'],float)
    locked=np.array([near_deck(p,135.0) or prot_at(p) for p in N])
    t=ctx.h(N[:,0],N[:,2])+0.125
    N[:,1]=np.where(locked,N[:,1],t)
    out_roads[nm]['nodes']=[tuple(x) for x in N]
L(f're-draped {fixed} roads onto the reshaped terrain (cut/fill along each road, grades capped near 13% where the ground allows)')

# ---------------- 4. assemble paths ----------------
final=[]
for p in paths:
    nm=p['name']
    if not nm.startswith('Road'): final.append(p); continue
    if nm in keep: final.append(p)
    if nm in out_roads: final.append(out_roads.pop(nm))
for nm,q in out_roads.items(): final.append(q)
road_polys=[np.array(q['nodes']) for q in final if q['name'].startswith('Road')]

# ---------------- 5. paint + decor clearing ----------------
for poly in removed_road_polys: RL.unpaint_road(ctx, poly, 5.5, road_polys)
for poly in touched_road_polys: RL.paint_road(ctx, poly, 5.5)
dec_idx=[k for k,p in enumerate(P) if p['category']=='Decor']
Dp=np.array([P[k]['pos'] for k in dec_idx])
kill=set()
for poly in touched_road_polys:
    Dd=RL.densify(poly,1.0); tr=cKDTree(Dd[:,[0,2]]); d,_=tr.query(Dp[:,[0,2]])
    kill |= {dec_idx[k] for k in np.where(d<7.5)[0]}
for C in (Cw,Cnw):
    d=np.hypot(Dp[:,0]-C[0],Dp[:,2]-C[2]); kill |= {dec_idx[k] for k in np.where(d<25)[0]}
L(f'cleared {len(kill)} trees/rocks (Decor) from the new road corridors and bridge sites')

# ---------------- 6. write ----------------
_rawby={rmap.path(r)['name']:r for r in v_raw_paths}
w['paths']=[(_rawby[q['name']] if (not q['name'].startswith('Road') and q['name'] in _rawby) else rmap.enc_path(q)) for q in final]
w['prefabs']=[raw for k,raw in enumerate(w['prefabs']) if k not in kill] + [rmap.enc_prefab(d) for d in new_prefabs]
Hn=np.clip(np.round((ctx.H+500.0)/1000.0*32768.0),0,65535).astype('<u2')
w['maps']['height']=Hn.tobytes()
w['maps']['topology']=ctx.T.astype('<i4').tobytes()
w['maps']['splat']=ctx.SP.tobytes()
pickle.dump((v,w),open('/home/claude/work13f.pkl','wb'))
json.dump({'log':log,'new_prefabs':len(new_prefabs),'killed':len(kill)},open('/home/claude/build_log.json','w'),indent=1)
L('new prefabs',len(new_prefabs),'paths',len(final))
