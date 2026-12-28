// Explorar el Accord en 3D — Rey del Norte Autopartes
// Carro: "2018 Honda Accord" por roflowhale (sketchfab.com/roflowhale), licencia CC BY 4.0, cortado en piezas.
// Se arma con:  npm run build3d   (deja x3d/explorar3d.js)
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import CSS from './estilo.css';

const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const COLORES = [['NH883P', 'Blanco platino', '#f4f3ee'], ['R94', 'Rojo San Marino', '#a3141c'], ['NH731P', 'Negro cristal', '#16171a'], ['NH830M', 'Plata lunar', '#b9bcc0'], ['NH797M', 'Gris acero', '#5b6166'], ['B575P', 'Azul noche', '#1c2a4d']];
const OCULTO = {
  ext: n => /^(i_|m_|x_bahia)/.test(n),
  mot: n => /^(i_|casco_motor)/.test(n),
  int: n => /^(m_|x_bahia|techo$|parabrisas(__\d+)?$|medallon(__\d+)?$|vidrio_|aleta_|poste_|postec_|cintura_|marco_|casco_cabina|antena$|cubretablero$)/.test(n)
};
const VISTA = { ext: [0.62, 1.2, 6.4, 0, 0.62, 0], mot: [0.32, 0.72, 3.3, 0, 0.66, 1.62], int: [2.8, 0.6, 4.7, 0, 0.72, 0.0] };  // azimut, polar, distancia, objetivo
const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;

