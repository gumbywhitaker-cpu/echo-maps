import sys,pickle,numpy as np,collections; sys.path.insert(0,'/home/claude/tools'); import rmap,terr
def segint(p1,p2,q1,q2):
    d=(p2[0]-p1[0])*(q2[1]-q1[1])-(p2[1]-p1[1])*(q2[0]-q1[0])
    if abs(d)<1e-9: return None
    t=((q1[0]-p1[0])*(q2[1]-q1[1])-(q1[1]-p1[1])*(q2[0]-q1[0]))/d
    u=((q1[0]-p1[0])*(p2[1]-p1[1])-(q1[1]-p1[1])*(p2[0]-p1[0]))/d
    if 0<=t<=1 and 0<=u<=1: return t,u
    return None
def audit(w, verbose=True):
    H=terr.grid(w,'height'); S=w['size']
    paths=[rmap.path(p) for p in w['paths']]
    rails=[(q['name'],np.array(q['nodes'])) for q in paths if q['name'].startswith('Rail')]
    roads=[(q['name'],np.array(q['nodes'])) for q in paths if q['name'].startswith('Road')]
    P=[rmap.prefab(p) for p in w['prefabs']]
    bridge=np.array([p['pos'] for p in P if 'Bridge' in p['category']]) if any('Bridge' in p['category'] for p in P) else np.zeros((0,3))
    out={}
    # rails vs terrain
    for nm,N in rails:
        t=terr.sample(H,N[:,0],N[:,2],S); dy=N[:,1]-t
        nb=np.array([len(bridge)>0 and np.min(np.hypot(bridge[:,0]-x,bridge[:,2]-z))<20 for x,_,z in N])
        buried=np.where((dy<-0.3)&~nb)[0]; floating=np.where((dy>1.0)&~nb)[0]
        out[nm]={'buried':buried.tolist(),'floating':floating.tolist()}
        if verbose: print(f'{nm}: buried(>0.3m) {len(buried)} worst {dy.min():.2f}  floating(>1m, no bridge) {len(floating)} worst {dy[~nb].max() if (~nb).any() else 0:.2f}')
    # decor on rails/roads
    dec=[p for p in P if p['category']=='Decor']; D=np.array([p['pos'] for p in dec])
    for nm,N in rails+roads:
        hits=set()
        for i in range(len(N)-1):
            a=N[i,[0,2]];b=N[i+1,[0,2]]; ab=b-a; L=np.dot(ab,ab)
            t=np.clip(((D[:,[0,2]]-a)@ab)/L,0,1); d=np.linalg.norm(D[:,[0,2]]-(a+t[:,None]*ab),axis=1)
            hits.update(np.where(d<(4 if nm.startswith('Rail') else 6))[0].tolist())
        out.setdefault(nm,{})['decor']=sorted(hits)
        if verbose and hits: print(f'{nm}: {len(hits)} decor prefabs on it')
    # roads over water / ending in sea
    for nm,N in roads:
        t=terr.sample(H,N[:,0],N[:,2],S); wet=np.where(t<0.5)[0]
        out[nm]['wet']=wet.tolist()
        if verbose and len(wet): print(f'{nm}: {len(wet)} of {len(N)} nodes at/under sea level (idx {wet.min()}..{wet.max()})')
    # crossings
    cr=[]
    for rn,R in rails:
        for dn,Dd in roads:
            for i in range(len(Dd)-1):
                for j in range(len(R)-1):
                    r=segint(Dd[i,[0,2]],Dd[i+1,[0,2]],R[j,[0,2]],R[j+1,[0,2]])
                    if r:
                        a=Dd[i+1,[0,2]]-Dd[i,[0,2]]; b=R[j+1,[0,2]]-R[j,[0,2]]
                        ang=np.degrees(np.arccos(abs(a@b)/np.linalg.norm(a)/np.linalg.norm(b)))
                        p=Dd[i,[0,2]]+r[0]*a
                        cr.append((dn,i,rn,j,p.round(1).tolist(),round(ang)))
    out['crossings']=cr
    if verbose:
        print('road/rail crossings:',len(cr))
        for c in cr: print('  ',c)
    return out
if __name__=='__main__':
    v,w=pickle.load(open(sys.argv[1],'rb')); audit(w)
