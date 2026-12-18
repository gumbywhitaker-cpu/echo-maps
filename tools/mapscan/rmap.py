import struct, lz4.block, sys

def varint(b, i):
    r = 0; s = 0
    while True:
        c = b[i]; i += 1
        r |= (c & 0x7f) << s; s += 7
        if not c & 0x80: return r, i

def lz4net_decode(b, i):
    out = bytearray()
    n = len(b)
    while i < n:
        flags, i = varint(b, i)
        orig, i = varint(b, i)
        if flags & 1:
            clen, i = varint(b, i)
            out += lz4.block.decompress(bytes(b[i:i+clen]), uncompressed_size=orig); i += clen
        else:
            out += b[i:i+orig]; i += orig
    return bytes(out)

def lz4net_encode(data, chunk=1<<20):
    def wv(v):
        o = bytearray()
        while True:
            c = v & 0x7f; v >>= 7
            if v: o.append(c | 0x80)
            else: o.append(c); return bytes(o)
    out = bytearray()
    for k in range(0, len(data), chunk):
        part = data[k:k+chunk]
        comp = lz4.block.compress(part, store_size=False)
        if len(comp) < len(part):
            out += wv(1) + wv(len(part)) + wv(len(comp)) + comp
        else:
            out += wv(0) + wv(len(part)) + part
    return bytes(out)

def fields(b):
    i = 0; n = len(b)
    while i < n:
        key, i = varint(b, i)
        f, wt = key >> 3, key & 7
        if wt == 0:
            v, i = varint(b, i)
        elif wt == 1:
            v = b[i:i+8]; i += 8
        elif wt == 2:
            l, i = varint(b, i); v = b[i:i+l]; i += l
        elif wt == 5:
            v = b[i:i+4]; i += 4
        else:
            raise ValueError('wt %d at %d' % (wt, i))
        yield f, wt, v

def vec(b):
    x = y = z = 0.0
    for f, wt, v in fields(b):
        fv = struct.unpack('<f', v)[0]
        if f == 1: x = fv
        elif f == 2: y = fv
        elif f == 3: z = fv
    return (x, y, z)

def load(path):
    raw = open(path, 'rb').read()
    ver = struct.unpack('<I', raw[:4])[0]
    if ver >= 10:
        ts = struct.unpack('<q', raw[4:12])[0]; data = lz4net_decode(raw, 12)
    else:
        ts = None; data = lz4net_decode(raw, 4)
    return ver, ts, data

def parse(data):
    w = {'size': None, 'maps': [], 'prefabs': [], 'paths': [], 'other': []}
    for f, wt, v in fields(data):
        if f == 1: w['size'] = v
        elif f == 2:
            m = {}
            for g, _, x in fields(v):
                if g == 1: m['name'] = x.decode()
                elif g == 2: m['data'] = x
            w['maps'].append(m)
        elif f == 3:
            p = {'category': '', 'id': 0, 'pos': (0,0,0), 'rot': (0,0,0), 'scale': (1,1,1)}
            for g, _, x in fields(v):
                if g == 1: p['category'] = x.decode(errors='replace')
                elif g == 2: p['id'] = x
                elif g == 3: p['pos'] = vec(x)
                elif g == 4: p['rot'] = vec(x)
                elif g == 5: p['scale'] = vec(x)
            w['prefabs'].append(p)
        elif f == 4:
            p = {'nodes': []}
            for g, gwt, x in fields(v):
                if g == 1: p['name'] = x.decode()
                elif g == 15: p['nodes'].append(vec(x))
                elif gwt == 0: p[g] = x
                elif gwt == 5: p[g] = struct.unpack('<f', x)[0]
                else: p[g] = x
            w['paths'].append(p)
        else:
            w['other'].append((f, wt, v if wt != 2 else len(v)))
    return w
