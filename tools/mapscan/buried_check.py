import sys,json,collections,numpy as np; sys.path.insert(0,'.'); import rmap
names={int(k):v for k,v in json.load(open('allnames.json')).items()}
base=lambda i: names.get(i,str(i)).rsplit('/',1)[-1]
A,B=sys.argv[1:3]
def load(f):
    _,_,d=rmap.load(f); M=rmap.parse(d); m={x['name']:bytes(x['data']) for x in M['maps']}
    return M,np.frombuffer(m['terrain'],'<u2').reshape(4097,4097).astype(float)/32766*1000-500
MA,TA=load(A); MB,TB=load(B)
gi=lambda v:int(round((v+2500)/5000*4096))
def gmax(T,x,z,r=1.3):
    i,j=gi(z),gi(x); k=max(1,int(r/1.22)); return T[i-k:i+k+1,j-k:j+k+1].max()
KEYS=('foundation','floor','steps','stair','doorway','door','ramp','wall_300x300','lake','pool')
for cat in ['Monument|130032|v10_villa_clean.asset','Monument|131983|v10_villa_clean.asset']:
    bad=collections.Counter(); ex=[]
    for M,T,lab in ((MA,TA,'before'),(MB,TB,'after')):
        P=[p for p in M['prefabs'] if p['category']==cat and any(k in base(p['id']) for k in KEYS)]
        n=0
        for p in P:
            x,y,z=p['pos']; g=gmax(T,x,z)
            if g>y+0.05:
                n+=1
                if lab=='after': ex.append((round(g-y,2),base(p['id'])[:26],[round(v,1) for v in p['pos']]))
        print(cat.split('|')[1],lab,'walkable pieces checked',len(P),'with ground above their surface:',n)
    for e in sorted(ex,reverse=True)[:12]: print('   ',e)
