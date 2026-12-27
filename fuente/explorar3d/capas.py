#!/usr/bin/env python3
"""Arma x3d/capas.json: el mapa de "qué hay detrás de cada pieza" de Explorar el Accord.
Cada nodo: id, l (nombre), m (mallas del carro 3D), p (piezas del catálogo), k (lo que hay detrás), a (punto 3D).
Uso (desde la raíz):  python3 fuente/explorar3d/capas.py"""
import json, re, sys, os
D = json.load(open('data.json', encoding='utf-8'))
PARTS = D['parts']; SECS = D['secs']
CHICAS = re.compile(r'^\[?(clip|ojal|anillo|tornillo|grapa|remache|tuerca|arandela|junta tórica|seguro\b|chaveta|pasador|abrazadera|banda \(abrazadera\)|banda desfasada|sujetador|tapón|collarín|fusible|etiqueta|cinta|terminal con|unión de terminal|conector|juego de grapas|balín|espaciador|retén \(seguro\)|llave especial|sello de orificio|sello c del|sello del orificio|clip|birlo|purgador|tope \(herramienta\)|hule de montaje|cojín)', re.I)
DER = re.compile(r'derech|pasajero|\bR\.', re.I); IZQ = re.compile(r'izquierd|conductor|\bL\.', re.I)
key = lambda p: 'G:' + p['g'] if p.get('g') else p['pn']
nom = lambda p: p.get('gn') or p['es']
USED = set()

def P(s, refs=None, lado=None, si=None, no=None, chicas=False):
    """piezas de la sección s; refs = lista de números del diagrama; lado = 'izq'/'der'"""
    out = []
    for p in PARTS:
        if p['s'] != s: continue
        r = p['ref'].split(',')[0].strip()
        if refs is not None and r not in [str(x) for x in refs]: continue
        n = nom(p)
        if lado == 'izq' and DER.search(n) and not IZQ.search(n): continue
        if lado == 'der' and IZQ.search(n) and not DER.search(n): continue
        if si and not re.search(si, n, re.I): continue
        if no and re.search(no, n, re.I): continue
        if refs is None and not chicas and CHICAS.search(n): continue
        k = key(p)
        if k not in out: out.append(k)
    return out

def N(id, l, m=None, p=None, k=None, a=None, **kw):
    n = {'id': id, 'l': l}
    if m: n['m'] = m if isinstance(m, list) else [m]
    if p: n['p'] = p; USED.update(p)
    kids = [c for c in (k or []) if c and (c.get('p') or c.get('k') or c.get('m') or c.get('ir') or c.get('ref'))]
    if kids: n['k'] = kids
    if a: n['a'] = [round(v, 3) for v in a]
    n.update(kw)
    return n

L = {'izq': 'izquierda', 'der': 'derecha'}
sx = lambda lado: 1 if lado == 'izq' else -1
def resto(id, l, secs, lado=None, a=None):
    """lo que quedó sin usar de esas secciones (para que ninguna pieza registrada quede fuera)"""
    p = []
    for s in secs:
        for kx in P(s, lado=lado, chicas=True):
            if kx not in USED and kx not in p: p.append(kx)
    return N(id, l, p=p, a=a) if p else None

# ---------------- EXTERIOR ----------------
def suspension_del(lado):
    x = sx(lado)
    return [
        N(f'freno_del_{lado}', 'Freno delantero', m=[f'b_disco_del_{lado}', f'b_caliper_del_{lado}'], p=P(23, [12, 3 if lado == 'der' else 4, 10, 9, 13]), a=(x * .80, .34, 1.50), k=[
            N(f'maza_del_{lado}', 'Maza y balero', p=P(23, [1, 2]), a=(x * .74, .34, 1.50)),
            N(f'flecha_{lado}', 'Flecha (semieje)', p=P(21, [1 if lado == 'der' else 2, 13, 3, 4]) + P(24), a=(x * .55, .32, 1.50)),
        ]),
        N(f'amort_del_{lado}', 'Amortiguador y resorte', m=[f'b_amort_del_{lado}'], p=P(26, [6 if lado == 'der' else 7, 1 if lado == 'der' else 4]), a=(x * .66, .62, 1.50), k=[
            N(f'amort_del_bases_{lado}', 'Bases, hules y cubrepolvo', p=P(26, [2, 3, 5, 8, 9, 10, 11, 12, 13, 14], lado=lado), a=(x * .64, .80, 1.50))]),
        N(f'nudillo_del_{lado}', 'Nudillo, horquilla y rótula', p=P(25, [1 if lado == 'der' else 2, 7 if lado == 'der' else 8, 3, 9, 10]), a=(x * .70, .26, 1.50), k=[
            N(f'estab_del_{lado}', 'Barra estabilizadora y eslabón', p=P(25, [4, 5, 6]), a=(x * .5, .30, 1.62)),
            N(f'abs_del_{lado}', 'Sensor ABS', p=P(25, [11 if lado == 'der' else 12]), a=(x * .72, .40, 1.46)),
            N(f'direccion_{lado}', 'Dirección (terminal y cremallera)', p=P(27, [9 if lado == 'der' else 10, 11, 2, 12, 13]), a=(x * .5, .34, 1.38)),
            N(f'manguera_freno_del_{lado}', 'Manguera de freno', p=P(20, [1 if lado == 'der' else 2, 20 if lado == 'der' else 21, 22 if lado == 'der' else 23]), a=(x * .66, .48, 1.42)),
        ]),
    ]

def suspension_tras(lado):
    x = sx(lado)
    return [
        N(f'freno_tras_{lado}', 'Freno trasero', m=[f'b_disco_tras_{lado}', f'b_caliper_tras_{lado}'], p=P(29, [2, 5 if lado == 'der' else 6, 9, 11, 12, 7 if lado == 'der' else 8]), a=(x * .80, .34, -1.30), k=[
            N(f'maza_tras_{lado}', 'Maza con balero', p=P(29, [1]), a=(x * .74, .34, -1.30)),
            N(f'epb_{lado}', 'Arnés del freno de mano eléctrico', p=P(30, [1 if lado == 'der' else 2]), a=(x * .7, .44, -1.36))]),
        N(f'amort_tras_{lado}', 'Amortiguador y resorte', m=[f'b_amort_tras_{lado}'], p=P(31, [4, 2]), a=(x * .62, .6, -1.30), k=[
            N(f'amort_tras_bases_{lado}', 'Bases y hules', p=P(31, [1, 3, 7, 8, 9]) + P(30, [16]), a=(x * .6, .78, -1.30))]),
        N(f'brazos_tras_{lado}', 'Nudillo y brazos de suspensión', p=P(30, [3 if lado == 'der' else 4, 8 if lado == 'der' else 9, 10 if lado == 'der' else 11, 14 if lado == 'der' else 15, 12]), a=(x * .64, .28, -1.30), k=[
            N(f'estab_tras_{lado}', 'Barra estabilizadora trasera', p=P(30, [5, 6, 7]), a=(x * .45, .3, -1.42)),
            N(f'manguera_freno_tras_{lado}', 'Manguera de freno', p=P(20, [3 if lado == 'der' else 4]), a=(x * .6, .46, -1.2))]),
    ]

