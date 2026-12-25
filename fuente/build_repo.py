"""Arma la página publicable a partir de fuente/.
Uso (desde la raíz del repositorio):  python3 fuente/build_repo.py
Lee fuente/config.json (copia de config.example.json con tus datos de Firebase)."""
import json,time,sys,os
F='fuente/'
if not os.path.exists(F+'config.json'):
    sys.exit('Falta fuente/config.json: copia fuente/config.example.json como config.json y llena tus datos de Firebase.')
C=json.load(open(F+'config.json',encoding='utf-8'));CFG=C['firebase'];OWNER=C['ownerEmail']
V=time.strftime('%Y%m%d-%H%M')
css=open(F+'app.css',encoding='utf-8').read()+open(F+'extra.css',encoding='utf-8').read()
# buscador compartido (app y tienda) con la lista de sinónimos
SIN=json.load(open(F+'sinonimos.json',encoding='utf-8'));SIN.pop('_nota',None)
BUS=open(F+'busqueda.js',encoding='utf-8').read().replace('__SINONIMOS__',json.dumps(SIN,ensure_ascii=False))
QZ=open(F+'quejas.js',encoding='utf-8').read()
# versión de los archivos del carro 3D (x3d/): cambia solo cuando cambian, para que el teléfono no los vuelva a bajar en cada actualización
import hashlib
X3V=hashlib.md5(b''.join(open('x3d/'+f,'rb').read() for f in ('explorar3d.js','capas.json','accord.glb','tex2k.webp','tex4k.webp','mask.png'))).hexdigest()[:10]
def fill(t):return t.replace('__X3V__',X3V).replace('__QUEJAS__',QZ).replace('__BUSQUEDA__',BUS).replace('__CSS__',css).replace('__FBCONFIG__',json.dumps(CFG)).replace('__VERSION__',V).replace('__OWNER_EMAIL__',OWNER)
open('index.html','w',encoding='utf-8').write(fill(open(F+'index.tpl.html',encoding='utf-8').read()))
open('tienda.html','w',encoding='utf-8').write(fill(open(F+'tienda.tpl.html',encoding='utf-8').read()))
open('sw.js','w').write(open(F+'sw.js').read().replace('__VERSION__',V))
open('firestore.rules','w',encoding='utf-8').write(open(F+'firestore.rules',encoding='utf-8').read().replace('__OWNER_EMAIL__',OWNER))
json.dump({'v':V},open('version.json','w'))
print(V)
