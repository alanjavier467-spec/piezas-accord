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
    if axis == 'x': m.apply_transform(rotation_matrix(np.pi / 2, [0, 1, 0]))
    if axis == 'y': m.apply_transform(rotation_matrix(np.pi / 2, [1, 0, 0]))
    m.apply_translation(c); return m
def seg(a, b, r, sections=16):
    return cylinder(r, segment=[a, b], sections=sections)
def join(*ms): return trimesh.util.concatenate(list(ms))

def build():
    """-> lista de (nombre, malla, material)"""
    o = []
    A = lambda n, m, mat: o.append((n, m, mat))
    for z, pre, r in ((1.505, 'del', .162), (-1.295, 'tras', .15)):
        for sgn, lado in ((1, 'izq'), (-1, 'der')):
            A(f'b_disco_{pre}_{lado}', join(cyl((sgn * .80, .335, z), r, .028), cyl((sgn * .815, .335, z), .075, .06)), 'metal')
            A(f'b_caliper_{pre}_{lado}', rbox((sgn * .80, .335 + (.02 if pre == 'del' else .0), z - (.13 if pre == 'del' else -.12)), (.09, .16, .08), .02), 'red')
            top = (sgn * .60, .86, z - (.02 if pre == 'del' else -.05)); bot = (sgn * .70, .36, z)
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
    # motor
    A('x_bahia', join(box((1.52, .02, 1.25), translation_matrix((0, .30, 1.72))), box((1.52, .62, .02), translation_matrix((0, .62, 1.10))), box((.02, .5, 1.25), translation_matrix((.76, .55, 1.72))), box((.02, .5, 1.25), translation_matrix((-.76, .55, 1.72)))), 'dark')
    A('m_motor', join(rbox((-.12, .62, 1.72), (.56, .30, .40), .04), rbox((-.12, .80, 1.72), (.50, .07, .44), .03), cyl((-.30, .845, 1.60), .028, .02, 'y')), 'engine')
    A('m_trans', join(rbox((.36, .52, 1.72), (.34, .32, .40), .08), cyl((.36, .52, 1.72), .17, .30)), 'metal')
    A('m_bateria', join(rbox((.50, .74, 1.36), (.19, .19, .27), .015), cyl((.50, .845, 1.28), .014, .02, 'y'), cyl((.50, .845, 1.44), .014, .02, 'y')), 'plastic')
    A('m_filtro', join(rbox((.47, .72, 1.93), (.33, .17, .34), .04), seg((.30, .74, 1.93), (.10, .74, 1.92), .04)), 'plastic')
    A('m_fusibles', rbox((-.52, .79, 1.38), (.20, .09, .27), .02), 'plastic')
    A('m_radiador', join(rbox((0, .56, 2.15), (.74, .42, .045), .01), cyl((.18, .56, 2.115), .16, .03, 'z'), cyl((-.18, .56, 2.115), .16, .03, 'z')), 'metal')
    A('m_anticongelante', join(rbox((-.52, .73, 1.97), (.13, .16, .20), .04), cyl((-.52, .82, 1.97), .025, .02, 'y')), 'white')
    A('m_frenos', join(cyl((.42, .76, 1.16), .11, .09, 'z'), rbox((.42, .82, 1.27), (.10, .08, .12), .02), cyl((.42, .87, 1.27), .025, .02, 'y')), 'white')
    A('m_alternador', cyl((-.46, .55, 1.92), .075, .12), 'metal')
    A('m_compresor', cyl((-.42, .38, 1.96), .065, .16), 'metal')
    A('m_marcha', cyl((.16, .42, 1.96), .045, .18), 'metal')
    A('m_lava', join(cyl((-.63, .76, 2.06), .03, .03, 'y'), seg((-.63, .76, 2.06), (-.63, .55, 2.06), .02)), 'blue')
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

MATS = {'metal': ((.62, .63, .65), .9, .35), 'red': ((.55, .03, .03), .3, .4), 'spring': ((.08, .08, .09), .6, .5), 'dark': ((.03, .03, .035), 0, .9),
        'plastic': ((.10, .10, .105), 0, .5), 'plastic2': ((.16, .16, .17), 0, .6), 'steel': ((.32, .32, .33), .8, .5), 'engine': ((.13, .13, .14), .3, .4),
        'white': ((.75, .76, .72), 0, .35), 'blue': ((.05, .2, .7), 0, .4), 'carpet': ((.09, .09, .095), 0, .95), 'screen': ((.01, .01, .012), 0, .12),
        'leather': ((.05, .05, .055), 0, .45), 'seat': ((.21, .21, .22), 0, .8)}