export async function mount(root, api) {
  if (!document.getElementById('x3-css')) { const s = document.createElement('style'); s.id = 'x3-css'; s.textContent = CSS; document.head.appendChild(s); }
  root.innerHTML = `<div class="x3">
    <div class="x3-modos" role="tablist"><button data-modo="ext" role="tab">Exterior</button><button data-modo="mot" role="tab">Motor</button><button data-modo="int" role="tab">Interior</button></div>
    <div class="x3-escena"><canvas aria-label="Honda Accord 2018 en 3D. Gíralo y toca una pieza."></canvas>
      <div class="x3-migas"></div><div class="x3-globos"></div>
      <div class="x3-colores" aria-label="Color del carro"></div><button class="x3-nombres" data-nombres hidden>Ver nombres</button><button class="x3-abajo" data-abajo>Ver por debajo</button>
      <div class="x3-ayuda">Gira el carro con el dedo · toca una pieza</div>
      <div class="x3-carga"><div class="x3-barra"><i></i></div><span>Cargando el Accord…</span></div></div>
    <div class="x3-hoja" aria-live="polite"></div>
    <div class="x3-credito">Modelo 3D: “2018 Honda Accord” por <a href="https://sketchfab.com/roflowhale" target="_blank" rel="noopener">roflowhale</a>, licencia <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>, adaptado.</div></div>`;
  const $ = s => root.querySelector(s);
  const canvas = $('canvas'), escena = $('.x3-escena'), hoja = $('.x3-hoja'), globos = $('.x3-globos'), migas = $('.x3-migas'), carga = $('.x3-carga');
  const base = api.base || './x3d/';
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' }); }
  catch (e) { carga.innerHTML = '<span>Tu teléfono no pudo abrir el carro en 3D. <a href="#inicio">Busca tu pieza en el catálogo</a>.</span>'; return { destroy() { }, refresh() { } }; }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
  const scene = new THREE.Scene();
  // luz de estudio: cielo claro arriba, horizonte suave y dos lámparas largas a los lados (dan el brillo corrido en la lámina)
  { const c = document.createElement('canvas'); c.width = 1024; c.height = 512; const g = c.getContext('2d');
    const gr = g.createLinearGradient(0, 0, 0, 512); gr.addColorStop(0, '#ffffff'); gr.addColorStop(.15, '#ffffff'); gr.addColorStop(.21, '#7b8085'); gr.addColorStop(.45, '#565a5e'); gr.addColorStop(.5, '#a9abad'); gr.addColorStop(.55, '#403e3b'); gr.addColorStop(1, '#201f1e');
    g.fillStyle = gr; g.fillRect(0, 0, 1024, 512); g.filter = 'blur(14px)'; g.fillStyle = '#ffffff';
    for (const x of [90, 600]) g.fillRect(x, 150, 330, 54);
    g.filter = 'none';
    const t = new THREE.CanvasTexture(c); t.mapping = THREE.EquirectangularReflectionMapping; t.colorSpace = THREE.SRGBColorSpace;
    const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromEquirectangular(t).texture; pm.dispose(); t.dispose(); scene.environmentIntensity = 1.6 }
  { const d = new THREE.DirectionalLight(0xffffff, 1.5); d.position.set(3, 6, 4); scene.add(d) }
  renderer.localClippingEnabled = true; const CORTE = [new THREE.Plane(new THREE.Vector3(0, -1, 0), 0.985)];   // en Interior el carro se corta parejo a la altura de las ventanas
  scene.add(new THREE.HemisphereLight(0x000000, 0xffffff, 0.9));   // luz desde el piso: alumbra lo de abajo del carro
  { const d = new THREE.DirectionalLight(0xffffff, 1.3); d.position.set(-1.5, -6, 2); scene.add(d) }   // y una luz directa desde abajo para que los bajos se vean con relieve
  const cam = new THREE.PerspectiveCamera(32, 1, 0.05, 60);
  const ctl = new OrbitControls(cam, canvas);
  ctl.enablePan = false; ctl.enableDamping = true; ctl.dampingFactor = 0.09; ctl.rotateSpeed = 0.75; ctl.zoomSpeed = 0.8;
  ctl.minDistance = 1.1; ctl.maxDistance = 11; ctl.minPolarAngle = 0.04; ctl.maxPolarAngle = 2.95;
  let sucio = true; const pinta = () => { sucio = true };
  ctl.addEventListener('change', pinta); ctl.addEventListener('end', () => { const ba = root.querySelector('.x3-abajo'); if (ba) ba.textContent = deAbajo() ? 'Ver por arriba' : 'Ver por debajo' });
  // sombra de contacto en el piso
  { const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); const gr = g.createRadialGradient(128, 128, 20, 128, 128, 128);
    gr.addColorStop(0, 'rgba(0,0,0,.55)'); gr.addColorStop(.6, 'rgba(0,0,0,.28)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 256);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(3.3, 6.6), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false }));
    m.rotation.x = -Math.PI / 2; m.position.y = 0.002; m.name = 'x_sombra'; scene.add(m); }

  // ---------- datos ----------
  const [capas, gltf] = await Promise.all([
    fetch(base + 'capas.json?v=' + (api.ver || '')).then(r => r.json()),
    new Promise((ok, no) => { const L = new GLTFLoader(); L.setMeshoptDecoder(MeshoptDecoder); L.load(base + 'accord.glb?v=' + (api.ver || ''), ok, e => { if (e.total) $('.x3-barra i').style.width = Math.round(e.loaded / e.total * 100) + '%' }, no) })
  ]).catch(e => { console.error(e); carga.innerHTML = '<span>No se pudo cargar el carro. Revisa tu internet y vuelve a entrar.</span>'; throw e });
  const M = {};   // mallas por nombre
  // textura del carro (pintada sobre el escaneo) + máscara de "esto es pintura": el color se cambia punto por punto, así las orillas salen limpias
  const TL = new THREE.TextureLoader(); const prepTex = (t, srgb) => { t.flipY = false; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); return t };
  const [tex, mask] = await Promise.all([TL.loadAsync(base + 'tex2k.webp?v=' + (api.ver || '')), TL.loadAsync(base + 'mask.png?v=' + (api.ver || ''))]);
  prepTex(tex, true); prepTex(mask, false);
  const paint = new THREE.Color(COLORES[0][2]); const UNI = { uMask: { value: mask }, uPaint: { value: paint } };
  // la pintura del escaneo trae brillos y sombras pintados: se aclaran en la carrocería (la luz ya la pone el visor) y el color se aplica punto por punto.
  // en los vidrios, lo oscuro se deja de un solo tono (vidrio limpio) y solo el marco conserva su dibujo.
  const conMascara = (m, vidrio) => { m.onBeforeCompile = sh => { sh.uniforms.uMask = UNI.uMask; sh.uniforms.uPaint = UNI.uPaint;
      sh.fragmentShader = 'uniform sampler2D uMask;\nuniform vec3 uPaint;\n' + sh.fragmentShader.replace('#include <map_fragment>', '#ifdef USE_MAP\n vec4 sampledDiffuseColor = texture2D( map, vMapUv );\n float pm = texture2D( uMask, vMapUv ).r;\n' +
        (vidrio ? ' float lum = dot( sampledDiffuseColor.rgb, vec3( 0.3, 0.6, 0.1 ) );\n float marco = smoothstep( 0.60, 0.85, lum );\n sampledDiffuseColor.rgb = mix( vec3( 0.035, 0.04, 0.045 ), mix( sampledDiffuseColor.rgb, vec3( 1.0 ), 0.6 ) * uPaint, marco );\n'
                : ' sampledDiffuseColor.rgb = mix( sampledDiffuseColor.rgb, mix( sampledDiffuseColor.rgb, vec3( 1.0 ), 0.93 ) * uPaint, pm );\n') + ' diffuseColor *= sampledDiffuseColor;\n#endif') };
    m.customProgramCacheKey = () => vidrio ? 'x3vidrio' : 'x3mascara'; return m };
  gltf.scene.traverse(o => {
    if (!o.isMesh) return; const src = o.material; let m;
    if (src.name === 'paint') m = conMascara(new THREE.MeshPhysicalMaterial({ map: tex, metalness: 0.35, roughness: 0.38, clearcoat: 1, clearcoatRoughness: 0.09 }));
    else if (src.name === 'glass') m = conMascara(new THREE.MeshPhysicalMaterial({ map: tex, metalness: 0.2, roughness: 0.08, envMapIntensity: 0.16 }), true);
    else if (src.name === 'trim') m = conMascara(new THREE.MeshStandardMaterial({ map: tex, metalness: 0.3, roughness: 0.4 }));
    else if (src.name === 'vidrioliso') m = new THREE.MeshPhysicalMaterial({ color: 0x12161a, metalness: 0.0, roughness: 0.16, reflectivity: 1, ior: 2.0, envMapIntensity: 0.6, side: THREE.DoubleSide });   // vidrio polarizado limpio
    else if (src.name === 'piano') m = new THREE.MeshPhysicalMaterial({ color: 0x0b0b0d, metalness: 0.55, roughness: 0.1, clearcoat: 1, clearcoatRoughness: 0.03, side: THREE.DoubleSide });   // negro piano: muy brillante, para que los postes se distingan del vidrio
    else { m = src.clone(); if (src.name === 'x_body') m.color.copy(paint) }
    if (o.name === 'cofre') m.side = THREE.DoubleSide;
    if (/^(vidrio_(del|tras)|aleta)_(izq|der)$|^(parabrisas|medallon|placa_tras|placa_del)$/.test(o.name)) { m.colorWrite = false; m.depthWrite = false }   // el vidrio manchado del escaneo no se dibuja: encima va su cara limpia (la pieza se sigue pudiendo tocar)
    if (src.name === 'dark') { m.color.setRGB(0.048, 0.05, 0.055); m.roughness = 0.7 }   // la estructura de adentro: gris muy oscuro con algo de relieve, no un negro plano
    m.userData.tipo = src.name; m.userData.color0 = m.color.clone(); o.material = m; M[o.name] = o;
  });
  // en equipos con memoria suficiente se cambia a la textura grande (más nítida de cerca)
  // la textura grande solo en equipos con memoria de sobra; en teléfonos que no dicen su memoria (iPhone) se queda la normal para no tumbar el navegador
  if ((navigator.deviceMemory >= 4 || (navigator.deviceMemory === undefined && matchMedia('(min-width:900px) and (hover:hover)').matches)) && renderer.capabilities.maxTextureSize >= 8192)
    TL.loadAsync(base + 'tex4k.webp?v=' + (api.ver || '')).then(t4 => { prepTex(t4, true); for (const n in M) { const m = M[n].material; if (m.map === tex) m.map = t4 } tex.dispose(); pinta() }).catch(() => { });
  scene.add(gltf.scene); gltf.scene.updateMatrixWorld(true);
  const SUB = {}; for (const n in M) { const b_ = n.split('__')[0]; (SUB[b_] = SUB[b_] || []).push(n) }
  const subs = lista => (lista || []).flatMap(n => SUB[n] || []);   // una pieza puede traer varias mallas (nombre__2, __3…)
  // cada malla trae su propia escala (por la compresión): se mete en un grupo "limpio" y lo que se mueve u oculta es el grupo (o.userData.g)
  for (const n in M) { const o = M[n]; const g = new THREE.Group(); g.name = 'g_' + n; o.parent.add(g); g.attach(o); o.userData.g = g; o.userData.centro = new THREE.Box3().setFromObject(o).getCenter(new THREE.Vector3()) }

  // ---------- mapa de capas ----------
  const porId = {}; const MODO = {};
  const anda = (n, padre, modo) => { n.padre = padre; n.modo = modo; porId[n.id] = porId[n.id] || n; (n.k || []).forEach(c => anda(c, n, modo)) };
  capas.modos.forEach(md => { MODO[md.id] = md; md.k.forEach(n => anda(n, null, md.id)) });
  const real = n => n && n.ref && porId[n.ref] ? Object.assign({}, porId[n.ref], { id: n.id, m: n.m || porId[n.ref].m, padre: n.padre, modo: n.modo, l: n.l, a: n.a || porId[n.ref].a }) : n;
  const piezas = n => (n.p || []).map(k => api.byK(k) || api.byK('G:' + k)).filter(Boolean);
  const vivo = n => !!(n.ir || piezas(n).length || (n.k || []).some(vivo));
  const hijos = n => (n ? (n.k || []) : MODO[st.modo].k).map(real).filter(vivo);
  const disp = n => piezas(n).some(it => it.ex === 'av');
  const dispDentro = n => disp(n) || (n.k || []).some(c => dispDentro(real(c)));

  // ---------- estado ----------
  const st = { modo: 'ext', ruta: [], sel: null, paso: 'elige', pieza: null, nombres: false };
  const nivel = () => st.ruta[st.ruta.length - 1] || null;
  const fuera = n => subs((n.m || []).concat(n.q || []));   // mallas que se quitan al ver detrás de n
  const quitadas = new Set();          // mallas apartadas (las piezas que ya "quitamos" para ver detrás)
  const anims = [];
  function anima(ms, paso, fin, llave) { if (llave) for (let i = anims.length - 1; i >= 0; i--) if (anims[i].llave === llave) { const a = anims.splice(i, 1)[0]; if (llave !== 'cam' && llave !== 'cofre') { a.paso(1); a.fin && a.fin() } } anims.push({ t0: performance.now(), ms, paso, fin, llave }); pinta() }
  function visibles() {
    const oc = OCULTO[st.modo];
    for (const n in M) { const o = M[n]; const m = o.material; const cortar = st.modo === 'int' && (m.userData.tipo === 'paint' || m.userData.tipo === 'trim' || m.userData.tipo === 'glass' || /^casco/.test(n) || /__2\d$/.test(n)) && !/^(espejo|rueda|tolva)/.test(n);
      if ((m.clippingPlanes === CORTE) !== cortar) { m.clippingPlanes = cortar ? CORTE : null; m.needsUpdate = true }
      if (o.userData.anim) continue; o.userData.g.visible = !oc(n) && !quitadas.has(n) }
  }
  function aparta(nombres, fuera) {
    nombres.forEach(nm => { const o = M[nm]; if (!o) return;
      if (fuera) quitadas.add(nm); else quitadas.delete(nm);
      const g = o.userData.g; if (OCULTO[st.modo](nm)) { g.visible = false; return }
      const c = o.userData.centro; const dir = new THREE.Vector3(c.x, Math.max(0, c.y - 0.75) * 0.9, c.z * 0.55);
      if (dir.lengthSq() < 0.02) dir.set(0, 1, 0); dir.normalize().multiplyScalar(0.55);
      const m = o.material; m.transparent = true; o.userData.anim = true; g.visible = true;
      anima(420, t => { const e = ease(fuera ? t : 1 - t); g.position.copy(dir).multiplyScalar(e); m.opacity = 1 - e },
        () => { o.userData.anim = false; g.visible = !fuera && !OCULTO[st.modo](nm); g.position.set(0, 0, 0); m.opacity = 1; m.transparent = false; pinta() }, 'p_' + nm) })
  }
  // cofre: se abre sobre su bisagra
  let cofreAbierto = 0;
  function cofre(abre) {
    if (!M.cofre) return; const o = M.cofre.userData.g; const a0 = cofreAbierto, a1 = abre ? 1 : 0; if (a0 === a1) return;
    const piv = new THREE.Vector3(0, 0.955, 1.10);
    anima(650, t => { const a = (a0 + (a1 - a0) * ease(t)) * -1.02; o.quaternion.setFromAxisAngle(new THREE.Vector3(1, 0, 0), a); o.position.copy(piv).sub(piv.clone().applyQuaternion(o.quaternion)); cofreAbierto = a0 + (a1 - a0) * t }, () => { cofreAbierto = a1 }, 'cofre')
  }
  // cámara
  function vuela(az, pol, dist, tx, ty, tz, ms = 700) {
    const sp = new THREE.Spherical().setFromVector3(cam.position.clone().sub(ctl.target)); const t0 = ctl.target.clone();
    let d = az - sp.theta; d = Math.atan2(Math.sin(d), Math.cos(d));
    anima(ms, t => { const e = ease(t); const s = new THREE.Spherical(sp.radius + (dist - sp.radius) * e, sp.phi + (pol - sp.phi) * e, sp.theta + d * e);
      ctl.target.set(t0.x + (tx - t0.x) * e, t0.y + (ty - t0.y) * e, t0.z + (tz - t0.z) * e); cam.position.setFromSpherical(s).add(ctl.target); cam.lookAt(ctl.target) }, () => ctl.update(), 'cam')
  }
  const ancla = n => { if (n.a) return new THREE.Vector3(...n.a); const o = subs(n.m).map(x => M[x]).find(Boolean); return o ? o.userData.centro.clone() : new THREE.Vector3(0, .6, 0) };
  function enfoca(n, cerca) {
    if (n.mas || (n.padre && n.padre.mas)) return;
    const a = ancla(n); const sp = new THREE.Spherical().setFromVector3(cam.position.clone().sub(ctl.target));
    let az = sp.theta, pol = sp.phi;
    if (st.modo === 'ext') {
      if (Math.abs(a.x) > 0.45 || Math.abs(a.z) > 1.7) { const want = Math.atan2(a.x * 1.6, a.z); let d = want - az; d = Math.atan2(Math.sin(d), Math.cos(d)); if (Math.abs(d) > 0.75) az = want - Math.sign(d) * 0.45 }
      pol = a.y > 1.15 || (Math.abs(a.x) < .45 && Math.abs(a.z) < 1.7 && a.y > .8) ? 0.7 : (a.y < 0.31 && Math.abs(a.x) < 0.78) ? 2.7 : Math.min(Math.max(pol, 1.0), 1.35);
    }
    const dist = st.modo === 'ext' ? (cerca ? 2.6 : 4.3) : (cerca ? 1.9 : 3.0);
    vuela(az, pol, dist, a.x * 0.8, Math.max(0.25, a.y * 0.9), a.z * 0.9);
  }

  // ---------- resaltado ----------
  let resaltadas = [];
  const TINTE = new THREE.Color(0.62, 1.0, 0.30);
  function resalta(n) {
    resaltadas.forEach(o => { const m = o.material; if (m.emissive) m.emissive.setHex(0); m.color.copy(m.userData.color0) }); resaltadas = [];
    if (n) subs(n.m).forEach(nm => { const o = M[nm]; if (!o) return; const m = o.material;
      m.color.copy(m.userData.color0).multiply(TINTE); if (m.emissive) { m.emissive.setHex(0x2c4a00); m.emissiveIntensity = 0.5 } resaltadas.push(o) });
    pinta();
  }

  // ---------- imágenes ----------
  const miniDe = it => it.f ? api.thumb(it.f).then(u => u || dibujoDe(it)) : dibujoDe(it);
  const dibujoDe = it => it.s == null ? Promise.resolve(null) : api.bundle(it.s).then(b => b[(it.ipn || it.pn) + '|' + it.ref] || null).catch(() => null);
  function ponMini(el, n) { const it = piezas(n)[0] || (n.k || []).map(real).map(c => piezas(c)[0]).find(Boolean); if (!it) return; miniDe(it).then(u => { if (u && el.isConnected) { el.style.backgroundImage = `url("${u}")`; el.classList.add('con') } }) }
  const estado = it => it.ex === 'av' ? '<b class="x3-ok">Disponible</b>' : it.ex === 'no' ? '<b class="x3-no">Sin existencia</b>' : '<b class="x3-rev">Por confirmar</b>';
  const precio = it => it.price ? (it.desde ? 'Desde ' : '') + api.money(it.price) + ' MXN' : 'Precio a consultar';

  // ---------- globos ----------
  let listaGlobos = [];
  function armaGlobos() {
    globos.innerHTML = ''; listaGlobos = [];
    const nv = nivel(); if (!nv && (st.modo === 'ext' || (st.modo !== 'ext' && !st.nombres))) return; if (nv && nv.mas) return;
    hijos(nv).forEach(n => { if (n.mas) return; const b = document.createElement('button'); b.className = 'x3-globo' + (dispDentro(n) ? ' av' : '') + (st.sel && st.sel.id === n.id ? ' on' : '') + (!nv ? ' pin' : '');
      b.innerHTML = (nv ? '<i></i>' : '') + `<span>${esc(n.l)}</span>`; b.dataset.nodo = n.id; if (nv) ponMini(b.firstChild, n); globos.appendChild(b); listaGlobos.push({ el: b, p: ancla(n), n }) });
  }
  const v3 = new THREE.Vector3();
  function colocaGlobos() {
    if (!listaGlobos.length) return; const w = escena.clientWidth, h = escena.clientHeight; const ps = [];
    listaGlobos.forEach(g => { v3.copy(g.p).project(cam); g.x = (v3.x * .5 + .5) * w; g.y = (-v3.y * .5 + .5) * h; g.z = v3.z; ps.push(g) });
    const pin = !nivel();
    for (let it = 0; it < 14; it++) for (let i = 0; i < ps.length; i++) for (let j = i + 1; j < ps.length; j++) { const a = ps[i], b = ps[j]; let dx = b.x - a.x, dy = b.y - a.y; const mx = pin ? 98 : 80, my = pin ? 31 : 64;
      if (Math.abs(dx) < mx && Math.abs(dy) < my) { const ox = (mx - Math.abs(dx)) / 2, oy = (my - Math.abs(dy)) / 2; if (ox * my < oy * mx) { const s = dx >= 0 ? 1 : -1; a.x -= ox * s; b.x += ox * s } else { const s = dy >= 0 ? 1 : -1; a.y -= oy * s; b.y += oy * s } } }
    ps.forEach(g => { const x = Math.max(40, Math.min(w - 40, g.x)), y = Math.max(74, Math.min(h - 34, g.y)); g.el.style.transform = `translate(${x}px,${y}px)`; g.el.style.display = g.z > 1 ? 'none' : '' });
  }

  // ---------- hoja ----------
  const nombreModo = { ext: 'Exterior', mot: 'Motor', int: 'Interior' };
  function pintaMigas() {
    const r = st.ruta; migas.innerHTML = (r.length || st.sel ? `<button class="x3-atras" data-atras aria-label="Regresar">‹ Regresar</button>` : '') +
      `<div class="x3-ruta"><button data-miga="-1">${nombreModo[st.modo]}</button>${r.map((n, i) => `<span>›</span><button data-miga="${i}">${esc(n.l)}</button>`).join('')}</div>`;
  }
  const filaPieza = it => `<button class="x3-fila" data-pieza="${esc(it.k)}"><i data-mini="${esc(it.k)}"></i><span><b>${esc(it.es)}</b><small>${it.vars ? 'Varios colores' : esc(it.pn)}</small></span><span class="x3-pr">${estado(it)}<small>${precio(it)}</small></span></button>`;
  function pintaHoja() {
    const n = st.sel, nv = nivel(); let h = '';
    if (st.paso === 'final' && st.pieza) {
      const it = st.pieza, on = api.inQ(it.k);
      h = `<div class="x3-cab"><i class="x3-foto" data-mini="${esc(it.k)}"></i><div><div class="x3-k">Tu pieza</div><h3 class="x3-nom">${esc(it.es)}</h3><p>${it.vars ? 'Viene en varios colores' : 'No. de parte ' + esc(it.pn)} · ${estado(it)}</p><p class="x3-precio">${precio(it)}</p></div></div>
        <div class="x3-dos">${it.vars || it.ex === 'no' ? `<button class="x3-b si" data-ficha="${esc(it.k)}">${it.vars ? 'Elegir color' : 'Ver la ficha'}</button>` : `<button class="x3-b si${on ? ' ya' : ''}" data-cot="${esc(it.k)}">${on ? '✓ Agregada a tu cotización' : 'Agregar a mi cotización'}</button>`}
        <a class="x3-b no" target="_blank" rel="noopener" href="${esc(api.waLink('Hola, me interesa esta pieza para Accord 2018 Sport 1.5T: ' + it.es + (it.vars ? '' : ' (' + it.pn + ')') + '. ¿La tienen?'))}">Preguntar por WhatsApp</a></div>
        <button class="x3-liga" data-ficha="${esc(it.k)}">Ver fotos y ficha completa</button>`;
    } else if (st.paso === 'lista' && n) {
      const ps = piezas(n);
      h = `<div class="x3-k">${esc(n.l)}</div><h3>¿Cuál de estas es?</h3><div class="x3-lista">${ps.map(filaPieza).join('')}</div>`;
    } else if (n) {
      const ps = piezas(n), ks = hijos(n), it = ps[0];
      const sub = n.ir ? 'Se abre el cofre y ves el motor completo.' : ps.length === 1 ? `${estado(it)} · ${precio(it)}` : ps.length ? `${ps.length} piezas${ps.some(p => p.ex === 'av') ? ' · <b class="x3-ok">hay disponibles</b>' : ''}` : `${ks.length} grupos de piezas adentro`;
      const A = n.ir ? `<button class="x3-b si" data-ir="${n.ir}">Abrir y ver el motor</button>` : ps.length ? `<button class="x3-b si" data-esta>${ps.length === 1 ? 'Esta es mi pieza' : 'Ver estas ' + ps.length + ' piezas'}</button>` : `<button class="x3-b si" data-detras>Ver lo que hay adentro</button>`;
      const B = ks.length && ps.length && !n.ir ? `<button class="x3-b no" data-detras>No, ver lo que hay detrás ›</button>` : `<button class="x3-b no" data-atras>No es esta, regresar</button>`;
      h = `<div class="x3-cab"><i class="x3-foto" data-nodo-mini></i><div><div class="x3-k">${nv ? (nv.mas ? 'Por diagrama' : 'Detrás de ' + esc(nv.l)) : nombreModo[st.modo]}</div><h3>${esc(n.l)}</h3><p>${sub}</p></div></div><div class="x3-dos">${A}${B}</div>`;
    } else if (nv) {
      const ks = hijos(nv);
      h = `<div class="x3-k">${nv.mas ? 'Más piezas' : 'Detrás de ' + esc(nv.l)}</div><h3>${nv.mas ? 'Elige un diagrama' : 'Toca la pieza que buscas'}</h3>
        <div class="${nv.mas ? 'x3-lista' : 'x3-tira'}">${ks.map(k => nv.mas ? `<button class="x3-fila" data-nodo="${k.id}"><i data-nodo-mini="${k.id}"></i><span><b>${esc(k.l)}</b><small>${piezas(k).length} piezas</small></span><span class="x3-pr">${dispDentro(k) ? '<b class="x3-ok">Hay disponibles</b>' : ''}</span></button>`
          : `<button class="x3-ficha${dispDentro(k) ? ' av' : ''}" data-nodo="${k.id}"><i data-nodo-mini="${k.id}"></i><span>${esc(k.l)}</span></button>`).join('')}</div>`;
    } else {
      const mas = hijos(null).find(k => k.mas);
      h = `<div class="x3-k">${nombreModo[st.modo]}</div><h3>${st.modo === 'ext' ? 'Toca una parte del carro' : st.modo === 'mot' ? 'Toca una parte del motor' : 'Toca una parte del interior'}</h3>
        <p>Si no es esa, la quitas y ves lo que hay detrás, hasta llegar a tu pieza.</p>${mas ? `<button class="x3-liga" data-nodo="${mas.id}">¿No la ves en el carro? Buscar por diagrama</button>` : ''}`;
    }
    hoja.innerHTML = h;
    hoja.querySelectorAll('[data-mini]').forEach(el => { const it = api.byK(el.dataset.mini); if (it) miniDe(it).then(u => { if (u && el.isConnected) { el.style.backgroundImage = `url("${u}")`; el.classList.add('con') } }) });
    hoja.querySelectorAll('[data-nodo-mini]').forEach(el => { const k = el.dataset.nodoMini ? hijos(nivel()).find(x => x.id === el.dataset.nodoMini) : st.sel; if (k) ponMini(el, k) });
  }
  function todo() { visibles(); pintaMigas(); armaGlobos(); pintaHoja(); root.querySelectorAll('[data-modo]').forEach(b => b.setAttribute('aria-selected', b.dataset.modo === st.modo)); $('.x3-colores').hidden = st.modo !== 'ext' || !!st.ruta.length; const ba = $('.x3-abajo'); ba.hidden = st.modo !== 'ext'; ba.textContent = deAbajo() ? 'Ver por arriba' : 'Ver por debajo'; const bn = $('.x3-nombres'); bn.hidden = st.modo === 'ext' || !!st.ruta.length; bn.textContent = st.nombres ? 'Quitar nombres' : 'Ver nombres'; pinta() }

  // ---------- acciones ----------
  function elige(n) { st.sel = n; st.paso = 'elige'; st.pieza = null; resalta(n); enfoca(n, !!nivel()); $('.x3-ayuda').hidden = true; todo() }
  function detras() {
    const n = st.sel; if (!n) return; const ks = hijos(n); if (!ks.length) return;
    st.ruta.push(n); st.sel = null; st.paso = 'elige'; resalta(null);
    aparta(fuera(n), true);
    enfoca(n, true); todo();
  }
  function atras() {
    if (st.paso === 'final' && st.sel && piezas(st.sel).length > 1) { st.paso = 'lista'; st.pieza = null; return todo() }
    if (st.paso !== 'elige') { st.paso = 'elige'; st.pieza = null; return todo() }
    if (st.sel) { st.sel = null; resalta(null); if (!nivel()) aleja(); return todo() }
    const n = st.ruta.pop(); if (n) { aparta(fuera(n), false); st.sel = n; resalta(n); if (!nivel()) enfoca(n, false) } todo();
  }
  function aNivel(i) { while (st.ruta.length > i + 1) { const n = st.ruta.pop(); aparta(fuera(n), false) } st.sel = null; st.paso = 'elige'; resalta(null); if (i < 0) aleja(); else enfoca(nivel(), true); todo() }
  const deAbajo = () => new THREE.Spherical().setFromVector3(cam.position.clone().sub(ctl.target)).phi > 1.75;
  function voltea() { const sp = new THREE.Spherical().setFromVector3(cam.position.clone().sub(ctl.target)); const ab = !deAbajo(); const k = escena.clientWidth < 520 ? 1.28 : 1;
    const alto = escena.clientHeight > escena.clientWidth * 0.8;   // en teléfono parado el carro se ve a lo largo; en pantalla ancha, acostado
    vuela(ab ? (alto ? 0.12 : 1.45) : VISTA.ext[0], ab ? 2.86 : VISTA.ext[1], ab ? (alto ? 12.2 : 6.8) : VISTA.ext[2] * k, 0, ab ? 0.3 : VISTA.ext[4], ab && alto ? -0.5 : 0, 900); setTimeout(todo, 950) }
  // regresar a ver el carro completo sin cambiar el ángulo en que lo tenía la persona
  function aleja() { const sp = new THREE.Spherical().setFromVector3(cam.position.clone().sub(ctl.target)); const v = VISTA[st.modo]; const k = escena.clientWidth < 520 ? 1.28 : 1; const ab = st.modo === 'ext' && sp.phi > 1.75; const alto = escena.clientHeight > escena.clientWidth * 0.8;
    vuela(sp.theta, sp.phi, ab ? (alto ? 10.4 : 6.8) : v[2] * k, v[3], ab ? 0.3 : v[4], v[5], 600) }
  function vistaModo() { const v = VISTA[st.modo]; vuela(v[0], v[1], v[2] * (escena.clientWidth < 520 ? 1.28 : 1), v[3], v[4], v[5], 800) }
  function modo(m) {
    if (m === st.modo && !st.ruta.length && !st.sel) return;
    while (st.ruta.length) { const n = st.ruta.pop(); aparta(fuera(n), false) }
    st.modo = m; st.sel = null; st.paso = 'elige'; st.pieza = null; resalta(null); cofre(m === 'mot'); vistaModo(); todo();
  }
  const nodoDeMalla = nm0 => { const nm = nm0.split('__')[0]; const nv = nivel(); const cand = hijos(nv); let n = cand.find(k => (k.m || []).includes(nm)); if (n) return n;
    for (const id in porId) { const k = real(porId[id]); if (k.modo === st.modo && (k.m || []).includes(nm) && vivo(k)) { if (!n || !k.padre) n = k; if (!k.padre) break } } return n };
  function irA(n) {          // llega a un nodo aunque esté en otro nivel: acomoda la ruta
    const cadena = []; let p = n.padre; while (p) { cadena.unshift(real(p)); p = p.padre }
    let i = 0; while (i < st.ruta.length && cadena[i] && st.ruta[i].id === cadena[i].id) i++;
    while (st.ruta.length > i) { const q = st.ruta.pop(); aparta(fuera(q), false) }
    for (; i < cadena.length; i++) { st.ruta.push(cadena[i]); aparta(fuera(cadena[i]), true) }
    elige(n);
  }

  // ---------- toques ----------
  const ray = new THREE.Raycaster(); let abajo = null;
  const toca = ev => { const r = canvas.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((ev.clientX - r.left) / r.width * 2 - 1, -(ev.clientY - r.top) / r.height * 2 + 1), cam);
    const objs = Object.values(M).filter(o => o.userData.g.visible && !o.userData.anim && !/^(casco|x_)/.test(o.name)); const hits = ray.intersectObjects(objs, false);
    for (const hit of hits) { const n = nodoDeMalla(hit.object.name); if (n) return n } return null };
  canvas.addEventListener('pointerdown', e => { abajo = { x: e.clientX, y: e.clientY, t: performance.now() }; $('.x3-ayuda').hidden = true });
  canvas.addEventListener('pointerup', e => { if (!abajo) return; const d = Math.hypot(e.clientX - abajo.x, e.clientY - abajo.y), dt = performance.now() - abajo.t; abajo = null; if (d > 7 || dt > 600) return;
    const n = toca(e); if (n) { if (n.padre && !st.ruta.some(q => q.id === n.padre.id)) irA(n); else if (!n.padre && st.ruta.length) { aNivel(-1); elige(n) } else elige(n) } });
  let ultHover = 0; canvas.addEventListener('pointermove', e => { if (e.pointerType !== 'mouse' || e.buttons) return; const t = performance.now(); if (t - ultHover < 90) return; ultHover = t; canvas.style.cursor = toca(e) ? 'pointer' : 'grab' });
  root.addEventListener('click', e => {
    const t = e.target.closest('[data-modo],[data-atras],[data-miga],[data-nodo],[data-esta],[data-detras],[data-pieza],[data-cot],[data-ficha],[data-ir],[data-color],[data-nombres],[data-abajo]'); if (!t) return; const d = t.dataset;
    if ('abajo' in d) return voltea();
    if ('nombres' in d) { st.nombres = !st.nombres; return todo() }
    if (d.modo) return modo(d.modo);
    if ('atras' in d) return atras();
    if (d.miga != null) return aNivel(+d.miga);
    if (d.nodo) { const n = hijos(nivel()).find(k => k.id === d.nodo); if (!n) return; if (n.mas) { st.sel = n; return detras() } return elige(n) }
    if ('esta' in d) { const ps = piezas(st.sel); if (ps.length === 1) { st.pieza = ps[0]; st.paso = 'final' } else st.paso = 'lista'; return todo() }
    if ('detras' in d) return detras();
    if (d.pieza) { st.pieza = api.byK(d.pieza); st.paso = 'final'; return todo() }
    if (d.cot) { api.toggleQ(d.cot); return pintaHoja() }
    if (d.ficha) return api.openDet(d.ficha);
    if (d.ir) return modo(d.ir === 'motor' ? 'mot' : d.ir);
    if (d.color) { paint.set(d.color); for (const n in M) { const m = M[n].material; if (m.userData.tipo === 'x_body') { m.color.copy(paint); m.userData.color0.copy(paint) } } resalta(st.sel); root.querySelectorAll('[data-color]').forEach(b => b.setAttribute('aria-pressed', b === t)); pinta() }
  });
  $('.x3-colores').innerHTML = COLORES.map(([c, l, h], i) => `<button data-color="${h}" title="${l}" aria-label="${l}" aria-pressed="${i === 0}" style="background:${h}"></button>`).join('');

  // ---------- ciclo ----------
  function mide() { const w = escena.clientWidth, h = escena.clientHeight; if (!w || !h) return; renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); pinta() }
  const ro = new ResizeObserver(mide); ro.observe(escena);
  let vivoLoop = true;
  function ciclo(now) {
    if (!vivoLoop) return; requestAnimationFrame(ciclo);
    if (!root.isConnected || document.hidden) return;
    for (let i = anims.length - 1; i >= 0; i--) { const a = anims[i]; const t = Math.min(1, (now - a.t0) / a.ms); a.paso(t); if (t >= 1) { anims.splice(i, 1); a.fin && a.fin() } sucio = true }
    if (!anims.length && ctl.update()) sucio = true;
    if (sucio) { sucio = false; renderer.render(scene, cam); colocaGlobos() }
  }
  { const v = VISTA.ext; const s = new THREE.Spherical(v[2] * (escena.clientWidth < 520 ? 1.28 : 1), v[1], v[0] + 0.9); ctl.target.set(v[3], v[4], v[5]); cam.position.setFromSpherical(s).add(ctl.target); ctl.update() }
  mide(); todo(); carga.remove(); requestAnimationFrame(ciclo); vistaModo();
  return root.__x3 = {
    refresh() { if (st.pieza) st.pieza = api.byK(st.pieza.k) || st.pieza; todo() },
    destroy() { vivoLoop = false; ro.disconnect(); ctl.dispose(); renderer.dispose() },
    _dbg: { st, M, cam, ctl, elige, detras, atras, modo, hijos, porId, real, pinta, render: () => { renderer.render(scene, cam); colocaGlobos() }, anims, irA }
  };
}
