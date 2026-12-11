import numpy as np, heapq, math
from scipy.spatial import cKDTree
from scipy import ndimage
import terr

TOPO_ROAD, TOPO_ROADSIDE, TOPO_MON, TOPO_RAIL, TOPO_RAILSIDE = 2048, 4096, 1024, 524288, 1048576

class Ctx:
    def __init__(s, w):
        s.w = w; s.S = w['size']
        s.H0 = terr.grid(w, 'height').astype(np.float64)
        s.H = s.H0.copy()
        s.n = s.H.shape[0]
        s.cell = s.S / (s.n - 1)
        s.protect = np.zeros_like(s.H, bool)
        s.T = np.frombuffer(w['maps']['topology'], '<i4').reshape(2048, 2048).copy()
        s.SP = np.frombuffer(w['maps']['splat'], np.uint8).reshape(8, 2048, 2048).copy()
        ys, xs = np.mgrid[0:s.n, 0:s.n]
        s.gx = xs * s.cell - s.S/2; s.gz = ys * s.cell - s.S/2   # world coords of height cells
    def h(s, x, z): return terr.sample(s.H, x, z, s.S)
    def h0(s, x, z): return terr.sample(s.H0, x, z, s.S)

def densify(P, step=1.0):
    out=[P[0]]
    for a,b in zip(P[:-1],P[1:]):
        L=np.linalg.norm(b[[0,2]]-a[[0,2]]); k=max(1,int(L/step))
        for t in np.arange(1,k+1)/k: out.append(a+(b-a)*t)
    return np.array(out)

def resample(P, step=7.5):
    P=np.asarray(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,[0,2]],axis=0),axis=1))]
    L=d[-1]; k=max(1,int(round(L/step))); s=np.linspace(0,L,k+1)
    return np.stack([np.interp(s,d,P[:,i]) for i in range(3)],1)

def chaikin(P, it=3):
    P=np.asarray(P,float)
    for _ in range(it):
        Q=[P[0]]
        for a,b in zip(P[:-1],P[1:]): Q+= [0.75*a+0.25*b, 0.25*a+0.75*b]
        Q.append(P[-1]); P=np.array(Q)
    return P

def apply_profile(ctx, P, hw, fade_min=8.0, mask_extra=None, offset=-0.125, only_up=False, only_down=False, fade_k=1.7, fade_max=15.0, max_change=None):
    """flatten terrain to polyline P (Nx3, y=road surface). hw: full-weight half width. Respects ctx.protect."""
    D=densify(P,0.75); tree=cKDTree(D[:,[0,2]])
    x0,z0=D[:,0].min(),D[:,2].min(); x1,z1=D[:,0].max(),D[:,2].max()
    pad=hw+40
    c0=int(max(0,(x0-pad+ctx.S/2)/ctx.cell)); c1=int(min(ctx.n-1,(x1+pad+ctx.S/2)/ctx.cell))
    r0=int(max(0,(z0-pad+ctx.S/2)/ctx.cell)); r1=int(min(ctx.n-1,(z1+pad+ctx.S/2)/ctx.cell))
    sub=(slice(r0,r1+1),slice(c0,c1+1))
    X=ctx.gx[sub]; Z=ctx.gz[sub]; old=ctx.H[sub]
    dist,idx=tree.query(np.stack([X.ravel(),Z.ravel()],1),distance_upper_bound=pad)
    ok=np.isfinite(dist); dist=np.where(ok,dist,1e9).reshape(X.shape); idx=np.where(ok,idx,0).reshape(X.shape)
    tgt=D[idx,1]+offset
    dh=np.abs(tgt-old); fade=np.clip(fade_k*dh,fade_min,fade_max)
    t=np.clip((dist-hw)/fade,0,1); wgt=1-(t*t*(3-2*t))
    wgt[dist>=1e8]=0
    wgt[ctx.protect[sub]]=0
    if mask_extra is not None: wgt[mask_extra[sub]]=0
    new=old*(1-wgt)+tgt*wgt
    if max_change is not None: new=old+np.clip(new-old,-max_change,max_change)
    if only_up: new=np.maximum(new,old)
    if only_down: new=np.minimum(new,old)
    ctx.H[sub]=new
    return sub, dist

def paint_road(ctx, P, hw):
    """topology ROAD/ROADSIDE + gravel splat on 2048 grids"""
    D=densify(P,1.0); tree=cKDTree(D[:,[0,2]])
    n=2048; cell=ctx.S/n
    x0,z0=D[:,0].min()-30,D[:,2].min()-30; x1,z1=D[:,0].max()+30,D[:,2].max()+30
    c0=int(max(0,(x0+ctx.S/2)/cell)); c1=int(min(n-1,(x1+ctx.S/2)/cell)); r0=int(max(0,(z0+ctx.S/2)/cell)); r1=int(min(n-1,(z1+ctx.S/2)/cell))
    ys,xs=np.mgrid[r0:r1+1,c0:c1+1]; X=(xs+0.5)*cell-ctx.S/2; Z=(ys+0.5)*cell-ctx.S/2
    dist,_=tree.query(np.stack([X.ravel(),Z.ravel()],1)); dist=dist.reshape(X.shape)
    T=ctx.T[r0:r1+1,c0:c1+1]; mon=(T&TOPO_MON)!=0
    road=(dist<hw)&~mon; side=(dist<hw+8)&~road&~mon
    T[road]|=TOPO_ROAD; T[side]|=TOPO_ROADSIDE
    g=np.clip((hw+1.5-dist)/2.0,0,1); g[mon]=0
    SP=ctx.SP[:,r0:r1+1,c0:c1+1].astype(np.float32)
    tot=SP.sum(0)+1e-6
    for k in range(8):
        tgt=255.0 if k==7 else 0.0
        SP[k]=SP[k]*(1-g)+tgt*g
    ctx.SP[:,r0:r1+1,c0:c1+1]=np.clip(SP,0,255).astype(np.uint8)

