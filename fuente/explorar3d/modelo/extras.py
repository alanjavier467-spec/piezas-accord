"""Piezas hechas a mano (frenos, bajos, motor, interior) para lo que el escaneo no trae."""
import numpy as np, trimesh
from trimesh.creation import icosphere, cylinder, box, torus
from trimesh.transformations import rotation_matrix, translation_matrix

def rbox(c, s, r=0.02, rot=None):
    sp = icosphere(1, r).vertices
    hs = np.array(s) / 2 - r
    pts = np.vstack([sp + hs * np.array([i, j, k]) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)])
    m = trimesh.convex.convex_hull(pts)
    if rot is not None: m.apply_transform(rotation_matrix(np.radians(rot[0]), rot[1]))
    m.apply_translation(c); return m
def cyl(c, r, h, axis='x', sections=28):
    m = cylinder(r, h, sections=sections)
    if axis == 'z': pass
    if axis == 'x': m.apply_transform(rotation_matrix(np.pi / 2, [0, 1, 0]))
    if axis == 'y': m.apply_transform(rotation_matrix(np.pi / 2, [1, 0, 0]))
    m.apply_translation(c); return m
def seg(a, b, r, sections=16):
    return cylinder(r, segment=[a, b], sections=sections)
def tubo(pts, r, n=12, rip=None, paso=0.012):
    """tubo que sigue una curva suave por los puntos; rip=(ondas, alto) lo hace corrugado"""
    from scipy.interpolate import CubicSpline
    Pn = np.array(pts, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pn, axis=0), axis=1))]
    m = max(2, int(d[-1] / paso)) * (4 if rip else 1) if len(Pn) > 2 or rip else 2
    t = np.linspace(0, d[-1], m)
    C = CubicSpline(d, Pn, bc_type='natural')(t) if len(Pn) > 2 else Pn[0] + (Pn[1] - Pn[0]) * (t / d[-1])[:, None]
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    nrm = np.cross(T[0], [0, 1, 0]);
    if np.linalg.norm(nrm) < 1e-3: nrm = np.cross(T[0], [1, 0, 0])
    V = []; 
    for i in range(m):
        nrm = nrm - T[i] * (nrm @ T[i]); nrm /= np.linalg.norm(nrm); b = np.cross(T[i], nrm)
        rr = r + (rip[1] * np.sin(i / (m - 1) * rip[0] * 2 * np.pi) if rip else 0)
        for k in range(n):
            a = 2 * np.pi * k / n; V.append(C[i] + rr * (np.cos(a) * nrm + np.sin(a) * b))
    F = []
    for i in range(m - 1):
        for k in range(n):
            a, b_, c, e = i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k
            F += [(a, b_, c), (a, c, e)]
    c0 = len(V); V.append(C[0]); c1 = len(V); V.append(C[-1])
    for k in range(n): F += [(c0, (k + 1) % n, k), (c1, (m - 1) * n + k, (m - 1) * n + (k + 1) % n)]
    me = trimesh.Trimesh(np.array(V), np.array(F), process=False); me.fix_normals(); return me
def placa(xz, y, h):
    from shapely.geometry import Polygon
    m = trimesh.creation.extrude_polygon(Polygon(xz), h)            # extruye en z local
    m.apply_transform(rotation_matrix(np.pi / 2, [1, 0, 0])); m.vertices[:, 1] *= -1; m.invert()   # (x, y_plano, alto) -> (x, alto, z)
    m.apply_translation((0, y - h / 2, 0)); return m
def join(*ms): return trimesh.util.concatenate(list(ms))

