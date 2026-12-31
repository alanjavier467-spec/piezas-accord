// Prueba: «‹ Regresar» y el botón atrás del teléfono vuelven un solo paso y al mismo lugar de la lista.
// Uso: python3 fuente/build_repo.py && python3 -m http.server 8767 &  node pruebas/regresar.js
const {chromium,devices}=require('playwright');const path=require('path'),fs=require('fs');const RZ=path.join(__dirname,'..');
const OWNER=JSON.parse(fs.readFileSync(RZ+'/fuente/config.json','utf8')).ownerEmail,D=JSON.parse(fs.readFileSync(RZ+'/data.json','utf8')).parts;
const R=[];const log=(k,ok,m)=>{R.push(!!ok);console.log((ok?'OK   ':'FALLA')+' '+k+' — '+m)};
const TH='data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==';
(async()=>{const b=await chromium.launch();const c=await b.newContext({...devices['Pixel 7'],serviceWorkers:'block'});
  for(const m of ['app','auth','firestore'])await c.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-'+m+'.js',r=>r.fulfill({path:path.join(__dirname,'mock',(m==='firestore'?'fs':m)+'.js'),contentType:'text/javascript'}));
  const hoy=new Date().toISOString();const pns=[...new Set(D.map(p=>p.pn))].slice(40,70);
  const S={'carros/A1':{code:'A1',year:'2018',def:'mala'},'config/negocio':{rev2mala:'x',mlAlt:1},'estado/A1':{m:{}},'indice/fotos':{v:1,ult:hoy,m:{}},'extras/x1':{name:'Pieza agregada uno',num:'XX-1',qty:1,status:'disponible',price:100,date:hoy,car:'A1'},'extras/x2':{name:'Pieza agregada dos',num:'XX-2',qty:1,status:'disponible',price:100,date:hoy,car:'A1'}};
  pns.forEach((pn,i)=>{S['estado/A1'].m[pn]={s:'quitada',n:1};S['fotos/f'+i]={pn,thumb:TH,date:hoy,car:'A1'};S['fotosfull/f'+i]={pn,img:TH};S['indice/fotos'].m['f'+i]={pn,date:hoy,car:'A1'}});
  const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('dialog',d=>d.accept());
  await p.addInitScript(([o,s])=>{window.__owner=o;window.__S=s},[OWNER,S]);await p.goto('http://localhost:8767/index.html?entrar');await p.waitForTimeout(2500);
  const w=ms=>p.waitForTimeout(ms||350);
  const donde=()=>p.evaluate(()=>{const s=document.querySelector('#sheet');if(s.hidden)return 'inicio';return (s.querySelector('.bar .hint')||{}).textContent+'|'+Math.round(s.scrollTop)+'|'+((s.querySelector('h2')||{}).textContent||'').slice(0,30)});
  const es=(d,t)=>d.includes(t);
  for(const [modo,atras] of [['botón Regresar',()=>p.click('#sheet [data-close]')],['atrás del teléfono',()=>p.goBack()]]){
    await p.click('#menu-btn');await w();await p.click('[data-nuevo]');await w();
    await p.evaluate(()=>{document.querySelector('#sheet').scrollTop=1500});await w();const l0=await donde();
    await p.evaluate(()=>[...document.querySelectorAll('#sheet [data-open]')][14].click());await w();const pz=await donde();
    await atras();await w();const l1=await donde();
    await p.evaluate(()=>[...document.querySelectorAll('#sheet [data-openx]')][0].click());await w();const ex=await donde();
    await atras();await w();const l2=await donde();await atras();await w();const mn=await donde();await atras();await w();const fin=await donde();
    log('un-paso ('+modo+')',es(l0,'Lo nuevo')&&!es(pz,'Lo nuevo')&&l1===l0&&!es(ex,'Lo nuevo')&&es(l2,'Lo nuevo')&&/men/i.test(mn)&&fin==='inicio',[l0,pz,l1,ex,l2,mn,fin].join('  →  '))}
  // pieza → agregar foto → regresar → pieza → regresar → lista
  await p.click('#menu-btn');await w();await p.click('[data-nuevo]');await w();await p.evaluate(()=>document.querySelector('#sheet [data-openx]').click());await w();const e1=await donde();
  await p.click('#sheet [data-intakefor]');await w();const f1=await donde();await p.click('#sheet [data-close]');await w();const e2=await donde();
  // ahora sí guarda la foto: la app vuelve sola a la pieza y Regresar lleva a la lista
  await p.click('#sheet [data-intakefor]');await w();const png=Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==','base64');
  await p.setInputFiles('#i-gal',{name:'a.png',mimeType:'image/png',buffer:png});await w(600);await p.click('[data-intsave]');await w(700);const e3=await donde();await p.click('#sheet [data-close]');await w();const l3=await donde();
  log('foto-y-regresar',es(f1,'foto')&&e2===e1&&e3.split('|')[2]===e1.split('|')[2]&&es(l3,'Lo nuevo'),[e1,f1,e2,e3,l3].join('  →  '));
  // cambiar de días no cuenta como un paso; borrar una pieza regresa a la lista
  await p.click('[data-nuevo="7"]');await w();await p.evaluate(()=>document.querySelector('#sheet [data-openx]').click());await w();await p.click('[data-delx]');await w(200);if(await p.$('[data-delx]'))await p.click('[data-delx]');await w(500);const l4=await donde();
  const d7=await p.evaluate(()=>(document.querySelector('[data-nuevo="7"]')||{getAttribute(){}}).getAttribute('aria-pressed'));await p.click('#sheet [data-close]');await w();const m4=await donde();await p.click('#sheet [data-close]');await w();
  log('borrar-y-dias',es(l4,'Lo nuevo')&&d7==='true'&&/men/i.test(m4)&&await donde()==='inicio',l4+'  →  '+m4+'  →  '+await donde());
  // desde el buscador: una pieza abre y cierra como siempre; cambiar de pestaña cierra todo
  await p.fill('input[type=search]',pns[3]);await w(500);await p.click('[data-open]');await w();await p.click('#sheet [data-close]');await w();const n1=await donde();
  log('buscador-igual',n1==='inicio',n1);
  await p.click('#menu-btn');await w();const bc=await p.$('[data-clientes],[data-clopen]');if(bc){await bc.click();await w();const c1=await donde();await p.click('#sheet [data-close]');await w();const c2=await donde();await p.click('#sheet [data-close]');await w();log('clientes-menu',c1!==c2&&/men/i.test(c2)&&await donde()==='inicio',c1+'  →  '+c2+'  →  '+await donde())}else log('clientes-menu',false,'no encontré el botón de clientes');
  log('sin-errores',!errs.length,errs.join(' | ')||'sin errores');
  await b.close();const ok=R.every(Boolean);console.log(ok?'Todo bien':'Hay fallas');process.exit(ok?0:1)})();
