#!/usr/bin/env python3
"""Corta el escaneo del Accord en piezas con nombre. Marco: X izquierda, Y arriba, Z frente (metros)."""
import numpy as np, pickle, cv2, sys, json

V, F, UV, _ = pickle.load(open('out/mesh.pkl', 'rb'))
V = V.copy(); V[:, 0] -= 0.012
tex = cv2.imread('out/tex.png')
TH, TW = tex.shape[:2]

FWC = (1.505, 0.335); RWC = (-1.295, 0.335); RT = 0.352; RA = 0.405   # centros de rueda (Z,Y), radio llanta, radio arco

def M(p):  # refleja un polígono de vista superior/frontal (primer eje se queda, X cambia de signo)
    return p + [(a, -b) for a, b in reversed(p)]

# ---- polígonos (coordenadas en metros) ----
# vista lateral: (Z, Y)
SALP = [(1.82, 0.56), (1.82, 0.715), (1.9, 0.75), (1.6, 0.815), (1.3, 0.862), (1.16, 0.90), (1.085, 0.955), (0.83, 0.975), (0.93, 0.92), (1.00, 0.80), (1.045, 0.65), (1.03, 0.5), (0.995, 0.3), (0.985, 0.2), (1.12, 0.2), (1.10, 0.35)]
PDEL = [(0.985, 0.285), (0.995, 0.3), (1.03, 0.5), (1.045, 0.65), (1.00, 0.80), (0.93, 0.92), (0.83, 0.975), (0.6, 1.105), (0.3, 1.25), (0.0, 1.325), (-0.24, 1.345), (-0.155, 0.97), (-0.15, 0.9), (-0.16, 0.5), (-0.165, 0.285)]
PTRA = [(-0.165, 0.285), (-0.16, 0.5), (-0.15, 0.9), (-0.155, 0.97), (-0.24, 1.345), (-0.6, 1.33), (-0.93, 1.275), (-1.02, 1.22), (-1.17, 1.01), (-1.19, 0.95), (-1.17, 0.88), (-1.10, 0.75), (-1.0, 0.57), (-0.9, 0.4), (-0.85, 0.3), (-0.84, 0.285)]
ESTR = [(1.0, 0.285), (-0.86, 0.285), (-0.9, 0.12), (1.1, 0.12)]
GAS = [(-1.315, 0.84), (-1.33, 0.955), (-1.47, 0.965), (-1.51, 0.93), (-1.50, 0.84), (-1.46, 0.825)]
MSAL = [(1.04, 0.69), (1.28, 0.69), (1.29, 0.66), (1.2, 0.625), (1.06, 0.625)]
MAN_D = [(0.19, 0.80), (0.19, 0.885), (-0.13, 0.885), (-0.13, 0.80)]
MAN_T = [(-0.82, 0.80), (-0.82, 0.89), (-1.11, 0.89), (-1.11, 0.80)]
FTRA_S = [(-1.55, 0.2), (-1.60, 0.60), (-1.85, 0.64), (-2.03, 0.68), (-2.12, 0.79), (-2.6, 0.79), (-2.6, 0.1), (-1.6, 0.1)]
FARO_S = [(2.36, 0.60), (2.33, 0.72), (2.15, 0.755), (1.9, 0.755), (1.78, 0.74), (1.9, 0.695), (2.05, 0.665), (2.2, 0.62), (2.3, 0.59)]
# vista superior: (Z, X)
COFRE = M([(2.395, 0), (2.39, 0.3), (2.36, 0.5), (2.29, 0.63), (2.15, 0.72), (1.9, 0.79), (1.5, 0.83), (1.2, 0.848), (1.07, 0.855), (1.05, 0.80), (1.11, 0.7), (1.18, 0.5), (1.225, 0.25), (1.24, 0)])
TECHO = M([(0.50, 0), (0.48, 0.3), (0.42, 0.55), (0.36, 0.62), (0.0, 0.625), (-0.6, 0.615), (-1.0, 0.60), (-1.13, 0.58), (-1.185, 0.4), (-1.20, 0)])
CAJ_T = M([(-1.915, 0), (-1.915, 0.5), (-1.89, 0.615), (-2.0, 0.695), (-2.2, 0.68), (-2.34, 0.62), (-2.6, 0.62), (-2.6, 0)])
# vista frontal / trasera: (X, Y)   (X positivo = izquierda del carro)
def MX(p): return p + [(-a, b) for a, b in reversed(p)]
PARR = MX([(0, 0.705), (0.40, 0.695), (0.445, 0.62), (0.465, 0.535), (0.42, 0.50), (0, 0.50)])
REJ = MX([(0, 0.50), (0.42, 0.50), (0.38, 0.40), (0.305, 0.255), (0, 0.245)])
FARO_F = [(0.42, 0.615), (0.47, 0.665), (0.62, 0.71), (0.82, 0.75), (0.93, 0.75), (0.93, 0.62), (0.80, 0.605), (0.6, 0.56), (0.48, 0.56)]
NIEB = [(0.36, 0.335), (0.5, 0.405), (0.86, 0.405), (0.88, 0.33), (0.8, 0.285), (0.45, 0.285)]
CAJ_R = MX([(0, 0.605), (0.45, 0.61), (0.52, 0.64), (0.60, 0.72), (0.65, 0.80), (0.655, 1.1), (0, 1.1)])
PLACA_T = MX([(0, 0.635), (0.165, 0.635), (0.165, 0.785), (0, 0.785)])
PLACA_F = MX([(0, 0.355), (0.165, 0.355), (0.165, 0.51), (0, 0.51)])
ESC = [(0.46, 0.285), (0.50, 0.365), (0.76, 0.365), (0.78, 0.30), (0.72, 0.275)]
CALA_R = [(0.355, 0.90), (0.5, 0.95), (0.84, 0.95), (0.90, 0.86), (0.86, 0.75), (0.66, 0.725), (0.40, 0.695), (0.355, 0.72), (0.52, 0.80), (0.475, 0.86)]
CALA_S = [(-1.90, 0.895), (-2.1, 0.935), (-2.3, 0.94), (-2.42, 0.90), (-2.36, 0.71), (-2.2, 0.765), (-2.07, 0.795), (-1.95, 0.855)]

