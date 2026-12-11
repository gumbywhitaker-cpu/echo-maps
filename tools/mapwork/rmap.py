"""Rust .map reader/writer: 4-byte version + lz4net chunked stream of WorldSerialization protobuf."""
import struct, lz4.block

def _varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1
        r |= (c & 0x7f) << s; s += 7
        if c < 0x80: return r, i

def _enc_varint(n):
    out = bytearray()
    while True:
        c = n & 0x7f; n >>= 7
        if n: out.append(c | 0x80)
        else: out.append(c); return bytes(out)

def load(path):
    raw = open(path, 'rb').read()
    ver = struct.unpack('<I', raw[:4])[0]
    i, out = 4, bytearray()
    while i < len(raw):
        flags, i = _varint(raw, i)
        olen, i = _varint(raw, i)
        if flags & 1:
            clen, i = _varint(raw, i)
            out += lz4.block.decompress(raw[i:i+clen], uncompressed_size=olen); i += clen
        else:
            out += raw[i:i+olen]; i += olen
    return ver, bytes(out)

def save(path, ver, data, chunk=1 << 20):
    out = bytearray(struct.pack('<I', ver))
    for k in range(0, len(data), chunk):
        part = data[k:k+chunk]
        comp = lz4.block.compress(part, mode='high_compression', compression=9, store_size=False)
        out += _enc_varint(1) + _enc_varint(len(part)) + _enc_varint(len(comp)) + comp
    open(path, 'wb').write(out)

def fields(b):
    """yield (fieldno, wiretype, value, rawbytes) ; value is int/bytes"""
    i, n = 0, len(b)
    while i < n:
        st = i
        key, i = _varint(b, i); fn, wt = key >> 3, key & 7
        if wt == 0: v, i = _varint(b, i)
        elif wt == 1: v = b[i:i+8]; i += 8
        elif wt == 2:
            l, i = _varint(b, i); v = b[i:i+l]; i += l
        elif wt == 5: v = b[i:i+4]; i += 4
        else: raise ValueError('wiretype %d' % wt)
        yield fn, wt, v, b[st:i]

def ld(fn, payload):
    return _enc_varint((fn << 3) | 2) + _enc_varint(len(payload)) + payload

def f32(fn, x): return _enc_varint((fn << 3) | 5) + struct.pack('<f', x)
def vint(fn, x): return _enc_varint(fn << 3) + _enc_varint(x)

def vec(b):
    d = {1: 0.0, 2: 0.0, 3: 0.0}
    for fn, wt, v, r in fields(b): d[fn] = struct.unpack('<f', v)[0]
    return (d[1], d[2], d[3])

def enc_vec(x, y, z): return f32(1, x) + f32(2, y) + f32(3, z)

def world(data):
    """returns dict: size, maps{name:bytes}, prefabs[list raw], paths[list raw], order list of (kind, raw)"""
    w = {'size': None, 'maps': {}, 'prefabs': [], 'paths': [], 'other': []}
    for fn, wt, v, r in fields(data):
        if fn == 1: w['size'] = v
        elif fn == 2:
            name = dat = None
            for a, _, b, _ in fields(v):
                if a == 1: name = b.decode()
                elif a == 2: dat = b
            w['maps'][name] = dat
        elif fn == 3: w['prefabs'].append(v)
        elif fn == 4: w['paths'].append(v)
        else: w['other'].append(r)
    return w

def prefab(b):
    d = {'category': '', 'id': 0, 'pos': (0,0,0), 'rot': (0,0,0), 'scale': (1,1,1)}
    for fn, wt, v, r in fields(b):
        if fn == 1: d['category'] = v.decode(errors='replace')
        elif fn == 2: d['id'] = v
        elif fn == 3: d['pos'] = vec(v)
        elif fn == 4: d['rot'] = vec(v)
        elif fn == 5: d['scale'] = vec(v)
    return d

def enc_prefab(d):
    return ld(1, d['category'].encode()) + vint(2, d['id']) + ld(3, enc_vec(*d['pos'])) + ld(4, enc_vec(*d['rot'])) + ld(5, enc_vec(*d['scale']))

PATH_FIELDS = {1:'name',2:'spline',3:'start',4:'end',5:'width',6:'innerPadding',7:'outerPadding',8:'innerFade',9:'outerFade',10:'randomScale',11:'meshOffset',12:'terrainOffset',13:'splat',14:'topology',15:'nodes',16:'hierarchy'}
def path(b):
    d = {'nodes': [], '_raw': {}}
    for fn, wt, v, r in fields(b):
        k = PATH_FIELDS.get(fn, fn)
        if fn == 1: d['name'] = v.decode()
        elif fn == 15: d['nodes'].append(vec(v))
        elif wt == 5: d[k] = struct.unpack('<f', v)[0]
        elif wt == 0: d[k] = v
        else: d[k] = v
    return d

def enc_path(d):
    out = ld(1, d['name'].encode())
    for fn in range(2, 17):
        k = PATH_FIELDS[fn]
        if fn == 15:
            for p in d['nodes']: out += ld(15, enc_vec(*p))
            continue
        if k not in d: continue
        v = d[k]
        if isinstance(v, float): out += f32(fn, v)
        elif isinstance(v, bool) or isinstance(v, int): out += vint(fn, int(v))
    return out

def enc_world(w, maps_order=None):
    out = bytearray()
    out += vint(1, w['size'])
    for name in (maps_order or w['maps']):
        out += ld(2, ld(1, name.encode()) + ld(2, w['maps'][name]))
    for p in w['prefabs']: out += ld(3, p)
    for p in w['paths']: out += ld(4, p)
    for r in w['other']: out += r
    return bytes(out)
