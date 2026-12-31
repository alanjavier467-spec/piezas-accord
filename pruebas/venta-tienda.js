// Prueba de punta a punta con botones: el dueño agrega al carrito, cobra, la pieza sale de la tienda del cliente; cancela y regresa.
// Se repite con las piezas del último lote (lote.json). Uso: python3 -m http.server 8767 &  node pruebas/venta-tienda.js
const {chromium,devices}=require('playwright');const path=require('path'),fs=require('fs');const RZ=path.join(__dirname,'..');
const OWNER=JSON.parse(fs.readFileSync(RZ+'/fuente/config.json','utf8')).ownerEmail,L=JSON.parse(fs.readFileSync(RZ+'/lote.json','utf8'));
const R=[];const log=(k,ok,m)=>{R.push(!!ok);console.log((ok?'OK   ':'FALLA')+' '+k+' — '+m)};const URL='http://localhost:8767/';
(async()=>{const b=await chromium.launch();const c=await b.newContext({...devices['Pixel 7'],serviceWorkers:'block'});
  for(const m of ['app','auth','firestore'])await c.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-'+m+'.js',r=>r.fulfill({path:path.join(__dirname,'mock',(m==='firestore'?'fs':m)+'.js'),contentType:'text/javascript'}));
  const S={'config/negocio':{rev2mala:'x',mlAlt:1,nombre:'Prueba'},'indice/fotos':{v:1,ult:'9',m:{}},'publico/inventario':{v:3,cars:[{code:'A1'}],items:[],xs:[]}};
  for(const k of ['A1','A2','A3','A4'])S['carros/'+k]={code:k,year:'2018',ver:'',def:'mala'};S['carros/BOD']={code:'BOD',def:'falta'};
  for(const e of L.estado){(S['estado/'+e.car]=S['estado/'+e.car]||{m:{}}).m[e.pn]={s:e.s,n:e.n}}
  for(const x of L.extras)S['extras/'+x.id]={...x,status:'disponible'};
  const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('dialog',d=>d.accept());
  await p.addInitScript(([o,s])=>{window.__owner=o;window.__S=s},[OWNER,S]);await p.goto(URL+'index.html?entrar');await p.waitForTimeout(6000);
  const pub=pn=>p.evaluate(pn=>{const P=window.__S['publico/inventario'];const a=[...P.items,...P.xs].map(x=>JSON.parse(x)).find(a=>a[0]===pn||a[2]===pn);if(!a)return 0;return a[0]===pn&&P.items.some(s=>JSON.parse(s)[0]===pn)?a[2]:a[4]},pn);
  const casos=[...new Set(L.estado.filter(e=>e.n>0).map(e=>e.pn))].concat(L.extras.map(x=>x.num));let bien=0;const mal=[];
  for(const pn of casos){const n0=await pub(pn);await p.click('[data-tab="buscar"]').catch(()=>{});await p.fill('input[type=search]',pn);await p.waitForTimeout(350);
    const fila=await p.evaluateHandle(pn=>[...document.querySelectorAll('button,a,[data-open],[data-x]')].find(e=>e.innerText&&e.innerText.includes(pn)&&e.innerText.length<500),pn);const el=fila.asElement();if(!el){mal.push(pn+' no sale en el buscador');continue}
    await el.click();await p.waitForTimeout(250);const add=await p.$('[data-add],[data-addx]');if(!add){mal.push(pn+' sin botón de carrito');await p.click('[data-close]').catch(()=>{});continue}
    await add.click();await p.waitForTimeout(200);await p.click('#sheet [data-close]').catch(()=>{});await p.waitForTimeout(100);bien+=n0>0?1:0;if(!n0)mal.push(pn+' no estaba en la tienda')}
  log('al-carrito',bien===casos.length,bien+' de '+casos.length+' piezas se encontraron, estaban en la tienda y entraron al carrito'+(mal.length?' · '+mal.slice(0,6).join(' ; '):''));
  const antes=await Promise.all(casos.map(pub));
  await p.click('[data-tab="carrito"]');await p.waitForTimeout(400);await p.click('[data-checkout]');await p.waitForTimeout(7500);
  const desp=await Promise.all(casos.map(pub));const nb=casos.filter((_,i)=>desp[i]===antes[i]-1).length;
  log('venta-sale-de-tienda',nb===casos.length,nb+' de '+casos.length+' bajaron exactamente 1 en la tienda'+(nb<casos.length?' · '+casos.map((c,i)=>c+' '+antes[i]+'→'+desp[i]).filter((_,i)=>desp[i]!==antes[i]-1).slice(0,5):''));
  const V=await p.evaluate(()=>Object.entries(window.__S).filter(([k])=>k.startsWith('ventas/')).map(([k,v])=>[k,v.items.length,v.total]));log('venta-guardada',V.length===1&&V[0][1]===casos.length,JSON.stringify(V));
  await p.click('[data-close]').catch(()=>{});await p.waitForTimeout(400);await p.click('[data-delsale]');await p.waitForTimeout(150);await p.click('[data-delsale]');
  await p.waitForTimeout(6000);const reg=await Promise.all(casos.map(pub));const nr=casos.filter((_,i)=>reg[i]===antes[i]).length;log('cancelar-regresa',nr===casos.length,nr+' de '+casos.length+' regresaron a la tienda con su cantidad');
  log('sin-errores',!errs.length,errs.join(' | ')||'sin errores');await b.close();const ok=R.every(Boolean);console.log(ok?'Todo bien':'Hay fallas');process.exit(ok?0:1)})();
