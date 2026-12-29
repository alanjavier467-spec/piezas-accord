#!/usr/bin/env python3
"""Arma accord_raw.glb con las piezas cortadas del escaneo + casco interior. Luego se optimiza con gltf-transform."""
import numpy as np, pickle, cv2, json, struct, sys, os
AQUI = os.path.dirname(os.path.abspath(__file__))      # carpeta de estos scripts; los datos intermedios van en out/
sys.path.insert(0, AQUI)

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
    V, UV, F, lab, _ = pickle.load(open(AQUI + '/out/cut.pkl', 'rb'))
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
    pi_ = np.where(pm_)[0]; tr2 = cKDTree(V[pi_]); nb2 = tr2.query_ball_point(V[pi_], 0.11)
    Np = np.array([N[pi_[b]].mean(0) for b in nb2]); Np /= np.linalg.norm(Np, axis=1)[:, None] + 1e-12
    N[pi_] = Np
    # los paneles grandes y planos (cofre, techo, cajuela, puertas, salpicaderas, costados) todavía más lisos, cada panel por separado para no borrar sus orillas
    for pref in ('cofre', 'techo', 'cajuela', 'puerta_del_izq', 'puerta_del_der', 'puerta_tras_izq', 'puerta_tras_der', 'salpicadera_izq', 'salpicadera_der', 'costado_izq', 'costado_der'):
        pg_ = np.unique(F[np.array([l.startswith(pref) for l in lab])])
        if len(pg_) < 10: continue
        trp = cKDTree(V[pg_]); nbp = trp.query_ball_point(V[pg_], 0.20)
        Nq = np.array([N[pg_[b]].mean(0) for b in nbp]); Nq /= np.linalg.norm(Nq, axis=1)[:, None] + 1e-12
        N[pg_] = Nq
    # y un último paso corto entre paneles vecinos, para que no se note un cambio de tono de una pieza a la otra
    nb3 = tr2.query_ball_point(V[pi_], 0.045)
    Np = np.array([N[pi_[b]].mean(0) for b in nb3]); Np /= np.linalg.norm(Np, axis=1)[:, None] + 1e-12
    N[pi_] = Np
    g = Glb()
    # la textura va en archivos aparte (x3d/tex2k.webp y tex4k.webp) y una máscara dice qué es pintura (lo que cambia de color)
    tex4 = cv2.imread(AQUI + '/out/tex.png')
    tex2 = cv2.resize(tex4, (2048, 2048), interpolation=cv2.INTER_AREA)
    cv2.imwrite(outdir + '/tex2k.webp', tex2, [cv2.IMWRITE_WEBP_QUALITY, 90]); cv2.imwrite(outdir + '/tex4k.webp', tex4, [cv2.IMWRITE_WEBP_QUALITY, 86])
    R = 2048; reg = np.zeros((R, R), np.uint8)
    NOTINT = ('rueda', 'faro', 'calavera', 'calaint', 'reflejante', 'placa', 'parrilla', 'rejilla', 'niebla', 'escape', 'moldura_salp', '_')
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
    # en la lámina todo es pintura, menos las zonas negras GRANDES (rejillas, plásticos); las rayas finas de la foto se pintan encima
    osc0 = (lum < 70).astype(np.uint8); kg = max(5, int(R / 2048 * 13)) | 1
    grande = cv2.GaussianBlur(cv2.morphologyEx(osc0, cv2.MORPH_OPEN, np.ones((kg, kg), np.uint8)).astype(np.float32), (0, 0), 1.2)
    mk = reg / 255.0 * np.where(lam > 0, 1 - np.clip(grande * 1.3, 0, 1), ss(85, 150))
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
    # faros y calaveras: el corte del escaneo les dejó pegada una orilla de lámina (blanca); esa orilla sí se pinta del color del carro
    kk2 = max(3, int(R / 2048 * 9)) | 1
    hsv = cv2.cvtColor(tex2, cv2.COLOR_BGR2HSV); blanco = ((hsv[:, :, 1] < 46) & (hsv[:, :, 2] > 125)).astype(np.uint8)
    FARO = [(0.405, 0.602), (0.43, 0.655), (0.47, 0.685), (0.52, 0.697), (0.60, 0.708), (0.70, 0.722), (0.78, 0.737), (0.84, 0.748), (0.868, 0.745), (0.885, 0.715), (0.885, 0.675), (0.868, 0.648), (0.80, 0.630), (0.70, 0.605), (0.60, 0.578), (0.52, 0.560), (0.47, 0.560), (0.43, 0.580)]
    from shapely.geometry import Polygon as _Pol2
    from shapely import contains_xy as _cxy2
    # faros: dentro de su contorno real NO se pinta nada (ahí lo blanco es mica y cromo); solo se pinta la lámina que el corte les dejó por fuera
    def pinta_fuera(pref, pol_):
        """de las mallas `pref`, marca los pixeles cuya posición real (|x|, y) cae FUERA del contorno pol_"""
        zf_ = np.zeros((R, R), np.uint8)
        for f in F[np.array([l.startswith(pref) for l in lab])]:
            pt = P[f]; bx0, by0 = np.floor(pt.min(0)).astype(int); bx1, by1 = np.ceil(pt.max(0)).astype(int) + 1
            if bx1 - bx0 < 1 or by1 - by0 < 1: continue
            gx_, gy_ = np.meshgrid(np.arange(bx0, bx1) + 0.5, np.arange(by0, by1) + 0.5); q_ = np.stack([gx_.ravel(), gy_.ravel()], 1)
            T_ = np.array([pt[1] - pt[0], pt[2] - pt[0]]).T
            if abs(np.linalg.det(T_)) < 1e-9: continue
            uv_ = np.linalg.solve(T_, (q_ - pt[0]).T).T; ins = (uv_[:, 0] >= -0.02) & (uv_[:, 1] >= -0.02) & (uv_.sum(1) <= 1.02)
            w3 = V[f[0]] + np.outer(uv_[:, 0], V[f[1]] - V[f[0]]) + np.outer(uv_[:, 1], V[f[2]] - V[f[0]])
            fuera_ = ins & ~_cxy2(pol_, np.abs(w3[:, 0]), w3[:, 1])
            qi = q_[fuera_].astype(int); ok_ = (qi[:, 0] >= 0) & (qi[:, 0] < R) & (qi[:, 1] >= 0) & (qi[:, 1] < R); zf_[qi[ok_, 1], qi[ok_, 0]] = 1
        return zf_
    zf_ = pinta_fuera('faro', _Pol2(FARO).buffer(-0.004))
    mk = np.maximum(mk, np.clip(cv2.GaussianBlur((zf_ & blanco).astype(np.float32), (0, 0), 0.8) * 1.4, 0, 1))
    # luz de niebla: su hueco negro (con la lámpara adentro) no se pinta; el contorno del hueco sale de dónde está lo negro en el escaneo
    from shapely.geometry import MultiPoint as _Mp
    fn_ = F[np.array([l.startswith('niebla') for l in lab])]; rs_ = np.random.RandomState(11)
    ar_ = np.linalg.norm(np.cross(V[fn_[:, 1]] - V[fn_[:, 0]], V[fn_[:, 2]] - V[fn_[:, 0]]), axis=1); pk = rs_.choice(len(fn_), 80000, p=ar_ / ar_.sum())
    u_ = rs_.rand(80000, 2); fl_ = u_.sum(1) > 1; u_[fl_] = 1 - u_[fl_]
    bar_ = lambda A_: A_[fn_[pk, 0]] + (A_[fn_[pk, 1]] - A_[fn_[pk, 0]]) * u_[:, :1] + (A_[fn_[pk, 2]] - A_[fn_[pk, 0]]) * u_[:, 1:]
    Wn = bar_(V); Pn = bar_(P).astype(int).clip(0, R - 1); osc_n = lum[Pn[:, 1], Pn[:, 0]] < 70
    pn_ = np.unique(np.round(np.stack([np.abs(Wn[osc_n, 0]), Wn[osc_n, 1]], 1) / 0.006).astype(int), axis=0) * 0.006        # lo negro, en cuadrícula de 6 mm (pocos puntos: engordarlos todos tronaba la memoria)
    hueco_n = _Mp(pn_).buffer(0.022, 4).buffer(-0.016)     # lo negro, engordado para que cubra la lámpara que lleva adentro
    print('hueco de la niebla (|x|, y):', np.round(hueco_n.bounds, 3))
    zn_ = pinta_fuera('niebla', hueco_n)
    mk = np.maximum(mk, np.clip(cv2.GaussianBlur((zn_ & blanco).astype(np.float32), (0, 0), 0.8) * 1.4, 0, 1))
    for pref in ('calavera', 'calaint', 'reflejante', 'rejilla'):
        sel_ = np.array([l.startswith(pref) for l in lab]); rl = np.zeros((R, R), np.uint8)
        for f in F[sel_]: cv2.fillConvexPoly(rl, P[f].astype(np.int32), 255)
        orilla_ = (rl > 0) & (cv2.erode(rl, np.ones((kk2, kk2), np.uint8), iterations=2) == 0)
        zona_ = orilla_.copy()
        if pref == 'calaint':
            # la calavera interior ocupa solo la parte de arriba de su recorte: lo de abajo es tapa de cajuela
            bajo = sel_ & (c3[:, 1] < 0.812) & (np.abs(c3[:, 0]) < 0.60); rb = np.zeros((R, R), np.uint8)
            for f in F[bajo]: cv2.fillConvexPoly(rb, P[f].astype(np.int32), 255)
            zona_ |= rb > 0
        # donde el corte cruza el cristal claro de la calavera (entre tapa y costado) no se pinta nada: ahí lo blanco es mica
        cruza = sel_ & (np.abs(c3[:, 0]) > 0.60) & (np.abs(c3[:, 0]) < 0.70) & (c3[:, 1] > 0.80) & (c3[:, 1] < 0.90); rc_ = np.zeros((R, R), np.uint8)
        for f in F[cruza]: cv2.fillConvexPoly(rc_, P[f].astype(np.int32), 255)
        zona_ &= rc_ == 0
        pinta_ = cv2.GaussianBlur((zona_ & (blanco > 0)).astype(np.float32), (0, 0), 0.8)
        mk = np.maximum(mk, np.clip(pinta_ * 1.4, 0, 1))
    cv2.imwrite(outdir + '/mask.png', (mk * 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    m_paint = g.mat('paint', rough=0.35, metal=0.3)
    m_trim = g.mat('trim', rough=0.5)
    m_glass = g.mat('glass', rough=0.1)
    m_dark = g.mat('dark', color=(0.035, 0.035, 0.04, 1), rough=0.85, double=True)
    names = sorted(set(lab))
    # moldura de la cajuela: su contorno (vista de atrás) y fuera la lámina del escaneo que queda debajo de ella
    # medido sobre el escaneo: barra entre las calaveras + la parte que baja entre el cristal claro (arriba) y la tira roja de abajo; no toca ninguna mica
    half = [(0.0, 0.948), (0.05, 0.948), (0.066, 0.915), (0.335, 0.915), (0.350, 0.903), (0.368, 0.884), (0.385, 0.864), (0.428, 0.824), (0.47, 0.818), (0.596, 0.818), (0.600, 0.797), (0.55, 0.786), (0.45, 0.772), (0.405, 0.772), (0.372, 0.788), (0.335, 0.810), (0.30, 0.821), (0.27, 0.825), (0.0, 0.826)]
    POLY_MOLD = half + [(-x_, y_) for x_, y_ in reversed(half[1:-1])]
    from shapely.geometry import Polygon as _Pol, Point as _Pt
    from shapely import contains_xy as _cxy
    POL_M = _Pol(POLY_MOLD)
    c3m = V[F].mean(1)
    pin_ = POL_M.buffer(-0.006); vin = _cxy(pin_, V[:, 0], V[:, 1])          # solo se quitan los triángulos que quedan COMPLETOS debajo de la moldura (si no, quedan hoyos en la orilla)
    bajo_m = (lab == 'cajuela') & (c3m[:, 2] < -2.2) & vin[F].all(1)
    lab = lab.copy(); lab[bajo_m] = '_encimado'; print('lámina bajo la moldura de cajuela', int(bajo_m.sum()))
    # contorno limpio del parabrisas y del medallón; la lámina que el escaneo dejó encimada adentro de ese contorno (orillas dentadas del techo) se quita
    CONT = {}
    c3x = V[F].mean(1); pint = np.array([l.startswith(PAINT) for l in lab])
    for nm in ('parabrisas', 'medallon'):
        Pg = V[np.unique(F[lab == nm])]
        c0_ = np.array([0.0, 0.5 * (Pg[:, 2].min() + Pg[:, 2].max())])
        # el techo del escaneo trae pegada una franja que en la foto es vidrio (oscura): cuenta como vidrio y se quita del techo
        pc = P[F].mean(1).astype(int).clip(0, R - 1); osc = mk[pc[:, 1], pc[:, 0]] < 0.45
        cerca = (np.abs(c3x[:, 0]) < np.abs(Pg[:, 0]).max()) & (c3x[:, 2] > Pg[:, 2].min() - 0.22) & (c3x[:, 2] < Pg[:, 2].max() + 0.22) & (c3x[:, 1] > Pg[:, 1].max() - 0.12)
        esv = np.array([l.startswith('techo') for l in lab]) & osc & cerca
        print('techo que en realidad es vidrio', nm, int(esv.sum()))
        # muestreo denso sobre los triángulos del vidrio (con solo los vértices el contorno salía con lóbulos)
        fg = F[(lab == nm) | esv]; rs = np.random.RandomState(7)
        ar = np.linalg.norm(np.cross(V[fg[:, 1]] - V[fg[:, 0]], V[fg[:, 2]] - V[fg[:, 0]]), axis=1); pick = rs.choice(len(fg), 120000, p=ar / ar.sum())
        u_ = rs.rand(120000, 2); fl_ = u_.sum(1) > 1; u_[fl_] = 1 - u_[fl_]
        Pg = V[fg[pick, 0]] + (V[fg[pick, 1]] - V[fg[pick, 0]]) * u_[:, :1] + (V[fg[pick, 2]] - V[fg[pick, 0]]) * u_[:, 1:]
        lab = lab.copy(); lab[esv] = '_encimado'
        dq = Pg[:, [0, 2]] - c0_
        ang = np.arctan2(dq[:, 1], dq[:, 0]); rad = np.linalg.norm(dq, axis=1); NB = 200
        bi = ((ang + np.pi) / (2 * np.pi) * NB).astype(int) % NB; rr = np.full(NB, np.nan)
        for b_ in range(NB):
            q_ = bi == b_
            if q_.sum(): rr[b_] = np.percentile(rad[q_], 99)
        ib = np.arange(NB); okb = ~np.isnan(rr); rr = np.interp(ib, ib[okb], rr[okb], period=NB)
        rr = np.median(np.stack([np.roll(rr, k_) for k_ in range(-3, 4)]), 0)      # quita picos y huecos sueltos
        for _ in range(8): rr = (np.roll(rr, 1) + 2 * rr + np.roll(rr, -1)) / 4
        CONT[nm] = (c0_, rr, NB)
        dq = c3x[:, [0, 2]] - c0_; bq = ((np.arctan2(dq[:, 1], dq[:, 0]) + np.pi) / (2 * np.pi) * NB).astype(int) % NB
        dn = dq / (np.linalg.norm(dq, axis=1)[:, None] + 1e-12); ht = np.clip((dn[:, 1] * (-1 if nm == 'parabrisas' else 1) - 0.35) / 0.4, 0, 1)
        ext = np.where(np.array([l.startswith('techo') for l in lab]), 0.05 * ht, 0.0) - 0.004        # hacia el techo se recorta 5 cm más: ahí el corte venía dentado
        dentro = pint & (np.linalg.norm(dq, axis=1) < rr[bq] + ext) & (c3x[:, 1] > Pg[:, 1].min() - 0.03) & (c3x[:, 1] < Pg[:, 1].max() + 0.08)
        print('lámina encimada en', nm, int(dentro.sum()), dict(zip(*np.unique(lab[dentro], return_counts=True))))
        lab = lab.copy(); lab[dentro] = '_encimado'
    for nm in names:
        if nm.startswith('_'): continue
        idx = np.where(lab == nm)[0]
        m = m_paint if nm.startswith(PAINT) else m_glass if nm.startswith(GLASS) else m_trim
        g.mesh(nm, V, F[idx], N, UV, m)
    # molduras de los vidrios: una tira negra pareja por todo el contorno de cada vidrio (tapa el borde disparejo del escaneo)
    m_mold = g.mat('mold', color=(0.03, 0.032, 0.036, 1), metal=0.2, rough=0.32, double=True)
    m_liso = g.mat('vidrioliso', color=(0.035, 0.04, 0.046, 1), metal=0.35, rough=0.07, double=True)
    m_cromo = g.mat('cromo', color=(0.83, 0.84, 0.86, 1), metal=1.0, rough=0.16, double=True)
    m_hule = g.mat('hule', color=(0.022, 0.023, 0.026, 1), metal=0.1, rough=0.42, double=True)
    def suave(P_, it, cerrado=True):
        for _ in range(it):
            if cerrado: P_ = (np.roll(P_, 1, 0) + 2 * P_ + np.roll(P_, -1, 0)) / 4
            else: P_[1:-1] = (P_[:-2] + 2 * P_[1:-1] + P_[2:]) / 4
        return P_
    for nm in names:
        if not nm.startswith(GLASS) or nm.startswith(('vidrio_', 'aleta_')): continue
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
        Pg = V[np.unique(f)]
        Bx = lambda x, z: np.stack([np.ones_like(x), x * x, z, z * z, x * x * z, x ** 4, z ** 3, x * x * z * z], 1)
        okg = np.ones(len(Pg), bool)
        for _ in range(4):
            cg = np.linalg.lstsq(Bx(Pg[okg, 0], Pg[okg, 2]), Pg[okg, 1], rcond=None)[0]
            okg = np.abs(Pg[:, 1] - Bx(Pg[:, 0], Pg[:, 2]) @ cg) < 0.012
        c0_, rr, NB = CONT[nm]; ib = np.arange(NB)
        th = (ib + 0.5) / NB * 2 * np.pi - np.pi
        xz = c0_ + np.stack([np.cos(th), np.sin(th)], 1) * rr[:, None]
        cen = xz.mean(0); k = len(xz); dr = (xz - cen) / (np.linalg.norm(xz - cen, axis=1)[:, None] + 1e-12)
        a3 = lambda q, lift: np.stack([q[:, 0], Bx(q[:, 0], q[:, 1]) @ cg + lift, q[:, 1]], 1)
        R_ = 8; Vf = np.concatenate([a3(cen + (xz + dr * 0.004 - cen) * s_, 0.003) for s_ in np.linspace(0, 1, R_)]); i = np.arange(k); Ff = []
        for r in range(R_ - 1):
            A = r * k + i; B = (r + 1) * k + i; A2 = r * k + (i + 1) % k; B2 = (r + 1) * k + (i + 1) % k
            Ff += [np.stack([A, B, A2], 1), np.stack([B, B2, A2], 1)]
        Ff = np.concatenate(Ff); g.mesh(nm + '__3', Vf, Ff, smooth_normals(Vf, Ff), None, m_liso)
        # franja negra: pareja alrededor y más ancha arriba (como la sombra que traen los vidrios), para tapar la orilla dentada del techo
        haciatecho = np.clip((dr[:, 1] * (-1 if nm == 'parabrisas' else 1) - 0.35) / 0.4, 0, 1); haciatecho = haciatecho * haciatecho * (3 - 2 * haciatecho)
        wi = (0.036 + 0.02 * haciatecho)[:, None]
        Vb = np.concatenate([a3(xz + dr * (0.030 + 0.04 * haciatecho)[:, None], 0.011 + 0.006 * haciatecho), a3(xz - dr * 0.004, 0.016), a3(xz - dr * wi, 0.008 + 0.008 * haciatecho)])
        Fb = []
        for r in range(2):
            A = r * k + i; B = (r + 1) * k + i; A2 = r * k + (i + 1) % k; B2 = (r + 1) * k + (i + 1) % k
            Fb += [np.stack([A, B, A2], 1), np.stack([B, B2, A2], 1)]
        Fb = np.concatenate(Fb); g.mesh(nm + '__2', Vb, Fb, smooth_normals(Vb, Fb), None, m_mold); print('vidrio limpio', nm, k, 'puntos usados %', round(100 * okg.mean()))
    # placas: una lámina blanca limpia con su marco oscuro (antes era un rectángulo deshilachado del escaneo)
    m_placa = g.mat('x_placa', color=(0.92, 0.92, 0.9, 1), metal=0.0, rough=0.45, double=True)
    for nm, sgz in (('placa_tras', -1), ('placa_del', 1)):
        Pp = V[np.unique(F[lab == nm])]
        if len(Pp) < 10: continue
        cx_, cy_p = 0.0, 0.5 * (np.percentile(Pp[:, 1], 3) + np.percentile(Pp[:, 1], 97)); hx = 0.152; hy = 0.078
        Ap = np.stack([np.ones(len(Pp)), Pp[:, 1]], 1); cz = np.linalg.lstsq(Ap, Pp[:, 2], rcond=None)[0]
        zf_ = lambda y_: cz[0] + cz[1] * y_ + sgz * (np.percentile(np.abs(Pp[:, 2] - Ap @ cz), 97) + 0.004)
        def rect(hx_, hy_, lift, r_=0.012, n_=6):
            pts = []
            for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
                for a_ in np.linspace(a0, a0 + 90, n_): pts.append((cx_ + sx * (hx_ - r_) + r_ * np.cos(np.radians(a_)), cy_p + sy * (hy_ - r_) + r_ * np.sin(np.radians(a_))))
            pts = np.array(pts); return np.stack([pts[:, 0], pts[:, 1], zf_(pts[:, 1]) + sgz * lift], 1)
        def tapa(hx_, hy_, lift):
            rr_ = rect(hx_, hy_, lift); c_ = rr_.mean(0)[None]; Vq = np.concatenate([c_, rr_]); k_ = len(rr_); i_ = np.arange(k_)
            return Vq, np.stack([np.zeros(k_, int), 1 + i_, 1 + (i_ + 1) % k_], 1)
        Vm_, Fm_ = tapa(hx + 0.008, hy + 0.008, 0.0); g.mesh(nm + '__2', Vm_, Fm_, smooth_normals(Vm_, Fm_), None, m_mold)
        Vw_, Fw_ = tapa(hx, hy, 0.003); g.mesh(nm + '__3', Vw_, Fw_, smooth_normals(Vw_, Fw_), None, m_placa)
    POL_FARO_G = _Pol2(FARO).buffer(0.035)
    def lineas():
        key = np.round(V * 5000).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
        fw = inv[F]; e = np.concatenate([fw[:, [0, 1]], fw[:, [1, 2]], fw[:, [2, 0]]]); e.sort(1); Lb = np.concatenate([lab, lab, lab])
        o = np.lexsort((e[:, 1], e[:, 0])); e = e[o]; Lb = Lb[o]
        dif = (e[1:] == e[:-1]).all(1) & (Lb[1:] != Lb[:-1])
        PRI = ('puerta', 'cofre', 'cajuela', 'tapa_gas', 'faro', 'calaint', 'calavera', 'niebla', 'fascia', 'salpicadera', 'estribo', 'costado')
        MOV = ('puerta', 'cofre', 'cajuela', 'tapa_gas', 'fascia'); LUZ = ('calaint', 'calavera', 'niebla')
        grupos = {}
        for (a_, b_), la, lb in zip(e[:-1][dif], Lb[:-1][dif], Lb[1:][dif]):
            if la.startswith(('_', 'manija', 'espejo', 'antena', 'faro')) or lb.startswith(('_', 'manija', 'espejo', 'antena', 'faro')): continue
            luz = la.startswith(LUZ) or lb.startswith(LUZ)
            if not luz and not ((la.startswith(MOV) or lb.startswith(MOV)) and la.startswith(PAINT) and lb.startswith(PAINT)): continue
            if la.startswith(LUZ) and lb.startswith(LUZ): continue
            rk = lambda l: next((i for i, p_ in enumerate(PRI) if l.startswith(p_)), 99)
            due = la if rk(la) <= rk(lb) else lb
            grupos.setdefault((due, luz), []).append((int(a_), int(b_)))
        cuenta = {}
        for (due, luz), eds in grupos.items():
            ady = {}
            for a_, b_ in eds: ady.setdefault(a_, []).append(b_); ady.setdefault(b_, []).append(a_)
            vis = set(); VV = []; FF = []; base_ = 0
            ini = [v_ for v_ in ady if len(ady[v_]) != 2] + list(ady)
            for v0 in ini:
                for v1 in ady[v0]:
                    if (v0, v1) in vis: continue
                    ch = [v0, v1]; vis.add((v0, v1)); vis.add((v1, v0))
                    while len(ady[ch[-1]]) == 2:
                        nx = [w for w in ady[ch[-1]] if w != ch[-2]]
                        if not nx or (ch[-1], nx[0]) in vis: break
                        vis.add((ch[-1], nx[0])); vis.add((nx[0], ch[-1])); ch.append(nx[0])
                    if len(ch) < 3: continue
                    p = V[first[ch]]; n_ = N[first[ch]]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
                    if d[-1] < 0.04: continue
                    t = np.linspace(0, d[-1], max(4, int(d[-1] / 0.01)))
                    p = np.stack([np.interp(t, d, p[:, k_]) for k_ in range(3)], 1); n_ = np.stack([np.interp(t, d, n_[:, k_]) for k_ in range(3)], 1)
                    p = suave(p, 5, False); n_ = suave(n_, 20, False); n_ /= np.linalg.norm(n_, axis=1)[:, None] + 1e-12
                    tg = np.gradient(p, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
                    sd = np.cross(tg, n_); sd /= np.linalg.norm(sd, axis=1)[:, None] + 1e-12
                    w = 0.0045 if luz else 0.003; q = p + n_ * (0.003 if luz else 0.002); k_ = len(p)
                    VV += [q - sd * w, q + sd * w]; i = np.arange(k_ - 1)
                    cerca_faro = (p[:, 2] > 1.7) & _cxy2(POL_FARO_G, np.abs(p[:, 0]), p[:, 1]); i = i[~(cerca_faro[i] | cerca_faro[i + 1])]
                    FF += [np.stack([base_ + i, base_ + k_ + i, base_ + i + 1], 1), np.stack([base_ + k_ + i, base_ + k_ + i + 1, base_ + i + 1], 1)]; base_ += 2 * k_
            if VV:
                Vl = np.concatenate(VV); Fl = np.concatenate(FF); cuenta[due] = cuenta.get(due, 0) + 1
                g.mesh(due + '__' + str(20 + cuenta[due]), Vl, Fl, smooth_normals(Vl, Fl), None, m_mold)
        print('líneas entre piezas:', len(grupos), 'grupos')
    lineas()
    # moldura de la cajuela (la que une las dos calaveras interiores y lleva el logo) y el emblema: piezas propias, limpias y con relieve
    m_body = g.mat('x_body', color=(1, 1, 1, 1), metal=0.3, rough=0.3, double=True)
    Pc = V[np.unique(F[np.array([l in ('cajuela', 'calaint_izq', 'calaint_der', '_encimado') for l in lab])])]; Pc = Pc[(np.abs(Pc[:, 0]) < 0.70) & (Pc[:, 1] > 0.76) & (Pc[:, 1] < 0.98) & (Pc[:, 2] < -2.2)]
    Bc = lambda x, y: np.stack([np.ones_like(x), x * x, y, y * y, x * x * y, x ** 4], 1)
    okc = np.ones(len(Pc), bool)
    for _ in range(4):
        cc = np.linalg.lstsq(Bc(Pc[okc, 0], Pc[okc, 1]), Pc[okc, 2], rcond=None)[0]
        rc = Bc(Pc[:, 0], Pc[:, 1]) @ cc - Pc[:, 2]; okc = np.abs(rc) < 0.02          # rc > 0: el escaneo sale más hacia atrás que la superficie lisa
    base = 0.008          # la lámina del escaneo que queda debajo de la moldura se quitó antes, así que no hace falta volarla
    zc_ = lambda x, y, lift: Bc(x, y) @ cc - base - lift
    poly = POLY_MOLD
    pp = np.array(poly + poly[:1]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pp, axis=0), axis=1))]; t = np.arange(0, d[-1], 0.008)
    con = suave(np.stack([np.interp(t, d, pp[:, 0]), np.interp(t, d, pp[:, 1])], 1), 3); k = len(con)
    tg = np.roll(con, -1, 0) - np.roll(con, 1, 0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
    nin = np.stack([-tg[:, 1], tg[:, 0]], 1)
    if not _cxy(_Pol(con), *(con[0] + nin[0] * 0.002)): nin = -nin          # normal hacia adentro
    p3 = lambda q, lift: np.stack([q[:, 0], q[:, 1], zc_(q[:, 0], q[:, 1], lift)], 1)
    def anillos(rs):
        Vv = np.concatenate([p3(q, lf) for q, lf in rs]); i = np.arange(k); Ff = []
        for r in range(len(rs) - 1):
            A_ = r * k + i; B_ = (r + 1) * k + i; A2 = r * k + (i + 1) % k; B2 = (r + 1) * k + (i + 1) % k
            Ff += [np.stack([A_, B_, A2], 1), np.stack([B_, B2, A2], 1)]
        return Vv, np.concatenate(Ff)
    # cuerpo con bisel: orilla abajo, sube y arriba queda plano
    r3 = con + nin * 0.009
    Vg, Fg = anillos([(con, 0.0), (con + nin * 0.004, 0.008), (r3, 0.011)])
    from scipy.spatial import Delaunay as _Del
    pol3 = _Pol(r3).buffer(0); gx, gy = np.meshgrid(np.arange(-0.70, 0.701, 0.02), np.arange(0.75, 0.97, 0.02)); gp = np.stack([gx.ravel(), gy.ravel()], 1)
    gp = gp[_cxy(pol3.buffer(-0.008), gp[:, 0], gp[:, 1])]; pts = np.concatenate([r3, gp]); tri = _Del(pts).simplices
    ctr = pts[tri].mean(1); tri = tri[_cxy(pol3.buffer(0.0005), ctr[:, 0], ctr[:, 1])]
    Vt_ = p3(pts, 0.011); Vg = np.concatenate([Vg, Vt_]); Fg = np.concatenate([Fg, tri + 3 * k])
    # la tapa comparte la orilla con el último anillo del bisel
    g.mesh('moldura_cajuela', Vg, Fg, smooth_normals(Vg, Fg), None, m_body)
    # la ranura oscura alrededor (la separación con la tapa y con las calaveras), para que la pieza se distinga
    Vr, Fr = anillos([(con - nin * 0.006, 0.001), (con - nin * 0.001, -0.001), (con + nin * 0.002, 0.001)])
    g.mesh('moldura_cajuela__2', Vr, Fr, smooth_normals(Vr, Fr), None, m_mold)
    # emblema cromado: marco redondeado y la letra, en relieve
    def caja(x0, x1, y0, y1, l0, l1):
        q = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]); Vb_ = np.concatenate([p3(q, l0), p3(q, l1)])
        Fb_ = np.array([(4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)])
        return Vb_, Fb_
    ex, ey, cy_ = 0.047, 0.036, 0.905; bt = 0.008; partes = []
    th_ = np.linspace(0, 2 * np.pi, 48, endpoint=False); sq = lambda a_, e_: np.sign(a_) * np.abs(a_) ** e_
    ro = np.stack([ex * sq(np.cos(th_), 0.45), cy_ + ey * sq(np.sin(th_), 0.45)], 1); ri = np.stack([(ex - bt) * sq(np.cos(th_), 0.45), cy_ + (ey - bt) * sq(np.sin(th_), 0.45)], 1)
    kq = len(th_); iq = np.arange(kq); jq = (iq + 1) % kq
    Vm_ = np.concatenate([p3(ro, 0.012), p3(ro, 0.019), p3(ri, 0.019), p3(ri, 0.012)])
    Fm_ = np.concatenate([np.stack([r * kq + iq, (r + 1) * kq + iq, r * kq + jq], 1) for r in range(3)] + [np.stack([(r + 1) * kq + iq, (r + 1) * kq + jq, r * kq + jq], 1) for r in range(3)])
    partes.append((Vm_, Fm_))
    for (x0, x1, y0, y1) in ((-0.024, -0.013, cy_ - 0.021, cy_ + 0.021), (0.013, 0.024, cy_ - 0.021, cy_ + 0.021), (-0.013, 0.013, cy_ - 0.005, cy_ + 0.005)):
        partes.append(caja(x0, x1, y0, y1, 0.012, 0.018))
    Ve = []; Fe = []; b0 = 0
    for Vp, Fp in partes: Ve.append(Vp); Fe.append(Fp + b0); b0 += len(Vp)
    Ve = np.concatenate(Ve); Fe = np.concatenate(Fe)
    fn_ = np.cross(Ve[Fe[:, 1]] - Ve[Fe[:, 0]], Ve[Fe[:, 2]] - Ve[Fe[:, 0]]); Vx = Ve[Fe].reshape(-1, 3); Nx = np.repeat(fn_ / (np.linalg.norm(fn_, axis=1)[:, None] + 1e-12), 3, 0)
    g.mesh('emblema_tras', Vx, np.arange(len(Vx)).reshape(-1, 3), Nx, None, m_cromo)
    print('moldura de cajuela: sale', round(base * 1000, 1), 'mm sobre la superficie lisa; puntos usados %', round(100 * okc.mean()))
    # ===== FRENTE: ala cromada de la parrilla, ceja cromada sobre cada faro, emblema y marco negro del faro (trazados sobre el escaneo visto de frente) =====
    from scipy.spatial import Delaunay as _Del2
    def sup_frente(Pp, base_fn):
        okp = np.ones(len(Pp), bool)
        for _ in range(4):
            cf = np.linalg.lstsq(base_fn(Pp[okp, 0], Pp[okp, 1]), Pp[okp, 2], rcond=None)[0]
            rs_ = Pp[:, 2] - base_fn(Pp[:, 0], Pp[:, 1]) @ cf; okp = np.abs(rs_) < 0.015
        alto = float(np.percentile(rs_[okp], 97))
        def p3f(q, lift):
            x_, y_ = q[:, 0], q[:, 1]; z_ = base_fn(x_, y_) @ cf
            e_ = 1e-3; gx = (base_fn(x_ + e_, y_) @ cf - z_) / e_; gy = (base_fn(x_, y_ + e_) @ cf - z_) / e_
            nn = np.stack([-gx, -gy, np.ones_like(gx)], 1); nn /= np.linalg.norm(nn, axis=1)[:, None]
            return np.stack([x_, y_, z_], 1) + nn * (alto + lift)
        return p3f
    def relleno(poly, p3f, lift, paso=0.012, bisel=0.004):
        pl = _Pol2(poly).buffer(0); ext = np.array(pl.exterior.coords)[:-1]
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[ext, ext[:1]], axis=0), axis=1))]; t = np.arange(0, d[-1], paso * 0.6); ee = np.r_[ext, ext[:1]]
        con = suave(np.stack([np.interp(t, d, ee[:, 0]), np.interp(t, d, ee[:, 1])], 1), 2)
        pc = _Pol2(con).buffer(0); x0_, y0_, x1_, y1_ = pc.bounds; gx, gy = np.meshgrid(np.arange(x0_, x1_, paso), np.arange(y0_, y1_, paso)); gp = np.stack([gx.ravel(), gy.ravel()], 1)
        gp = gp[_cxy2(pc.buffer(-paso * 0.45), gp[:, 0], gp[:, 1])]; pts = np.concatenate([con, gp]) if len(gp) else con
        tri = _Del2(pts).simplices; ctr = pts[tri].mean(1); tri = tri[_cxy2(pc.buffer(0.0003), ctr[:, 0], ctr[:, 1])]
        Vv = p3f(pts, lift); Nn = p3f(pts, lift + 1.0) - Vv
        return Vv, tri, Nn / (np.linalg.norm(Nn, axis=1)[:, None] + 1e-12)
    def espejo_x(Vv, Ff): Vm = Vv.copy(); Vm[:, 0] *= -1; return np.concatenate([Vv, Vm]), np.concatenate([Ff, Ff[:, ::-1] + len(Vv)])
    Bf = lambda x, y: np.stack([np.ones_like(x), x * x, y, y * y, x * x * y, x ** 4], 1)
    cF = V[F].mean(1); nF = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    # ala cromada: la barra de arriba de la parrilla, de punta a punta, que se adelgaza hacia los faros
    Pw = V[np.unique(F[(lab == 'parrilla') & (cF[:, 1] > 0.63) & (nF[:, 2] > 0)])]
    p3w = sup_frente(Pw, Bf)
    ala = [(0.0, 0.691), (0.2, 0.693), (0.4, 0.699), (0.50, 0.704), (0.47, 0.684), (0.43, 0.669), (0.30, 0.660), (0.0, 0.655)]
    ala = ala + [(-x_, y_) for x_, y_ in reversed(ala[1:-1])]
    Vv, Ff, Nn_ = relleno(ala, p3w, 0.006); g.mesh('parrilla__2', Vv, Ff, Nn_, None, m_cromo)
    # emblema del frente (más grande que el de atrás), cromado y en relieve, sobre la parrilla
    Pe = V[np.unique(F[(lab == 'parrilla') & (np.abs(cF[:, 0]) < 0.12) & (cF[:, 1] > 0.53) & (cF[:, 1] < 0.67) & (nF[:, 2] > 0)])]
    p3e = sup_frente(Pe, lambda x, y: np.stack([np.ones_like(x), y], 1))
    ex, ey, cy_ = 0.060, 0.047, 0.603; bt = 0.010; partes = []
    ro = np.stack([ex * sq(np.cos(th_), 0.45), cy_ + ey * sq(np.sin(th_), 0.45)], 1); ri = np.stack([(ex - bt) * sq(np.cos(th_), 0.45), cy_ + (ey - bt) * sq(np.sin(th_), 0.45)], 1)
    Vm_ = np.concatenate([p3e(ro, 0.002), p3e(ro, 0.020), p3e(ri, 0.020), p3e(ri, 0.002)])
    Fm_ = np.concatenate([np.stack([r * kq + jq, (r + 1) * kq + iq, r * kq + iq], 1) for r in range(3)] + [np.stack([r * kq + jq, (r + 1) * kq + jq, (r + 1) * kq + iq], 1) for r in range(3)])
    partes.append((Vm_, Fm_))
    for (x0, x1, y0, y1) in ((-0.031, -0.017, cy_ - 0.028, cy_ + 0.028), (0.017, 0.031, cy_ - 0.028, cy_ + 0.028), (-0.017, 0.017, cy_ - 0.007, cy_ + 0.007)):
        q = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]); Vb_ = np.concatenate([p3e(q, 0.002), p3e(q, 0.019)])
        partes.append((Vb_, np.array([(4, 6, 5), (4, 7, 6), (0, 5, 1), (0, 4, 5), (1, 6, 2), (1, 5, 6), (2, 7, 3), (2, 6, 7), (3, 4, 0), (3, 7, 4)])))
    Ve = []; Fe = []; b0 = 0
    for Vp, Fp in partes: Ve.append(Vp); Fe.append(Fp + b0); b0 += len(Vp)
    Ve = np.concatenate(Ve); Fe = np.concatenate(Fe)
    fn_ = np.cross(Ve[Fe[:, 1]] - Ve[Fe[:, 0]], Ve[Fe[:, 2]] - Ve[Fe[:, 0]]); Vx = Ve[Fe].reshape(-1, 3); Nx = np.repeat(fn_ / (np.linalg.norm(fn_, axis=1)[:, None] + 1e-12), 3, 0)
    g.mesh('parrilla__3', Vx, np.arange(len(Vx)).reshape(-1, 3), Nx, None, m_cromo)
    Vf_ = np.concatenate([p3e(np.array([[0.0, cy_]]), 0.008), p3e(ro * [1.04, 1] + [0, 0], 0.008)]); Vf_[1:, 1] = cy_ + (Vf_[1:, 1] - cy_) * 1.04
    Ff_ = np.stack([np.zeros(kq, int), 1 + jq, 1 + iq], 1); g.mesh('parrilla__4', Vf_, Ff_, smooth_normals(Vf_, Ff_), None, m_mold)
    # faros: marco negro parejo por todo su contorno y la ceja cromada por arriba
    Bh = lambda x, y: np.stack([np.ones_like(x), x, y, x * x, x * y, y * y, x ** 3, x * x * y], 1)
    for lado, sg in (('izq', 1), ('der', -1)):
        fh = F[np.array([l in ('faro_' + lado, 'fascia_del', 'cofre', 'salpicadera_' + lado, 'parrilla') for l in lab]) & (nF[:, 2] > 0.15 * np.linalg.norm(nF, axis=1)) & (cF[:, 0] * sg > 0.3) & (cF[:, 1] > 0.5) & (cF[:, 1] < 0.82)]
        rs_ = np.random.RandomState(3); ar_ = np.linalg.norm(np.cross(V[fh[:, 1]] - V[fh[:, 0]], V[fh[:, 2]] - V[fh[:, 0]]), axis=1); pk = rs_.choice(len(fh), 60000, p=ar_ / ar_.sum())
        u_ = rs_.rand(60000, 2); fl_ = u_.sum(1) > 1; u_[fl_] = 1 - u_[fl_]
        Sx = (V[fh[pk, 0]] + (V[fh[pk, 1]] - V[fh[pk, 0]]) * u_[:, :1] + (V[fh[pk, 2]] - V[fh[pk, 0]]) * u_[:, 1:]) * [sg, 1, 1]
        Sn = np.cross(V[fh[pk, 1]] - V[fh[pk, 0]], V[fh[pk, 2]] - V[fh[pk, 0]]) * [sg, 1, 1]; Sn /= np.linalg.norm(Sn, axis=1)[:, None] + 1e-12
        kd = cKDTree(Sx[:, :2])
        def p3h(q, lift):
            dd, ix_ = kd.query(q, k=60); wq = np.exp(-(dd / 0.012) ** 2) + 1e-9; wq /= wq.sum(1)[:, None]
            zz_ = (Sx[ix_, 2] * wq).sum(1); nn = (Sn[ix_] * wq[:, :, None]).sum(1); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12
            return (np.stack([q[:, 0], q[:, 1], zz_], 1) + nn * (0.004 + lift)) * [sg, 1, 1]
        pf = _Pol2(FARO)
        ext = np.array(pf.buffer(0.008).exterior.coords)[:-1]; inn = np.array(pf.buffer(-0.007).exterior.coords)[:-1]
        def remu(c_, n_):
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[c_, c_[:1]], axis=0), axis=1))]; cc_ = np.r_[c_, c_[:1]]; t = np.linspace(0, d[-1], n_, endpoint=False)
            return np.stack([np.interp(t, d, cc_[:, 0]), np.interp(t, d, cc_[:, 1])], 1)
        ext = suave(remu(ext, 160), 3); inn = remu(inn, 160); inn = np.roll(inn, -int(np.argmin(np.linalg.norm(inn - ext[0], axis=1))), 0)
        if np.linalg.norm(inn[1] - ext[1]) > np.linalg.norm(inn[-1] - ext[1]): inn = np.r_[inn[:1], inn[:0:-1]]
        k_ = 160; i_ = np.arange(k_); j_ = (i_ + 1) % k_
        Vr_ = np.concatenate([p3h(ext, 0.002), p3h(0.5 * (ext + inn), 0.005), p3h(inn, 0.002)])
        Fr_ = np.concatenate([np.stack([r * k_ + i_, (r + 1) * k_ + i_, r * k_ + j_], 1) for r in range(2)] + [np.stack([(r + 1) * k_ + i_, (r + 1) * k_ + j_, r * k_ + j_], 1) for r in range(2)])
        g.mesh('faro_' + lado + '__2', Vr_, Fr_, smooth_normals(Vr_, Fr_), None, m_mold)
        tx = np.linspace(0.47, 0.850, 60); ty = np.interp(tx, [0.47, 0.52, 0.60, 0.70, 0.78, 0.84, 0.85], [0.685, 0.697, 0.708, 0.722, 0.737, 0.748, 0.748])
        ceja = [(a_, b_ + 0.003) for a_, b_ in zip(tx, ty)] + [(a_, b_ - 0.012 * min(1, (0.86 - a_) / 0.06 + 0.25)) for a_, b_ in zip(tx[::-1], ty[::-1])]
        Vc_, Fc_, Nc_ = relleno(ceja, p3h, 0.009, paso=0.006)
        g.mesh('faro_' + lado + '__3', Vc_, Fc_, Nc_, None, m_cromo)
    # reflejantes de la fascia trasera: una mica roja limpia con su marco, en lugar de las rayitas rotas del escaneo
    m_refl = g.mat('x_reflej', color=(0.62, 0.03, 0.03, 1), metal=0.1, rough=0.22, double=True)
    for lado, sg in (('izq', 1), ('der', -1)):
        Pr_ = V[np.unique(F[lab == 'reflejante_' + lado])] * [sg, 1, 1]
        if len(Pr_) < 10: continue
        fh = F[np.array([l in ('reflejante_' + lado, 'fascia_tras') for l in lab]) & (nF[:, 2] < -0.15 * np.linalg.norm(nF, axis=1)) & (cF[:, 0] * sg > 0.35) & (cF[:, 1] > 0.42) & (cF[:, 1] < 0.66)]
        rs_ = np.random.RandomState(5); ar_ = np.linalg.norm(np.cross(V[fh[:, 1]] - V[fh[:, 0]], V[fh[:, 2]] - V[fh[:, 0]]), axis=1); pk = rs_.choice(len(fh), 40000, p=ar_ / ar_.sum())
        u_ = rs_.rand(40000, 2); fl_ = u_.sum(1) > 1; u_[fl_] = 1 - u_[fl_]
        Sx = (V[fh[pk, 0]] + (V[fh[pk, 1]] - V[fh[pk, 0]]) * u_[:, :1] + (V[fh[pk, 2]] - V[fh[pk, 0]]) * u_[:, 1:]) * [sg, 1, 1]
        Sn = np.cross(V[fh[pk, 1]] - V[fh[pk, 0]], V[fh[pk, 2]] - V[fh[pk, 0]]) * [sg, 1, 1]; Sn /= np.linalg.norm(Sn, axis=1)[:, None] + 1e-12
        Sn *= np.sign(-Sn[:, 2:3] + 1e-9)        # todas hacia atrás (afuera)
        kd2 = cKDTree(Sx[:, :2])
        def p3r(q, lift, kd2=kd2, Sx=Sx, Sn=Sn, sg=sg):
            dd, ix_ = kd2.query(q, k=60); wq = np.exp(-(dd / 0.012) ** 2) + 1e-9; wq /= wq.sum(1)[:, None]
            zz_ = (Sx[ix_, 2] * wq).sum(1); nn = (Sn[ix_] * wq[:, :, None]).sum(1); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12
            return (np.stack([q[:, 0], q[:, 1], zz_], 1) + nn * (0.004 + lift)) * [sg, 1, 1]
        cl_ = np.polyfit(Pr_[:, 0], Pr_[:, 1], 1); xa, xb = np.percentile(Pr_[:, 0], 3), np.percentile(Pr_[:, 0], 97)
        from shapely.geometry import LineString as _Ls
        eje_ = _Ls([(xa + 0.012, np.polyval(cl_, xa + 0.012)), (xb - 0.012, np.polyval(cl_, xb - 0.012))])
        for suf, anc, lf, mat_ in (('__2', 0.019, 0.0, m_mold), ('__3', 0.011, 0.004, m_refl)):
            Vq_, Fq_, Nq_ = relleno(list(eje_.buffer(anc).exterior.coords)[:-1], p3r, lf, paso=0.008)
            g.mesh('reflejante_' + lado + suf, Vq_, Fq_ if sg > 0 else Fq_[:, ::-1], Nq_, None, mat_)
    print('frente: ala, emblema, marcos y cejas listos')
    # molduras y postes de las ventanas laterales: piezas propias (se venden sueltas), trazadas con líneas limpias sobre una superficie lisa
    m_piano = g.mat('piano', color=(0.012, 0.013, 0.015, 1), metal=0.0, rough=0.07, double=True)
    def tira(nombre, mat, fa, fb, n=40, alza=0.007, panza=0.0, filas=3):
        """tira o cara entre dos curvas fa(t), fb(t) -> (y, z); x sale de la superficie lisa del costado (sup)"""
        t = np.linspace(0, 1, n); fl = []
        for k, w in enumerate(np.linspace(0, 1, filas)):
            yz = np.array([(1 - w) * np.array(fa(u)) + w * np.array(fb(u)) for u in t])
            x = sup(yz[:, 0], yz[:, 1]) + alza + (panza * 4 * w * (1 - w))
            fl.append(np.stack([sg * x, yz[:, 0], yz[:, 1]], 1))
        Vt = np.concatenate(fl); i = np.arange(n - 1); Ft = []
        for r in range(filas - 1):
            a_ = r * n + i; b_ = (r + 1) * n + i
            Ft += [np.stack([a_, b_, a_ + 1], 1), np.stack([b_, b_ + 1, a_ + 1], 1)]
        Ft = np.concatenate(Ft)
        g.mesh(nombre, Vt, Ft, smooth_normals(Vt, Ft), None, mat)
    for lado, sg in (('izq', 1), ('der', -1)):
        Pd = V[np.unique(F[lab == 'vidrio_del_' + lado])] * [sg, 1, 1]; Pt = V[np.unique(F[lab == 'vidrio_tras_' + lado])] * [sg, 1, 1]; Pa = V[np.unique(F[lab == 'aleta_' + lado])] * [sg, 1, 1]
        Q = np.concatenate([Pd, Pt, Pa])
        # UNA sola superficie lisa para todo el costado de vidrios (las dos puertas): todas las piezas se apoyan en ella, cada una a su altura
        G = np.concatenate([Pd, Pt])
        basS = lambda y, z: np.stack([np.ones_like(y), y, z, y * z, z * z, y * y, z ** 3, y * z * z, y * y * z, z ** 4], 1)
        ok = np.ones(len(G), bool)
        for _ in range(4):
            co = np.linalg.lstsq(basS(G[ok, 1], G[ok, 2]), G[ok, 0], rcond=None)[0]
            res = G[:, 0] - basS(G[:, 1], G[:, 2]) @ co; ok = np.abs(res) < 0.012     # se ignoran los bultos del escaneo (base del espejo, arrugas)
        sup = lambda y, z: basS(np.atleast_1d(np.asarray(y, float)), np.atleast_1d(np.asarray(z, float))) @ co
        H0 = 0.003        # la cara de vidrio limpia va sobre la superficie lisa (el vidrio del escaneo queda invisible en el visor)
        def borde(Pp, eje, cual, lo, hi, grado, paso=0.03):
            """curva del borde: por franjas del eje, el mínimo o máximo de la otra coordenada; se ajusta un polinomio"""
            o = 1 if eje == 2 else 2; xs = []; ys = []
            for c0 in np.arange(lo, hi, paso):
                q = (Pp[:, eje] >= c0) & (Pp[:, eje] < c0 + paso)
                if q.sum() > 2: xs.append(c0 + paso / 2); ys.append(Pp[q, o].min() if cual == 'min' else Pp[q, o].max())
            return np.poly1d(np.polyfit(xs, ys, grado))
        zs_a = borde(Pd, 1, 'min', 0.97, 1.33, 1); zs_b = borde(Pt, 1, 'max', 0.97, 1.33, 1)
        zs = lambda y: (zs_a(y) + zs_b(y)) / 2                       # línea donde se juntan las dos puertas
        yb = borde(G, 2, 'min', -1.10, 0.66, 1)                      # cintura: UNA sola recta para las dos puertas
        yt_d = borde(Pd, 2, 'max', -0.22, 0.84, 3); yt_t = borde(Pt, 2, 'max', -0.99, -0.25, 3)     # marco (arriba del vidrio)
        zc_a = borde(Pa, 1, 'max', 0.99, 1.24, 1)                                                    # línea vidrio trasero / aleta
        L = lambda a_, b_: (lambda u: a_ + (b_ - a_) * u)
        ytop = lambda z: float(yt_d(z)) if z > float(zs(1.33)) else float(yt_t(max(z, -0.985)))
        zsp0 = float(zs(float(yb(-0.2)))); zsp1 = float(zs(1.33)); y1 = 0.5 * (float(yt_d(zsp1)) + float(yt_t(zsp1)))
        # la punta de adelante: donde el marco baja hasta la cintura
        zq = np.linspace(0.6, 0.95, 300); ztip = float(zq[int(np.argmin(np.abs(yt_d(zq) - yb(zq))))])
        inv = np.poly1d(np.polyfit([zc_a(y_) for y_ in (1.0, 1.1, 1.2)], [1.0, 1.1, 1.2], 1))          # y de la línea inclinada (aleta) según z
        zq = np.linspace(-1.30, -1.05, 300); zB = float(zq[int(np.argmin(np.abs(inv(zq) - yb(zq))))])  # esquina de atrás-abajo
        zv = -0.89
        yup = lambda z: float(min(ytop(z), inv(z)))
        # 1) caras de vidrio limpias (tapan lo manchado del escaneo)
        zz = L(zsp1 - 0.02, ztip)
        tira('vidrio_del_' + lado + '__2', m_liso, lambda u: (float(yb(zz(u))), zz(u)), lambda u: (max(ytop(zz(u)), float(yb(zz(u)))), zz(u)), n=70, alza=H0, filas=9)
        zz2 = L(zv - 0.01, zsp0 + 0.02)
        tira('vidrio_tras_' + lado + '__2', m_liso, lambda u: (float(yb(zz2(u))), zz2(u)), lambda u: (ytop(zz2(u)), zz2(u)), n=60, alza=H0, filas=9)
        # 2) postes negro piano (rectos), uno por puerta, y la garnición triangular de atrás
        yy = L(float(yb(zsp0)) - 0.004, y1 - 0.002)
        tira('poste_del_' + lado, m_piano, lambda u: (yy(u), zs(yy(u)) + 0.004), lambda u: (yy(u), zs(yy(u)) + 0.070), alza=H0 + 0.004, panza=0.002)
        tira('poste_tras_' + lado, m_piano, lambda u: (yy(u), zs(yy(u)) - 0.004), lambda u: (yy(u), zs(yy(u)) - 0.078), alza=H0 + 0.004, panza=0.002)
        zt3 = L(zv, zB + 0.002)
        tira('postec_' + lado, m_piano, lambda u: (float(yb(zt3(u))) - 0.002, zt3(u)), lambda u: (max(yup(zt3(u)), float(yb(zt3(u))) - 0.002), zt3(u)), n=36, alza=H0 + 0.004, filas=5)
        # 3) moldura de cintura: una línea negra pareja y continua de punta a punta, partida por puerta
        zd = L(float(zs(float(yb(zsp0)))) + 0.001, ztip + 0.01); ztr = L(zB - 0.01, float(zs(float(yb(zsp0)))) - 0.001)
        tira('cintura_del_' + lado, m_hule, lambda u: (float(yb(zd(u))) - 0.012, zd(u)), lambda u: (float(yb(zd(u))) + 0.008, zd(u)), n=50, alza=H0 + 0.016, panza=0.0015)
        tira('cintura_tras_' + lado, m_hule, lambda u: (float(yb(ztr(u))) - 0.012, ztr(u)), lambda u: (float(yb(ztr(u))) + 0.008, ztr(u)), n=50, alza=H0 + 0.016, panza=0.0015)
        # 4) moldura cromada del marco: sigue el arco de arriba, de la punta de adelante hasta la aleta
        zd2 = L(zsp1 + 0.002, ztip + 0.01); zt2 = L(-0.985, zsp1 - 0.002)
        tira('marco_del_' + lado, m_cromo, lambda u: (max(float(yt_d(zd2(u))), float(yb(zd2(u)))) - 0.010, zd2(u)), lambda u: (max(float(yt_d(zd2(u))), float(yb(zd2(u)))) + 0.012, zd2(u)), n=70, alza=H0 + 0.008, panza=0.0015)
        tira('marco_tras_' + lado, m_cromo, lambda u: (float(yt_t(zt2(u))) - 0.010, zt2(u)), lambda u: (float(yt_t(zt2(u))) + 0.012, zt2(u)), n=60, alza=H0 + 0.008, panza=0.0015)
        print('ventanas', lado, 'altura cara mm', round(H0 * 1000, 1), 'punta', round(ztip, 3), 'esquina atrás', round(zB, 3), 'puntos usados %', round(100 * ok.mean()))
        # aleta (cristal fijo del costado): cara limpia de vidrio, marco negro parejo y el cromo que sigue por arriba
        ab_x, ab_y = [], []
        for c0 in np.arange(-1.44, -1.16, 0.03):
            q = (Pa[:, 2] >= c0) & (Pa[:, 2] < c0 + 0.03)
            if q.sum() > 2: ab_x.append(c0 + 0.015); ab_y.append(Pa[q, 1].min())
        ya_b = np.poly1d(np.polyfit(ab_x, ab_y, 1)); ya_t = borde(Pa, 2, 'max', -1.44, -1.0, 2)
        # esquinas: frente-abajo (línea inclinada con el borde de abajo), arriba (línea inclinada con el borde de arriba) y la punta de atrás
        ys_ = np.linspace(0.90, 1.35, 400); zl = zc_a(ys_)
        iA = int(np.argmin(np.abs(ya_b(zl) - ys_))); iB = int(np.argmin(np.abs(ya_t(zl) - ys_)))
        zs_ = np.linspace(-1.455, -1.20, 400); iC = int(np.argmin(np.abs(ya_t(zs_) - ya_b(zs_))))
        A_ = (ys_[iA], zl[iA]); B_ = (ys_[iB], zl[iB]); C_ = (float(ya_b(zs_[iC])), zs_[iC])
        cont = [(A_[0] + (B_[0] - A_[0]) * u, A_[1] + (B_[1] - A_[1]) * u) for u in np.linspace(0, 1, 30, endpoint=False)]
        cont += [(float(ya_t(z_)), z_) for z_ in np.linspace(B_[1], C_[1], 50, endpoint=False)]
        cont += [(float(ya_b(z_)), z_) for z_ in np.linspace(C_[1], A_[1], 40, endpoint=False)]
        cont = suave(np.array(cont), 6)
        md = cont; dd = np.sqrt(((Q[:, None, 1:3] - md[None, ::3]) ** 2).sum(2)).min(1); Ql = Q[dd < 0.08]
        bas2 = lambda y, z: np.stack([np.ones_like(y), y, z, y * z, z * z, y * y], 1)
        cl2 = np.linalg.lstsq(bas2(Ql[:, 1], Ql[:, 2]), Ql[:, 0], rcond=None)[0]
        def a3(yz, alza): return np.stack([sg * (bas2(yz[:, 0], yz[:, 1]) @ cl2 + alza), yz[:, 0], yz[:, 1]], 1)
        cen = cont.mean(0); k_ = len(cont)
        # cara de vidrio (abanico desde el centro)
        Vg = np.concatenate([a3(cen[None], 0.006), a3(cont, 0.006)]); i_ = np.arange(k_)
        Fg = np.stack([np.zeros(k_, int), 1 + i_, 1 + (i_ + 1) % k_], 1)
        g.mesh('aleta_' + lado + '__2', Vg, Fg, smooth_normals(Vg, Fg), None, m_liso)
        # marco negro: anillo hacia adentro de 16 mm
        dentro = cont + (cen - cont) / np.linalg.norm(cen - cont, axis=1)[:, None] * 0.016
        Vm = np.concatenate([a3(cont, 0.008), a3(dentro, 0.008)])
        Fm = np.concatenate([np.stack([i_, k_ + i_, (i_ + 1) % k_], 1), np.stack([k_ + i_, k_ + (i_ + 1) % k_, (i_ + 1) % k_], 1)])
        g.mesh('aleta_' + lado + '__3', Vm, Fm, smooth_normals(Vm, Fm), None, m_mold)
        # cromo por la orilla de arriba (sigue el del marco de las puertas hasta la punta)
        tp = np.array([(float(ya_t(z_)), z_) for z_ in np.linspace(B_[1] + 0.01, C_[1] + 0.03, 40)])
        Vc = np.concatenate([a3(tp + [0.012, 0], 0.011), a3(tp + [-0.004, 0], 0.011)]); j_ = np.arange(len(tp) - 1); n_ = len(tp)
        Fc = np.concatenate([np.stack([j_, n_ + j_, j_ + 1], 1), np.stack([n_ + j_, n_ + j_ + 1, j_ + 1], 1)])
        g.mesh('aleta_' + lado + '__4', Vc, Fc, smooth_normals(Vc, Fc), None, m_cromo)
        print('aleta', lado, 'esquinas', np.round(A_, 3), np.round(B_, 3), np.round(C_, 3))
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
