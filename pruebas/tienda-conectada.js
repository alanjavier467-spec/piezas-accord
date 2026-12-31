// Prueba: la tienda queda igual que el inventario.
// - Sin cambios, la app publica una sola vez (antes: cada 5 segundos, por comparar los campos en otro orden).
// - Al marcar una pieza vendida, sale de la tienda.
// - Si se guarda el teléfono enseguida de vender, la tienda se publica en ese momento.
// - Si la base local del navegador se daña, la tienda se manda directo por internet (plan B) y la app se repara sola.
// Uso: python3 fuente/build_repo.py && python3 -m http.server 8767 &  node pruebas/tienda-conectada.js
const {chromium}=require('playwright');const path=require('path'),fs=require('fs');
const OWNER=JSON.parse(fs.readFileSync(path.join(__dirname,'..','fuente','config.json'),'utf8')).ownerEmail;
const URL='http://localhost:'+(process.env.PUERTO||8767)+'/';const R=[];const log=(k,ok,m)=>{R.push(!!ok);console.log((ok?'OK   ':'FALLA')+' '+k+' — '+m)};
const TH='data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==';const A='80315-TVA-A01',B='80331-TVA-A01';
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
  const c=await b.newContext({viewport:{width:390,height:844},serviceWorkers:'block'});
  for(const m of ['app','auth','firestore'])await c.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-'+m+'.js',r=>r.fulfill({path:path.join(__dirname,'mock',(m==='firestore'?'fs':m)+'.js'),contentType:'text/javascript'}));
  const rest=[];await c.route('https://firestore.googleapis.com/**',r=>{rest.push({m:r.request().method(),b:r.request().postData()||''});r.fulfill({status:200,contentType:'application/json',headers:{'access-control-allow-origin':'*','access-control-allow-methods':'*','access-control-allow-headers':'authorization,content-type'},body:'{}'})});
  const S={'carros/A1':{code:'A1',year:'2018',ver:'',color:'NH731P',def:'falta'},'config/negocio':{nombre:'Prueba',rev2mala:'x',mlAlt:1},'indice/fotos':{v:1,ult:'2026-10-27',m:{fa:{pn:A,date:'2026-10-27'},fb:{pn:A,date:'2026-10-27'}}},'fotos/fa':{pn:A,date:'2026-10-27',thumb:TH},'fotos/fb':{pn:A,date:'2026-10-27',thumb:TH},
    'publico/inventario':{v:3,cars:[{code:'A1'}],items:[],xs:[]},'estado/A1':{m:{[A]:{s:'quitada',n:1},[B]:{s:'quitada',n:1}}}};
  const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));let cargas=0;p.on('load',()=>cargas++);
  await p.addInitScript(([o,s])=>{window.__owner=o;window.__S=s;window.__cache={'fotos/fa':{pn:'80315-TVA-A01'}}},[OWNER,S]);
  const veces=()=>p.evaluate(()=>(window.__puestas||[]).filter(x=>x==='publico/inventario').length);
  const tienda=()=>p.evaluate(()=>(window.__S['publico/inventario'].items||[]).map(x=>JSON.parse(x)[0]).sort().join());
  const vende=pn=>p.evaluate(async pn=>{const m=await import('https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js');await m.setDoc(m.doc({},'estado','A1'),{m:{[pn]:{s:'vendida',n:0}}},{merge:true})},pn);
  await p.goto(URL+'index.html?entrar');await p.waitForTimeout(24000);
  log('publica-una-vez',await veces()===1,await veces()+' veces en 24 segundos sin cambios');
  log('tienda-completa',await tienda()===[A,B].sort().join(),await tienda());
  await p.fill('#q, input[type=search]',A);await p.waitForTimeout(1500);
  log('foto-movida',await p.evaluate(()=>{const i=[...document.querySelectorAll('img[data-tf="fa"]')];return i.length>0&&i.every(x=>x.src.startsWith('data:'))}),'la miniatura se baja completa aunque la copia local traiga solo una parte');
  await vende(A);await p.waitForTimeout(6000);
  log('vendida-sale',await tienda()===B,'queda: '+await tienda()+' · publicaciones: '+await veces());
  await vende(B);await p.evaluate(()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))});await p.waitForTimeout(400);
  log('guardar-telefono',await tienda()==='','al guardar el teléfono queda: "'+await tienda()+'"');
  await p.evaluate(()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>false})});
  // base dañada: llega un cambio y setDoc truena
  await p.evaluate(async pn=>{const m=await import('https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js');await m.setDoc(m.doc({},'estado','A1'),{m:{[pn]:{s:'quitada',n:1}}},{merge:true});window.__rota=true},A);
  const c0=cargas;await p.waitForTimeout(4900);
  const pt=rest.filter(x=>x.m==='PATCH'&&x.b.includes(A));log('plan-B',pt.length>=1,pt.length+' envío(s) directo(s) por internet');
  await p.waitForTimeout(5000);log('se-repara-sola',cargas===c0+1,(cargas-c0)+' recarga(s)');
  log('sin-marca',await p.evaluate(()=>localStorage.getItem('fsRota'))===null,'la copia dañada se borró al abrir');
  const e=errs.filter(x=>!/INTERNAL ASSERTION/.test(x));log('sin-errores',!e.length,e.join(' | ')||'sin errores');
  await b.close();const ok=R.every(Boolean);console.log(ok?'Todo bien':'Hay fallas');process.exit(ok?0:1)})();
