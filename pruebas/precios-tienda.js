// Prueba: precios en la tienda (lo que ve el cliente) y edición del dueño desde la tienda.
// - Pieza con precio guardado por el dueño → sale ese precio.
// - Pieza publicada en Mercado Libre → precio de ML menos la comisión (549 con 13% → $470).
// - Pieza sin precio guardado → "Precio a consultar" y botón "Pregunta el precio por WhatsApp".
// - El dueño cambia el precio desde la tienda → se guarda en precios/ y la tienda se actualiza.
// Uso: python3 fuente/build_repo.py && python3 -m http.server 8767 &  node pruebas/precios-tienda.js
const {chromium}=require('playwright');const path=require('path'),fs=require('fs');
const OWNER=JSON.parse(fs.readFileSync(path.join(__dirname,'..','fuente','config.json'),'utf8')).ownerEmail;
const URL='http://localhost:8767/';const R=[];const log=(k,ok,m)=>{R.push(ok);console.log((ok?'OK   ':'FALLA')+' '+k+' — '+m)};
const FIJA='80315-TVA-A01',ML='84121-TVA-A01ZA',PREG='80331-TVA-A01';
async function page(b,state,user){const c=await b.newContext({viewport:{width:390,height:844},serviceWorkers:'block'});
  for(const m of ['app','auth','firestore'])await c.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-'+m+'.js',r=>r.fulfill({path:path.join(__dirname,'mock',(m==='firestore'?'fs':m)+'.js'),contentType:'text/javascript'}));
  const p=await c.newPage();p.errs=[];p.on('pageerror',e=>p.errs.push(e.message));
  await p.addInitScript(([o,s,u])=>{window.__owner=o;window.__S=s;if(u!=='__def')window.__user=u},[OWNER,state,user===undefined?'__def':user]);return p}
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
  const S={'carros/A1':{code:'A1',year:'2018',ver:'',color:'NH731P',def:'falta'},'config/negocio':{nombre:'Prueba'},
    'publico/inventario':{v:3,cars:[{code:'A1'}],items:[],xs:[]},['precios/'+FIJA]:{price:1234,es:'x'},
    'estado/A1':{m:{[FIJA]:{s:'esta',n:1},[ML]:{s:'esta',n:1},[PREG]:{s:'esta',n:1}}}};
  // 1) la app del dueño publica la tienda
  let p=await page(b,S);await p.goto(URL+'index.html?entrar');await p.waitForTimeout(7000);
  const S1=await p.evaluate(()=>window.__S);const it=Object.fromEntries((S1['publico/inventario'].items||[]).map(x=>JSON.parse(x)).map(r=>[r[0],r]));
  log('precio-dueño',it[FIJA]&&it[FIJA][1]===1234,JSON.stringify(it[FIJA]));
  log('precio-ml',it[ML]&&it[ML][1]===470&&it[ML][8]===549,JSON.stringify(it[ML]));
  log('precio-a-consultar',it[PREG]&&it[PREG][1]===0&&it[PREG][6]===1,JSON.stringify(it[PREG]));
  const e1=p.errs;await p.context().close();
  // 2) la tienda como cliente (sin sesión)
  p=await page(b,S1,null);await p.goto(URL+'tienda.html#p/'+PREG);await p.waitForTimeout(2500);
  await p.evaluate(k=>{const e=document.querySelector(`[data-det="${k}"]`);if(e)e.click()},PREG).catch(()=>{});
  if(await p.$('#modal[hidden]'))await p.evaluate(()=>{location.hash='#catalogo'});
  await p.fill('input[type=search]',PREG).catch(()=>{});await p.waitForTimeout(800);
  await p.click(`[data-det="${PREG}"]`).catch(()=>{});await p.waitForTimeout(600);
  const tx=await p.$eval('#modal',e=>e.innerText).catch(()=>'');
  log('tienda-consultar',/Precio a consultar/.test(tx)&&/Pregunta el precio por WhatsApp/.test(tx),tx.slice(0,160).replace(/\s+/g,' '));
  log('cliente-no-edita',!/Solo tú \(dueño\)/.test(tx),'el cliente no ve el panel del dueño');
  const e2=p.errs;await p.context().close();
  // 3) la tienda con la sesión del dueño: le pone precio
  p=await page(b,S1);await p.goto(URL+'tienda.html');await p.waitForTimeout(2500);
  await p.fill('input[type=search]',PREG).catch(()=>{});await p.waitForTimeout(800);
  await p.click(`[data-det="${PREG}"]`);await p.waitForTimeout(800);
  const vis=await p.$('[data-ownsave]');log('dueño-ve-panel',!!vis,vis?'aparece el panel de edición':'no apareció');
  if(vis){await p.fill('#o-pr','777');await p.click('[data-ownsave]');await p.waitForTimeout(1200);
    const S3=await p.evaluate(()=>window.__S);const r=(S3['publico/inventario'].items||[]).map(x=>JSON.parse(x)).find(r=>r[0]===PREG);
    log('dueño-guarda',S3['precios/'+PREG]&&S3['precios/'+PREG].price===777&&r&&r[1]===777,JSON.stringify(S3['precios/'+PREG])+' tienda: '+JSON.stringify(r))}
  const errs=[...e1,...e2,...p.errs];log('sin-errores',!errs.length,errs.join(' | ')||'sin errores');
  await b.close();const ok=R.every(Boolean);console.log(ok?'Todo bien':'Hay fallas');process.exit(ok?0:1)})();
