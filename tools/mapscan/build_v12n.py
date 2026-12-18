# v12n = v12l with the old Wild West town buildings taken out of Haven town (E11)
# and Rust's own roadside monuments (supermarket, gas station, warehouse) put in their place.
# Raven's villa (E13), the Haven services, market, cafe, rocks and no-build sphere are kept.
# usage: python3 build_v12n.py SRC.map DST.map PREFABS.md
import sys, struct, time, math, hashlib, json, re, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__file__)); import rmap
SRC, DST, NAMES = sys.argv[1], sys.argv[2], sys.argv[3]
raw = open(SRC, 'rb').read(); ver = struct.unpack('<I', raw[:4])[0]; data = rmap.lz4net_decode(raw, 12)
def wv(v):
    o = bytearray()
    while True:
        c = v & 0x7f; v >>= 7
        if v: o.append(c | 0x80)
        else: o.append(c); return bytes(o)
def fld(f, b): return wv((f << 3) | 2) + wv(len(b)) + b
def fvec(f, v): return fld(f, b''.join(wv((k << 3) | 5) + struct.pack('<f', x) for k, x in zip((1, 2, 3), v)))
def hid(s): return struct.unpack('<I', hashlib.md5(s.encode()).digest()[:4])[0]
top = [(f, wt, bytes(v) if wt == 2 else v) for f, wt, v in rmap.fields(data)]
maps = {}
for k, (f, wt, v) in enumerate(top):
    if f == 2:
        for g, _, x in rmap.fields(v):
            if g == 1: maps[bytes(x).decode()] = k
S = [v for f, wt, v in top if f == 1][0]
def mapdata(name):
    for g, _, x in rmap.fields(top[maps[name]][2]):
        if g == 2: return bytes(x)
def setmap(name, b): top[maps[name]] = (2, 2, fld(1, name.encode()) + fld(2, b))
r = 2049; cs = S / (r - 1)
H = -500 + np.frombuffer(mapdata('height'), '<u2').reshape(r, r).astype(np.float64) / 32766 * 1000; H0 = H.copy()
def enc(Hm): return np.clip(np.round((Hm + 500) / 1000 * 32766), 0, 65535).astype('<u2')
def hat(x, z):
    j = (x + S / 2) / cs; i = (z + S / 2) / cs; j0 = int(j); i0 = int(i); fj = j - j0; fi = i - i0
    return H[i0, j0]*(1-fj)*(1-fi) + H[i0, j0+1]*fj*(1-fi) + H[i0+1, j0]*(1-fj)*fi + H[i0+1, j0+1]*fj*fi
log = []
# ---------------- 1. take out the old Wild West buildings
REMOVE = {'Haven:Valentain', 'Haven:Saloon', 'Haven:Bar', 'Haven:Sheriff'}
kill = set(); removed = {}
for k, (f, wt, v) in enumerate(top):
    if f != 3: continue
    cat = ''
    for g, _, x in rmap.fields(v):
        if g == 1: cat = bytes(x).decode(errors='replace'); break
    if cat in REMOVE: kill.add(k); removed[cat] = removed.get(cat, 0) + 1
log.append('removed old Wild West town pieces: ' + ', '.join(f'{c} {n}' for c, n in sorted(removed.items())))
# ---------------- 1b. flatten the bare mounds the old saloon, bar and sheriff stood on (Nick, 18 Dec: "Flatten them")
# cells more than 19.5 m high in the box north of the square, grown by ~5 m, are refilled from the ground around them
bx0, bx1, bz0, bz1 = -1300.0, -1140.0, 180.0, 290.0
i0, i1 = int((bz0 + S/2)/cs), int((bz1 + S/2)/cs) + 1; j0, j1 = int((bx0 + S/2)/cs), int((bx1 + S/2)/cs) + 1
sub = H[i0:i1, j0:j1].copy(); m = sub > 19.5
for _ in range(3):
    g = m.copy(); g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]; m = g
m[0, :] = m[-1, :] = m[:, 0] = m[:, -1] = False
mound_peak = float(sub[m].max()); f = sub.copy(); f[m] = np.median(sub[~m])
for _ in range(3000):
    avg = (np.roll(f, 1, 0) + np.roll(f, -1, 0) + np.roll(f, 1, 1) + np.roll(f, -1, 1)) / 4
    f[m] = avg[m]
