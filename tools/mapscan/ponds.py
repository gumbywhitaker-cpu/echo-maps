import sys, pickle, math, numpy as np, collections
from scipy import ndimage
sys.path.insert(0,'/home/claude/scan'); import names
w = pickle.load(open(sys.argv[1],'rb'))
M = {m['name']: m['data'] for m in w['maps']}; S=w['size']
h = np.frombuffer(M['height'],'<u2').astype(np.float32); r=int(np.sqrt(h.size)); H=(-500+h/32766*1000).reshape(r,r)
cs=S/(r-1)
def g(x,z):
    c=S/math.floor(S/146.3); return f'{chr(65+int((x+S/2)//c))}{int((S/2-z)//c)}'
for lvl in (0.0, 0.5):
    lab,n=ndimage.label(H<lvl)
    edge=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))-{0}
    sizes=ndimage.sum(np.ones_like(H),lab,range(1,n+1))
    print(f'== cells below {lvl} m not joined to the open sea')
    for k in np.argsort(-sizes):
        L=k+1
        if L in edge or sizes[k]<4: continue
        ii,jj=np.where(lab==L); x=jj.mean()*cs-S/2; z=ii.mean()*cs-S/2
        print(f'  {sizes[k]*cs*cs:8.0f} m2 at {g(x,z)} ({x:.0f},{z:.0f}) deepest {H[ii,jj].min():.1f} m')
# shallow land near sea level: ground between 0 and 0.6 (gets wet with waves) away from the coast? count
lab,n=ndimage.label(H<0); edge=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))-{0}
sea=np.isin(lab,list(edge))
print('sea cells',sea.sum())
# Where does sea reach far into land? distance from map-edge-sea... skip
np.save('H.npy',H)