def sdist(P2, poly):
    """distancia con signo a un polígono (negativa adentro)"""
    poly = np.array(poly, float); n = len(poly)
    d = np.full(len(P2), 1e9); inside = np.zeros(len(P2), bool)
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]; ab = b - a
        t = np.clip(((P2 - a) @ ab) / (ab @ ab + 1e-12), 0, 1)
        d = np.minimum(d, np.linalg.norm(P2 - (a + t[:, None] * ab), axis=1))
        c = ((a[1] > P2[:, 1]) != (b[1] > P2[:, 1])) & (P2[:, 0] < (b[0] - a[0]) * (P2[:, 1] - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
        inside ^= c
    return np.where(inside, -d, d)

SIDE = lambda X: X[:, [2, 1]]
TOP = lambda X: X[:, [2, 0]]
TOPABS = lambda X: np.stack([X[:, 2], np.abs(X[:, 0])], 1)
FRONT = lambda X: X[:, [0, 1]]
FRONTABS = lambda X: np.stack([np.abs(X[:, 0]), X[:, 1]], 1)

def split(V, UVv, F, f, mask):
    fv = f(V)
    ok = mask(V)
    Vl = [V]; UVl = [UVv]; nV = len(V)
    s = fv[F] > 0
    mixed = (s.any(1) & ~s.all(1)) & ok[F].all(1)
    keep = F[~mixed]; new = []
    cache = {}; addV = []; addUV = []
    def mid(a, b):
        nonlocal nV
        k = (a, b) if a < b else (b, a)
        if k in cache: return cache[k]
        t = fv[a] / (fv[a] - fv[b])
        addV.append(V[a] + t * (V[b] - V[a])); addUV.append(UVv[a] + t * (UVv[b] - UVv[a]))
        cache[k] = nV; nV += 1
        return cache[k]
    for a, b, c in F[mixed]:
        sa, sb, sc = fv[a] > 0, fv[b] > 0, fv[c] > 0
        if sb != sa and sb != sc: a, b, c = b, c, a
        elif sc != sa and sc != sb: a, b, c = c, a, b
        ab, ac = mid(a, b), mid(a, c)
        new += [(a, ab, ac), (ab, b, c), (ab, c, ac)]
    if addV:
        V = np.vstack([V, np.array(addV)]); UVv = np.vstack([UVv, np.array(addUV)])
        F = np.vstack([keep, np.array(new, int)])
    return V, UVv, F

YBOT = lambda z: np.interp(z, [-2.5, -2.2, -1.72, -1.70, -0.92, -0.90, 1.08, 1.10, 1.88, 1.90, 2.5], [.35, .285, .255, 0, 0, .21, .21, 0, 0, .205, .205])

def contornos_vidrio():
    """Saca de la pintura del escaneo el contorno de cada vidrio, ya suavizado, para cortar con línea limpia."""
    C = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    cu = UV[F].mean(1); col = tex[np.clip(((1 - cu[:, 1]) * TH).astype(int), 0, TH - 1), np.clip((cu[:, 0] * TW).astype(int), 0, TW - 1)].astype(int)
    dark = col.sum(1) / 3 < 95
    S = 500.0
    def blob(sel, a0, a1, lo, hi, eps=0.006, minarea=0.02):
        w, h = int((hi[0] - lo[0]) * S), int((hi[1] - lo[1]) * S); img = np.zeros((h, w), np.uint8)
        P = np.stack([(V[:, a0] - lo[0]) * S, (hi[1] - V[:, a1]) * S], 1)
        for f in F[sel]: cv2.fillConvexPoly(img, P[f].astype(np.int32), 255)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)); img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, k); img = cv2.morphologyEx(img, cv2.MORPH_OPEN, k)
        img = cv2.GaussianBlur(img, (0, 0), 3); img = (img > 127).astype(np.uint8) * 255
        cs, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); out = []
        for c in cs:
            if cv2.contourArea(c) / S / S < minarea: continue
            c = cv2.approxPolyDP(c, eps * S, True)[:, 0, :].astype(float)
            out.append([(lo[0] + x / S, hi[1] - y / S) for x, y in c])
        return out
    G = {}
    for sgn, nm in ((1, 'izq'), (-1, 'der')):
        sel = dark & (C[:, 1] > 0.955) & (C[:, 0] * sgn > 0.5) & (np.abs(n[:, 0]) > 0.35) & (C[:, 2] < 0.95) & (C[:, 2] > -1.85)
        G['lado_' + nm] = blob(sel, 2, 1, (-2.0, 0.9), (1.1, 1.45))
    sel = dark & (C[:, 1] > 0.93) & (C[:, 2] > 0.33) & (C[:, 2] < 1.14 - 0.27 * C[:, 0] ** 2) & (np.abs(C[:, 0]) < 0.78) & (n[:, 2] > 0.25)
    G['parabrisas'] = blob(sel, 2, 0, (0.2, -0.9), (1.3, 0.9))
    sel = dark & (C[:, 1] > 0.93) & (C[:, 2] < -0.98) & (C[:, 2] > -1.95) & (np.abs(C[:, 0]) < 0.66) & (n[:, 2] < -0.2) & (n[:, 1] > 0.2)
    G['medallon'] = blob(sel, 2, 0, (-2.1, -0.8), (-0.9, 0.8))
    print({k: [len(p) for p in v] for k, v in G.items()})
    return G