H[i0:i1, j0:j1] = f
log.append(f'mounds north of the square: {int(m.sum())} height cells ({m.sum()*cs*cs:.0f} m2, highest {mound_peak:.1f} m) refilled to the ground around them, now {f[m].min():.1f}..{f[m].max():.1f} m')
# ---------------- 2. new buildings: Rust's own roadside monuments (ids checked against the prefab list and the live map)
names = set(re.findall(r'\|(assets/[^|]+\.prefab)\|', open(NAMES).read()))
M = 'assets/bundled/prefabs/autospawn/monument/roadside/'
# name, centre x, z, yaw, ground offset (ground height above the prefab origin, measured on the map's own copies),
# flat pad half-width (local x), pad local z range
SITES = [
    ('supermarket_1', -1295.0, 195.0, 270.0, 0.0, 24.0, (-30.0, 24.0)),
    ('gas_station_1', -1292.0, 146.0, 270.0, 3.0, 22.0, (-14.0, 26.0)),
    ('warehouse',     -1225.0, 125.0, 270.0, 0.0, 18.0, (-14.0, 20.0)),
]
GROUND = 15.0; SKIRT = 8.0
jj, ii = np.meshgrid(np.arange(r), np.arange(r))
items = []
for nm, cx, cz, yaw, goff, hx, (z0, z1) in SITES:
    path = M + nm + '.prefab'; assert path in names, path
    t = math.radians(yaw); ux = np.array([math.cos(t), -math.sin(t)]); uz = np.array([math.sin(t), math.cos(t)])
    R = 70
    i0, i1 = int((cz - R + S/2)/cs), int((cz + R + S/2)/cs); j0, j1 = int((cx - R + S/2)/cs), int((cx + R + S/2)/cs)
    X = jj[i0:i1, j0:j1]*cs - S/2 - cx; Z = ii[i0:i1, j0:j1]*cs - S/2 - cz
    LX = X*ux[0] + Z*ux[1]; LZ = X*uz[0] + Z*uz[1]
    zc, zh = (z0 + z1)/2, (z1 - z0)/2
    d = np.hypot(np.maximum(np.abs(LX) - hx, 0), np.maximum(np.abs(LZ - zc) - zh, 0))
    wgt = np.clip(1 - d/SKIRT, 0, 1); wgt = wgt*wgt*(3 - 2*wgt)
    sub = H[i0:i1, j0:j1]; inside = d == 0
    before = (sub[inside].min(), sub[inside].max())
    H[i0:i1, j0:j1] = sub*(1 - wgt) + GROUND*wgt
    oy = GROUND - goff
    items.append((nm, path, (cx, oy, cz), (0.0, yaw % 360, 0.0)))
    log.append(f'{nm}: at ({cx}, {oy}, {cz}) yaw {yaw}; ground under it set to {GROUND} m (was {before[0]:.2f}..{before[1]:.2f} m), blended over {SKIRT:.0f} m')
# ---------------- 2b. anything else left inside a new pad would clip into the new buildings: take it out
pads=[]
for nm, cx, cz, yaw, goff, hx, (z0, z1) in SITES:
    t=math.radians(yaw); pads.append((cx,cz,(math.cos(t),-math.sin(t)),(math.sin(t),math.cos(t)),hx,z0,z1))
inpad={}
for k,(f,wt,v) in enumerate(top):
    if f!=3 or k in kill: continue
    cat='';pos=None
    for g,_,x in rmap.fields(v):
        if g==1: cat=bytes(x).decode(errors='replace')
        elif g==3: pos=rmap.vec(x)
    if pos is None or cat=='Monument': continue
    for cx,cz,ux,uz,hx,z0,z1 in pads:
        X,Z=pos[0]-cx,pos[2]-cz; lx=X*ux[0]+Z*ux[1]; lz=X*uz[0]+Z*uz[1]
        if abs(lx)<=hx+2 and z0-2<=lz<=z1+2:
            kill.add(k); inpad[cat]=inpad.get(cat,0)+1; break
log.append('also removed, because they sat inside a new building pad: '+(', '.join(f'{c} {n}' for c,n in sorted(inpad.items())) or 'nothing'))
# ---------------- 3. write back
hb = enc(H).tobytes(); setmap('height', hb); setmap('terrain', hb)
log.append(f'height cells changed: {int((enc(H) != enc(H0)).sum())}')
newp = [(3, 2, fld(1, b'Monument') + wv((2 << 3) | 0) + wv(hid(p)) + fvec(3, pos) + fvec(4, rot) + fvec(5, (1.0, 1.0, 1.0)))
        for nm, p, pos, rot in items]
last3 = max(k for k, (f, _, _) in enumerate(top) if f == 3)
seq = [x for k, x in enumerate(top[:last3+1]) if k not in kill] + newp + [x for k, x in enumerate(top[last3+1:], last3+1) if k not in kill]
body = bytearray()
for f, wt, v in seq:
    if wt == 2: body += fld(f, v)
    elif wt == 0: body += wv(f << 3) + wv(v)
    else: body += wv((f << 3) | wt) + bytes(v)
open(DST, 'wb').write(struct.pack('<I', ver) + struct.pack('<q', int(time.time()*1000)) + rmap.lz4net_encode(bytes(body)))
json.dump({'log': log, 'items': items}, open(DST + '.log.json', 'w'), indent=1)
print('\n'.join(log))