def lado_ext(lado):
    x = sx(lado); d = lado == 'der'; Ld = L[lado]
    return [
        N(f'salpicadera_{lado}', f'Salpicadera {Ld}', m=f'salpicadera_{lado}', p=P(11, [1 if d else 3]), a=(x * .92, .78, 1.45), k=[
            N(f'moldura_salp_{lado}', 'Moldura de salpicadera', m=f'moldura_salp_{lado}', p=P(11, [8 if d else 16, 9]), a=(x * .95, .66, 1.16)),
            N(f'carenado_salp_{lado}', 'Cubierta (carenado) y soporte', p=P(11, [7 if d else 15, 2 if d else 4]), a=(x * .86, .88, 1.2)),
            N(f'tolva_del_{lado}', f'Tolva / lodera delantera {Ld}', m=f'tolva_del_{lado}', q=[f'rueda_del_{lado}'], p=P(11, [5 if d else 13]), a=(x * .80, .70, 1.50), k=suspension_del(lado) + [
                N(f'estructura_del_{lado}', 'Estructura (torreta, larguero, soportes)', p=P(7, lado=lado, si='amortiguador|pozo de rueda|salpicadera|chasis|placa posterior|estabilizador'), a=(x * .6, .84, 1.42)),
                (N('lavaparabrisas', 'Depósito del lavaparabrisas', p=P(75, [18, 2, 10, 1, 4, 20]), a=(x * .74, .5, 1.95), k=[N('lava_tubos', 'Tubos, espreas y uniones', p=P(75, [5, 6, 7, 9, 11, 12, 13, 14, 15, 16]), a=(x * .6, .9, 1.3))]) if d else None),
            ]),
        ]),
        N(f'rueda_del_{lado}', f'Rin y llanta delantera {Ld}', m=f'rueda_del_{lado}', p=P(35, [3, 5, 6]), a=(x * .93, .34, 1.50), k=suspension_del(lado)),
        N(f'puerta_del_{lado}', f'Puerta delantera {Ld}', m=f'puerta_del_{lado}', q=[f'poste_del_{lado}', f'cintura_del_{lado}', f'marco_del_{lado}'], p=P(10, [1 if d else 2, 3 if d else 4]), a=(x * .93, .65, .45), k=[
            N(f'manija_del_{lado}', 'Manija exterior', m=f'manija_del_{lado}', p=P(9, [11 if d else 25, 20 if d else 30, 13 if d else 27, 12 if d else 26] + ([] if d else [1])), a=(x * .95, .85, .03)),
            N(f'molduras_pdel_{lado}', 'Hules y burletes de la puerta', p=P(10, [9 if d else 13]) + P(110, [8 if d else 9]) + P(125, [2 if d else 3]), a=(x * .93, 1.0, .5)),
            N(f'bisagras_pdel_{lado}', 'Bisagras y retén', p=P(10, [5, 6, 12] if d else [7, 8, 15]) + P(10, [18]), a=(x * .9, .6, .98)),
            N(f'int_pdel_{lado}', 'Adentro de la puerta', a=(x * .86, .7, .45), k=[
                N(f'elevador_del_{lado}', 'Elevador (regulador) del vidrio', p=P(8, [1, 2, 3] if d else [4, 5, 6]), a=(x * .86, .62, .4)),
                N(f'chapa_del_{lado}', 'Chapa (cerradura) y varillas', p=P(9, [4, 5] if d else [21, 22]) + P(9, [8, 9, 10]), a=(x * .88, .8, -.05)),
                N(f'bocina_del_{lado}', 'Bocina y tweeter', p=P(69, [1, 10]), a=(x * .86, .45, .7)),
                N(f'arnes_pdel_{lado}', 'Arnés de la puerta', p=P(76, si='puerta del pasajero' if d else 'puerta del conductor'), a=(x * .86, .55, .2)),
                N(f'tapiceria_del_{lado}', 'Tapicería de la puerta (por dentro)', m=f'i_tapiceria_del_{lado}', p=P(110, [12 if d else 15, 10 if d else 14, 13 if d else 16, 11]), a=(x * .78, .7, .45), k=[
                    N(f'controles_pdel_{lado}', 'Controles de vidrios y espejos', p=P(110, [5] if d else [3, 4, 6]), a=(x * .76, .82, .5)),
                    N(f'manija_int_del_{lado}', 'Manija interior', p=P(9, [6 if d else 23]), a=(x * .77, .9, .3))]),
            ]),
        ]),
        N(f'poste_del_{lado}', f'Poste negro piano puerta delantera {Ld} (moldura central)', m=f'poste_del_{lado}', p=P(124, [3 if d else 8]) + P(10, [16 if d else 17]), a=(x * .80, 1.15, -.16)),
        N(f'marco_del_{lado}', f'Moldura cromada del marco puerta delantera {Ld}', m=f'marco_del_{lado}', p=P(124, [2 if d else 7]), a=(x * .70, 1.28, .25)),
        N(f'cintura_del_{lado}', f'Moldura de cintura puerta delantera {Ld} (hule exterior del vidrio)', m=f'cintura_del_{lado}', p=P(124, [1 if d else 6]), a=(x * .88, .96, .35)),
        N(f'vidrio_del_{lado}', f'Vidrio de puerta delantera {Ld}', m=f'vidrio_del_{lado}', p=P(8, [7 if d else 8]), a=(x * .82, 1.15, .35)),
        N(f'espejo_{lado}', f'Espejo {Ld}', m=f'espejo_{lado}', p=P(123, [5 if d else 12]), a=(x * 1.0, .98, .72), k=[
            N(f'espejo_partes_{lado}', 'Luna, tapa y carcasa', p=P(123, [3, 1, 4, 2, 7] if d else [10, 8, 11, 9, 13]), a=(x * 1.0, .98, .72))]),
        N(f'puerta_tras_{lado}', f'Puerta trasera {Ld}', m=f'puerta_tras_{lado}', q=[f'poste_tras_{lado}', f'postec_{lado}', f'cintura_tras_{lado}', f'marco_tras_{lado}'], p=P(17, [1 if d else 2, 3 if d else 4]), a=(x * .93, .65, -.6), k=[
            N(f'manija_tras_{lado}', 'Manija exterior', m=f'manija_tras_{lado}', p=P(16, [24 if d else 31, 12 if d else 33, 25 if d else 32, 5 if d else 14]), a=(x * .95, .85, -.96)),
            N(f'molduras_ptra_{lado}', 'Hules y burletes de la puerta', p=P(17, [9, 11] if d else [13, 15]) + P(127, [4, 6] if d else [5, 7]) + P(125, [4 if d else 5]), a=(x * .93, 1.0, -.6)),
            N(f'bisagras_ptra_{lado}', 'Bisagras y retén', p=P(17, [5, 6, 12] if d else [7, 8, 16]) + P(17, [19]), a=(x * .9, .6, -.18)),
            N(f'int_ptra_{lado}', 'Adentro de la puerta', a=(x * .86, .7, -.6), k=[
                N(f'elevador_tras_{lado}', 'Elevador (regulador) del vidrio', p=P(15, [1, 2, 3] if d else [4, 5, 6]), a=(x * .86, .62, -.55)),
                N(f'chapa_tras_{lado}', 'Chapa (cerradura) y varillas', p=P(16, [17, 19, 3, 18] if d else [26, 28, 13, 27]) + P(16, [22, 23, 4]), a=(x * .88, .8, -1.05)),
                N(f'bocina_tras_{lado}', 'Bocina trasera', p=P(69, [2]), a=(x * .86, .45, -.4)),
                N(f'arnes_ptra_{lado}', 'Arnés de la puerta', p=P(76, si='puerta trasero derecho' if d else 'puerta trasero izquierdo'), a=(x * .86, .55, -.8)),
                N(f'tapiceria_tras_{lado}', 'Tapicería de la puerta (por dentro)', m=f'i_tapiceria_tras_{lado}', p=P(127, [8, 9, 10] if d else [11, 12, 13]), a=(x * .78, .7, -.6), k=[
                    N(f'controles_ptra_{lado}', 'Interruptor de vidrio y manija interior', p=P(127, [3]) + P(16, [20 if d else 29]), a=(x * .76, .82, -.5))]),
            ]),
        ]),
        N(f'poste_tras_{lado}', f'Poste negro piano puerta trasera {Ld} (moldura central)', m=f'poste_tras_{lado}', p=P(124, [13 if d else 16]) + P(17, [17 if d else 18]), a=(x * .80, 1.15, -.24)),
        N(f'postec_{lado}', f'Poste negro piano trasero puerta trasera {Ld} (moldura del poste)', m=f'postec_{lado}', p=P(124, [9 if d else 10]), a=(x * .76, 1.1, -1.05)),
        N(f'marco_tras_{lado}', f'Moldura cromada del marco puerta trasera {Ld}', m=f'marco_tras_{lado}', p=P(124, [12 if d else 15]), a=(x * .70, 1.28, -.55)),
        N(f'cintura_tras_{lado}', f'Moldura de cintura puerta trasera {Ld} (hule exterior del vidrio)', m=f'cintura_tras_{lado}', p=P(124, [11 if d else 14]), a=(x * .85, .97, -.65)),
        N(f'vidrio_tras_{lado}', f'Vidrio de puerta trasera {Ld}', m=f'vidrio_tras_{lado}', p=P(15, [7 if d else 8]), a=(x * .8, 1.15, -.6)),
        N(f'aleta_{lado}', f'Aleta (cristal lateral trasero) {Ld}', m=f'aleta_{lado}', p=P(18, [3 if d else 5, 4]), a=(x * .74, 1.1, -1.35)),
        N(f'estribo_{lado}', f'Moldura del estribo {Ld}', m=f'estribo_{lado}', p=P(133, [1 if d else 2]), a=(x * .93, .22, 0), k=[
            N(f'estribo_lam_{lado}', 'Panel del estribo (lámina)', p=P(14, [1 if d else 4, 23 if d else 32, 24 if d else 33]) + P(6, [23 if d else 25, 37 if d else 47]), a=(x * .88, .24, 0)),
            N(f'cubiertas_piso_{lado}', 'Cubiertas inferiores del piso', p=P(133, [5, 6] if d else [8, 9]), a=(x * .6, .18, 0)),
            N(f'moldura_estribo_int_{lado}', 'Molduras del estribo (por dentro)', p=P(108, [15, 16] if d else [17, 18]), a=(x * .8, .3, 0))]),
        N(f'costado_{lado}', f'Costado trasero {Ld} (cuarto)', m=f'costado_{lado}', p=P(14, [3 if d else 6]), a=(x * .9, .85, -1.6), k=[
            (None if d else N('tapa_gas', 'Tapa del tanque de gasolina', m='tapa_gas', p=P(14, [35, 7]), a=(.93, .9, -1.4), k=[
                N('tapa_gas_partes', 'Adaptador, actuador y cubierta', p=P(14, [45, 47, 48]) + P(54, [7, 8, 15]), a=(.86, .9, -1.4))])),
            N(f'tolva_tras_{lado}', f'Salpicadera interior trasera {Ld}', m=f'tolva_tras_{lado}', q=[f'rueda_tras_{lado}'], p=P(133, [7 if d else 10, 3 if d else 4]), a=(x * .8, .7, -1.30), k=suspension_tras(lado) + [
                N(f'estructura_tras_{lado}', 'Estructura (pozo de rueda, pilar, chasis)', p=P(6, [8, 9, 10, 11, 12, 28, 36] if d else [16, 17, 18, 19, 20, 38, 46]), a=(x * .62, .85, -1.4))]),
            N(f'aislantes_tras_{lado}', 'Aislantes y desfogue', p=P(129, [3, 4] if d else [5, 6]) + P(14, [49]), a=(x * .82, .6, -1.9)),
            N(f'pilares_{lado}', 'Pilares y refuerzos (lámina)', p=P(14, [2, 16, 17, 18, 19, 21, 22, 25, 56, 57, 43] if d else [5, 26, 27, 28, 29, 30, 31, 34, 58, 59, 44]) + P(6, [5, 6, 7] if d else [13, 14, 15]), a=(x * .8, 1.1, -.15)),
        ]),
        N(f'rueda_tras_{lado}', f'Rin y llanta trasera {Ld}', m=f'rueda_tras_{lado}', p=P(35, [3, 5, 6]), a=(x * .93, .34, -1.30), k=suspension_tras(lado)),
        N(f'faro_{lado}', f'Faro {Ld}', m=f'faro_{lado}', p=P(57, [1 if d else 5]), a=(x * .7, .68, 2.2), k=[
            N(f'faro_focos_{lado}', 'Foco y cubierta de hule', p=P(57, [3, 4]) + P(72, [14]), a=(x * .7, .68, 2.1))]),
        N(f'niebla_{lado}', f'Faro de niebla {Ld}', m=f'niebla_{lado}', p=P(51, [1 if d else 2]), a=(x * .62, .34, 2.3), k=[
            N(f'niebla_cub_{lado}', 'Cubierta y moldura del faro de niebla', p=P(109, [2, 3] if d else [5, 6]), a=(x * .62, .36, 2.3))]),
        N(f'calavera_{lado}', f'Calavera {Ld}', m=f'calavera_{lado}', p=P(72, [1 if d else 5]), a=(x * .8, .85, -2.25), k=[
            N(f'calavera_partes_{lado}', 'Foco, socket, junta y moldura', p=P(72, [3, 4, 12 if d else 13, 2 if d else 6]), a=(x * .78, .85, -2.2))]),
        N(f'calaint_{lado}', f'Calavera interior {Ld} (en la cajuela)', m=f'calaint_{lado}', p=P(72, [9 if d else 11]), a=(x * .5, .85, -2.38)),
        N(f'reflejante_{lado}', f'Reflejante trasero {Ld}', m=f'reflejante_{lado}', p=P(126, [4 if d else 5]), a=(x * .66, .55, -2.42)),
        N(f'escape_{lado}', f'Salida de escape {Ld}', m=f'escape_{lado}', p=P(126, [2 if d else 3]), a=(x * .62, .32, -2.4), k=[
            N(f'mofle_{lado}', f'Mofle (silenciador) {Ld}', p=P(50, [10 if d else 9, 13 if d else 14]), a=(x * .55, .3, -2.0))]),
    ]

