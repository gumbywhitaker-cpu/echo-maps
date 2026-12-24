"""Before/after check for a Cayleon test copy: what changed, and that nothing else did."""
import sys,os,json,collections,math,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import rmap
A,B=sys.argv[1:3]
NAMES={int(k):v for k,v in json.load(open(os.path.join(HERE,'allnames.json'))).items()}
base=lambda i: NAMES.get(i,str(i)).rsplit('/',1)[-1]
_,_,a=rmap.load(A); MA=rmap.parse(a); _,_,b=rmap.load(B); MB=rmap.parse(b)
ma={m['name']:bytes(m['data']) for m in MA['maps']}; mb={m['name']:bytes(m['data']) for m in MB['maps']}
print('layers unchanged:',[k for k in ma if ma[k]==mb[k]]); print('layers changed:',[k for k in ma if ma[k]!=mb[k]])
print('paths unchanged:',MA['paths']==MB['paths'],'| prefabs',len(MA['prefabs']),'->',len(MB['prefabs']))
cats=lambda M:collections.Counter(p['category'] for p in M['prefabs'])
ca,cb=cats(MA),cats(MB); print('categories with a different count:',{k:(ca[k],cb[k]) for k in set(ca)|set(cb) if ca[k]!=cb[k]})
def bycat(M,c): return [p for p in M['prefabs'] if p['category']==c]
ch=collections.Counter(); same=[]
for c in ca:
    pa,pb=bycat(MA,c),bycat(MB,c)
    if len(pa)==len(pb):
        d=[(p,q) for p,q in zip(pa,pb) if p!=q]
        if d: ch.update((c.split('|')[-1][:24],base(p['id']),base(q['id'])) for p,q in d)
        else: same.append(c)
    else:
        ia=collections.Counter(base(p['id']) for p in pa); ib=collections.Counter(base(p['id']) for p in pb)
        ch.update({(c.split('|')[-1][:24],'removed',k):v for k,v in (ia-ib).items()}); ch.update({(c.split('|')[-1][:24],'added',k):v for k,v in (ib-ia).items()})
print('prefab changes:',dict(ch))
print('Outpost overlay identical:',bycat(MA,[c for c in ca if 'Outpost' in c][0])==bycat(MB,[c for c in cb if 'Outpost' in c][0]))
def ents(r):
    for g,w,x in rmap.fields(r):
        if g==4:
            f={h:bytes(y) for h,_,y in rmap.fields(bytes(x))}
            if f.get(1)==b'entities': return json.loads(f[2])
def hdr(r): return [(g,x) for g,w,x in rmap.fields(r) if w==0]+[bytes(x) for g,w,x in rmap.fields(r) if g==4 and b'entities' not in bytes(x)[:12]]
EA,EB=ents(ma['rustedit']),ents(mb['rustedit']); print('RustEdit header and other records unchanged:',hdr(ma['rustedit'])==hdr(mb['rustedit']))
ida={e['UniqueId'] for e in EB}; print('RustEdit entities',len(EA),'->',len(EB),'removed:',collections.Counter(base(e['PrefabID']) for e in EA if e['UniqueId'] not in ida))
print('entities kept unchanged:',all(e==f for e,f in zip([e for e in EA if e['UniqueId'] in ida],EB)))
J=json.loads(mb['monumentrecords']); ok=True
for r in J:
    idx=r['Prefabs']; good=all(('|%d|'%r['Uid']) in MB['prefabs'][i]['category'] for i in idx) and len(idx)==cb[[c for c in cb if ('|%d|'%r['Uid']) in c][0]]
    ok&=good
print('monument records point at the right pieces:',ok)
L=lambda m:np.frombuffer(m['terrain'],'<u2').reshape(4097,4097).astype(float)/32766*1000-500
TA,TB=L(ma),L(mb); D=TB-TA; ii,jj=np.nonzero(np.abs(D)>0.01); w=lambda i:i/4096*5000-2500
print('terrain cells changed',len(ii),'max raise %.2f m, max lower %.2f m'%(D.max(),-D.min()))
for lab,sel in (('north (Raven villa + club)',w(ii)>2000),('south villa',w(ii)<0)):
    if sel.any(): print('  %s x %.0f..%.0f z %.0f..%.0f'%(lab,w(jj[sel]).min(),w(jj[sel]).max(),w(ii[sel]).min(),w(ii[sel]).max()))
gi=lambda v:int(round((v+2500)/5000*4096))
bur=[(q['category'][:20],base(q['id'])) for q in MB['prefabs'] if abs(q['pos'][0])<2499 and abs(q['pos'][2])<2499 and D[gi(q['pos'][2]),gi(q['pos'][0])]>0.3 and 'villa' not in q['category'] and TA[gi(q['pos'][2]),gi(q['pos'][0])]-0.5<=q['pos'][1]<TB[gi(q['pos'][2]),gi(q['pos'][0])]-0.5]
print('other pieces newly buried by the ground fill:',len(bur))
for cat in ['Monument|130032|v10_villa_clean.asset','Monument|131983|v10_villa_clean.asset','Monument|133934|BeachClub_v10.asset']:
    out=[]
    for M,T in ((MA,TA),(MB,TB)):
        P=[p for p in M['prefabs'] if p['category']==cat and base(p['id']).startswith(('foundation','floor.','floor_'))]
        lo=min(p['pos'][1] for p in P); P=[p for p in P if p['pos'][1]<=lo+1.6]
        g=np.array([p['pos'][1]-T[gi(p['pos'][2]),gi(p['pos'][0])] for p in P]); out.append('gap>1m %d, ground through floor %d'%((g>1).sum(),(g<0).sum()))
    print('  %s ground-storey floors %d: before %s | after %s'%(cat.split('|')[-1][:14]+' '+cat.split('|')[1],len(P),*out))
hi=[p for p in MB['prefabs'] if 'v7_village' in p['category'] and p['pos'][1]>30]; print('cabin village pieces above 30 m after:',len(hi))
