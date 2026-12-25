// Cerrar la ficha nunca debe sacar al cliente de la tienda (antes, "Regresar" siempre retrocedía en el historial).
// Uso: python3 -m http.server 8767 &  node pruebas/cerrar-ficha.js
const {chromium}=require('playwright');const path=require('path');
const URL='http://localhost:8767/';const res=[];const ok=(n,c,d)=>{res.push(c);console.log((c?'OK   ':'FALLA')+' '+n+' — '+d)};
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});const errs=[];
  const ctx=await b.newContext({viewport:{width:390,height:844},serviceWorkers:'block'});
  for(const m of ['app','auth','firestore'])await ctx.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-'+m+'.js',r=>r.fulfill({path:path.join(__dirname,'mock',(m==='firestore'?'fs':m)+'.js'),contentType:'text/javascript'}));
  const t=await ctx.newPage();t.on('pageerror',e=>errs.push(e.message));
  await t.addInitScript(()=>{window.__user=null;window.__S={'publico/inventario':{v:3,wa:'6140000000',cars:[{code:'A1',year:'2018',ver:'Sport 1.5T',color:'Rojo',foto:'',n:2}],
    items:[JSON.stringify(['33100-TVA-A01',6800,1,'A1','','Usado',1]),JSON.stringify(['74101-TVA-A00',900,1,'A1','','Usado',1])],xs:[]}}});
  await t.goto('about:blank');await t.goto(URL+'tienda.html');await t.waitForTimeout(2500);
  // 1) abrir y cerrar normal
  await t.evaluate(()=>document.querySelector('[data-det]').click());await t.waitForTimeout(600);
  await t.evaluate(()=>document.querySelector('#modal [data-close]').click());await t.waitForTimeout(600);
  ok('cerrar-normal',await t.evaluate(()=>document.querySelector('#modal').hidden)&&t.url().includes('tienda.html'),'la ficha se cierra y sigue en la tienda');
  // 2) cerrar y abrir otra enseguida, y volver a cerrar: antes esto sacaba de la tienda
  await t.evaluate(()=>document.querySelector('[data-det]').click());await t.waitForTimeout(600);
  await t.evaluate(()=>{document.querySelector('#modal [data-close]').click();[...document.querySelectorAll('[data-det]')].pop().click()});await t.waitForTimeout(800);
  await t.evaluate(()=>{const x=document.querySelector('#modal [data-close]');if(x)x.click()}).catch(()=>{});await t.waitForTimeout(800);
  ok('cerrar-rapido',t.url().includes('tienda.html'),'dirección: '+t.url().slice(-30));
  // 3) con Escape
  await t.evaluate(()=>document.querySelector('[data-det]').click()).catch(()=>{});await t.waitForTimeout(600);
  await t.keyboard.press('Escape');await t.waitForTimeout(600);
  ok('cerrar-escape',t.url().includes('tienda.html')&&await t.evaluate(()=>document.querySelector('#modal').hidden),'se cierra con Esc');
  ok('sin-errores',!errs.length,errs.join(' | ')||'ninguno');
  await b.close();console.log(res.every(Boolean)?'Todo bien':'HAY FALLAS');process.exit(res.every(Boolean)?0:1)})();