def exterior():
    return [
        N('cofre', 'Cofre', m='cofre', p=P(4, [1]), a=(0, .9, 1.7), k=[
            N('cofre_bisagras', 'Bisagras', p=P(4, [2, 3]), a=(.6, .92, 1.15)),
            N('cofre_chapa', 'Chapa, pestillo y cable', p=P(4, [4, 5, 6, 8, 7]), a=(0, .72, 2.25)),
            N('cofre_aislante', 'Aislante, hules y varilla', p=P(4, [9, 10, 11, 12, 13, 14, 15]) + P(111, [14]) + P(116, [1]), a=(0, .86, 1.7)),
            N('ir_motor', 'Abrir el cofre: ver el motor', ir='motor', a=(0, .7, 1.75)),
        ]),
        N('fascia_del', 'Fascia (defensa) delantera', m='fascia_del', p=P(109, [1, 4]), a=(0, .5, 2.42), k=[
            N('fascia_molduras', 'Molduras y cubiertas de la fascia', p=P(109, [9, 10, 20, 13]), a=(0, .72, 2.4)),
            N('fascia_alma', 'Alma (refuerzo) y soportes', m='u_alma_del', p=P(109, [11, 12, 14, 21, 15, 16]) + P(111, [6]), a=(0, .5, 2.28), k=[
                N('fascia_ductos', 'Ductos de aire', p=P(109, [18, 19, 22, 23, 24]), a=(.45, .4, 2.25)),
                N('radar', 'Radar y sus soportes', p=P(64, [3, 4, 6, 7, 8]), a=(0, .42, 2.3)),
                N('claxon', 'Claxon', p=P(47, [4, 5, 6, 7], si='claxon'), a=(-.45, .5, 2.2)),
                N('sensor_impacto', 'Sensor de impacto y de temperatura', p=P(70, [2]) + P(3, [3]), a=(.25, .55, 2.25)),
                N('ir_motor2', 'Más al fondo: radiador y motor', ir='motor', a=(0, .6, 2.1)),
            ]),
            N('estructura_frente', 'Estructura del frente (lámina)', p=P(7, si='defensa|subchasis|escuadra|marco|mamparo delantero|brida'), a=(0, .35, 2.1)),
        ]),
        N('parrilla', 'Parrilla', m='parrilla', p=P(111, [1, 2, 4]), a=(0, .6, 2.43), k=[
            N('emblema_del', 'Emblema H', p=P(111, [15]), a=(0, .62, 2.45)),
            N('parrilla_ext', 'Extensiones, cubiertas y hules', p=P(111, [3, 5, 7, 8, 9, 10, 11, 12]) + P(109, [8]), a=(.3, .62, 2.4)),
            N('ir_motor3', 'Más al fondo: radiador y motor', ir='motor', a=(0, .6, 2.2))]),
        N('rejilla_inf', 'Rejilla inferior de la fascia', m='rejilla_inf', p=P(109, [7]), a=(0, .36, 2.44)),
        N('parabrisas', 'Parabrisas', m='parabrisas', p=P(13, [1]), a=(0, 1.2, .8), k=[
            N('parabrisas_molduras', 'Molduras y hules', p=P(13, [2, 3, 4, 5]) + P(124, [17, 18]), a=(0, 1.38, .5)),
            N('limpiadores', 'Limpiaparabrisas (brazos y plumas)', p=P(52, [7, 8, 9, 13, 10, 14, 11, 12]), a=(.3, .98, 1.08), k=[
                N('limp_motor', 'Motor y varillaje', p=P(52, [1, 3, 4, 16]), a=(.2, .9, 1.12))]),
            N('cubretablero', 'Rejilla del cofre (cowl)', m='cubretablero', p=P(52, [16]) + P(7, [34]), a=(0, .97, 1.12)),
            N('camara', 'Cámara delantera y sensor de lluvia/luz', p=P(64, [1, 2]) + P(3, [1, 5]), a=(0, 1.36, .55)),
            N('retrovisor', 'Espejo retrovisor interior', p=P(123, [14]), a=(0, 1.3, .5)),
        ]),
        N('techo', 'Techo (toldo)', m='techo', p=P(14, [9]), a=(0, 1.44, -.3), k=[
            N('antena', 'Antena (aleta de tiburón)', m='antena', p=P(39, [1]), a=(0, 1.44, -1.1)),
            N('techo_rieles', 'Rieles y arcos del toldo', p=P(14, [10, 11, 12, 13, 14, 15, 36, 37, 38, 39, 40]), a=(0, 1.4, -.3)),
            N('cielo', 'Cielo (toldo interior)', p=P(130, [2]), a=(0, 1.36, -.3), k=[
                N('viseras', 'Viseras y agarraderas', p=P(130, [4, 12, 13, 7, 8, 9, 10]), a=(.3, 1.34, .3)),
                N('luces_techo', 'Luces y consola del techo', p=P(61), a=(0, 1.34, .2)),
                N('cortinas', 'Bolsas de aire de cortina', p=P(70, [5, 6]), a=(.55, 1.3, -.3)),
                N('mic', 'Micrófonos', p=P(130, [1, 3]), a=(0, 1.35, 0))]),
        ]),
        N('medallon', 'Medallón (cristal trasero)', m='medallon', p=P(18, [1]), a=(0, 1.25, -1.55), k=[
            N('medallon_hules', 'Hules y sujetadores', p=P(18, [2, 7, 8, 9]), a=(0, 1.1, -1.85)),
            N('tercera_luz', 'Tercera luz de freno', p=P(129, [2]), a=(0, 1.3, -1.25)),
            N('repisa', 'Repisa trasera', p=P(129, [7, 8, 1]) + P(125, [21, 22]), a=(0, 1.02, -1.7), k=[
                N('repisa_lam', 'Lámina de la repisa', p=P(6, [52, 53]), a=(0, 1.0, -1.7))]),
        ]),
        N('moldura_cajuela', 'Moldura de la cajuela (une las calaveras y lleva el logo)', m=['moldura_cajuela', 'placa_tras'], q=['emblema_tras'], p=P(19, [21]), a=(0, .92, -2.42), k=[
            N('luz_placa', 'Luz de placa y cámara de reversa', p=P(72, [8]) + P(56, [1]), a=(0, .8, -2.4))]),
        N('emblema_tras', 'Emblema H trasero', m='emblema_tras', p=P(19, [24]), a=(0, .908, -2.44)),
        N('cajuela', 'Tapa de la cajuela', m='cajuela', q=['moldura_cajuela', 'placa_tras', 'emblema_tras', 'calaint_izq', 'calaint_der'], p=P(19, [1]), a=(0, 1.05, -2.15), k=[
            N('aleron', 'Alerón', p=P(19, [4]), a=(0, 1.07, -2.33)),
            N('emblemas_letras', 'Emblemas Accord y Sport', p=P(107, [4, 8]), a=(.45, .8, -2.38)),
            N('cajuela_chapa', 'Chapa, cilindro y contrachapa', p=P(19, [10, 11, 12, 5, 20]), a=(0, .66, -2.38)),
            N('cajuela_bisagras', 'Bisagras, resortes y topes', p=P(19, [2, 3, 15, 16, 19, 22, 7, 8, 9, 13]), a=(.5, 1.0, -1.95)),
            N('cajuela_vest', 'Vestidura de la tapa', p=P(129, [12, 9]), a=(0, .95, -2.2)),
            N('cajuela_int', 'Adentro de la cajuela', a=(0, .6, -1.9), k=[
                N('cajuela_vestiduras', 'Vestiduras y piso de la cajuela', p=P(129, [10, 11, 14, 15, 16, 17]), a=(0, .5, -1.9)),
                N('refaccion', 'Llanta de refacción, gato y herramienta', p=P(35, [1, 4]) + P(132), a=(0, .35, -1.9)),
                N('antena_gps', 'Antena GPS y sintonizador', p=P(56, [2]) + P(39, [7, 8]), a=(.4, .7, -1.8)),
                N('cajuela_lam', 'Piso y panel trasero (lámina)', p=P(14, [41, 42]) + P(6, [26, 27, 50, 51]), a=(0, .3, -2.1)),
            ]),
        ]),
        N('fascia_tras', 'Fascia (defensa) trasera', m='fascia_tras', p=P(126, [1]), a=(0, .5, -2.44), k=[
            N('fascia_tras_molduras', 'Molduras de la fascia trasera', p=P(126, [7, 8, 10]), a=(0, .32, -2.42)),
            N('alma_tras', 'Alma (refuerzo), absorbedores y soportes', m='u_alma_tras', p=P(126, [11, 15, 16, 12, 17, 18, 19, 20, 21]), a=(0, .52, -2.3), k=[
                N('panel_trasero', 'Soportes del alma (lámina)', p=P(6, [31, 34, 41, 44, 32, 33, 42, 43, 35, 45]), a=(0, .45, -2.2))]),
        ]),
    ] + lado_ext('izq') + lado_ext('der') + [
    ] + bajos()

