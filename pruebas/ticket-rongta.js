// Ticket como imagen para RONGTA (100×163 mm): se descarga la imagen y debe caber en una etiqueta.
const {chromium}=require('playwright');const path=require('path'),fs=require('fs');
const RAIZ=path.join(__dirname,'..');const MOCK=path.join(__dirname,'mock');
const OWNER=JSON.parse(fs.readFileSync(path.join(RAIZ,'fuente','config.json'),'utf8')).ownerEmail;
const OUT=path.join(__dirname,'capturas');fs.mkdirSync(OUT,{recursive:true});
const R=[];const log=(k,ok,msg)=>{R.push({k,ok,msg});console.log((ok?'OK   ':'FALLA')+' '+k+' — '+msg)};
const nombres=['Placa delantera de la cubierta inferior del motor','Ducto lateral izquierdo de la defensa delantera','Módulo bolsa de aire de cortina derecho','Juego de tapetes alfombra TPE Honda Accord 2018-2022 (delanteros y traseros)','Sujetador de la visera (negro profundo) *NH900L*','Faro izquierdo LED','Calavera derecha exterior','Espejo lateral izquierdo con direccional'];
function venta(n){const items=[];const g=['Pedro Coyote','Juan Pérez','Sin cliente'];for(let i=0;i<n;i++)items.push({pn:i%3?'74110-TVA-A0'+i:'',es:nombres[i%nombres.length],car:'',qty:1,price:400+i*137,cliN:g[i%3]});
  const grupos=g.map(n2=>{const t=items.filter(it=>it.cliN===n2).reduce((a,it)=>a+it.price,0);return {n:n2,sub:t,desc:0,total:t,puntos:Math.floor(t/100)}});const tot=items.reduce((a,it)=>a+it.price,0);
  return {items,grupos,sub:tot,desc:0,total:tot,pago:'Transferencia',cliente:'Varios: '+g.join(', '),date:'2026-12-19T19:30:00Z',by:'x',byName:'Alan',folio:'A86QNW'}}
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
  for(const n of [15,40]){const ctx=await b.newContext({viewport:{width:390,height:844},serviceWorkers:'block',acceptDownloads:true});
    for(const m of ['app','auth','firestore'])await ctx.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-'+m+'.js',r=>r.fulfill({path:path.join(MOCK,(m==='firestore'?'fs':m)+'.js'),contentType:'text/javascript'}));
    const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
    await p.addInitScript(([o,s])=>{window.__owner=o;window.__S=s},[OWNER,{'config/negocio':{nombre:'Rey del Norte Autopartes',tel:'614 000 0000'},'publico/inventario':{v:3,cars:[],items:[],xs:[]},'ventas/v1':venta(n)}]);
    await p.goto('http://localhost:8767/index.html?entrar');await p.waitForTimeout(2500);await p.click('button[data-tab="ventas"]');await p.waitForTimeout(300);await p.click('[data-ticket="v1"]');await p.waitForTimeout(300);
    const dls=[];p.on('download',d=>dls.push(d));await p.click('[data-tkrongta]');await p.waitForTimeout(1500);
    for(const d of dls){const f=path.join(OUT,'rongta-'+n+'-'+d.suggestedFilename());await d.saveAs(f)}
    log('piezas-'+n,dls.length===(n<=15?1:dls.length)&&dls.length>=1&&!errs.length,dls.length+' imagen(es)'+(errs.length?' errores: '+errs.join(' | '):''));await ctx.close()}
  await b.close();process.exit(R.every(r=>r.ok)?0:1)})();
