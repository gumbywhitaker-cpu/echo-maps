import numpy as np
def grid(w, name):
    b = w['maps'][name]
    if name in ('height','water'):
        n = int(round((len(b)//2)**0.5)); a = np.frombuffer(b, '<u2').reshape(n, n).astype(np.float32)
        return a / 32768.0 * 1000.0 - 500.0   # world Y
    if name == 'topology':
        n = int(round((len(b)//4)**0.5)); return np.frombuffer(b, '<i4').reshape(n, n)
    return b
def w2g(x, z, size, n):
    # grid [row=z, col=x], world origin centre
    return (np.asarray(z)/size + 0.5)*(n-1), (np.asarray(x)/size + 0.5)*(n-1)
def sample(H, x, z, size):
    n = H.shape[0]; r, c = w2g(x, z, size, n)
    r0 = np.clip(np.floor(r).astype(int), 0, n-2); c0 = np.clip(np.floor(c).astype(int), 0, n-2)
    fr = r - r0; fc = c - c0
    return (H[r0,c0]*(1-fr)*(1-fc) + H[r0,c0+1]*(1-fr)*fc + H[r0+1,c0]*fr*(1-fc) + H[r0+1,c0+1]*fr*fc)