def bajos():
    """Lo que se ve por debajo: cada cubierta y cada pieza se toca directo (mallas u_*)."""
    out = [
        N('u_labio', 'Cubierta inferior de la defensa delantera (media luna)', m='u_labio', p=P(109, [20]), a=(0, .17, 2.30), k=[
            N('labio_ductos', 'Ductos de aire de la defensa', p=P(109, [18, 19, 22, 23, 24]), a=(0, .3, 2.25)),
            N('labio_intercooler', 'Intercooler y sus tubos', p=P(60), a=(0, .34, 2.15))]),
        N('u_cubrecarter', 'Cubierta inferior del motor (cubre cárter)', m='u_cubrecarter', q=['u_placa_cubre', 'u_tapa_filtro'], p=P(11, [10]), a=(0, .17, 1.70), k=[
            N('carter', 'Cárter y filtro de aceite', p=P(86, [5, 14]) + P(95, [4, 5]), a=(-.15, .3, 1.60)),
            N('carter_trans', 'Cárter de la transmisión', p=P(142, [1, 6, 18]), a=(.27, .3, 1.60)),
            N('estab_del', 'Barra estabilizadora delantera', p=P(25, [4, 5, 6]), a=(0, .22, 1.78)),
            N('cremallera', 'Cremallera de dirección', p=P(27, [12, 5, 6, 7, 13, 8]), a=(0, .28, 1.36)),
            N('soportes_motor', 'Soportes del motor', p=P(5), a=(.1, .3, 1.45)),
            N('compresor_bajo', 'Compresor del aire acondicionado', p=P(1, [2]), a=(-.42, .36, 1.9)),
        ]),
        N('u_placa_cubre', 'Placa delantera de la cubierta del motor', m='u_placa_cubre', p=P(11, [11]), a=(0, .16, 2.01)),
        N('u_tapa_filtro', 'Tapa para el filtro de aceite', m='u_tapa_filtro', p=P(11, [12]), a=(-.22, .16, 1.50)),
        N('u_subchasis_del', 'Subchasis (puente) delantero', m='u_subchasis_del', p=P(12, [1]), a=(0, .2, 1.15)),
        N('u_catalitico', 'Convertidor catalítico y sensores', m='u_catalitico', p=P(84), a=(-.03, .24, 1.12)),
        N('u_deflector_a', 'Deflector de calor del piso A (aluminio)', m='u_deflector_a', p=P(50, [11]), a=(0, .22, .55)),
        N('u_deflector_b', 'Deflector de calor del piso B (aluminio)', m='u_deflector_b', p=P(50, [12]), a=(0, .22, -.23)),
        N('u_escape', 'Tubo de escape', m='u_escape', p=P(50, [1, 7, 8]), a=(0, .19, -.38), k=[
            N('escape_hules', 'Hules de soporte del escape', p=P(50, [2, 3, 4, 5, 6]), a=(0, .22, -.8))]),
        N('u_tanque', 'Tanque de gasolina', m='u_tanque', p=P(54, [1]), a=(.38, .2, -.79), k=[
            N('tanque_prot', 'Protector, bandas y cuello', p=P(55) + P(54, [11, 12, 13, 14]), a=(.38, .18, -.79)),
            N('bomba_gas', 'Bomba de gasolina y medidor', p=P(54, [2, 3, 4, 5, 6, 10, 9]), a=(0, .4, -.79)),
            N('lineas_gas', 'Tubería de gasolina', p=P(53), a=(.4, .22, 0))]),
        N('u_canister', 'Canister (filtro de vapores)', m='u_canister', p=P(43), a=(-.42, .25, -1.10)),
        N('u_subchasis_tras', 'Subchasis (puente) trasero', m='u_subchasis_tras', p=P(12, [2, 3, 4, 5]), a=(0, .22, -1.31)),
        N('u_estab_tras', 'Barra estabilizadora trasera', m='u_estab_tras', p=P(30, [5, 6, 7]), a=(0, .22, -1.57)),
        N('u_refaccion', 'Pozo de la llanta de refacción', m='u_refaccion', p=P(6, [27]), a=(0, .2, -1.87), k=[
            N('refaccion_bajo', 'Llanta de refacción, gato y herramienta', p=P(35, [1, 4]) + P(132), a=(0, .35, -1.87))]),
        N('u_moldura_tras', 'Moldura inferior de la defensa trasera', m='u_moldura_tras', p=P(126, [7]), a=(0, .3, -2.32)),
        N('u_piso', 'Piso y largueros (lámina)', m='u_piso', p=P(6, [21, 22, 24, 26, 48, 49, 54, 29, 30, 39, 40]), a=(0, .22, -1.0), k=[
            N('lineas_freno', 'Líneas de freno', p=P(20, [5, 6, 7, 8, 9]), a=(.35, .2, .4)),
            N('ojales', 'Tapones del piso', p=P(117, chicas=True) + P(118, chicas=True) + P(116, [2, 7]), a=(0, .2, -.2))]),
    ]
    for lado in ('izq', 'der'):
        x = sx(lado); d = lado == 'der'; Ld = L[lado]
        out += [
            N(f'u_piso_del_{lado}', f'Cubierta del piso delantera {Ld}', m=f'u_piso_del_{lado}', p=P(133, [5 if d else 8]), a=(x * .45, .17, .55)),
            N(f'u_piso_med_{lado}', f'Cubierta del piso media {Ld}', m=f'u_piso_med_{lado}', p=P(133, [6 if d else 9]), a=(x * .45, .17, -.23)),
            N(f'u_strake_{lado}', f'Deflector trasero {Ld}', m=f'u_strake_{lado}', p=P(133, [3 if d else 4]), a=(x * .7, .16, -.93)),
            N(f'u_horquilla_{lado}', f'Horquilla delantera {Ld}', m=f'u_horquilla_{lado}', p=P(25, [7 if d else 8, 3, 9, 10]), a=(x * .6, .2, 1.48)),
            N(f'u_flecha_{lado}', f'Flecha (semieje) {Ld}', m=f'u_flecha_{lado}', p=P(21, [1 if d else 2, 13, 3, 4]) + P(24), a=(x * .55, .28, 1.505)),
            N(f'u_brazo_tras_{lado}', f'Brazos de suspensión traseros {Ld}', m=f'u_brazo_tras_{lado}', p=P(30, [8 if d else 9, 10 if d else 11, 14 if d else 15, 12, 3 if d else 4]), a=(x * .56, .2, -1.30)),
            N(f'u_mofle_{lado}', f'Mofle (silenciador) {Ld}', m=f'u_mofle_{lado}', p=P(50, [10 if d else 9]), a=(x * .5, .27, -2.02), k=[
                N(f'u_defl_mofle_{lado}', f'Deflector de calor del mofle {Ld} (aluminio)', m=f'u_defl_mofle_{lado}', p=P(50, [13 if d else 14]), a=(x * .5, .36, -2.02))]),
        ]
    return out

