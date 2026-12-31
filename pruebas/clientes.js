// Pruebas de "Clientes" del dueño: crear, venderle, enlazar con su cuenta de la tienda (Firebase simulado, sin internet).
const {chromium}=require('playwright');const path=require('path'),fs=require('fs');
const RAIZ=path.join(__dirname,'..');const MOCK=path.join(__dirname,'mock');
const OWNER=JSON.parse(fs.readFileSync(path.join(RAIZ,'fuente','config.json'),'utf8')).ownerEmail;
const URL='http://localhost:8767/';const OUT=path.join(__dirname,'capturas');fs.mkdirSync(OUT,{recursive:true});
const R=[];const log=(k,ok,msg)=>{R.push({k,ok,msg});console.log((ok?'OK   ':'FALLA')+' '+k+' — '+msg)};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
  const ctx=await b.newContext({viewport:{width:390,height:844},serviceWorkers:'block'});
  for(const m of ['app','auth','firestore'])await ctx.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-'+m+'.js',r=>r.fulfill({path:path.join(MOCK,(m==='firestore'?'fs':m)+'.js'),contentType:'text/javascript'}));
  const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
  const state={'config/negocio':{nombre:'Prueba'},'publico/inventario':{v:3,cars:[],items:[],xs:[]},'clientes/u1':{user:'juanito',name:'Juan Pérez',tel:'6141112222',puntos:5,compras:1,created:'2026-12-01T10:00:00Z'}};
  await p.addInitScript(([o,s])=>{window.__owner=o;window.__S=s;localStorage.setItem('comanda',JSON.stringify([{pn:'',es:'Faro izquierdo',car:'',qty:1,price:'1500'}]))},[OWNER,state]);
  await p.goto(URL+'index.html?entrar');await p.waitForTimeout(2500);
  const S=()=>p.evaluate(()=>window.__S);const fichas=async()=>Object.entries(await S()).filter(([k])=>k.startsWith('fichas/'));
  // 1) crear cliente desde el menú
  await p.click('#menu-btn');await p.waitForTimeout(300);await p.click('#sheet [data-clopen]');await p.waitForTimeout(300);
  log('lista-cuentas',/Juan Pérez/.test(await p.textContent('#cl-list')),'la cuenta de la tienda sale en la lista');
  await p.click('[data-fnew]');await p.waitForTimeout(200);
  await p.fill('#f-name','Pedro Coyote');await p.fill('#f-tel','614 999 8888');await p.click('[data-ftipo="Coyotero"]');await p.fill('#f-carros','Accord 2018 blanco');await p.click('[data-ftrato="facil"]');await p.fill('#f-notas','Paga en efectivo');
  await p.click('[data-favr]');await p.screenshot({path:path.join(OUT,'cliente-nuevo.png'),fullPage:true});
  await p.click('[data-fsave]');await p.waitForTimeout(400);let F=await fichas();
  const f0=F[0]&&F[0][1];log('crear',F.length===1&&f0.name==='Pedro Coyote'&&f0.tel==='6149998888'&&f0.tipo==='Coyotero'&&f0.trato==='facil'&&f0.carros==='Accord 2018 blanco'&&f0.av&&f0.av.e,JSON.stringify(f0&&{n:f0.name,t:f0.tel,tipo:f0.tipo,trato:f0.trato,av:f0.av}));
  const fid=F[0][0].split('/')[1];
  // 2) venderle desde su ficha
  await p.click('[data-fvender]');await p.waitForTimeout(500);
  log('carrito-cliente',/Pedro Coyote/.test(await p.textContent('#view')),'el carrito ya trae a Pedro');
  await p.screenshot({path:path.join(OUT,'cliente-carrito.png'),fullPage:true});
  await p.click('[data-checkout]');await p.waitForTimeout(1200);await p.evaluate(()=>{document.querySelector('[data-close]')&&document.querySelector('[data-close]').click()});await p.waitForTimeout(300);
  let s=await S();const v=Object.entries(s).find(([k])=>k.startsWith('ventas/'));
  log('venta-ficha',v&&v[1].fichaId===fid&&v[1].puntos===15&&!v[1].cliId,JSON.stringify(v&&{f:v[1].fichaId,p:v[1].puntos,c:v[1].cliente}));
  log('puntos-ficha',s['fichas/'+fid].puntos===15&&s['fichas/'+fid].compras===1,'ficha: '+s['fichas/'+fid].puntos+' pts, '+s['fichas/'+fid].compras+' compras');
  // 3) enlazar con la cuenta de Juan
  await p.click('#menu-btn');await p.waitForTimeout(300);await p.click('#sheet [data-clopen]');await p.waitForTimeout(300);await p.click(`[data-fopen="F:${fid}"]`);await p.waitForTimeout(300);
  await p.fill('#flq','juan');await p.waitForTimeout(200);await p.click('[data-flink="u1"]');await p.click('[data-flink="u1"]');await p.waitForTimeout(600);
  s=await S();const v2=Object.entries(s).find(([k])=>k.startsWith('ventas/'));
  log('enlazar',s['clientes/u1'].puntos===20&&s['clientes/u1'].compras===2&&s['fichas/'+fid].link==='u1'&&s['fichas/'+fid].puntos===0&&v2[1].cliId==='u1','cuenta: '+s['clientes/u1'].puntos+' pts '+s['clientes/u1'].compras+' compras; venta cliId '+v2[1].cliId);
  const txt=await p.textContent('#sheet');log('ficha-enlazada',/Enlazado con/.test(txt)&&/⭐ 20/.test(txt)&&/Faro izquierdo/.test(txt),'la ficha muestra enlace, 20 puntos y su compra');
  await p.screenshot({path:path.join(OUT,'cliente-enlazado.png'),fullPage:true});
  await p.click('[data-clback]');await p.waitForTimeout(300);const lt=await p.textContent('#cl-list');
  log('sin-duplicar',(lt.match(/Juan Pérez/g)||[]).length===0&&/Pedro Coyote/.test(lt)&&/Con cuenta/.test(lt),'Juan ya no sale aparte; Pedro sale “Con cuenta”');
  // 4) crear rápido desde el carrito y cancelar venta resta puntos
  for(let k=0;k<4&&await p.$('#sheet:not([hidden]) [data-close]');k++){await p.click('#sheet [data-close]');await p.waitForTimeout(300)}/* Regresar va de a un paso */await p.click('button[data-tab="ventas"]');await p.waitForTimeout(300);
  await p.click('[data-delsale]');await p.waitForTimeout(150);await p.click('[data-delsale]').catch(()=>{});await p.waitForTimeout(500);s=await S();
  log('cancelar',s['clientes/u1'].puntos===5&&s['clientes/u1'].compras===1,'tras cancelar: '+s['clientes/u1'].puntos+' pts');
  await p.evaluate(()=>{localStorage.setItem('comanda',JSON.stringify([{pn:'',es:'Espejo',car:'',qty:1,price:'900'}]))});await p.reload();await p.waitForTimeout(2500);
  await p.click('button[data-tab="carrito"]');await p.waitForTimeout(300);await p.fill('#cliq','Mario Taller');await p.waitForTimeout(500);await p.click('[data-fquick]');await p.waitForTimeout(400);
  F=await fichas();log('crear-rapido',F.some(([,x])=>x.name==='Mario Taller')&&/Mario Taller/.test(await p.textContent('#view')),'se creó Mario y quedó en el carrito');
  log('sin-errores',!errs.length,errs.join(' | ')||'ninguno');
  await b.close();process.exit(R.every(r=>r.ok)?0:1)})();
