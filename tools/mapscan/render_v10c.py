import sys,os,json,math,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import rmap
A,B,OUT=sys.argv[1:4]
NAMES={int(k):v for k,v in json.load(open(os.path.join(HERE,'allnames.json'))).items()}
base=lambda i: NAMES.get(i,'').rsplit('/',1)[-1]
def load(f):
    _,_,d=rmap.load(f); M=rmap.parse(d); m={x['name']:bytes(x['data']) for x in M['maps']}
    return M,np.frombuffer(m['terrain'],'<u2').reshape(4097,4097).astype(float)/32766*1000-500
MA,TA=load(A); MB,TB=load(B)
gi=lambda v:(v+2500)/5000*4096
def crop(T,x0,x1,z0,z1): return T[int(gi(z0)):int(gi(z1)),int(gi(x0)):int(gi(x1))]
def shade(H):
    gy,gx=np.gradient(H); s=np.clip(0.6+0.4*(-gx-gy)/np.sqrt(1+gx*gx+gy*gy)*2,0,1); return s
def area(ax,M,T,box,cat,title,col='#d33'):
    x0,x1,z0,z1=box; H=crop(T,*box)
    ax.imshow(H,origin='lower',extent=[x0,x1,z0,z1],cmap='terrain',vmin=-10,vmax=30); ax.imshow(shade(H),origin='lower',extent=[x0,x1,z0,z1],cmap='gray',alpha=0.35)
    P=[p for p in M['prefabs'] if x0<p['pos'][0]<x1 and z0<p['pos'][2]<z1 and (cat is None or any(c in p['category'] for c in cat))]
    ax.scatter([p['pos'][0] for p in P],[p['pos'][2] for p in P],s=2,c=col); ax.set_title(title,fontsize=9); ax.set_xticks([]); ax.set_yticks([])
fig,axs=plt.subplots(3,3,figsize=(15,14))
B1=(140,230,2120,2230); area(axs[0,0],MA,TA,B1,['villa','BeachClub'],"Raven's villa + beach club, BEFORE"); area(axs[0,1],MB,TB,B1,['villa','BeachClub'],'AFTER (ground filled under villa floor)')
ax=axs[0,2]; V=[p for p in MB['prefabs'] if 'Monument|130032' in p['category']]
z=2148.5; xs=np.linspace(150,215,300)
for T,lab,c in ((TA,'ground before','#a55'),(TB,'ground after','#2a2')): ax.plot(xs,[T[int(round(gi(z))),int(round(gi(x)))] for x in xs],c=c,label=lab)
F=[p for p in V if base(p['id']).startswith(('foundation','floor')) and abs(p['pos'][2]-z)<4]
ax.scatter([p['pos'][0] for p in F],[p['pos'][1] for p in F],s=8,c='k',label='floors'); ax.legend(fontsize=8); ax.set_title("Raven's villa side cut (z 2148), height m",fontsize=9)
B2=(-300,-225,-800,-725); area(axs[1,0],MA,TA,B2,['131983'],'South villa, BEFORE'); area(axs[1,1],MB,TB,B2,['131983'],'South villa, AFTER')
ax=axs[1,2]
for M,c,lab,off,mk in ((MA,'#c33','roof end caps before',-0.25,'s'),(MB,'#2a2','roof end caps after',0.25,'s')):
    P=[p for p in M['prefabs'] if 'Monument|130032' in p['category'] and 'end.' in base(p['id'])]
    ax.scatter([p['pos'][2] for p in P],[(1 if p['pos'][0]>179 else 0)+off+(0.1 if 'left' in base(p['id']) else -0.1) for p in P],s=40,c=c,marker=mk,label=lab)
ax.set_yticks([0,1]); ax.set_yticklabels(['west roof side','east roof side']); ax.set_xlabel('along the roof ridge (z)')
ax.legend(fontsize=8); ax.set_title("Raven's villa roof end caps: before every slot had both caps",fontsize=9)
B3=(440,560,630,740); area(axs[2,0],MA,TA,B3,['v7_village'],'Cabin village, BEFORE (red = pieces)'); area(axs[2,1],MB,TB,B3,['v7_village'],'Cabin village, AFTER')
ax=axs[2,2]
for M,c,lab in ((MA,'#c33','before'),(MB,'#2a2','after')):
    P=[p for p in M['prefabs'] if 'v7_village' in p['category'] and math.hypot(p['pos'][0]-502,p['pos'][2]-682)<20]
    ax.scatter([p['pos'][0] for p in P],[p['pos'][1] for p in P],s=4,c=c,label=lab)
ax.legend(fontsize=8); ax.set_title('Cabin village by (502,682), side view: floating room removed',fontsize=9)
plt.tight_layout(); plt.savefig(OUT,dpi=90)
