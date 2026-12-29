#!/bin/sh
# Vuelve a armar el carro 3D completo (x3d/) a partir del escaneo original.
# Uso, desde la carpeta del proyecto:   sh fuente/explorar3d/modelo/armar.sh
# Antes, una sola vez:   npm install   y   pip install -r fuente/explorar3d/modelo/requisitos.txt
# Con TODO=1 repite también el corte del escaneo (solo hace falta si se cambió cut.py).
set -e
cd "$(dirname "$0")"; M=$(pwd); R=$(cd ../../.. && pwd); T="$R/node_modules/.bin/gltf-transform"
mkdir -p out
if [ ! -f out/cut.pkl ] || [ -n "$TODO" ]; then
  echo "1/4 cortando el escaneo en piezas…"
  python3 prep.py >/dev/null; python3 ortho.py >/dev/null; python3 cut.py >/dev/null
fi
echo "2/4 armando el carro…"
cd out && python3 "$M/export.py" accord_raw.glb | tail -1
echo "3/4 aligerando…"
"$T" weld accord_raw.glb t1.glb >/dev/null 2>&1
"$T" simplify t1.glb t2.glb --ratio ${RATIO:-0.6} --error 0.0003 --lock-border true >/dev/null 2>&1
"$T" merge t2.glb accord_raw_extras.glb t3.glb --merge-scenes true >/dev/null 2>&1
"$T" meshopt t3.glb accord.glb --level medium >/dev/null 2>&1
cp accord.glb tex2k.webp tex4k.webp mask.png "$R/x3d/"
echo "4/4 armando la página…"
cd "$R" && npm run -s build3d >/dev/null
echo "Listo. Probar con: python3 -m http.server 8767   y   node pruebas/explorar3d.js"
