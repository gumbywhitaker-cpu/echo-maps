"""Walk test around Raven's villa and the beach club: can someone on foot get from the villa's doors down to the club
and to the water? Grid = terrain cells (1.22 m). A step is allowed when the rise or drop is under 0.5 m or the slope is
under MAXDEG; cliffs and rocks block a disc, club and villa walls block their cell; floors and walkways count as ground
at their own height. Prints the result and writes a picture.  Usage: walk_check.py MAP OUT.png [label]"""
import sys,os,json,math,heapq,numpy as np
from scipy import ndimage
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import rmap
MAP,OUT=sys.argv[1:3]; LABEL=sys.argv[3] if len(sys.argv)>3 else os.path.basename(MAP)
MAXDEG=float(os.environ.get('MAXDEG',40))
NAMES={int(k):v for k,v in json.load(open(os.path.join(HERE,'allnames.json'))).items()}
base=lambda i: NAMES.get(i,'').rsplit('/',1)[-1]
CLUB='Monument|133934|BeachClub_v10.asset'; VILLA='Monument|130032|v10_villa_clean.asset'
_,_,d=rmap.load(MAP); M=rmap.parse(d)
T=np.frombuffer(bytes([m for m in M['maps'] if m['name']=='terrain'][0]['data']),'<u2').reshape(4097,4097).astype(float)/32766*1000-500
cell=5000/4096; x0,x1,z0,z1=90,300,2120,2300
j0,j1=int((x0+2500)/cell),int((x1+2500)/cell); i0,i1=int((z0+2500)/cell),int((z1+2500)/cell)
H=T[i0:i1,j0:j1].copy(); G=H.copy(); ni,nj=H.shape
xs=np.arange(j0,j1)*cell-2500; zs=np.arange(i0,i1)*cell-2500
ij=lambda x,z:(int(round((z+2500)/cell))-i0,int(round((x+2500)/cell))-j0)
block=np.zeros(H.shape,bool)
for e in []: pass
for p in M['prefabs']:
    x,y,z=p['pos']
    if not(x0<x<x1 and z0<z<z1): continue
    b=base(p['id']); i,j=ij(x,z)
    if not(0<=i<ni and 0<=j<nj): continue
    sc=max(abs(p['scale'][0]),abs(p['scale'][2]))
    if p['category']=='Decor' and ('cliff' in b or 'rock_formation' in b or 'coastal_rocks' in b):
        r=(6 if 'cliff' in b else 3 if 'medium' in b or 'large' in b else 1.8)*sc
        if y+ (8 if 'cliff' in b else 2)*sc < G[i,j]+0.3: continue      # buried below the ground
        rr=int(math.ceil(r/cell)); I,J=np.ogrid[-rr:rr+1,-rr:rr+1]; m=(I*I+J*J)<=(r/cell)**2
        a,bb=max(0,i-rr),max(0,j-rr); block[a:i+rr+1,bb:j+rr+1]|=m[a-(i-rr):m.shape[0]-max(0,i+rr+1-ni),bb-(j-rr):m.shape[1]-max(0,j+rr+1-nj)]
    elif p['category'] in (CLUB,VILLA):
        if b.startswith(('wall','wooden_walkway_barrier','fence','railing')) and 'doorway' not in b and 'frame' not in b and abs(y-G[i,j])<2.5:
            block[i,j]=True
        elif any(w in b for w in ('floor','foundation','walkway','stairs','steps','ramp')) and y>G[i,j]-0.2 and y<G[i,j]+3:
            H[i,j]=max(H[i,j] if H[i,j]>G[i,j] else -1e9,y) if H[i,j]>G[i,j] else y
deep=H<-1.2
tanmax=math.tan(math.radians(MAXDEG))
def ok_step(a,b,dist): return abs(H[b]-H[a])<0.5 or abs(H[b]-H[a])/dist<tanmax
def dijkstra(starts):
    D=np.full(H.shape,np.inf); P=-np.ones(H.shape+(2,),int); q=[]
    for s in starts: D[s]=0; heapq.heappush(q,(0,s))
    nb=[(di,dj,math.hypot(di,dj)*cell) for di in(-1,0,1) for dj in(-1,0,1) if di or dj]
    while q:
        dd,(i,j)=heapq.heappop(q)
        if dd>D[i,j]: continue
        for di,dj,w in nb:
            a,b=i+di,j+dj
            if not(0<=a<ni and 0<=b<nj) or block[a,b] or deep[a,b]: continue
            if not ok_step((i,j),(a,b),w): continue
            nd=dd+w
            if nd<D[a,b]: D[a,b]=nd; P[a,b]=(i,j); heapq.heappush(q,(nd,(a,b)))
    return D,P