def main():
    global V, F, UV
    G = contornos_vidrio()
    sideL = lambda X: X[:, 0] > 0.45
    sideR = lambda X: X[:, 0] < -0.45
    side = lambda X: np.abs(X[:, 0]) > 0.45
    lowside = lambda X: (np.abs(X[:, 0]) > 0.45) & (X[:, 1] < 1.0)
    up = lambda X: X[:, 1] > 0.6
    front = lambda X: X[:, 2] > 1.85
    rear = lambda X: X[:, 2] < -1.9
    cuts = []
    for poly in (SALP, PDEL, PTRA, ESTR, FTRA_S): cuts.append((lambda X, p=poly: sdist(SIDE(X), p), side))
    for poly in (GAS,): cuts.append((lambda X, p=poly: sdist(SIDE(X), p), sideL))
    for poly in (MSAL, MAN_D, MAN_T): cuts.append((lambda X, p=poly: sdist(SIDE(X), p), lambda X: np.abs(X[:, 0]) > 0.8))
    cuts.append((lambda X: sdist(SIDE(X), FARO_S), lambda X: np.abs(X[:, 0]) > 0.6))
    for poly, m in ((COFRE, up), (TECHO, lambda X: X[:, 1] > 1.2), (CAJ_T, lambda X: X[:, 1] > 0.9)): cuts.append((lambda X, p=poly: sdist(TOP(X), p), m))
    for poly in (PARR, REJ, PLACA_F): cuts.append((lambda X, p=poly: sdist(FRONT(X), p), front))
    for poly in (FARO_F, NIEB): cuts.append((lambda X, p=poly: sdist(FRONTABS(X), p), front))
    for poly in (CAJ_R, PLACA_T): cuts.append((lambda X, p=poly: sdist(FRONT(X), p), rear))
    cuts.append((lambda X: sdist(FRONTABS(X), ESC), rear))
    cuts.append((lambda X: sdist(FRONTABS(X), CALA_R), lambda X: X[:, 2] < -2.1))
    cuts.append((lambda X: sdist(SIDE(X), CALA_S), lambda X: np.abs(X[:, 0]) > 0.66))
    for c in (FWC, RWC):
        cuts.append((lambda X, c=c: RT - np.hypot(X[:, 2] - c[0], X[:, 1] - c[1]), lambda X: np.abs(X[:, 0]) > 0.6))
        cuts.append((lambda X, c=c: RA - np.hypot(X[:, 2] - c[0], X[:, 1] - c[1]), lambda X: np.abs(X[:, 0]) > 0.6))
    cuts.append((lambda X: X[:, 2] - 1.82, lambda X: (np.abs(X[:, 0]) > 0.6) & (X[:, 1] < 0.75)))
    for sgn, nm in ((1, 'izq'), (-1, 'der')):
        for p in G['lado_' + nm]: cuts.append((lambda X, p=p: sdist(SIDE(X), p), lambda X, sgn=sgn: (X[:, 0] * sgn > 0.5) & (X[:, 1] > 0.9)))
    for p in G['parabrisas']: cuts.append((lambda X, p=p: sdist(TOP(X), p), lambda X: (X[:, 1] > 0.9) & (X[:, 2] > 0.2)))
    for p in G['medallon']: cuts.append((lambda X, p=p: sdist(TOP(X), p), lambda X: (X[:, 1] > 0.9) & (X[:, 2] < -0.9)))
    cuts.append((lambda X: X[:, 1] - 0.16, lambda X: np.abs(X[:, 0]) < 0.8))
    cuts.append((lambda X: X[:, 1] - YBOT(X[:, 2]), lambda X: X[:, 1] < 0.45))   # orilla de abajo de estribos y defensas: corte parejo
    for f, m in cuts:
        V, UV, F = split(V, UV, F, f, m)
    print('tras cortes', len(V), len(F))
    C = V[F].mean(1)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    cu = UV[F].mean(1)
    col = tex[np.clip(((1 - cu[:, 1]) * TH).astype(int), 0, TH - 1), np.clip((cu[:, 0] * TW).astype(int), 0, TW - 1)].astype(int)  # BGR
    b, g, r = col[:, 0], col[:, 1], col[:, 2]
    lum = (r + g + b) / 3
    dark = lum < 95
    red = (r > 90) & (r > 1.3 * g) & (r > 1.3 * b)
    X, Y, Z = C[:, 0], C[:, 1], C[:, 2]; ax = np.abs(X)
    sd = np.where(X > 0, 'izq', 'der')
    lab = np.full(len(F), '', dtype=object)
    def setl(mask, name, bysd=False):
        m = mask & (lab == '')
        lab[m] = (name + '_' + sd[m]) if bysd else name
    inS = lambda p: sdist(SIDE(C), p) < 0
    inT = lambda p: sdist(TOP(C), p) < 0
    inF = lambda p: sdist(FRONT(C), p) < 0
    inFA = lambda p: sdist(FRONTABS(C), p) < 0
    dF = np.hypot(Z - FWC[0], Y - FWC[1]); dR = np.hypot(Z - RWC[0], Y - RWC[1])
    # ruedas y pasos de rueda
    setl((dF < RT) & (ax > 0.66), 'rueda_del', True); setl((dR < RT) & (ax > 0.66), 'rueda_tras', True)
    setl((dF < RA + 0.0) & (ax > 0.5) & (Y < 0.80), 'tolva_del', True); setl((dR < RA + 0.0) & (ax > 0.5) & (Y < 0.80), 'tolva_tras', True)
    # basura bajo el carro
    setl((dF > RA) & (dR > RA) & (Y < YBOT(Z)), '_bajo')
    setl((Y < 0.16) & (ax < 0.8) | (Y < 0.02), '_bajo')
    setl((n[:, 1] < -0.5) & (Y < 0.25), '_bajo')
    # espejos
    setl((ax > 0.905) & (Y > 0.86) & (Z > 0.50) & (Z < 0.97), 'espejo', True)
    setl((ax > 0.955) & (Y > 0.8), 'espejo', True)
    setl((ax > 0.875) & (Y > 0.925) & (Y < 1.03) & (Z > 0.66) & (Z < 0.92), 'espejo', True)
    # antena
    setl((Y > 1.405) & (Z < -0.95) & (Z > -1.25) & (ax < 0.1), 'antena')
    # vidrios (por color)
    def en(polys, view): 
        r = np.zeros(len(C), bool)
        for p in polys: r |= sdist(view(C), p) < 0
        return r
    setl(en(G['parabrisas'], TOP) & (Y > 0.9) & (Z > 0.2) & (n[:, 2] > 0.1), 'parabrisas')
    setl(en(G['medallon'], TOP) & (Y > 0.9) & (Z < -0.9) & (n[:, 2] < 0) & (n[:, 1] > 0.1), 'medallon')
    in_pd = inS(PDEL); in_pt = inS(PTRA)
    for sgn, nm in ((1, 'izq'), (-1, 'der')):
        sg = en(G['lado_' + nm], SIDE) & (X * sgn > 0.5) & (Y > 0.9) & (np.abs(n[:, 0]) > 0.2)
        setl(sg & in_pd, 'vidrio_del_' + nm); setl(sg & in_pt, 'vidrio_tras_' + nm); setl(sg & (Z < -0.9), 'aleta_' + nm)
    # luces
    setl((inFA(FARO_F) & (Z > 1.95)) | (inS(FARO_S) & (ax > 0.72)), 'faro', True)
    cala = ((Z < -2.15) & inFA(CALA_R)) | ((ax > 0.7) & inS(CALA_S))
    setl(cala & (ax > 0.645 - (Y - 0.80) * 0.1), 'calavera', True); setl(cala, 'calaint', True)
    setl((Z < -2.0) & red & (Y < 0.62), 'reflejante', True)
    # frente
    fr = Z > 1.95
    setl(fr & inF(PLACA_F) & (Z > 2.3), 'placa_del')
    setl(fr & inF(PARR), 'parrilla'); setl(fr & inF(REJ), 'rejilla_inf'); setl(fr & inFA(NIEB), 'niebla', True)
    # arriba
    setl(inT(COFRE) & (Y > 0.6) & (n[:, 1] > -0.2) & (Z > 1.0), 'cofre')
    setl(inT(TECHO) & (Y > 1.2), 'techo')
    setl((Z < -2.25) & inF(PLACA_T), 'placa_tras')
    setl((inT(CAJ_T) & (Y > 0.93) & (Z > -2.36)) | ((Z < -2.2) & inF(CAJ_R) & (Y > 0.55)), 'cajuela')
    # costados
    sm = ax > 0.5
    setl(sm & (ax > 0.86) & inS(MAN_D) & in_pd, 'manija_del', True); setl(sm & (ax > 0.86) & inS(MAN_T) & in_pt, 'manija_tras', True)
    setl(sm & (ax > 0.86) & inS(MSAL), 'moldura_salp', True)
    setl(sm & (X > 0) & inS(GAS), 'tapa_gas')
    setl((Z < -2.0) & inFA(ESC), 'escape', True)
    setl(sm & inS(ESTR) & (Y < 0.30), 'estribo', True)
    setl(sm & inS(SALP) & (Y < 1.0), 'salpicadera', True)
    setl(sm & in_pd, 'puerta_del', True); setl(sm & in_pt, 'puerta_tras', True)
    setl((Z > 1.82) | ((Z > 1.0) & (Y < 0.62) & (ax < 0.75)), 'fascia_del')
    setl((Z > 1.0) & (Y < 0.99), 'salpicadera', True)
    setl(inS(FTRA_S) | ((Z < -2.0) & (Y < 0.80)) | ((Z < -1.5) & (ax < 0.7) & (Y < 0.62)) | ((Z < -1.6) & (Y < 0.45)), 'fascia_tras')
    setl((Z > 0.3) & (Z < 1.3) & (Y > 0.9) & (ax < 0.8), 'cubretablero')
    setl(lab == '', 'costado', True)
    names, counts = np.unique(lab, return_counts=True)
    print(dict(zip(names, counts.tolist())))
    pickle.dump((V, UV, F, lab, n), open('out/cut.pkl', 'wb'))
    return V, UV, F, lab, n

