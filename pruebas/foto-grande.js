// Prueba: en la ficha de la tienda se ve la foto real en tamaño grande (fotosfull), no la miniatura,
// y si la pieza tiene foto real ya no se enseña el dibujo de Honda.
// Uso: python3 fuente/build_repo.py && python3 -m http.server 8767 &  node pruebas/foto-grande.js
const {chromium}=require('playwright');const path=require('path');
const R=[];const log=(k,ok,m)=>{R.push(ok);console.log((ok?'OK   ':'FALLA')+' '+k+' — '+m)};
const PN='80315-TVA-A01';
const px=(w,h,c)=>`data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><rect width="100%" height="100%" fill="${c}"/></svg>`)}`;
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
  const c=await b.newContext({viewport:{width:390,height:844},serviceWorkers:'block'});
  for(const m of ['app','auth','firestore'])await c.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-'+m+'.js',r=>r.fulfill({path:path.join(__dirname,'mock',(m==='firestore'?'fs':m)+'.js'),contentType:'text/javascript'}));
  const S={'publico/inventario':{v:3,pc:1,cars:[{code:'A1',year:'2018'}],items:[JSON.stringify([PN,500,1,'A1','f1','Usado',0,1,0,0])],xs:[]},
    'fotos/f1':{pn:PN,thumb:px(200,114,'#888')},'fotosfull/f1':{pn:PN,img:px(1100,627,'#246')}};
  const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
  await p.addInitScript(s=>{window.__S=s;window.__user=null},S);
  await p.goto('http://localhost:8767/tienda.html');await p.waitForTimeout(2500);
  await p.fill('#q',PN).catch(()=>{});await p.waitForTimeout(800);await p.click(`[data-det="${PN}"]`);await p.waitForTimeout(1500);
  const r=await p.$$eval('#bigph img',a=>a.map(i=>({cls:i.className,w:i.naturalWidth})));
  log('solo-foto-real',r.length===1&&r[0].cls==='real','vistas: '+JSON.stringify(r));
  log('foto-grande',r[0]&&r[0].w===1100,'ancho de la foto: '+(r[0]&&r[0].w));
  log('sin-errores',!errs.length,errs.join(' | ')||'sin errores');
  await b.close();const ok=R.every(Boolean);console.log(ok?'Todo bien':'Hay fallas');process.exit(ok?0:1)})();
