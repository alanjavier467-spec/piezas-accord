// Prueba de "Explorar el Accord" en 3D, sin internet y con Firebase simulado.
// Abre la tienda en tamaño de teléfono, espera el carro, recorre TODAS las piezas del mapa y revisa que cada una enseñe sus dos botones.
// Uso, desde la raíz:  python3 fuente/build_repo.py && python3 -m http.server 8767 &  node pruebas/explorar3d.js
const {chromium}=require('playwright');const path=require('path'),fs=require('fs');
const OUT=path.join(__dirname,'capturas');fs.mkdirSync(OUT,{recursive:true});const URL='http://localhost:8767/';
(async()=>{const b=await chromium.launch(Object.assign({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']},process.env.CHROME?{executablePath:process.env.CHROME}:{}));const errs=[];
  const ctx=await b.newContext({viewport:{width:390,height:844},serviceWorkers:'block'});
  for(const m of ['app','auth','firestore'])await ctx.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-'+m+'.js',r=>r.fulfill({path:path.join(__dirname,'mock',(m==='firestore'?'fs':m)+'.js'),contentType:'text/javascript'}));
  const t=await ctx.newPage();t.on('pageerror',e=>errs.push(e.message));
  await t.addInitScript(()=>{window.__user=null;window.__S={'publico/inventario':{v:3,wa:'6140000000',cars:[{code:'A1',year:'2018',ver:'18',color:'Rojo',foto:'',n:1}],items:[JSON.stringify(['33100-TVA-A01',6800,1,'A1','','Usado',1])],xs:[]}}});
  await t.goto(URL+'tienda.html#accord');
  await t.waitForFunction(()=>{const e=document.querySelector('#x3dbox');return e&&e.__x3},null,{timeout:120000});await t.waitForTimeout(1500);
  await t.screenshot({path:path.join(OUT,'explorar3d.png')});
  const r=await t.evaluate(()=>{const x=document.querySelector('#x3dbox').__x3._dbg;let n=0;const mal=[];
    for(const md of ['ext','mot','int']){x.modo(md);for(const id in x.porId){const k=x.real(x.porId[id]);if(k.modo!==md)continue;try{x.irA(k);n++;const h=document.querySelector('.x3-hoja');
      if(!h.querySelector('.x3-dos'))mal.push('sin botones: '+id);const e=h.querySelector('[data-esta]');if(e){e.click();const p=h.querySelector('[data-pieza]');if(p)p.click();if(!h.querySelector('.x3-dos'))mal.push('ficha sin botones: '+id)}}catch(e){mal.push(id+': '+e.message)}}}
    x.modo('ext');return {n,mal,ancho:document.documentElement.scrollWidth}});
  if(r.n<300)errs.push('el mapa trae muy pocas piezas: '+r.n);if(r.ancho>390)errs.push('la página se desborda a lo ancho: '+r.ancho);errs.push(...r.mal);
  // toque real en el centro del carro
  const c=await t.locator('#x3dbox canvas').boundingBox();await t.mouse.click(c.x+c.width/2,c.y+c.height*0.5);await t.waitForTimeout(1200);
  if(!await t.evaluate(()=>!!document.querySelector('#x3dbox').__x3._dbg.st.sel))errs.push('al tocar el carro no se eligió ninguna pieza');
  await t.screenshot({path:path.join(OUT,'explorar3d-pieza.png')});
  console.log(errs.length?'Errores:\n'+errs.join('\n'):'Sin errores. Piezas del mapa recorridas: '+r.n);
  await b.close();process.exit(errs.length?1:0)})();
