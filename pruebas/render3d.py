# Saca fotos del visor 3D con Firebase simulado.  Uso (con "python3 -m http.server 8767" corriendo):
#   python3 pruebas/render3d.py pasos.json /tmp/foto_ 1568 800
# pasos.json = lista de {"js": "código a correr en la página", "wait": milisegundos}; guarda /tmp/foto_0.jpg, _1.jpg…
import sys,asyncio,json,os
from playwright.async_api import async_playwright
RAIZ=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INV={'publico/inventario':{'v':3,'wa':'6140000000','cars':[{'code':'A1','year':'2018','ver':'18','color':'Rojo','foto':'','n':3}],
 'items':[json.dumps(['60211-TVA-A90ZZ',4500,1,'A1','','Usado',1]),json.dumps(['33100-TVA-A01',6800,1,'A1','','Usado',1]),json.dumps(['74101-TVA-A00',900,2,'A1','','Usado',1])],'xs':[]}}
async def run(steps,out,w=390,h=844,hash_='#accord'):
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROME') or None,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox'])
        ctx=await b.new_context(viewport={'width':w,'height':h},service_workers='block',device_scale_factor=1)
        for m in ['app','auth','firestore']:
            f=os.path.join(RAIZ,'pruebas','mock',('fs' if m=='firestore' else m)+'.js')
            await ctx.route('https://www.gstatic.com/firebasejs/10.12.2/firebase-'+m+'.js',lambda r,_q=None,f=f:r.fulfill(path=f,content_type='text/javascript'))
        pg=await ctx.new_page(); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.on('console',lambda m:errs.append('console: '+m.text[:300]) if m.type=='error' and 'GL Driver' not in m.text else None)
        await pg.add_init_script('window.__user=null;window.__S='+json.dumps(INV))
        await pg.goto('http://localhost:8767/tienda.html'+hash_)
        await pg.wait_for_function("document.querySelector('#x3dbox')&&document.querySelector('#x3dbox').__x3",timeout=120000)
        await pg.wait_for_timeout(1500)
        i=0
        for st in steps:
            if st.get('js'):
                r=await pg.evaluate(st['js'])
                if r is not None: print('->',str(r)[:1500])
            await pg.wait_for_timeout(st.get('wait',1100))
            if st.get('shot',True):
                await pg.screenshot(path=f'{out}{i}.jpg',type='jpeg',quality=78,full_page=st.get('full',False)); i+=1
        print('errores:',errs[:8])
        await b.close()
if __name__=='__main__':
    steps=json.loads(open(sys.argv[1]).read()); asyncio.run(run(steps,sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 390,int(sys.argv[4]) if len(sys.argv)>4 else 844))