def build():
    """-> lista de (nombre, malla, material)"""
    o = []
    A = lambda n, m, mat: o.append((n, m, mat))
    for z, pre, r in ((1.505, 'del', .162), (-1.295, 'tras', .15)):
        for sgn, lado in ((1, 'izq'), (-1, 'der')):
            A(f'b_disco_{pre}_{lado}', join(cyl((sgn * .80, .335, z), r, .028), cyl((sgn * .815, .335, z), .075, .06)), 'metal')
            A(f'b_caliper_{pre}_{lado}', rbox((sgn * .80, .335 + (.02 if pre == 'del' else .0), z - (.13 if pre == 'del' else -.12)), (.09, .16, .08), .02), 'red')
            top = (sgn * .63, .80, z - .125) if pre == 'del' else (sgn * .60, .86, z + .05); bot = (sgn * .70, .36, z)
            mid = [bot[i] + (top[i] - bot[i]) * .45 for i in range(3)]
            A(f'b_amort_{pre}_{lado}', join(seg(bot, top, .028), seg(mid, top, .07, 18), cyl(top, .08, .03, 'y')), 'spring')
            pz = cylinder(.40, .36, sections=36); pz.apply_transform(rotation_matrix(np.pi / 2, [0, 1, 0]))
            pz.update_faces((pz.triangles_center[:, 0] * sgn) < 0.179); pz.remove_unreferenced_vertices(); pz.apply_translation((sgn * .70, .335, z))
            A(f'x_pozo_{pre}_{lado}', pz, 'dark')
    # bajos
    A('u_piso', rbox((0, .168, -.15), (1.50, .02, 3.3), .008), 'dark')
    A('u_cubrecarter', rbox((0, .172, 1.78), (1.30, .022, .80), .01), 'plastic')
    A('u_escape', join(seg((-.12, .215, 1.25), (-.12, .215, -1.55), .034), seg((-.12, .215, -1.55), (.5, .25, -1.9), .03), seg((-.12, .215, -1.55), (-.5, .25, -1.9), .03), rbox((-.12, .215, .1), (.2, .11, .5), .05)), 'steel')
    for sgn, lado in ((1, 'izq'), (-1, 'der')):
        A(f'u_mofle_{lado}', rbox((sgn * .5, .27, -2.02), (.46, .15, .30), .07), 'steel')
    A('u_tanque', rbox((0, .245, -.78), (1.0, .15, .56), .06), 'plastic')
    A('u_subchasis_del', join(rbox((0, .21, 1.62), (1.1, .07, .1), .02), rbox((0, .21, 1.28), (1.1, .07, .1), .02), rbox((.5, .21, 1.45), (.1, .07, .44), .02), rbox((-.5, .21, 1.45), (.1, .07, .44), .02)), 'steel')
    A('u_subchasis_tras', join(rbox((0, .26, -1.18), (1.1, .07, .09), .02), rbox((0, .26, -1.44), (1.1, .07, .09), .02), rbox((.48, .26, -1.31), (.09, .07, .36), .02), rbox((-.48, .26, -1.31), (.09, .07, .36), .02)), 'steel')
    A('u_alma_del', rbox((0, .50, 2.27), (1.36, .10, .07), .02), 'steel')
    A('u_alma_tras', rbox((0, .52, -2.30), (1.36, .11, .07), .02), 'steel')
    # motor: acomodado como se ve al abrir el cofre de un Accord 1.5T (visto desde el frente: batería, caja del filtro y fusibles
    # del lado del conductor; anticongelante, ABS y lavaparabrisas del lado del pasajero; motor al centro con el ducto de aire al frente)
    def P(n, mat, *ms): A(n, join(*ms), mat)
    A('x_bahia', join(box((1.36, .02, .90), translation_matrix((0, .30, 1.72))), box((1.44, .62, .02), translation_matrix((0, .60, 1.275))), rbox((0, .90, 1.24), (1.44, .03, .12), .01)), 'dark')
    A('x_bahia__2', join(rbox((0, .40, 1.75), (1.2, .16, .7), .03), rbox((.52, .45, 1.6), (.3, .3, .6), .03), rbox((-.52, .42, 1.7), (.3, .22, .7), .03)), 'dark')   # relleno oscuro para que no se vea hueco
    # --- motor ---
    P('m_motor', 'engine', rbox((-.11, .53, 1.52), (.46, .30, .36), .03), rbox((-.11, .70, 1.50), (.42, .07, .27), .025), rbox((-.10, .725, 1.625), (.36, .035, .06), .012),
      *[rbox((-.26 + i * .10, .752, 1.47), (.05, .045, .085), .012) for i in range(4)], *[cyl((-.26 + i * .10, .735, 1.535), .014, .03, 'z', 10) for i in range(4)])
    P('m_motor__2', 'alu', rbox((-.352, .53, 1.52), (.035, .33, .35), .012), rbox((-.11, .37, 1.52), (.44, .06, .34), .02), rbox((-.10, .7445, 1.628), (.13, .004, .032), .0015))
    P('m_motor__3', 'plastic', cyl((-.35, .748, 1.44), .03, .028, 'y', 20), cyl((-.35, .765, 1.44), .012, .012, 'y', 10))
    P('m_motor__4', 'orange', torus(.013, .004, major_sections=14, minor_sections=6).apply_transform(translation_matrix((-.385, .70, 1.67))), seg((-.385, .56, 1.67), (-.385, .69, 1.67), .004, 6))
    P('m_soporte', 'alu', rbox((-.50, .64, 1.52), (.20, .05, .11), .015), cyl((-.56, .64, 1.52), .05, .06, 'y', 18))
    P('m_soporte__2', 'hose', cyl((-.56, .675, 1.52), .035, .012, 'y', 16))
    P('m_trans', 'alu', rbox((.27, .46, 1.56), (.30, .26, .34), .07), cyl((.20, .46, 1.56), .16, .10))
    # --- aire ---
    P('m_filtro', 'plastic', rbox((.52, .655, 1.88), (.36, .19, .36), .04), rbox((.52, .758, 1.88), (.33, .02, .33), .01), *[rbox((.52, .771, 1.76 + i * .08), (.28, .008, .018), .003) for i in range(4)],
      rbox((.44, .66, 2.12), (.13, .07, .16), .02))
    P('m_filtro__2', 'steel', *[rbox((.52 + sx_ * .185, .70, 1.88 + dz), (.012, .05, .03), .004) for sx_ in (-1, 1) for dz in (-.1, .1)])
    P('m_ducto', 'hose', tubo([(.345, .70, 1.83), (.10, .70, 1.835)], .047, rip=(13, .006)),
      tubo([(.10, .70, 1.835), (-.12, .70, 1.86), (-.33, .675, 1.905), (-.43, .62, 1.885), (-.46, .56, 1.84)], .041), rbox((-.07, .645, 1.935), (.17, .075, .09), .02), tubo([(-.02, .70, 1.85), (-.02, .73, 1.70), (-.06, .74, 1.62)], .012))
    P('m_ducto__2', 'steel', cyl((.34, .70, 1.83), .051, .014, 'x', 20), cyl((.10, .70, 1.835), .051, .014, 'x', 20), cyl((-.13, .70, 1.86), .046, .012, 'x', 20))
    P('m_turbo', 'alu', rbox((-.14, .52, 2.00), (.26, .13, .10), .03), cyl((-.37, .50, 1.97), .075, .09), rbox((.06, .50, 2.02), (.16, .07, .06), .02), tubo([(-.44, .50, 1.97), (-.50, .46, 2.05), (-.40, .40, 2.12)], .03))
    # --- lado del conductor ---
    P('m_bateria', 'plastic', rbox((.45, .695, 1.42), (.26, .19, .18), .012), rbox((.45, .793, 1.42), (.24, .012, .165), .004), tubo([(.36, .80, 1.47), (.30, .78, 1.52), (.20, .70, 1.60)], .011), tubo([(.55, .80, 1.37), (.62, .78, 1.33), (.66, .70, 1.30)], .010))
    P('m_bateria__2', 'red', rbox((.37, .812, 1.47), (.065, .03, .055), .008))
    P('m_bateria__3', 'label', rbox((.47, .8005, 1.42), (.12, .003, .08), .001))
    P('m_bateria__4', 'steel', rbox((.45, .805, 1.335), (.27, .008, .014), .003), cyl((.55, .808, 1.37), .012, .02, 'y', 10))
    P('m_fusibles', 'plastic', rbox((.665, .735, 1.53), (.12, .10, .30), .015), rbox((.665, .79, 1.53), (.125, .012, .305), .005), rbox((.665, .799, 1.50), (.06, .004, .12), .002))
    P('m_frenos', 'white', rbox((.25, .755, 1.225), (.075, .075, .095), .015), tubo([(.25, .72, 1.20), (.25, .69, 1.17)], .02))
    P('m_frenos__2', 'yellow', cyl((.25, .80, 1.235), .028, .018, 'y', 18))
    P('m_frenos__3', 'plastic', cyl((.27, .68, 1.165), .105, .06, 'z', 28), rbox((.25, .66, 1.24), (.07, .06, .10), .012))
    # --- lado del pasajero ---
    P('m_anticongelante', 'white', rbox((-.58, .625, 1.61), (.17, .17, .19), .04), tubo([(-.50, .66, 1.66), (-.42, .64, 1.78), (-.30, .62, 2.02)], .009))
    P('m_anticongelante__2', 'plastic', cyl((-.57, .725, 1.60), .034, .03, 'y', 20), cyl((-.57, .745, 1.60), .02, .012, 'y', 12))
    P('m_lava', 'white', tubo([(-.66, .50, 1.93), (-.655, .62, 1.98), (-.64, .70, 2.02)], .024))
    P('m_lava__2', 'blue', cyl((-.64, .715, 2.022), .034, .022, 'y', 20))
    P('m_abs', 'alu', rbox((-.60, .63, 1.36), (.11, .09, .10), .012), *[tubo([(-.64 + i * .016, .675, 1.36), (-.64 + i * .016, .72, 1.34), (-.60 + i * .02, .73, 1.20)], .0045, n=6) for i in range(6)])
    P('m_abs__2', 'plastic', cyl((-.52, .62, 1.36), .04, .07), rbox((-.60, .60, 1.44), (.10, .08, .05), .01))
    P('m_ac', 'alu', tubo([(-.40, .74, 1.17), (-.43, .73, 1.40), (-.47, .68, 1.72), (-.50, .58, 1.95), (-.44, .48, 2.08)], .011), tubo([(-.36, .72, 1.17), (-.39, .71, 1.36), (-.42, .66, 1.66), (-.40, .56, 1.86)], .0075))
    P('m_ac__2', 'plastic', cyl((-.43, .745, 1.40), .011, .022, 'y', 10), cyl((-.405, .72, 1.52), .009, .02, 'y', 10))
    # --- frente ---
    P('m_radiador', 'plastic', placa([(-.60, 2.07), (.60, 2.07), (.56, 2.17), (.44, 2.235), (-.44, 2.235), (-.56, 2.17)], .655, .024), rbox((0, .46, 2.075), (.70, .33, .03), .01),
      tubo([(-.27, .64, 2.07), (-.36, .66, 1.92), (-.345, .62, 1.72)], .021))
    P('m_radiador__2', 'alu', rbox((0, .46, 2.115), (.74, .34, .035), .008), cyl((-.27, .675, 2.10), .022, .03, 'y', 14))
    P('m_radiador__3', 'label', rbox((-.20, .6685, 2.17), (.07, .003, .045), .001), rbox((-.12, .6685, 2.17), (.05, .003, .045), .001), rbox((.28, .6685, 2.16), (.06, .003, .03), .001))
    P('m_radiador__4', 'yellow', rbox((-.205, .6705, 2.155), (.05, .002, .014), .0008))
    P('m_chapa', 'steel', rbox((0, .665, 2.215), (.09, .04, .05), .008), tubo([(-.03, .68, 2.22), (0, .71, 2.225), (.03, .68, 2.22)], .005, n=6))
    # --- torretas y arneses ---
    for sgn, lado in ((1, 'izq'), (-1, 'der')):
        P(f'm_torreta_{lado}', 'body', cyl((sgn * .575, .83, 1.245), .105, .035, 'y', 28), rbox((sgn * .60, .80, 1.26), (.26, .03, .26), .012))
        P(f'm_torreta_{lado}__2', 'steel', *[cyl((sgn * .575 + .062 * np.cos(a), .852, 1.245 + .062 * np.sin(a)), .011, .012, 'y', 8) for a in (0.4, 2.5, 4.6)])
        P(f'm_torreta_{lado}__3', 'plastic', cyl((sgn * .575, .852, 1.245), .03, .014, 'y', 16))
    P('x_arnes', 'hose', tubo([(.60, .74, 1.36), (.40, .76, 1.30), (.05, .74, 1.30), (-.20, .745, 1.34), (-.33, .72, 1.42)], .013), tubo([(.60, .70, 1.68), (.50, .62, 1.72), (.30, .60, 1.70)], .012),
      tubo([(-.30, .70, 1.21), (.10, .72, 1.20), (.45, .72, 1.22)], .015), tubo([(-.45, .66, 2.06), (-.20, .68, 2.08), (.25, .68, 2.08)], .009))
    DZ = {'m_motor': .10, 'm_soporte': .10, 'm_trans': .06, 'm_bateria': .105, 'm_fusibles': .09, 'm_frenos': .16, 'm_abs': .16, 'm_anticongelante': .07, 'm_torreta_izq': .115, 'm_torreta_der': .115, 'm_ac': .11, 'x_arnes': .09}
    DX = {'m_torreta_izq': .055, 'm_torreta_der': -.055}
    for nm, me, _ in o:
        b_ = nm.split('__')[0]
        if b_ in DZ: me.apply_translation((DX.get(b_, 0), 0, DZ[b_]))
    # interior
    A('i_piso', rbox((0, .285, -.28), (1.62, .03, 2.45), .012), 'carpet')
    A('i_tablero', join(rbox((0, .86, .80), (1.56, .26, .42), .06), rbox((0, .995, .86), (1.50, .05, .34), .02)), 'plastic')
    A('i_cluster', join(rbox((.37, 1.0, .705), (.30, .12, .06), .02), rbox((.37, 1.045, .74), (.36, .035, .16), .015)), 'screen')
    A('i_pantalla', rbox((0, 1.05, .615), (.25, .155, .022), .008, rot=(-12, [1, 0, 0])), 'screen')
    A('i_guantera', rbox((-.40, .74, .585), (.42, .16, .03), .012), 'plastic2')
    sw = torus(.175, .019, major_sections=40, minor_sections=10)
    sw.apply_transform(rotation_matrix(np.radians(-22), [1, 0, 0])); sw.apply_translation((.37, .93, .40))
    hub = rbox((.37, .93, .415), (.15, .10, .05), .02, rot=(-22, [1, 0, 0]))
    A('i_volante', join(sw, hub, seg((.37, .93, .42), (.37, .86, .62), .03), rbox((.37, .93, .405), (.34, .03, .02), .008, rot=(-22, [1, 0, 0]))), 'leather')
    A('i_consola', join(rbox((0, .50, .22), (.27, .30, .62), .04), rbox((0, .56, -.30), (.25, .30, .44), .05)), 'plastic2')
    A('i_palanca', join(cyl((0, .70, .30), .028, .09, 'y'), rbox((0, .66, .30), (.09, .02, .13), .008)), 'leather')
    def asiento(x, z, w):
        return join(rbox((x, .43, z), (w, .15, .52), .05), rbox((x, .78, z - .30), (w, .64, .14), .05, rot=(-14, [1, 0, 0])), rbox((x, 1.17, z - .40), (min(w, .28), .17, .10), .04))
    A('i_asiento_izq', asiento(.37, -.02, .50), 'seat'); A('i_asiento_der', asiento(-.37, -.02, .50), 'seat')
    A('i_asiento_tras', join(rbox((0, .43, -.95), (1.34, .15, .50), .05), rbox((0, .78, -1.25), (1.34, .62, .14), .05, rot=(-18, [1, 0, 0])), rbox((.42, 1.13, -1.37), (.26, .15, .09), .04), rbox((-.42, 1.13, -1.37), (.26, .15, .09), .04)), 'seat')
    for sgn, lado in ((1, 'izq'), (-1, 'der')):
        A(f'i_tapiceria_del_{lado}', join(rbox((sgn * .80, .66, .42), (.035, .62, 1.02), .015), rbox((sgn * .765, .66, .35), (.06, .06, .5), .02)), 'plastic2')
        A(f'i_tapiceria_tras_{lado}', join(rbox((sgn * .80, .66, -.64), (.035, .62, .86), .015), rbox((sgn * .765, .66, -.6), (.06, .06, .4), .02)), 'plastic2')
        A(f'i_pilar_{lado}', rbox((sgn * .78, .80, -.15), (.04, .95, .10), .015), 'plastic2')
    A('i_pedales', join(rbox((.30, .40, .80), (.07, .09, .02), .008, rot=(35, [1, 0, 0])), rbox((.43, .38, .80), (.05, .13, .02), .008, rot=(35, [1, 0, 0]))), 'metal')
    return o

MATS = {'alu': ((.70, .71, .73), .85, .38), 'orange': ((.95, .42, .05), 0, .5), 'yellow': ((.95, .78, .08), 0, .45), 'label': ((.9, .9, .88), 0, .6), 'hose': ((.02, .02, .022), 0, .62), 'body': ((.9, .9, .88), .3, .4),
        'metal': ((.62, .63, .65), .9, .35), 'red': ((.55, .03, .03), .3, .4), 'spring': ((.08, .08, .09), .6, .5), 'dark': ((.03, .03, .035), 0, .9),
        'plastic': ((.035, .035, .038), 0, .48), 'plastic2': ((.16, .16, .17), 0, .6), 'steel': ((.32, .32, .33), .8, .5), 'engine': ((.05, .05, .055), .25, .42),
        'white': ((.82, .83, .78), 0, .3), 'blue': ((.05, .2, .7), 0, .4), 'carpet': ((.09, .09, .095), 0, .95), 'screen': ((.01, .01, .012), 0, .12),
        'leather': ((.05, .05, .055), 0, .45), 'seat': ((.21, .21, .22), 0, .8)}
