"""Plain 3D view of Raven's villa (pieces as coloured blocks on the ground), before and after."""
import sys,os,json,math,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import rmap
A,B,OUT=sys.argv[1:4]
NAMES={int(k):v for k,v in json.load(open(os.path.join(HERE,'allnames.json'))).items()}
base=lambda i: NAMES.get(i,'').rsplit('/',1)[-1]
CAT=os.environ.get('CAT','Monument|130032|v10_villa_clean.asset')
def load(f):
    _,_,d=rmap.load(f); M=rmap.parse(d); m={x['name']:bytes(x['data']) for x in M['maps']}
    return M,np.frombuffer(m['terrain'],'<u2').reshape(4097,4097).astype(float)/32766*1000-500
gi=lambda v:(v+2500)/5000*4096
def colour(n):
    if n.startswith('roof.twig'): return ('#f2e27a',60) if 'end' not in n else ('#ffffff',90)
    if n.startswith('roof'): return ('#7a4a2a',60) if 'end' not in n else ('#ffffff',90)
    if n.startswith(('wall','cabin_wall','wooden_')): return ('#c9b28a',40)
    if 'palm' in n or 'junk' in n or 'cracks' in n: return ('#2e8b2e',60)
    if n.startswith(('floor','foundation')): return ('#8f8f8f',40)
    if 'glass' in n: return ('#7fb7e6',30)
    if n=='test_cliff_1.prefab': return ('#ffffff',70)
    if n=='black_cube.prefab': return ('#111111',50)
    if n.startswith('pillar'): return ('#6b4a30',6)
    return None
def draw(ax,M,T,title,elev,azim):
    x0,x1,z0,z1=[float(v) for v in os.environ.get('BOX','162,206,2134,2162').split(',')]
    xs=np.arange(x0,x1,1.0); zs=np.arange(z0,z1,1.0); X,Z=np.meshgrid(xs,zs)
    H=np.array([[T[int(round(gi(z))),int(round(gi(x)))] for x in xs] for z in zs])
    ax.plot_surface(X,Z,H,color='#9bb36b',alpha=0.35,linewidth=0,shade=True)
    P=[(p,colour(base(p['id']))) for p in M['prefabs'] if p['category']==CAT]
    P=[(p,c) for p,c in P if c]
    for col,size in sorted({c for _,c in P},key=lambda c:c[1]):
        Q=[p for p,c in P if c==(col,size)]
        ax.scatter([p['pos'][0] for p in Q],[p['pos'][2] for p in Q],[p['pos'][1] for p in Q],c=col,s=size,depthshade=False,edgecolors='#555' if col=='#ffffff' else 'none',linewidths=0.4)
    ax.set_xlim(x0,x1); ax.set_ylim(z0,z1); zl=[float(v) for v in os.environ.get('ZLIM','4,24').split(',')]; ax.set_zlim(*zl); ax.set_box_aspect((x1-x0,z1-z0,zl[1]-zl[0]),zoom=1.35); ax.view_init(elev,azim); ax.set_axis_off(); ax.set_title(title,fontsize=11)
MA,TA=load(A); MB,TB=load(B)
fig=plt.figure(figsize=(16,12))
for k,(M,T,lab) in enumerate(((MA,TA,'BEFORE (live map)'),(MB,TB,'AFTER (test map v10c)'))):
    for r,(e,a) in enumerate(((22,-60),(14,30))):
        ax=fig.add_subplot(2,2,1+k+2*r,projection='3d'); draw(ax,M,T,os.environ.get('LABEL',"Raven's villa")+', '+lab+(' - from the south-west' if r==0 else ' - from the south-east'),e,a)
fig.text(0.5,0.02,os.environ.get('KEY','')+'brown = roof   white with grey edge = test-cliff trims and roof end caps   black = new trims   grey = floors   tan = walls   blue = glass   dark green = palms and ground bits   pale green = ground',ha='center',fontsize=11)
plt.tight_layout(rect=(0,0.04,1,1)); plt.savefig(OUT,dpi=85)
