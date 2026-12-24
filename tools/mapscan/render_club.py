"""Picture sheet for the beach club move: top row = walk maps before/after (from walk_check.py); bottom row = side cuts
through the club and Raven's villa, before and after, with sea level.  Usage: render_club.py BEFORE.map AFTER.map WALK_BEFORE.png WALK_AFTER.png OUT.png"""
import sys,os,json,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy import ndimage
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import rmap
A,B,WA,WB,OUT=sys.argv[1:6]
NAMES={int(k):v for k,v in json.load(open(os.path.join(HERE,'allnames.json'))).items()}
base=lambda i: NAMES.get(i,'').rsplit('/',1)[-1]
CLUB='Monument|133934|BeachClub_v10.asset'; VILLA='Monument|130032|v10_villa_clean.asset'
def load(f):
    M=rmap.parse(rmap.load(f)[2]); return M,np.frombuffer(bytes([m for m in M['maps'] if m['name']=='terrain'][0]['data']),'<u2').reshape(4097,4097).astype(float)/32766*1000-500
gi=lambda v:(np.asarray(v)+2500)/5000*4096
fig=plt.figure(figsize=(15,13))
for k,f in enumerate((WA,WB)):
    ax=fig.add_subplot(2,2,1+k); ax.imshow(plt.imread(f)); ax.set_axis_off()
for k,(f,lab) in enumerate(((A,'BEFORE (live map)'),(B,'AFTER (test map v10c)'))):
    M,T=load(f); ax=fig.add_subplot(4,2,5+k); ax2=fig.add_subplot(4,2,7+k)
    for a,(axis,fixed,rng,title) in ((ax,('z',182,(2120,2300),'north-south cut at x=182: villa (left) to the north shore')),(ax2,('x',2210,(90,290),'west-east cut at z=2210: west bay (left) across the club'))):
        s=np.arange(*rng,0.5)
        if axis=='z': h=ndimage.map_coordinates(T,[gi(s),gi(np.full_like(s,fixed))],order=1)
        else: h=ndimage.map_coordinates(T,[gi(np.full_like(s,fixed)),gi(s)],order=1)
        a.fill_between(s,-20,h,color='#c8b47a'); a.axhline(0,color='#2a6fdb',lw=1.2); a.fill_between(s,np.minimum(h,0),0,color='#7fb7e6',alpha=0.6)
        for cat,col in ((CLUB,'black'),(VILLA,'crimson')):
            P=np.array([p['pos'] for p in M['prefabs'] if p['category']==cat])
            sel=np.abs(P[:,0 if axis=='z' else 2]-fixed)<12
            a.scatter(P[sel,2 if axis=='z' else 0],P[sel,1],s=3,c=col)
        a.set_xlim(*rng); a.set_ylim(-12,26); a.set_title(lab+': '+title,fontsize=9); a.set_ylabel('height (m)',fontsize=8); a.tick_params(labelsize=7)
fig.text(0.5,0.005,'Side cuts: tan = ground, blue = sea (sea level is 0 m), black dots = beach club pieces, red dots = Raven\'s villa pieces (within 12 m of the cut line)',ha='center',fontsize=10)
plt.tight_layout(rect=(0,0.02,1,1)); plt.savefig(OUT,dpi=80)