# ---------------- MOTOR ----------------
def motor():
    # Cada parte que se ve al abrir el cofre tiene su figura en el carro (mallas m_*), acomodada como en el Accord 1.5T real.
    return [
        N('m_motor', 'Motor 1.5 Turbo', m='m_motor', p=P(89, [1, 2]), a=(-.12, .78, 1.52), k=[
            N('tapa_punterias', 'Tapa de punterías', p=P(88), a=(-.12, .80, 1.50), k=[
                N('bobinas', 'Bobinas y bujías', p=P(96), a=(-.12, .78, 1.47)),
                N('levas', 'Cadena de distribución y VTC', p=P(81) + P(82), a=(-.36, .6, 1.52)),
                N('valvulas', 'Válvulas y balancines', p=P(102) + P(98), a=(0, .70, 1.52)),
                N('cabeza', 'Cabeza (culata)', p=P(87) + P(93, [1]), a=(-.2, .64, 1.52))]),
            N('admision', 'Múltiple de admisión y cuerpo de aceleración', p=P(94) + P(100), a=(-.1, .62, 1.36), k=[
                N('inyectores', 'Inyectores y bomba de alta presión', p=P(92), a=(-.1, .68, 1.40)),
                N('purga', 'Válvulas de purga y derivación', p=P(97) + P(37) + P(80), a=(.08, .66, 1.38))]),
            N('bloque', 'Bloque, cárter y cigüeñal', p=P(86) + P(85, [8, 14, 6, 1, 2]), a=(-.12, .46, 1.60), k=[
                N('metales', 'Metales, pistones y bielas', p=P(85), a=(-.12, .44, 1.56)),
                N('bomba_aceite', 'Bomba y filtro de aceite', p=P(95), a=(-.3, .38, 1.62))]),
            N('bomba_agua', 'Bomba de agua y termostato', p=P(104), a=(-.36, .58, 1.70)),
            N('m_alternador', 'Alternador', p=P(77, [1]), a=(-.38, .52, 1.66), k=[
                N('alternador_partes', 'Polea, portacarbones y baleros', p=P(77, no='^Alternador'), a=(-.38, .5, 1.66)),
                N('banda', 'Banda y tensor', p=P(78) + P(79), a=(-.40, .46, 1.56))]),
            N('m_marcha', 'Marcha (motor de arranque)', p=P(99, [1]), a=(.10, .42, 1.70), k=[
                N('marcha_partes', 'Armadura y portacarbones', p=P(99, [4, 5]), a=(.10, .40, 1.70))]),
            N('arnes_motor', 'Arnés del motor', p=P(90) + P(91), a=(.05, .76, 1.34)),
            N('m_calefaccion', 'Mangueras de calefacción', p=P(74), a=(0, .70, 1.22)),
        ]),
        N('m_ducto', 'Ducto de aire (del filtro al turbo)', m='m_ducto', p=P(38, no='carcasa|cubierta del filtro|elemento'), a=(-.05, .72, 1.85), k=[
            N('resonador', 'Resonador y toma de aire', p=P(67), a=(-.07, .64, 1.94))]),
        N('m_filtro', 'Caja del filtro de aire', m='m_filtro', p=P(38, [1, 2, 10]), a=(.52, .78, 1.88)),
        N('m_turbo', 'Turbocompresor', m='m_turbo', p=P(101, [17]), a=(-.2, .56, 2.0), k=[
            N('turbo_partes', 'Tubos, cubierta y sensores del turbo', p=P(101, no='^Turbocompresor$'), a=(-.2, .58, 1.98)),
            N('mangueras_turbo', 'Mangueras de agua del turbo', p=P(103), a=(-.35, .55, 1.95)),
            N('intercooler', 'Intercooler y sus tubos', p=P(60), a=(0, .36, 2.16))]),
        N('m_trans', 'Transmisión CVT', m='m_trans', p=P(89, [3]), a=(.27, .55, 1.56), k=[
            N('convertidor', 'Convertidor de par y carcasa', p=P(83) + P(141), a=(.18, .5, 1.56)),
            N('cuerpo_valvulas', 'Cuerpo de válvulas y cárter', p=P(143) + P(142), a=(.27, .40, 1.56)),
            N('trans_interna', 'Engranes, embrague y diferencial', p=P(136) + P(137) + P(138) + P(140), a=(.34, .48, 1.6)),
            N('trans_tapas', 'Tapas, sensores y calentador', p=P(139) + P(134) + P(135) + P(93, [2]), a=(.42, .5, 1.5)),
            N('tcm', 'Módulo y arnés de la transmisión', p=P(73), a=(.4, .62, 1.62))]),
        N('m_bateria', 'Batería', m='m_bateria', p=P(42, [1]), a=(.45, .82, 1.42), k=[
            N('bateria_base', 'Caja, placa y sensor de batería', p=P(42, [2, 4, 5, 11, 15]) + P(7, [40, 37]), a=(.45, .66, 1.42)),
            N('cables_bateria', 'Cables de batería y de marcha', p=P(42, [7, 8, 9, 12]) + P(76, si='tierra'), a=(.3, .76, 1.5))]),
        N('m_fusibles', 'Caja de fusibles y relevadores', m='m_fusibles', p=P(47, si='caja de relevadores|módulo|cubierta de la caja', no='claxon') + P(76, [19, 20]), a=(.66, .80, 1.53), k=[
            N('pcm', 'Computadora del motor (PCM)', p=P(47, si='PCM|control del motor|tren motriz'), a=(.62, .66, 1.7)),
            N('relevadores', 'Relevadores y fusibles', p=P(47, si='relevador|fusible|extractor', chicas=True) + P(76, si='fusible', chicas=True), a=(.66, .76, 1.5)),
            N('arnes_cofre', 'Arnés del compartimento del motor', p=P(76, si='compartimento del motor|extremo delantero|defensa delantera'), a=(.5, .7, 1.3))]),
        N('m_frenos', 'Depósito de frenos y servofreno', m='m_frenos', p=P(22, [18, 15, 14]), a=(.25, .82, 1.22), k=[
            N('frenos_partes', 'Tapón, manguera y soportes', p=P(22, [4, 6, 7, 8, 9, 16]), a=(.25, .78, 1.22))]),
        N('m_abs', 'Modulador ABS / VSA', m='m_abs', p=P(36), a=(-.6, .7, 1.36)),
        N('m_ac', 'Tubos del aire acondicionado', m='m_ac', p=P(0), a=(-.45, .72, 1.5), k=[
            N('m_compresor', 'Compresor del aire acondicionado', p=P(1, [2]), a=(-.42, .40, 1.9), k=[
                N('compresor_partes', 'Embrague, estator y válvula', p=P(1, [1, 7, 9]), a=(-.42, .38, 1.9))]),
            N('condensador', 'Condensador', p=P(2), a=(0, .5, 2.2))]),
        N('m_anticongelante', 'Depósito de anticongelante', m='m_anticongelante', p=P(66, [1, 2]), a=(-.58, .76, 1.61), k=[
            N('anticong_partes', 'Mangueras y soporte', p=P(66, [3, 4, 5, 6, 7]), a=(-.5, .66, 1.7))]),
        N('m_lava', 'Depósito del lavaparabrisas', m='m_lava', p=P(75, [18, 2, 10, 1]), a=(-.64, .74, 2.02)),
        N('m_radiador', 'Radiador, ventiladores y cubierta', m='m_radiador', p=P(65, [1, 3, 5, 6, 10, 11, 12]), a=(0, .72, 2.16), k=[
            N('radiador_partes', 'Tapón, sensor y mangueras', p=P(65, [2, 7, 9, 13, 16]) + P(66, [9, 11]), a=(-.27, .7, 2.1)),
            N('condensador2', 'Condensador del aire acondicionado', ref='condensador', a=(0, .5, 2.2))]),
        N('m_chapa', 'Chapa del cofre', m='m_chapa', ref='cofre_chapa'),
        N('m_soporte', 'Soportes del motor', m='m_soporte', ref='soportes_motor'),
        N('m_torreta_izq', 'Torreta izquierda (base del amortiguador)', m='m_torreta_izq', p=P(26, [5, 8, 14]) + P(7, [18, 5]), a=(.575, .86, 1.245)),
        N('m_torreta_der', 'Torreta derecha (base del amortiguador)', m='m_torreta_der', p=P(26, [5, 8, 14]) + P(7, [14, 3]), a=(-.575, .86, 1.245)),
    ]