# starts: ground just outside the villa's ground-floor outside doors and its north edge
VP=np.array([p['pos'] for p in M['prefabs'] if p['category']==VILLA])
vx0,vx1,vz0,vz1=VP[:,0].min(),VP[:,0].max(),VP[:,2].min(),VP[:,2].max()
starts=[]
for x in np.arange(vx0,vx1,1.0):
    i,j=ij(x,vz1+2.0)
    if not block[i,j] and not deep[i,j]: starts.append((i,j))
D,P=dijkstra(starts)
CP=[p for p in M['prefabs'] if p['category']==CLUB]
deck=[ij(p['pos'][0],p['pos'][2]) for p in CP if any(w in base(p['id']) for w in ('floor','walkway_large','walkway_surface'))]
deck=[t for t in deck if 0<=t[0]<ni and 0<=t[1]<nj]
from scipy.spatial import cKDTree
_kt=cKDTree(np.array([[p['pos'][0],p['pos'][2]] for p in M['prefabs'] if p['category']==CLUB]))
water=[t for t in zip(*np.where((H>-0.6)&(H<0.05)&(~block))) if _kt.query([xs[t[1]],zs[t[0]]])[0]<12]
res={}
for nmn,tg in (('club deck',deck),('club beach (water edge)',water)):
    tg=[t for t in tg if np.isfinite(D[t])]
    res[nmn]=(min(tg,key=lambda t:D[t]) if tg else None)
paths={}
for k,t in res.items():
    if t is None: continue
    path=[t]
    while P[path[-1]][0]>=0: path.append(tuple(P[path[-1]]))
    pts=np.array(path); hh=H[pts[:,0],pts[:,1]]
    stp=[abs(hh[a+1]-hh[a])/(cell*math.hypot(*(pts[a+1]-pts[a]))) for a in range(len(pts)-1)]
    paths[k]=pts
    print('%s: reached, walk %.0f m, steepest step %.0f deg, drop %.1f m'%(k,D[t],math.degrees(math.atan(max(stp) if stp else 0)),hh[-1]-hh[0]))
for k,t in res.items():
    if t is None: print('%s: NOT reachable'%k)
reach=np.isfinite(D)
gy,gx=np.gradient(G,cell); sl=np.degrees(np.arctan(np.hypot(gx,gy)))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(8,7.2))
ax.imshow(G,origin='lower',extent=[x0,x1,z0,z1],cmap='terrain',vmin=-15,vmax=30)
ax.contour(xs,zs,G,levels=[0],colors='navy',linewidths=1.5)
ax.contourf(xs,zs,(sl>MAXDEG).astype(float),levels=[0.5,1.5],colors=['#ff000055'])
ax.scatter(VP[:,0],VP[:,2],s=1,c='crimson')
CPa=np.array([p['pos'] for p in CP]); ax.scatter(CPa[:,0],CPa[:,2],s=1,c='black')
bi,bj=np.where(block); ax.scatter(xs[bj],zs[bi],s=1,c='#555555',marker='s')
for k,pts in paths.items(): ax.plot(xs[pts[:,1]],zs[pts[:,0]],'-',lw=2.5,c='#ffd400' if k=='club deck' else '#00e5ff',label='walk path: villa to '+k)
ax.plot([],[],'s',c='#ff000088',label='too steep to walk (>%d deg)'%MAXDEG); ax.plot([],[],'s',c='#555555',label='rocks and walls')
ax.plot([],[],'.',c='crimson',label="Raven's villa"); ax.plot([],[],'.',c='black',label='beach club')
ax.legend(loc='lower left',fontsize=7.5); ax.set_title(LABEL,fontsize=10)
plt.tight_layout(); plt.savefig(OUT,dpi=90)
