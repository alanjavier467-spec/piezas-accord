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
    V, UV, F, lab, _ = pickle.load(open('/home/claude/scan/out/cut.pkl', 'rb'))
    N = smooth_normals(V, F)
    # vidrios: el escaneo los trae con ondas; se alisan sus normales para que el reflejo salga parejo
    from scipy.spatial import cKDTree
    gm = np.zeros(len(V), bool); gm[np.unique(F[np.array([l.startswith(GLASS) for l in lab])])] = True
    gi = np.where(gm)[0]; tr = cKDTree(V[gi])
    nb = tr.query_ball_point(V[gi], 0.14)
    Ns = np.array([N[gi[b]].mean(0) for b in nb]); Ns /= np.linalg.norm(Ns, axis=1)[:, None] + 1e-12
    N[gi] = Ns
    g = Glb()
    tex = cv2.imread('/home/claude/scan/out/tex.png')
    tex = cv2.resize(tex, (2048, 2048), interpolation=cv2.INTER_AREA)
    ok, enc = cv2.imencode('.jpg', tex, [cv2.IMWRITE_JPEG_QUALITY, 88])
    t = g.image(enc.tobytes(), 'image/jpeg')
    m_paint = g.mat('paint', rough=0.35, metal=0.3, tex=t)
    m_trim = g.mat('trim', rough=0.5, tex=t)
    m_glass = g.mat('glass', color=(0.03, 0.04, 0.045, 1), rough=0.05)
    m_dark = g.mat('dark', color=(0.035, 0.035, 0.04, 1), rough=0.85, double=True)
    names = sorted(set(lab))
    for nm in names:
        if nm.startswith('_'): continue
        idx = np.where(lab == nm)[0]
        m = m_paint if nm.startswith(PAINT) else m_glass if nm.startswith(GLASS) else m_trim
        g.mesh(nm, V, F[idx], N, UV, m)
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
    import extras
    mid = {}
    for nm, me, mt in extras.build():
        if mt not in mid:
            c, mm, rr = extras.MATS[mt]; mid[mt] = g.mat('x_' + mt, color=(*c, 1), metal=mm, rough=rr, double=(mt == 'dark'))
        g.mesh(nm, np.asarray(me.vertices, float), np.asarray(me.faces), np.asarray(me.vertex_normals, float), None, mid[mt])
    g.save(out)
    print('ok', out, len(g.bin) // 1024, 'KB')

if __name__ == '__main__':
    main(sys.argv[1])