# ---------------- INTERIOR ----------------
def interior():
    return [
        N('i_tablero', 'Tablero', m='i_tablero', p=P(120, [3]), a=(0, .95, .75), k=[
            N('tablero_molduras', 'Molduras y paneles (lado del conductor)', p=P(121, [5, 6, 7, 8, 9, 10, 15, 16, 14, 11, 13]), a=(.4, .9, .7)),
            N('tablero_molduras_p', 'Molduras y paneles (lado del pasajero)', p=P(122, [3, 4, 5, 6, 7, 2]), a=(-.4, .9, .7)),
            N('guantera', 'Guantera', m='i_guantera', p=P(122, [8, 1, 9, 10]), a=(-.4, .72, .62)),
            N('usb', 'Puertos USB, toma de corriente y luz ambiental', p=P(121, [1, 2, 3, 4]) + P(61, [9]), a=(0, .7, .55)),
            N('bolsa_pasajero', 'Bolsas de aire (pasajero y rodillas)', p=P(120, [10, 11, 12]) + P(70, [3, 4]), a=(-.4, .95, .7)),
            N('detras_tablero', 'Detrás del tablero', a=(0, .8, .9), k=[
                N('viga', 'Viga del tablero (soporte)', p=P(120, [1, 2]), a=(0, .82, .9)),
                N('calefactor', 'Calefactor, evaporador y motores', p=P(59), a=(0, .7, .95)),
                N('soplador', 'Soplador y filtro de cabina', p=P(58), a=(-.45, .65, .9)),
                N('ductos', 'Ductos de aire', p=P(106), a=(0, .5, .3)),
                N('bcm', 'Caja de fusibles interior y módulos (BCM)', p=P(46), a=(.6, .6, .9)),
                N('llave', 'Módulos de la llave inteligente', p=P(68) + P(62), a=(.2, .6, .8)),
                N('arnes_tablero', 'Arnés del tablero', p=P(76, si='tablero|piso|USB|interior'), a=(-.2, .7, .9)),
                N('aislante_tablero', 'Aislantes del tablero', p=P(108, [1, 2]), a=(0, .6, 1.05)),
                N('mamparo', 'Mamparo (lámina)', p=P(7, [33, 35, 36, 38, 39, 43, 7]), a=(0, .7, 1.1))]),
        ]),
        N('i_volante', 'Volante', m='i_volante', p=P(34, [6]), a=(.37, .93, .42), k=[
            N('bolsa_volante', 'Bolsa de aire del volante', p=P(34, [4]), a=(.37, .93, .44)),
            N('controles_volante', 'Controles y paletas del volante', p=P(34, [1, 3, 14, 15]), a=(.37, .9, .42)),
            N('molduras_volante', 'Molduras y cubiertas del volante', p=P(34, [8, 9, 10, 12]), a=(.37, .88, .44)),
            N('columna', 'Columna de dirección y palancas', p=P(33, [1, 2]) + P(45) + P(121, [17, 18]), a=(.37, .82, .6), k=[
                N('resorte_reloj', 'Resorte reloj', p=P(70, [1]) + P(34, [5]), a=(.37, .86, .5))]),
        ]),
        N('i_cluster', 'Tablero de instrumentos (medidor)', m='i_cluster', p=P(63, [1]), a=(.37, 1.0, .68), k=[
            N('cluster_mica', 'Mica y visera', p=P(63, [2, 3]) + P(121, [5]), a=(.37, 1.02, .66))]),
        N('i_pantalla', 'Pantalla y estéreo', m='i_pantalla', p=P(44, [1]) + P(40, [2]), a=(0, 1.02, .6), k=[
            N('pantalla_partes', 'Soportes, carcasa y perilla', p=P(44, [2, 3, 5, 6]) + P(40, [3, 4]), a=(0, 1.0, .64)),
            N('interruptores', 'Botones (encendido, VSA, freno de mano)', p=P(71), a=(.2, .8, .5))]),
        N('i_consola', 'Consola central', m='i_consola', p=P(105, [30, 11, 29]), a=(0, .6, .05), k=[
            N('consola_paneles', 'Paneles y molduras de la consola', p=P(105, [10, 12, 13, 14, 22, 24, 27, 19]), a=(0, .6, .1)),
            N('consola_partes', 'Charola, descansabrazos y tomas', p=P(105, [21, 23, 28, 17, 20, 7, 8, 26, 1, 2]), a=(0, .62, -.1)),
            N('srs', 'Unidad SRS y Gateway', p=P(70, [3]) + P(46, [8, 9]), a=(0, .4, .2))]),
        N('ventilas', 'Salidas de aire (ventilas)', m='i_ventilas', p=P(121, [19]) + P(122, [11, 12]) + P(120, [4, 8, 9, 6, 7]), a=(0, .92, .60)),
        N('clima', 'Control del clima', m='i_clima', p=P(41), a=(0, .82, .57)),
        N('palanca', 'Palanca de cambios', m='i_palanca', p=P(32), a=(.05, .72, .3)),
        N('i_portavasos', 'Portavasos', m='i_portavasos', p=P(105, [9]), a=(-.068, .63, .28)),
        N('i_tapetes', 'Tapetes', m='i_tapetes', p=P(108, [6]), a=(.4, .32, .38), k=[
            N('sujetadores_tapete', 'Sujetadores del tapete', p=P(108, [11, 12, 13, 14], chicas=True), a=(.37, .3, .3))]),
        N('i_repisa', 'Repisa trasera', m='i_repisa', ref='repisa'),
        N('i_asiento_izq', 'Asiento del conductor', m='i_asiento_izq', p=P(112, [7, 9, 3]), a=(.37, .6, -.05), k=[
            N('asiento_izq_partes', 'Cubiertas, guías y cabecera', p=P(112, no='forro|cabecera delantera'), a=(.37, .5, -.05)),
            N('asiento_izq_estructura', 'Estructura, motores e interruptores', p=P(114), a=(.37, .4, -.05)),
            N('cinturon_izq', 'Cinturón de seguridad', p=P(131, [3, 4, 19, 17, 18]), a=(.6, .8, -.2))]),
        N('i_asiento_der', 'Asiento del pasajero', m='i_asiento_der', p=P(113, [4, 6, 9]), a=(-.37, .6, -.05), k=[
            N('asiento_der_partes', 'Cubiertas, guías y perilla', p=P(113, no='forro|cabecera delantera'), a=(-.37, .5, -.05)),
            N('asiento_der_estructura', 'Estructura y arnés', p=P(115), a=(-.37, .4, -.05)),
            N('cinturon_der', 'Cinturón de seguridad', p=P(131, [1, 2, 11]), a=(-.6, .8, -.2))]),
        N('i_asiento_tras', 'Asiento trasero', m='i_asiento_tras', p=P(128, [9, 3, 27]), a=(0, .6, -.95), k=[
            N('asiento_tras_partes', 'Cabeceras, descansabrazos y costados', p=P(128, [13, 14, 15, 16, 17, 19, 32, 36, 7]), a=(0, .8, -1.05)),
            N('asiento_tras_estructura', 'Estructura, seguros y cables', p=P(128, [5, 29, 21, 22, 33, 34, 23, 35, 24, 26]), a=(0, .5, -1.1)),
            N('cinturones_tras', 'Cinturones traseros', p=P(131, [5, 6, 7, 8, 9]), a=(.5, .8, -1.1)),
            N('aislante_asiento', 'Aislante del asiento trasero', p=P(108, [3]), a=(0, .35, -.9))]),
        N('i_alfombra', 'Alfombra', m='i_piso', p=P(108, [4, 5]), a=(0, .3, -.3), k=[
            N('pedales', 'Pedales', m='i_pedales', p=P(28), a=(.37, .4, .72)),
            N('arnes_piso', 'Arnés del piso', p=P(76, si='piso|trasero'), a=(0, .28, -.4))]),
        N('i_pilares', 'Molduras de pilares y postes', m=['i_pilar_izq', 'i_pilar_der'], p=P(125, [8, 15, 10, 17, 12, 18, 13, 19]), a=(.72, 1.0, -.15), k=[
            N('pilares_tapas', 'Tapas y vestiduras laterales', p=P(125, [6, 7, 9, 11, 14, 16, 20, 1]), a=(.72, .5, .6))]),
        N('i_tapiceria_del_izq', 'Tapicería puerta delantera izquierda', m='i_tapiceria_del_izq', ref='tapiceria_del_izq'),
        N('i_tapiceria_del_der', 'Tapicería puerta delantera derecha', m='i_tapiceria_del_der', ref='tapiceria_del_der'),
        N('i_tapiceria_tras_izq', 'Tapicería puerta trasera izquierda', m='i_tapiceria_tras_izq', ref='tapiceria_tras_izq'),
        N('i_tapiceria_tras_der', 'Tapicería puerta trasera derecha', m='i_tapiceria_tras_der', ref='tapiceria_tras_der'),
    ]