def unpaint_road(ctx, P, hw, keep_roads):
    D=densify(P,1.0); tree=cKDTree(D[:,[0,2]])
    K=np.concatenate([densify(k,1.0) for k in keep_roads]) if keep_roads else np.zeros((1,3))+1e9
    ktree=cKDTree(K[:,[0,2]])
    n=2048; cell=ctx.S/n
    x0,z0=D[:,0].min()-30,D[:,2].min()-30; x1,z1=D[:,0].max()+30,D[:,2].max()+30
    c0=int(max(0,(x0+ctx.S/2)/cell)); c1=int(min(n-1,(x1+ctx.S/2)/cell)); r0=int(max(0,(z0+ctx.S/2)/cell)); r1=int(min(n-1,(z1+ctx.S/2)/cell))
    ys,xs=np.mgrid[r0:r1+1,c0:c1+1]; X=(xs+0.5)*cell-ctx.S/2; Z=(ys+0.5)*cell-ctx.S/2
    pts=np.stack([X.ravel(),Z.ravel()],1)
    dist,_=tree.query(pts); kd,_=ktree.query(pts); dist=dist.reshape(X.shape); kd=kd.reshape(X.shape)
    T=ctx.T[r0:r1+1,c0:c1+1]; mon=(T&TOPO_MON)!=0
    clr=(dist<hw+8)&(kd>hw+8)&~mon
    T[clr]&=~(TOPO_ROAD|TOPO_ROADSIDE)
    g=np.clip((hw+1.5-dist)/2.0,0,1); g[(kd<hw+3)|mon]=0
    SP=ctx.SP[:,r0:r1+1,c0:c1+1].astype(np.float32)
    for k in range(8):
        tgt=255.0 if k==4 else 0.0   # grass
        SP[k]=SP[k]*(1-g)+tgt*g
    ctx.SP[:,r0:r1+1,c0:c1+1]=np.clip(SP,0,255).astype(np.uint8)

def grade_limit(y, step, gmax):
    y=y.copy()
    for _ in range(200):
        ch=False
        for i in range(1,len(y)):
            if y[i]-y[i-1]>gmax*step: y[i]=y[i-1]+gmax*step; ch=True
            elif y[i-1]-y[i]>gmax*step: y[i]=y[i-1]-gmax*step; ch=True
        for i in range(len(y)-2,-1,-1):
            if y[i]-y[i+1]>gmax*step: y[i]=y[i+1]+gmax*step; ch=True
            elif y[i+1]-y[i]>gmax*step: y[i]=y[i+1]-gmax*step; ch=True
        if not ch: break
    return y

def smooth_heights(y, win=5, fix_ends=True):
    if len(y)<3: return y
    k=np.ones(win)/win; yp=np.pad(y,(win//2,win//2),mode='edge'); s=np.convolve(yp,k,'valid')
    if fix_ends: s[0]=y[0]; s[-1]=y[-1]
    return s

# ---------- router ----------
class Router:
    def __init__(s, ctx, blocked, f=2):
        s.ctx=ctx; s.f=f
        H=ctx.H[::f,::f]; s.Hc=H; s.m=H.shape[0]; s.cell=ctx.cell*f
        s.block=blocked[::f,::f].copy()
    def w2c(s,x,z): return int(round((z+s.ctx.S/2)/s.cell)), int(round((x+s.ctx.S/2)/s.cell))
    def c2w(s,r,c): return c*s.cell-s.ctx.S/2, r*s.cell-s.ctx.S/2
    def route(s, a, b, maxnodes=600000, free_radius=6):
        Hc=s.Hc; m=s.m; blk=s.block.copy()
        for (x,z) in (a,b):
            r,c=s.w2c(x,z); rr=int(free_radius/s.cell)+1
            blk[max(0,r-rr):r+rr+1,max(0,c-rr):c+rr+1]=False
        sr,sc=s.w2c(*a); gr,gc=s.w2c(*b)
        moves=[(dr,dc) for dr in range(-2,3) for dc in range(-2,3) if (dr,dc)!=(0,0) and math.gcd(abs(dr),abs(dc))==1]
        g={ (sr,sc):0.0 }; par={}; pq=[(0.0,sr,sc)]; seen=0
        def hcost(r,c): return math.hypot(r-gr,c-gc)*s.cell
        while pq:
            f_,r,c=heapq.heappop(pq)
            if (r,c)==(gr,gc): break
            seen+=1
            if seen>maxnodes: return None
            gc0=g[(r,c)]
            for dr,dc in moves:
                r2,c2=r+dr,c+dc
                if r2<0 or c2<0 or r2>=m or c2>=m or blk[r2,c2]: continue
                # intermediate cell for knight moves
                if abs(dr)==2 or abs(dc)==2:
                    if blk[r+int(np.sign(dr)),c+int(np.sign(dc))]: continue
                d=math.hypot(dr,dc)*s.cell; gr_=abs(Hc[r2,c2]-Hc[r,c])/d
                cost=d*(1+6*gr_+400*max(0,gr_-0.10)**2)
                ng=gc0+cost
                if ng<g.get((r2,c2),1e18):
                    g[(r2,c2)]=ng; par[(r2,c2)]=(r,c); heapq.heappush(pq,(ng+hcost(r2,c2),r2,c2))
        if (gr,gc) not in g: return None
        path=[(gr,gc)]
        while path[-1]!=(sr,sc): path.append(par[path[-1]])
        path=path[::-1]
        pts=np.array([[*s.c2w(r,c)] for r,c in path])
        pts[0]=a; pts[-1]=b
        return pts
