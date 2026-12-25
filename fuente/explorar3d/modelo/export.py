#!/usr/bin/env python3
"""Arma accord_raw.glb con las piezas cortadas del escaneo + casco interior. Luego se optimiza con gltf-transform."""
import numpy as np, pickle, cv2, json, struct, sys
sys.path.insert(0, '/home/claude/scan')

class Glb:
    def __init__(s):
        s.bin = bytearray(); s.views = []; s.acc = []; s.meshes = []; s.nodes = []; s.mats = []; s.images = []; s.textures = []
    def _view(s, data, target=None):
        while len(s.bin) % 4: s.bin.append(0)
        off = len(s.bin); s.bin += data
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target: v['target'] = target
        s.views.append(v); return len(s.views) - 1
    def _acc(s, arr, ctype, typ, target, minmax=False):
        arr = np.ascontiguousarray(arr)
        a = {'bufferView': s._view(arr.tobytes(), target), 'componentType': ctype, 'count': int(arr.shape[0]) if typ != 'SCALAR' else int(arr.size), 'type': typ}
        if minmax: a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
        s.acc.append(a); return len(s.acc) - 1
    def image(s, data, mime):
        s.images.append({'bufferView': s._view(data), 'mimeType': mime}); s.textures.append({'source': len(s.images) - 1, 'sampler': 0}); return len(s.textures) - 1
    def mat(s, name, color=(1, 1, 1, 1), metal=0.0, rough=0.5, tex=None, blend=False, double=False):
        m = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': list(color), 'metallicFactor': metal, 'roughnessFactor': rough}}
        if tex is not None: m['pbrMetallicRoughness']['baseColorTexture'] = {'index': tex}
        if blend: m['alphaMode'] = 'BLEND'
        if double: m['doubleSided'] = True
        s.mats.append(m); return len(s.mats) - 1
    def mesh(s, name, V, F, N=None, UV=None, mat=0):
        used = np.unique(F); remap = np.full(len(V), -1, np.int64); remap[used] = np.arange(len(used))
        f = remap[F].astype(np.uint32)
        at = {'POSITION': s._acc(V[used].astype(np.float32), 5126, 'VEC3', 34962, True)}
        if N is not None: at['NORMAL'] = s._acc(N[used].astype(np.float32), 5126, 'VEC3', 34962)
        if UV is not None:
            uv = UV[used].astype(np.float32).copy(); uv[:, 1] = 1 - uv[:, 1]
            at['TEXCOORD_0'] = s._acc(uv, 5126, 'VEC2', 34962)
        s.meshes.append({'name': name, 'primitives': [{'attributes': at, 'indices': s._acc(f.reshape(-1), 5125, 'SCALAR', 34963), 'material': mat}]})
        s.nodes.append({'name': name, 'mesh': len(s.meshes) - 1})
    def save(s, path, extras=None):
        g = {'asset': {'version': '2.0', 'generator': 'rey-del-norte', 'copyright': '"2018 Honda Accord" por roflowhale (sketchfab.com/roflowhale), CC BY 4.0, modificado'},
             'scene': 0, 'scenes': [{'nodes': list(range(len(s.nodes)))}], 'nodes': s.nodes, 'meshes': s.meshes, 'materials': s.mats,
             'accessors': s.acc, 'bufferViews': s.views, 'buffers': [{'byteLength': len(s.bin)}]}
        if s.images: g['images'] = s.images; g['textures'] = s.textures; g['samplers'] = [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}]
        if extras: g['extras'] = extras
        js = json.dumps(g, separators=(',', ':')).encode()
        while len(js) % 4: js += b' '
        while len(s.bin) % 4: s.bin.append(0)
        with open(path, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(s.bin)))
            f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
            f.write(struct.pack('<II', len(s.bin), 0x004E4942)); f.write(s.bin)

def smooth_normals(V, F):
    key = np.round(V * 20000).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    acc = np.zeros((inv.max() + 1, 3))
    for k in range(3): np.add.at(acc, inv[F[:, k]], fn)
    N = acc[inv]; l = np.linalg.norm(N, axis=1); l[l == 0] = 1
    return N / l[:, None]

PAINT = ('cofre', 'salpicadera', 'puerta', 'costado', 'techo', 'cajuela', 'fascia', 'espejo', 'manija', 'tapa_gas', 'estribo', 'antena')
GLASS = ('parabrisas', 'medallon', 'vidrio', 'aleta')

