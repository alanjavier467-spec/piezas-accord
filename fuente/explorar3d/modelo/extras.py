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
    # bajos: lo que se ve al asomarse por debajo, de adelante hacia atrás
    def PB(n, mat, *ms): A(n, join(*ms), mat)
    arco = lambda rx, z0, rz, sgn=1, n=24: [(rx * np.sin(t), z0 + sgn * rz * np.cos(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, n)]
    mx = lambda p: [(-x, z) for x, z in reversed(p)]
    PB('u_piso', 'dark', placa([(-.60, 1.25), (.60, 1.25), (.60, 1.08), (.74, 1.02), (.74, -.85), (.60, -.92), (.60, -1.70), (.70, -1.78), (.70, -2.2), (-.70, -2.2), (-.70, -1.78), (-.60, -1.70), (-.60, -.92), (-.74, -.85), (-.74, 1.02), (-.60, 1.08)], .235, .02),
       rbox((.45, .215, .1), (.06, .03, 1.9), .01), rbox((-.45, .215, .1), (.06, .03, 1.9), .01), rbox((0, .215, -.02), (1.3, .03, .06), .01))
    # media luna bajo la defensa delantera
    PB('u_labio', 'plasticu', placa(arco(.83, 2.03, .385) + list(reversed(arco(.60, 2.03, .09))), .172, .014))
    # cubierta inferior del motor (cubre cárter), su placa delantera y la tapa del filtro de aceite
    cc = [(-.60, 2.06), (.60, 2.06), (.64, 1.84), (.60, 1.67), (.42, 1.63), (.40, 1.27), (-.40, 1.27), (-.42, 1.63), (-.60, 1.67), (-.64, 1.84)]
    PB('u_cubrecarter', 'plasticu', placa(cc, .170, .014), *[rbox((x, .160, 1.62), (.02, .008, .60), .003) for x in (-.3, -.1, .1, .3)], rbox((0, .160, 1.90), (1.0, .008, .02), .003))
    PB('u_placa_cubre', 'alu', placa([(-.52, 2.07), (.52, 2.07), (.50, 1.96), (-.50, 1.96)], .156, .008))
    PB('u_tapa_filtro', 'plastic2', rbox((-.22, .156, 1.50), (.15, .008, .12), .003))
    # puente delantero, horquillas y flechas
    PB('u_subchasis_del', 'steel', rbox((0, .21, 1.62), (1.1, .07, .1), .02), rbox((0, .205, 1.15), (1.0, .06, .13), .02), rbox((.5, .21, 1.40), (.1, .07, .52), .02), rbox((-.5, .21, 1.40), (.1, .07, .52), .02))
    for sgn, lado in ((1, 'izq'), (-1, 'der')):
        h = [(sgn * .40, 1.60), (sgn * .74, 1.54), (sgn * .75, 1.46), (sgn * .56, 1.40), (sgn * .44, 1.24), (sgn * .38, 1.27), (sgn * .47, 1.45)]
        PB(f'u_horquilla_{lado}', 'steel', placa(h if sgn > 0 else list(reversed(h)), .195, .03), cyl((sgn * .735, .20, 1.50), .03, .05, 'y', 14))
        PB(f'u_flecha_{lado}', 'steel', seg((sgn * .40, .265, 1.505), (sgn * .70, .30, 1.505), .017, 12))
        PB(f'u_flecha_{lado}__2', 'hose', seg((sgn * .43, .268, 1.505), (sgn * .50, .275, 1.505), .04, 14), seg((sgn * .62, .29, 1.505), (sgn * .69, .298, 1.505), .042, 14))
        # cubiertas largas del piso (delantera y media) de cada lado
        d = [(sgn * .17, 1.04), (sgn * .70, 1.00), (sgn * .72, .07), (sgn * .17, .07)]
        PB(f'u_piso_del_{lado}', 'plasticu', placa(d if sgn < 0 else list(reversed(d)), .178, .012), *[rbox((sgn * .45, .168, z), (.46, .007, .018), .003) for z in (.85, .55, .25)])
        d = [(sgn * .17, .045), (sgn * .72, .045), (sgn * .72, -.50), (sgn * .17, -.50)]
        PB(f'u_piso_med_{lado}', 'plasticu', placa(d if sgn < 0 else list(reversed(d)), .178, .012), *[rbox((sgn * .45, .168, z), (.46, .007, .018), .003) for z in (-.1, -.35)])
        PB(f'u_strake_{lado}', 'plastic2', rbox((sgn * .70, .16, -.93), (.11, .035, .045), .01))
        # tanque (dos lóbulos) y sus bandas
        PB(f'u_brazo_tras_{lado}', 'steel', rbox((sgn * .56, .20, -1.30), (.36, .035, .085), .012), seg((sgn * .62, .22, -.96), (sgn * .70, .235, -1.27), .02, 10), seg((sgn * .42, .24, -1.42), (sgn * .70, .25, -1.36), .016, 10))
        PB(f'u_mofle_{lado}', 'steel', rbox((sgn * .50, .27, -2.02), (.44, .15, .28), .07), cyl((sgn * .52, .30, -2.20), .04, .12, 'z', 16))
        dm = [(sgn * .24, -1.84), (sgn * .77, -1.84), (sgn * .77, -2.19), (sgn * .24, -2.19)]
        PB(f'u_defl_mofle_{lado}', 'alu', placa(dm if sgn > 0 else list(reversed(dm)), .36, .006))
    PB('u_tanque', 'plastic', rbox((.38, .225, -.79), (.50, .12, .46), .05), rbox((-.38, .225, -.79), (.50, .12, .46), .05), rbox((0, .26, -.79), (.4, .05, .40), .02))
    PB('u_tanque__2', 'steel', rbox((.38, .162, -.79), (.035, .008, .50), .003), rbox((-.38, .162, -.79), (.035, .008, .50), .003))
    PB('u_canister', 'plastic2', rbox((-.42, .25, -1.10), (.24, .09, .10), .02))
    # túnel: escape con sus dos deflectores de calor de aluminio
    PB('u_deflector_a', 'alu', placa([(-.15, 1.00), (.15, 1.00), (.15, .09), (-.15, .09)], .222, .006), rbox((-.15, .205, .545), (.012, .03, .9), .004), rbox((.15, .205, .545), (.012, .03, .9), .004))
    PB('u_deflector_b', 'alu', placa([(-.15, .06), (.15, .06), (.15, -.52), (-.15, -.52)], .222, .006), rbox((-.15, .205, -.23), (.012, .03, .57), .004), rbox((.15, .205, -.23), (.012, .03, .57), .004))
    PB('u_catalitico', 'alu', cyl((-.03, .235, 1.12), .065, .22, 'z', 20), tubo([(-.06, .30, 1.30), (-.04, .25, 1.24)], .03))
    PB('u_escape', 'steel', tubo([(-.03, .235, 1.0), (0, .19, .85), (0, .185, .2), (0, .185, -.15)], .030), rbox((0, .19, -.38), (.19, .10, .44), .045), tubo([(0, .19, -.6), (0, .20, -1.0), (0, .22, -1.5)], .028),
       tubo([(0, .22, -1.5), (.25, .24, -1.72), (.48, .26, -1.88)], .026), tubo([(0, .22, -1.5), (-.25, .24, -1.72), (-.48, .26, -1.88)], .026))
    # atrás: puente trasero, barra, pozo de la refacción y moldura inferior de la defensa
    PB('u_subchasis_tras', 'steel', rbox((0, .225, -1.18), (1.0, .06, .085), .02), rbox((0, .225, -1.44), (1.0, .06, .085), .02), rbox((.46, .225, -1.31), (.085, .06, .34), .02), rbox((-.46, .225, -1.31), (.085, .06, .34), .02))
    PB('u_estab_tras', 'steel', tubo([(-.64, .22, -1.50), (-.42, .215, -1.57), (.42, .215, -1.57), (.64, .22, -1.50)], .009, n=8))
    PB('u_refaccion', 'dark2', cyl((0, .205, -1.87), .22, .05, 'y', 32))
    PB('u_moldura_tras', 'plasticu', placa(arco(.80, -2.05, .37, -1) + list(reversed(arco(.62, -2.05, .13, -1))), .30, .014).apply_translation((0, 0, 0)))
    # almas (refuerzos): curvas como la defensa y más cortas, para que no se asomen por las esquinas
    def alma(y, alto, zc, sgn):
        xs = np.linspace(-.60, .60, 11); ps = []
        for x0, x1 in zip(xs[:-1], xs[1:]):
            z0, z1 = zc(abs(x0)), zc(abs(x1)); L_ = float(np.hypot(x1 - x0, z1 - z0)) + .012
            m = trimesh.creation.box(extents=(L_, alto, .06)); m.apply_transform(rotation_matrix(-np.arctan2(z1 - z0, x1 - x0), [0, 1, 0])); m.apply_translation(((x0 + x1) / 2, y, (z0 + z1) / 2)); ps.append(m)
        return join(*ps)
    A('u_alma_del', alma(.50, .10, lambda x: float(np.interp(x, [0, .3, .5, .6, .7], [2.40, 2.385, 2.36, 2.30, 2.235])) - .115, 1), 'steel')
    A('u_alma_tras', alma(.52, .11, lambda x: float(np.interp(x, [0, .3, .5, .6, .7], [-2.446, -2.435, -2.406, -2.374, -2.326])) + .115, -1), 'steel')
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
    # interior: acomodado como el Accord real (pantalla flotante al centro, ventilas debajo, tres perillas de clima, palanca y portavasos en la consola)
    R = lambda deg: (deg, [1, 0, 0])
    def PI(n, mat, *ms): A(n, join(*ms), mat)
    PI('i_piso', 'carpet', rbox((0, .285, -.28), (1.62, .03, 2.45), .012), rbox((0, .33, -.30), (.30, .10, 2.2), .04), rbox((0, .36, .95), (1.58, .16, .12), .03))
    PI('i_tapetes', 'plastic', *[rbox((sx_ * .40, .305, z), (.42, .012, l), .005) for sx_ in (1, -1) for z, l in ((.38, .50), (-.62, .40))])
    # tablero
    PI('i_tablero', 'plastic', rbox((0, .925, .87), (1.60, .13, .40), .05), rbox((0, .845, .665), (1.58, .19, .10), .035, rot=R(-14)), rbox((0, .665, .715), (1.58, .22, .13), .04),
       rbox((.37, .985, .72), (.40, .06, .24), .028))
    PI('i_tablero__2', 'trimdash', rbox((-.41, .868, .606), (.60, .022, .014), .005, rot=R(-14)), rbox((.66, .868, .606), (.16, .022, .014), .005, rot=R(-14)))
    PI('i_cluster', 'screen', rbox((.37, .935, .640), (.30, .105, .02), .008, rot=R(-16)))
    PI('i_cluster__2', 'alu', *[torus(.043, .0035, major_sections=24, minor_sections=6).apply_transform(rotation_matrix(np.radians(-16), [1, 0, 0])).apply_translation((.37 + dx, .937, .628)) for dx in (-.075, .075)])
    PI('i_pantalla', 'screen', rbox((0, 1.04, .625), (.255, .155, .016), .007, rot=R(-10)))
    PI('i_pantalla__2', 'plastic2', rbox((0, 1.035, .636), (.275, .175, .014), .008, rot=R(-10)), rbox((0, .955, .66), (.10, .06, .05), .015))
    PI('i_pantalla__3', 'alu', cyl((-.118, .975, .618), .011, .012, 'z', 12), cyl((.118, .975, .618), .011, .012, 'z', 12))
    def ventila(x, w): return [rbox((x, .895, .612), (w, .05, .02), .008, rot=R(-14))]
    PI('i_ventilas', 'plastic2', *ventila(-.068, .12), *ventila(.068, .12), *ventila(-.70, .13), *ventila(.70, .13))
    PI('i_ventilas__2', 'hose', *[rbox((x, .895 + dy, .600), (w - .012, .005, .006), .002, rot=R(-14)) for x, w in ((-.068, .12), (.068, .12), (-.70, .13), (.70, .13)) for dy in (-.013, 0, .013)])
    PI('i_clima', 'plastic', rbox((0, .805, .585), (.30, .062, .02), .008, rot=R(-22)))
    PI('i_clima__2', 'alu', *[cyl((x, .806, .572), .019, .022, 'z', 18).apply_transform(translation_matrix((0, 0, 0))) for x in (-.095, 0, .095)])
    PI('i_guantera', 'plastic2', rbox((-.42, .70, .628), (.48, .17, .022), .01, rot=R(-10)))
    PI('i_guantera__2', 'alu', rbox((-.42, .765, .612), (.07, .012, .012), .004))
    # volante
    def inclina(m, c): m.apply_translation([-v for v in c]); m.apply_transform(rotation_matrix(np.radians(-24), [1, 0, 0])); m.apply_translation(c); return m
    cv = (.37, .925, .425)
    aro = torus(.185, .0185, major_sections=44, minor_sections=10); aro.apply_translation(cv)
    PI('i_volante', 'leather', inclina(aro, cv), inclina(rbox((cv[0], cv[1], cv[2] + .012), (.15, .115, .05), .03), cv), inclina(rbox((cv[0] - .115, cv[1] + .005, cv[2] + .005), (.11, .035, .022), .01), cv),
       inclina(rbox((cv[0] + .115, cv[1] + .005, cv[2] + .005), (.11, .035, .022), .01), cv), inclina(rbox((cv[0], cv[1] - .11, cv[2] + .005), (.04, .12, .022), .01), cv), seg((.37, .915, .45), (.37, .85, .64), .032, 16))
    PI('i_volante__2', 'alu', inclina(rbox((cv[0], cv[1], cv[2] - .015), (.045, .04, .006), .002), cv), inclina(rbox((cv[0] - .105, cv[1] + .005, cv[2] - .008), (.05, .022, .006), .002), cv), inclina(rbox((cv[0] + .105, cv[1] + .005, cv[2] - .008), (.05, .022, .006), .002), cv))
    PI('i_volante__3', 'plastic', seg((.34, .90, .52), (.20, .93, .50), .009, 8), seg((.40, .90, .52), (.54, .93, .50), .009, 8))
    PI('i_pedales', 'alu', rbox((.30, .40, .80), (.075, .085, .02), .008, rot=R(35)), rbox((.44, .385, .80), (.05, .14, .02), .008, rot=R(35)))
    PI('i_pedales__2', 'plastic', seg((.30, .43, .82), (.30, .62, .90), .009, 8), seg((.44, .44, .82), (.44, .60, .90), .008, 8), rbox((.16, .40, .82), (.07, .16, .03), .01, rot=R(30)))
    # consola
    PI('i_consola', 'plastic2', rbox((0, .64, .515), (.29, .26, .15), .04, rot=R(-18)), rbox((0, .47, .14), (.28, .27, .72), .04), rbox((0, .47, -.34), (.26, .27, .36), .04))
    PI('i_consola__2', 'leather', rbox((0, .64, -.25), (.235, .07, .38), .03))
    PI('i_consola__3', 'screen', rbox((0, .608, .25), (.24, .008, .36), .003))
    PI('i_palanca', 'leather', rbox((.05, .70, .30), (.052, .075, .06), .022), cyl((.05, .645, .30), .011, .07, 'y', 10))
    PI('i_palanca__2', 'alu', rbox((.05, .6135, .30), (.10, .006, .19), .002), rbox((.05, .742, .30), (.03, .006, .04), .002))
    PI('i_portavasos', 'alu', *[torus(.04, .005, major_sections=24, minor_sections=6).apply_transform(rotation_matrix(np.pi / 2, [1, 0, 0])).apply_translation((-.068, .614, z)) for z in (.335, .235)])
    PI('i_portavasos__2', 'hose', *[cyl((-.068, .606, z), .037, .012, 'y', 20) for z in (.335, .235)])
    # asientos
    def asiento(x, z):
        cuerpo = [rbox((x, .445, z), (.34, .12, .50), .05), rbox((x, .805, z - .305), (.32, .58, .10), .045, rot=R(-14)), rbox((x, 1.19, z - .405), (.25, .17, .10), .045, rot=R(-10))]
        lados = [rbox((x + d * .205, .475, z), (.085, .15, .49), .04) for d in (-1, 1)] + [rbox((x + d * .19, .78, z - .285), (.085, .50, .12), .04, rot=R(-14)) for d in (-1, 1)]
        base = [rbox((x, .345, z - .02), (.47, .07, .52), .02), rbox((x + .245 * (1 if x > 0 else -1), .43, z - .22), (.035, .16, .2), .012)]
        postes = [seg((x + d * .06, 1.07, z - .385), (x + d * .06, 1.13, z - .395), .007, 8) for d in (-1, 1)]
        return cuerpo, lados, base, postes
    for x, nm in ((.37, 'izq'), (-.37, 'der')):
        c, l, bs, po = asiento(x, -.02)
        PI(f'i_asiento_{nm}', 'seat', *c); PI(f'i_asiento_{nm}__2', 'leather', *l); PI(f'i_asiento_{nm}__3', 'plastic', *bs); PI(f'i_asiento_{nm}__4', 'alu', *po)
    PI('i_asiento_tras', 'seat', rbox((.42, .445, -.94), (.48, .13, .50), .05), rbox((-.42, .445, -.94), (.48, .13, .50), .05), rbox((.42, .80, -1.245), (.48, .58, .11), .045, rot=R(-20)), rbox((-.42, .80, -1.245), (.48, .58, .11), .045, rot=R(-20)),
       rbox((.42, 1.15, -1.375), (.24, .14, .09), .04, rot=R(-16)), rbox((-.42, 1.15, -1.375), (.24, .14, .09), .04, rot=R(-16)), rbox((0, 1.12, -1.365), (.2, .09, .08), .035, rot=R(-16)))
    PI('i_asiento_tras__2', 'leather', rbox((0, .44, -.94), (.36, .12, .50), .05), rbox((0, .79, -1.24), (.36, .56, .11), .04, rot=R(-20)), *[rbox((d * .69, .46, -.94), (.06, .15, .50), .03) for d in (-1, 1)], *[rbox((d * .69, .80, -1.245), (.06, .58, .12), .03, rot=R(-20)) for d in (-1, 1)])
    PI('i_repisa', 'plastic2', rbox((0, 1.005, -1.63), (1.30, .03, .46), .012))
    PI('i_repisa__2', 'hose', cyl((.42, 1.022, -1.63), .085, .006, 'y', 24), cyl((-.42, 1.022, -1.63), .085, .006, 'y', 24))
    # puertas y postes
    for sgn, lado in ((1, 'izq'), (-1, 'der')):
        for pre, z0, ln in (('del', .42, 1.02), ('tras', -.64, .86)):
            PI(f'i_tapiceria_{pre}_{lado}', 'plastic2', rbox((sgn * .815, .64, z0), (.03, .66, ln), .012), rbox((sgn * .79, .93, z0), (.05, .06, ln * .96), .02))
            PI(f'i_tapiceria_{pre}_{lado}__2', 'leather', rbox((sgn * .765, .70, z0 - ln * .08), (.085, .055, ln * .62), .022), rbox((sgn * .795, .45, z0), (.02, .16, ln * .7), .008))
            PI(f'i_tapiceria_{pre}_{lado}__3', 'alu', rbox((sgn * .79, .835, z0 + ln * .18), (.014, .022, .11), .006))
            PI(f'i_tapiceria_{pre}_{lado}__4', 'screen', rbox((sgn * .765, .7295, z0 + ln * .1), (.06, .006, .16 if pre == 'del' else .07), .002))
            PI(f'i_tapiceria_{pre}_{lado}__5', 'hose', cyl((sgn * .798, .50, z0 + ln * .33), .075, .01, 'x', 22))
        PI(f'i_pilar_{lado}', 'plastic2', rbox((sgn * .80, .82, -.16), (.05, 1.0, .12), .018))
        PI(f'i_pilar_{lado}__2', 'hose', seg((sgn * .775, 1.25, -.16), (sgn * .60, .50, -.24), .012, 6))
    return o

MATS = {'trimdash': ((.30, .30, .32), .8, .3),
        'plasticu': ((.085, .085, .09), 0, .62), 'dark2': ((.06, .06, .065), .2, .7),
        'alu': ((.70, .71, .73), .85, .38), 'orange': ((.95, .42, .05), 0, .5), 'yellow': ((.95, .78, .08), 0, .45), 'label': ((.9, .9, .88), 0, .6), 'hose': ((.02, .02, .022), 0, .62), 'body': ((.9, .9, .88), .3, .4),
        'metal': ((.62, .63, .65), .9, .35), 'red': ((.55, .03, .03), .3, .4), 'spring': ((.08, .08, .09), .6, .5), 'dark': ((.03, .03, .035), 0, .9),
        'plastic': ((.035, .035, .038), 0, .48), 'plastic2': ((.075, .075, .08), 0, .55), 'steel': ((.32, .32, .33), .8, .5), 'engine': ((.05, .05, .055), .25, .42),
        'white': ((.82, .83, .78), 0, .3), 'blue': ((.05, .2, .7), 0, .4), 'carpet': ((.04, .04, .043), 0, .95), 'screen': ((.01, .01, .012), 0, .12),
        'leather': ((.04, .04, .043), 0, .42), 'seat': ((.105, .105, .11), 0, .85)}
