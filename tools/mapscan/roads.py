import sys, pickle, math, numpy as np
sys.path.insert(0,'/home/claude/scan'); import names
w = pickle.load(open(sys.argv[1],'rb'))
M = {m['name']: m['data'] for m in w['maps']}; S=w['size']
h = np.frombuffer(M['height'],'<u2').astype(np.float32); r=int(np.sqrt(h.size)); H=(-500+h/32766*1000).reshape(r,r)
def th(x,z):
    j=np.clip((np.asarray(x)+S/2)/S*(r-1),0,r-1.001); i=np.clip((np.asarray(z)+S/2)/S*(r-1),0,r-1.001)
    j0=j.astype(int); i0=i.astype(int); fj=j-j0; fi=i-i0
    return H[i0,j0]*(1-fj)*(1-fi)+H[i0,j0+1]*fj*(1-fi)+H[i0+1,j0]*(1-fj)*fi+H[i0+1,j0+1]*fj*fi
def grid(x,z):
    cs=S/math.floor(S/146.3); col=int((x+S/2)//cs); row=int((S/2-z)//cs)
    return chr(65+col) if col<26 else 'A'+chr(65+col-26), row
def g(x,z): c,rw=grid(x,z); return f'{c}{rw}'
roads=[(p['name'],np.array(p['nodes'])) for p in w['paths'] if p['name'].startswith('Road')]
rivers=[(p['name'],np.array(p['nodes'])) for p in w['paths'] if p['name'].startswith('River')]
def segdist(P, N):
    best=1e9; bi=-1
    for i in range(len(N)-1):
        a=N[i,[0,2]]; b=N[i+1,[0,2]]; ab=b-a; L=ab@ab
        t=0 if L==0 else np.clip((P-a)@ab/L,0,1); d=np.linalg.norm(P-(a+t*ab))
        if d<best: best=d; bi=i
    return best, bi
print('== Roads')
tot=0
for nm,N in roads:
    L=np.linalg.norm(np.diff(N[:,[0,2]],axis=0),axis=1).sum(); tot+=L
    t=th(N[:,0],N[:,2]); dy=N[:,1]-t
    seg=np.linalg.norm(np.diff(N[:,[0,2]],axis=0),axis=1); grade=np.abs(np.diff(N[:,1]))/np.maximum(seg,0.1)*100
    wet=np.where(t<0.3)[0]
    ends=[]
    for e,idx in (('start',0),('end',-1)):
        P=N[idx,[0,2]]; dmin=1e9; who=None
        for nm2,N2 in roads:
            if nm2==nm: 
                # self (for loops)
                if len(N)>3:
                    d,_=segdist(P, N[3:] if idx==0 else N[:-3]); 
                    if d<dmin: dmin,who=d,nm2+'(self)'
                continue
            d,_=segdist(P,N2)
            if d<dmin: dmin,who=d,nm2
        ends.append((e,g(*P),round(dmin,1),who))
    print(f'{nm:8s} {L:6.0f} m nodes {len(N):4d}  road-vs-ground {dy.min():5.1f}..{dy.max():5.1f}  max grade {grade.max():4.0f}%  wet nodes {len(wet)}  ends {ends}')
print('total road km', tot/1000)
print('== Rivers')
for nm,N in rivers:
    t=th(N[:,0],N[:,2]); 
    print(nm, len(N), 'start', g(N[0,0],N[0,2]), 'ground at start', round(float(t[0]),1),'end', g(N[-1,0],N[-1,2]),'ground at end',round(float(t[-1]),1), 'node y', N[0,1].round(1), N[-1,1].round(1), 'uphill steps', int((np.diff(N[:,1])>0.5).sum()), 'ground min/max', t.min().round(1), t.max().round(1))