def debug(V, F, lab, n):
    rng = np.random.default_rng(3); pal = {k: rng.integers(40, 255, 3).tolist() for k in sorted(set(lab))}
    pal['_bajo'] = [0, 0, 0]
    def view(name, ah, av, ad, sh, sdn, S=330):
        h = V[:, ah] * sh; v = V[:, av]; d = V[:, ad] * sdn
        x0, x1 = h.min() - .03, h.max() + .03; y0, y1 = v.min() - .03, v.max() + .03
        img = np.full((int((y1 - y0) * S), int((x1 - x0) * S), 3), 255, np.uint8)
        P = np.stack([(h - x0) * S, (y1 - v) * S], 1)
        order = np.argsort(d[F].mean(1)); facing = n[:, ad] * sdn > 0
        Lg = np.array([0.4, 0.6, 0.6]); Lg /= np.linalg.norm(Lg); shd = 0.55 + 0.45 * np.clip(np.abs(n @ Lg), 0, 1)
        for i in order:
            if facing[i]: cv2.fillConvexPoly(img, P[F[i]].astype(np.int32), [int(c * shd[i]) for c in pal[lab[i]]])
        cv2.imwrite(f'out/d_{name}.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 82])
    view('izq', 2, 1, 0, -1, 1); view('der', 2, 1, 0, 1, -1); view('arriba', 2, 0, 1, -1, 1); view('frente', 0, 1, 2, -1, 1, 450); view('atras', 0, 1, 2, 1, -1, 450)

if __name__ == '__main__':
    V, UV, F, lab, n = main()
    if '--debug' in sys.argv: debug(V, F, lab, n)
