# Cómo se armó el carro 3D (x3d/accord.glb)

No hace falta volver a correr esto para usar la tienda. Queda guardado por si un día se quiere cambiar un corte o rehacer el carro.

1. Carro original: "2018 Honda Accord" por roflowhale, escaneo 3D de un Accord Sport real (Sketchfab, licencia CC BY 4.0). Se baja en formato GLB con textura 4k.
2. `prep.py` y `ortho.py` juntan el escaneo y sacan vistas medidas (lado, arriba, frente, atrás) para ubicar las uniones de las piezas.
3. `cut.py` corta el carro en piezas con nombre (cofre, salpicaderas, puertas, fascias, vidrios, faros, ruedas…). Los contornos de cada pieza están al inicio del archivo, en metros.
4. `extras.py` agrega lo que el escaneo no trae: frenos, bajos, motor e interior (figuras sencillas).
5. `export.py` arma el GLB. Luego se aligera con gltf-transform:
   `weld` → `simplify --ratio 0.6 --error 0.0003 --lock-border true` → `webp --quality 88` → `meshopt --level medium`.

Las rutas dentro de los scripts apuntan a la carpeta de trabajo donde se hizo (`/home/claude/scan`); hay que ajustarlas si se vuelven a usar.
