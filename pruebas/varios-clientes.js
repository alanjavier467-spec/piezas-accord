// Carrito con varios clientes: un ticket por cliente, o todo en un ticket separado por cliente (Firebase simulado).
const {chromium}=require('playwright');const path=require('path'),fs=require('fs');
const RAIZ=path.join(__dirname,'..');const MOCK=path.join(__dirname,'mock');
const OWNER=JSON.parse(fs.readFileSync(path.join(RAIZ,'fuente','config.json'),'utf8')).ownerEmail;
const URL='http://localhost:8767/';const OUT=path.join(__dirname,'capturas');fs.mkdirSync(OUT,{recursive:true});
const R=[];const log=(k,ok,msg)=>{R.push({k,ok,msg});console.log((ok?'OK   ':'FALLA')+' '+k+' — '+msg)};
const CART=[{pn:'',es:'Faro izquierdo',car:'',qty:1,price:'1500'},{pn:'',es:'Defensa',car:'',qty:1,price:'2000'},{pn:'',es:'Espejo',car:'',qty:1,price:'500'}];
const base=()=>({'config/negocio':{nombre:'Prueba'},'publico/inventario':{v:3,cars:[],items:[],xs:[]},
  'clientes/u1':{user:'juanito',name:'Juan Pérez',tel:'6141112222',puntos:5,compras:1},
  'fichas/f1':{name:'Pedro Coyote',tel:'6149998888',tipo:'Coyotero',av:{e:'🦊',c:'#b71c1c'},puntos:0,compras:0,created:'2026-12-01T00:00:00Z'}});
async function abre(b,state,ls){const ctx=await b.newContext({viewport:{width:390,height:844},serviceWorkers:'block'});
  for(const m of ['app','auth','firestore'])await ctx.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-'+m+'.js',r=>r.fulfill({path:path.join(MOCK,(m==='firestore'?'fs':m)+'.js'),contentType:'text/javascript'}));
  const p=await ctx.newPage();p.errs=[];p.on('pageerror',e=>p.errs.push(e.message));
  await p.addInitScript(([o,s,l])=>{window.__owner=o;window.__S=s;for(const k in l)localStorage.setItem(k,JSON.stringify(l[k]))},[OWNER,state,ls]);
  await p.goto(URL+'index.html?entrar');await p.waitForTimeout(2500);await p.click('button[data-tab="carrito"]');await p.waitForTimeout(300);return p}
async function asigna(p,i,q,sel){await p.click(`[data-lcli="${i}"]`);await p.waitForTimeout(200);await p.fill('#cliq',q);await p.waitForTimeout(500);await p.click(`[data-pickcli="${sel}"]`);await p.waitForTimeout(200)}
(async()=>{const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{});
  // A) todo en un ticket
  let p=await abre(b,base(),{comanda:CART});
  await asigna(p,0,'pedro','F:f1');await asigna(p,1,'juan','u1');
  const t=await p.textContent('#view');log('ui-grupos',/Hay 3 clientes/.test(t)&&/Pedro Coyote: \$1,500/.test(t)&&/Juan Pérez: \$2,000/.test(t),(t.match(/Hay \d clientes[^🧾]*/)||['no'])[0]);
  await p.screenshot({path:path.join(OUT,'varios-carrito.png'),fullPage:true});
  await p.click('[data-checkout="uno"]');await p.waitForTimeout(1200);let S=await p.evaluate(()=>window.__S);
  let V=Object.entries(S).filter(([k])=>k.startsWith('ventas/')).map(([,v])=>v);
  log('uno-una-venta',V.length===1&&V[0].grupos&&V[0].grupos.length===3&&V[0].total===4000,'ventas: '+V.length+', grupos: '+(V[0]&&V[0].grupos||[]).map(g=>g.n+' '+g.total).join(' / '));
  log('uno-puntos',S['fichas/f1'].puntos===15&&S['clientes/u1'].puntos===25&&S['clientes/u1'].compras===2,'Pedro '+S['fichas/f1'].puntos+' pts, Juan '+S['clientes/u1'].puntos+' pts');
  const tk=await p.textContent('#sheet .tk');
  log('uno-ticket',/— Pedro Coyote —/.test(tk)&&/Subtotal Pedro Coyote/.test(tk)&&/— Juan Pérez —/.test(tk)&&/— Sin cliente —/.test(tk),'ticket agrupado por cliente');
  await p.screenshot({path:path.join(OUT,'varios-ticket.png'),fullPage:true});
  await p.click('[data-close]');await p.waitForTimeout(200);await p.click('[data-delsale]');await p.waitForTimeout(150);await p.click('[data-delsale]').catch(()=>{});await p.waitForTimeout(500);S=await p.evaluate(()=>window.__S);
  log('uno-cancelar',S['fichas/f1'].puntos===0&&S['clientes/u1'].puntos===5,'tras cancelar: Pedro '+S['fichas/f1'].puntos+', Juan '+S['clientes/u1'].puntos);
  const e1=p.errs;
  // B) un ticket por cliente, con 10% de descuento
  p=await abre(b,base(),{comanda:CART,desc:{mode:'pct',pct:10,amt:'',target:''}});
  await asigna(p,0,'pedro','F:f1');await asigna(p,1,'juan','u1');await asigna(p,2,'juan','u1');
  await p.click('[data-checkout="sep"]');await p.waitForTimeout(1200);S=await p.evaluate(()=>window.__S);
  V=Object.entries(S).filter(([k])=>k.startsWith('ventas/')).map(([,v])=>v);const vp=V.find(v=>v.fichaId==='f1'),vj=V.find(v=>v.cliId==='u1');
  log('sep-ventas',V.length===2&&vp&&vj&&vp.total===1350&&vj.total===2250&&vp.desc+vj.desc===400,'Pedro '+(vp&&vp.total)+', Juan '+(vj&&vj.total));
  log('sep-puntos',S['fichas/f1'].puntos===13&&S['clientes/u1'].puntos===27,'Pedro '+S['fichas/f1'].puntos+', Juan '+S['clientes/u1'].puntos);
  log('sin-errores',!e1.length&&!p.errs.length,[...e1,...p.errs].join(' | ')||'ninguno');
  await b.close();process.exit(R.every(r=>r.ok)?0:1)})();