def main():
    ext = exterior(); mot = motor(); inte = interior()
    for n in inte:
        if n.get('ref'): n['_keep'] = 1
    # lo que no quedó en ningún lado: un grupo "más piezas" por zona, para que nada registrado quede fuera
    ZONA = {'ext': [4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 23, 24, 25, 26, 27, 29, 30, 31, 35, 39, 43, 50, 51, 52, 53, 54, 55, 56, 57, 64, 72, 75, 107, 109, 111, 116, 117, 118, 123, 124, 126, 133],
            'mot': [0, 1, 2, 3, 5, 22, 36, 37, 38, 42, 47, 48, 49, 60, 65, 66, 67, 73, 74, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143],
            'int': [28, 32, 33, 34, 40, 41, 44, 45, 46, 58, 59, 61, 62, 63, 68, 69, 70, 71, 105, 106, 108, 110, 112, 113, 114, 115, 120, 121, 122, 125, 127, 128, 129, 130, 131, 132]}
    stats = {}
    for zid, tree, a in (('ext', ext, (0, .3, 0)), ('mot', mot, (0, .5, 1.5)), ('int', inte, (0, .5, 0))):
        kids = []
        for s in ZONA[zid]:
            rest = [k for k in P(s, chicas=True) if k not in USED]
            if rest:
                kids.append({'id': f'mas_{s}', 'l': SECS[s]['es'], 'p': rest, 's': s}); USED.update(rest)
        if kids: tree.append({'id': 'mas_' + zid, 'l': 'Más piezas (por diagrama)', 'k': kids, 'a': list(a), 'mas': 1})
        stats[zid] = sum(len(k['p']) for k in kids)
    allk = {key(p) for p in PARTS}
    out = {'v': 1, 'modos': [{'id': 'ext', 'l': 'Exterior', 'k': ext}, {'id': 'mot', 'l': 'Motor', 'k': mot}, {'id': 'int', 'l': 'Interior', 'k': inte}]}
    os.makedirs('x3d', exist_ok=True)
    json.dump(out, open('x3d/capas.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    def count(ns):
        c = 0; d = 0
        for n in ns:
            c += 1
            if n.get('k'):
                cc, dd = count(n['k']); c += cc; d = max(d, dd)
        return c, d + 1
    print('piezas del catálogo:', len(allk), '· en el mapa:', len(USED & allk), '· sin lugar:', len(allk - USED), '· en "más piezas":', stats)
    for m in out['modos']: print(m['l'], 'nodos y niveles:', count(m['k']))
    print('KB', os.path.getsize('x3d/capas.json') // 1024)

if __name__ == '__main__':
    main()