def main(out):
    import os; outdir = os.path.dirname(os.path.abspath(out))
    V, UV, F, lab, _ = pickle.load(open('/home/claude/scan/out/cut.pkl', 'rb'))
    # detrás de las ruedas traseras el escaneo trae una arruga en la fascia: se plancha solo esa zona
    def plancha(V, sel_f, it=40):
        key = np.round(V * 5000).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
        Pw = V[first].copy(); fw = inv[F[sel_f]]
        mov = np.zeros(len(Pw), bool); mov[np.unique(fw)] = True
        # la orilla de la zona (vértices que también usa algún triángulo de fuera) se queda fija
        mov[np.unique(inv[F[~sel_f]])] = False
        e = np.concatenate([fw[:, [0, 1]], fw[:, [1, 2]], fw[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
        for _ in range(it):
            acc = np.zeros_like(Pw); cnt = np.zeros(len(Pw)); np.add.at(acc, e[:, 0], Pw[e[:, 1]]); np.add.at(cnt, e[:, 0], 1)
            m = mov & (cnt > 0); Pw[m] = 0.5 * Pw[m] + 0.5 * acc[m] / cnt[m][:, None]
        return Pw[inv]
    c3_ = V[F].mean(1)
    selp = np.array([l.startswith(('fascia_tras', 'costado')) for l in lab]) & (c3_[:, 2] > -1.93) & (c3_[:, 2] < -1.62) & (c3_[:, 1] > 0.36) & (c3_[:, 1] < 0.74) & (np.abs(c3_[:, 0]) > 0.7)
    V = plancha(V, selp)
    N = smooth_normals(V, F)
    # vidrios: el escaneo los trae con ondas; se alisan sus normales para que el reflejo salga parejo
    from scipy.spatial import cKDTree
    gm = np.zeros(len(V), bool); gm[np.unique(F[np.array([l.startswith(GLASS) for l in lab])])] = True
    gi = np.where(gm)[0]; tr = cKDTree(V[gi])
    nb = tr.query_ball_point(V[gi], 0.14)
    Ns = np.array([N[gi[b]].mean(0) for b in nb]); Ns /= np.linalg.norm(Ns, axis=1)[:, None] + 1e-12
    N[gi] = Ns
    # lámina: el escaneo trae la superficie con granito; se alisan un poco sus normales para que la pintura refleje parejo, como lámina de verdad
    SUAVE = ('cofre', 'salpicadera', 'puerta', 'costado', 'techo', 'cajuela', 'fascia', 'espejo', 'tapa_gas', 'estribo')
    pm_ = np.zeros(len(V), bool); pm_[np.unique(F[np.array([l.startswith(SUAVE) for l in lab])])] = True
    pi_ = np.where(pm_)[0]; tr2 = cKDTree(V[pi_]); nb2 = tr2.query_ball_point(V[pi_], 0.06)
    Np = np.array([N[pi_[b]].mean(0) for b in nb2]); Np /= np.linalg.norm(Np, axis=1)[:, None] + 1e-12
    N[pi_] = Np
    g = Glb()
    # la textura va en archivos aparte (x3d/tex2k.webp y tex4k.webp) y una máscara dice qué es pintura (lo que cambia de color)
    tex4 = cv2.imread('/home/claude/scan/out/tex.png')
    tex2 = cv2.resize(tex4, (2048, 2048), interpolation=cv2.INTER_AREA)
    cv2.imwrite(outdir + '/tex2k.webp', tex2, [cv2.IMWRITE_WEBP_QUALITY, 90]); cv2.imwrite(outdir + '/tex4k.webp', tex4, [cv2.IMWRITE_WEBP_QUALITY, 86])
    R = 2048; reg = np.zeros((R, R), np.uint8)
    NOTINT = ('rueda', 'faro', 'calavera', 'calaint', 'reflejante', 'placa', 'parrilla', 'rejilla', 'escape', 'moldura_salp', '_')
    tint = np.array([not l.startswith(NOTINT) for l in lab])
    P = np.stack([UV[:, 0] * R, (1 - UV[:, 1]) * R], 1)
    for f in F[tint]: cv2.fillConvexPoly(reg, P[f].astype(np.int32), 255)
    notint = np.zeros((R, R), np.uint8)
    for f in F[~tint]: cv2.fillConvexPoly(notint, P[f].astype(np.int32), 255)
    reg = cv2.dilate(reg, np.ones((5, 5), np.uint8)); reg[notint > 0] = 0
    for f in F[tint]: cv2.fillConvexPoly(reg, P[f].astype(np.int32), 255)
    lum = cv2.cvtColor(tex2, cv2.COLOR_BGR2GRAY).astype(np.float32)
    ss = lambda lo, hi: (lambda t: t * t * (3 - 2 * t))(np.clip((lum - lo) / (hi - lo), 0, 1))
    # en los paneles de lámina casi todo es pintura (solo las rayas oscuras de las uniones se respetan); en lo demás, solo lo claro
    lam = np.zeros((R, R), np.uint8)
    for f in F[np.array([l.startswith(PAINT) for l in lab])]: cv2.fillConvexPoly(lam, P[f].astype(np.int32), 255)
    mk = reg / 255.0 * np.where(lam > 0, ss(40, 90), ss(85, 150))
    # detrás de las ruedas traseras el escaneo trae una mancha negra (sombra) que parece hoyo: ahí todo se pinta, menos las rayas finas
    c3 = V[F].mean(1)
    zf = np.array([l.startswith(('costado', 'fascia_tras')) for l in lab]) & (c3[:, 2] > -1.97) & (c3[:, 2] < -1.60) & (c3[:, 1] > 0.33) & (c3[:, 1] < 0.78) & (np.abs(c3[:, 0]) > 0.6)
    zona = np.zeros((R, R), np.uint8)
    for f in F[zf]: cv2.fillConvexPoly(zona, P[f].astype(np.int32), 255)
    # orilla del arco de rueda: triángulos de lámina que quedaron dentro del radio de la tolva y venían en blanco
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
    zt = np.array([l.startswith('tolva') for l in lab]) & (np.abs(c3[:, 0]) > 0.87) & (np.abs(fn[:, 0]) > 0.6)
    orilla = np.zeros((R, R), np.uint8)
    for f in F[zt]: cv2.fillConvexPoly(orilla, P[f].astype(np.int32), 255)
    print('orilla de arco', int(zt.sum()))
    osc = (lum < 90).astype(np.uint8); kk = max(3, int(R / 2048 * 9)) | 1
    fino = osc & (1 - cv2.morphologyEx(osc, cv2.MORPH_OPEN, np.ones((kk, kk), np.uint8)))
    fino = cv2.GaussianBlur(fino.astype(np.float32), (0, 0), 1.0)
    mk = np.where(zona > 0, reg / 255.0 * (1 - np.clip(fino * 1.5, 0, 1)), mk)
    cv2.imwrite(outdir + '/mask.png', (mk * 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    m_paint = g.mat('paint', rough=0.35, metal=0.3)
    m_trim = g.mat('trim', rough=0.5)
    m_glass = g.mat('glass', rough=0.1)
    m_dark = g.mat('dark', color=(0.035, 0.035, 0.04, 1), rough=0.85, double=True)
    names = sorted(set(lab))
    for nm in names:
        if nm.startswith('_'): continue
        idx = np.where(lab == nm)[0]
        m = m_paint if nm.startswith(PAINT) else m_glass if nm.startswith(GLASS) else m_trim
        g.mesh(nm, V, F[idx], N, UV, m)
    # molduras de los vidrios: una tira negra pareja por todo el contorno de cada vidrio (tapa el borde disparejo del escaneo)
    m_mold = g.mat('mold', color=(0.03, 0.032, 0.036, 1), metal=0.2, rough=0.32, double=True)
    def suave(P_, it, cerrado=True):
        for _ in range(it):
            if cerrado: P_ = (np.roll(P_, 1, 0) + 2 * P_ + np.roll(P_, -1, 0)) / 4
            else: P_[1:-1] = (P_[:-2] + 2 * P_[1:-1] + P_[2:]) / 4
        return P_
    for nm in names:
        if not nm.startswith(GLASS): continue
        f = F[lab == nm]
        key = np.round(V * 5000).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
        fw = inv[f]; fw = fw[(fw[:, 0] != fw[:, 1]) & (fw[:, 1] != fw[:, 2]) & (fw[:, 0] != fw[:, 2])]
        e = np.concatenate([fw[:, [0, 1]], fw[:, [1, 2]], fw[:, [2, 0]]]); es = np.sort(e, 1)
        _, ix, cnt = np.unique(es, axis=0, return_index=True, return_counts=True)
        be = e[ix[cnt == 1]]
        nxt = {}
        for a_, b_ in be: nxt.setdefault(int(a_), []).append(int(b_))
        usados = set(); lazos = []
        for a0 in list(nxt):
            if a0 in usados: continue
            lz = [a0]; usados.add(a0); c = a0
            while True:
                sig = [x for x in nxt.get(c, []) if x not in usados]
                if not sig: break
                c = sig[0]; usados.add(c); lz.append(c)
            if len(lz) > 5: lazos.append(lz)
        VV = []; FF = []; NN = []; base_ = 0
        for lz in lazos:
            p = V[first[lz]].copy(); n_ = N[first[lz]].copy()
            cerr = np.linalg.norm(p[0] - p[-1]) < 0.03
            L = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1).sum() if cerr else np.linalg.norm(np.diff(p, axis=0), axis=1).sum()
            if L < (0.5 if cerr else 0.08): continue
            # se remuestrea parejo cada 1.2 cm y se suaviza para que la tira no herede los dientes
            pp = np.r_[p, p[:1]] if cerr else p; nn = np.r_[n_, n_[:1]] if cerr else n_
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pp, axis=0), axis=1))]; t = np.arange(0, L, 0.012)
            p = np.stack([np.interp(t, d, pp[:, k]) for k in range(3)], 1); n_ = np.stack([np.interp(t, d, nn[:, k]) for k in range(3)], 1)
            p = suave(p, 10, cerr); n_ = suave(n_, 40, cerr); n_ /= np.linalg.norm(n_, axis=1)[:, None] + 1e-12
            tg = np.roll(p, -1, 0) - np.roll(p, 1, 0)
            if not cerr: tg[0] = p[1] - p[0]; tg[-1] = p[-1] - p[-2]
            tg = tg.copy(); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
            sd = np.cross(tg, n_); sd /= np.linalg.norm(sd, axis=1)[:, None] + 1e-12
            w = 0.017 if nm.startswith(('parabrisas', 'medallon')) else 0.014
            k = len(p); q = p + n_ * 0.006
            VV += [q - sd * w, q + sd * w, q + n_ * 0.004]; NN += [n_, n_, n_]
            i = np.arange(k if cerr else k - 1); j = (i + 1) % k
            A = base_ + i; B = base_ + k + i; C = base_ + 2 * k + i; A2 = base_ + j; B2 = base_ + k + j; C2 = base_ + 2 * k + j
            FF += [np.stack([A, C, A2], 1), np.stack([C, C2, A2], 1), np.stack([C, B, C2], 1), np.stack([B, B2, C2], 1)]
            base_ += 3 * k
        if VV:
            g.mesh(nm + '__2', np.concatenate(VV), np.concatenate(FF), np.concatenate(NN), None, m_mold); print('moldura', nm, base_)
    # casco interior: la cáscara exterior metida 3 cm, simplificada
    import fast_simplification
    skip = ('rueda', 'tolva', 'espejo', '_bajo', 'antena', 'manija', 'escape')
    keep = np.array([not l.startswith(skip) for l in lab])
    groups = {'casco_motor': ('cofre',), 'casco_cabina': ('techo', 'parabrisas', 'medallon', 'vidrio', 'aleta', 'cubretablero'), 'casco_cajuela': ('cajuela', 'placa_tras', 'calaint')}
    def grp(l):
        for k, pre in groups.items():
            if l.startswith(pre): return k
        return 'casco'
    gl = np.array([grp(l) for l in lab])
    Vo = V - N * 0.03
    for k in ['casco', 'casco_motor', 'casco_cabina', 'casco_cajuela']:
        idx = np.where(keep & (gl == k))[0]
        used = np.unique(F[idx]); remap = np.full(len(V), -1); remap[used] = np.arange(len(used))
        v = Vo[used]; f = remap[F[idx]]
        key = np.round(v * 2000).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
        v = v[first]; f = inv[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        v2, f2 = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_reduction=0.93)
        n2 = smooth_normals(v2.astype(float), f2)
        g.mesh(k, v2.astype(float), f2, n2, None, m_dark)
        print(k, len(f2))
    g.save(out)
    import importlib, extras; importlib.reload(extras)
    g2 = Glb(); mid = {}
    for nm, me, mt in extras.build():
        if mt not in mid:
            c, mm, rr = extras.MATS[mt]; mid[mt] = g2.mat('x_' + mt, color=(*c, 1), metal=mm, rough=rr, double=(mt in ('dark', 'hose')))
        g2.mesh(nm, np.asarray(me.vertices, float), np.asarray(me.faces), np.asarray(me.vertex_normals, float), None, mid[mt])
    g2.save(out.replace('.glb', '_extras.glb'))
    g.save(out)
    print('ok', out, len(g.bin) // 1024, 'KB')

if __name__ == '__main__':
    main(sys.argv[1])
