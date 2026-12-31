// Prueba: reparación de la copia local con la librería REAL de Firestore (sin internet a Firebase): copia local, cambios pendientes y reparación
const {chromium}=require('playwright');const fs=require('fs');const FB=process.env.FBREAL||'/tmp/fbreal/node_modules/firebase/'/* npm i firebase@10.12.2 en una carpeta aparte */;const M=__dirname+'/mock/';
const o=JSON.parse(fs.readFileSync(__dirname+'/../fuente/config.json')).ownerEmail;const DB='firestore/[DEFAULT]/piezas-accord/main';
(async()=>{const b=await chromium.launch();const c=await b.newContext({viewport:{width:390,height:844},serviceWorkers:'block'});
const app=fs.readFileSync(FB+'firebase-app.js','utf8'),fst=fs.readFileSync(FB+'firebase-firestore.js','utf8');
await c.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js',r=>r.fulfill({body:app,contentType:'text/javascript'}));
await c.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js',r=>r.fulfill({body:fst,contentType:'text/javascript'}));
await c.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js',r=>r.fulfill({path:M+'auth.js',contentType:'text/javascript'}));
await c.route('https://firestore.googleapis.com/**',r=>r.abort());
const p=await c.newPage();const err=[];p.on('pageerror',e=>err.push(e.message.slice(0,120)));let car=0;p.on('load',()=>car++);
await p.addInitScript(([o])=>{window.__owner=o},[o]);
const U='http://localhost:8767/index.html?entrar';const F='https://www.gstatic.com/firebasejs/10.12.2/firebase-';
const info=()=>p.evaluate(async DB=>{const l=(await indexedDB.databases()).find(d=>d.name===DB);if(!l)return 'sin base';const db=await new Promise((r,j)=>{const q=indexedDB.open(DB);q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error)});if(!db.objectStoreNames.contains('mutations')){db.close();return 'SIN TABLAS'}const n=await new Promise(r=>{const q=db.transaction('mutations').objectStore('mutations').count();q.onsuccess=()=>r(q.result)});const t=db.objectStoreNames.length;db.close();return 'v'+l.version+' tablas '+t+' pendientes '+n},DB);
await p.goto(U);await p.waitForTimeout(4000);console.log('1 abre normal:',await info());
// sin pendientes + marca => se borra y se rehace
await p.evaluate(()=>localStorage.setItem('fsRota','1'));await p.evaluate(DB=>new Promise(r=>{const q=indexedDB.open(DB);q.onsuccess=()=>{const db=q.result;const tx=db.transaction('clientMetadata','readwrite');tx.objectStore('clientMetadata').put({clientId:'testigo',updateTimeMs:1,networkEnabled:true,inForeground:false});tx.oncomplete=()=>{db.close();r()}}}),DB);
await p.reload();await p.waitForTimeout(4000);
const tes=await p.evaluate(DB=>new Promise(r=>{const q=indexedDB.open(DB);q.onsuccess=()=>{const db=q.result;if(!db.objectStoreNames.contains('clientMetadata')){db.close();return r('sin tablas')}const g=db.transaction('clientMetadata').objectStore('clientMetadata').get('testigo');g.onsuccess=()=>{db.close();r(!!g.result)}}}),DB);
console.log('2 con marca, sin pendientes: rehecha',await info(),'| testigo viejo sigue:',tes,'| marca:',await p.evaluate(()=>localStorage.getItem('fsRota')));
// con un cambio sin subir + marca => NO se borra
await p.evaluate(async F=>{const m=await import(F+'firestore.js');const a=await import(F+'app.js');const f=m.getFirestore(a.getApp());m.setDoc(m.doc(f,'estado','PRUEBA'),{m:{x:1}});await new Promise(r=>setTimeout(r,1500));localStorage.setItem('fsRota','1')},F);
console.log('3 antes de recargar:',await info());await p.reload();await p.waitForTimeout(4000);console.log('  con cambio sin subir: se conserva ->',await info());
// base dañada de verdad: se quita una tabla que Firestore necesita y se ve si la app se repara
console.log('errores de página:',err.length?[...new Set(err)].join(' | '):'ninguno');
const c0=car;await p.evaluate(()=>{localStorage.removeItem('fsRotaT');window.dispatchEvent(new ErrorEvent('error',{message:'Uncaught Error: FIRESTORE (10.12.2) INTERNAL ASSERTION FAILED: Unexpected state'}))});await p.waitForTimeout(5000);console.log('4 al detectar el daño: recargas',car-c0,'| base',await info());
const c1=car;await p.evaluate(()=>{window.dispatchEvent(new ErrorEvent('error',{message:'INTERNAL ASSERTION FAILED'}))});await p.waitForTimeout(5000);console.log('5 otra vez enseguida: recargas',car-c1,'(debe ser 0, no se cicla)');
{const q=await c.newPage();await q.route('**/vacia',r=>r.fulfill({body:'x',contentType:'text/html'}));await p.close();await q.goto('http://localhost:8767/vacia');
await q.evaluate(DB=>new Promise((r,j)=>{const d=indexedDB.deleteDatabase(DB);d.onsuccess=()=>{const o=indexedDB.open(DB,16);o.onupgradeneeded=()=>{o.result.createObjectStore('owner');o.result.createObjectStore('clientMetadata',{keyPath:'clientId'})};o.onsuccess=()=>{o.result.close();r()};o.onerror=()=>j(o.error)}}),DB);
const e2=[];q.on('pageerror',e=>e2.push(e.message.slice(0,90)));let k=0;q.on('load',()=>k++);await q.addInitScript(([o])=>{window.__owner=o},[o]);await q.goto(U);await q.waitForTimeout(12000);
const v=await q.evaluate(async DB=>{const l=(await indexedDB.databases()).find(d=>d.name===DB);if(!l)return 'sin base';const db=await new Promise(r=>{const q=indexedDB.open(DB);q.onsuccess=()=>r(q.result)});const n=db.objectStoreNames.length;db.close();return 'tablas '+n+' marca '+localStorage.getItem('fsRota')},DB);
console.log('6 base rota de verdad: cargas',k,'|',v,'| avisos:',[...new Set(e2)].join(' / ')||'ninguno');await b.close();return}
})()
