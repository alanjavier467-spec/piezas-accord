// Prueba: una pieza agregada con foto que está en varios carros (registros con "grupo").
// Vender la del carro A2 descuenta solo esa; la tienda publica una sola entrada con la suma y los carros correctos.
// Uso: python3 fuente/build_repo.py && python3 -m http.server 8767 &  node pruebas/extras-carros.js
const {chromium}=require('playwright');const path=require('path'),fs=require('fs');
const OWNER=JSON.parse(fs.readFileSync(path.join(__dirname,'..','fuente','config.json'),'utf8')).ownerEmail;
const R=[];const log=(k,ok,m)=>{R.push(ok);console.log((ok?'OK   ':'FALLA')+' '+k+' — '+m)};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
  const c=await b.newContext({viewport:{width:390,height:844},serviceWorkers:'block'});
  for(const m of ['app','auth','firestore'])await c.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-'+m+'.js',r=>r.fulfill({path:path.join(__dirname,'mock',(m==='firestore'?'fs':m)+'.js'),contentType:'text/javascript'}));
  const S={'config/negocio':{nombre:'Prueba'},'publico/inventario':{v:3,cars:[{code:'A1'}],items:[],xs:[]},
    'carros/A1':{code:'A1',year:'2018',def:'falta'},'carros/A2':{code:'A2',year:'2019',def:'falta'},
    'extras/r1':{name:'Moldura de prueba',num:'X-1',cond:'Usado',car:'A1',qty:1,status:'disponible',price:500,date:'2026-11-20T00:00:00Z'},
    'extras/r2':{grupo:'r1',name:'Moldura de prueba',num:'X-1',cond:'Usado',car:'A2',qty:2,status:'disponible',price:500,date:'2026-11-21T00:00:00Z'}};
  const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
  await p.addInitScript(([o,s])=>{window.__owner=o;window.__S=s},[OWNER,S]);
  await p.goto('http://localhost:8767/index.html?entrar');await p.waitForTimeout(2500);
  const lista=await p.$$eval('#view [data-openx]',e=>e.map(x=>x.textContent.replace(/\s+/g,' ')));
  log('una-entrada',lista.length===1&&/A1, A2/.test(lista[0])&&/×3/.test(lista[0]),JSON.stringify(lista));
  await p.click('#view [data-openx]');await p.waitForTimeout(400);
  await p.click('[data-addx="r2"]');await p.waitForTimeout(300);await p.click('[data-close]').catch(()=>{});
  await p.click('[data-tab="carrito"]');await p.waitForTimeout(400);await p.click('[data-checkout]');await p.waitForTimeout(1200);
  let S2=await p.evaluate(()=>window.__S);
  log('descuenta-el-carro',S2['extras/r2'].qty===1&&S2['extras/r1'].qty===1,`A1: ${S2['extras/r1'].qty}, A2: ${S2['extras/r2'].qty}`);
  await p.waitForTimeout(5000);S2=await p.evaluate(()=>window.__S);
  const xs=(S2['publico/inventario'].xs||[]).map(x=>JSON.parse(x));
  log('tienda-suma',xs.length===1&&xs[0][0]==='r1'&&xs[0][4]===2&&xs[0][5]==='A1,A2',JSON.stringify(xs));
  log('sin-errores',!errs.length,errs.join(' | ')||'sin errores');
  await b.close();const ok=R.every(Boolean);console.log(ok?'Todo bien':'Hay fallas');process.exit(ok?0:1)})();
