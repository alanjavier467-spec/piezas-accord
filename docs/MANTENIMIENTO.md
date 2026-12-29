# Cómo mantener la página sin depender de nadie

Escrito el 2026-12-28. Para Alan, o para cualquier persona o asistente que retome el proyecto.

## Lo que sigue funcionando solo

La tienda y la app **no dependen de Claude ni de ningún plan de Claude**. Viven en dos servicios:

| Servicio | Qué hace | Cuenta |
|---|---|---|
| GitHub Pages | Guarda y muestra las páginas (`alanjavier467-spec/piezas-accord`, rama `main`) | La cuenta de GitHub de Alan |
| Firebase (Firestore + Authentication) | Guarda inventario, fotos, clientes, ventas y cuentas | El proyecto de Firebase de Alan |

Mientras esas dos cuentas existan y Alan pueda entrar, la página sigue igual.

## Lo que Alan debe cuidar

1. **No perder la entrada a GitHub ni a Google/Firebase.** Tener a la mano el correo, la contraseña y los códigos de recuperación de las dos cuentas. Si se pierde una, se pierde el control de la página.
2. **Respaldo de los datos una vez al mes.** En la app: *Menú → Respaldo*. Guardar el archivo en la computadora y en otro lugar (USB o nube). Trae datos privados: no compartirlo.
3. **Límites del plan gratis de Firebase.** Si un día la tienda deja de cargar piezas o la app no guarda, revisar en la consola de Firebase la pestaña de uso. Lo que más ocupa espacio son las fotos.
4. **El inventario público va en un solo documento** (`publico/inventario`), y Firestore no acepta documentos de más de 1 MB. Con muchos miles de piezas publicadas la app avisaría "No se pudo actualizar la tienda". La solución sería partirlo en varios documentos.
5. **El código QR de la tienda** lo dibuja un servicio ajeno y gratuito (`api.qrserver.com`). Si ese servicio cierra, solo falla la pantalla del QR; conviene guardar ya la imagen del QR.
6. **Cambiar la dirección de la página** (cuenta de GitHub, nombre del proyecto o dominio propio) rompe los enlaces, los QR impresos y las apps instaladas, y hay que dar de alta la dirección nueva en Firebase Authentication.

## Cómo hacer un cambio

1. Bajar el proyecto de GitHub y trabajar en una rama nueva.
2. Cambiar solo dentro de `fuente/`. No tocar a mano `index.html`, `tienda.html`, `sw.js`, `firestore.rules` ni `version.json`.
3. Armar: `python3 fuente/build_repo.py`.
4. Probar con Firebase simulado (nunca con el real): `python3 -m http.server 8767` y luego `node pruebas/prueba.js` y las demás pruebas de `pruebas/`.
5. Unir la rama a `main` y subirla. GitHub publica solo en uno o dos minutos; los teléfonos se actualizan al volver a abrir.

Para regresar a una versión anterior: en GitHub, revertir el último cambio de `main`.

## El carro 3D ("Explorar el Accord")

Todo lo necesario está dentro del proyecto; no hace falta ninguna carpeta externa.

| Qué | Dónde |
|---|---|
| Visor (girar, tocar piezas) | `fuente/explorar3d/main.js`, `estilo.css` |
| Qué pieza hay detrás de cuál | `fuente/explorar3d/capas.py` |
| Escaneo original del carro | `fuente/explorar3d/modelo/2018_honda_accord.glb` |
| Corte en piezas, vidrios, molduras, pintura | `fuente/explorar3d/modelo/` (`cut.py`, `extras.py`, `export.py`) |
| Lo que ve el cliente | `x3d/` (se genera) |

Preparar una vez: `npm install` y `pip install -r fuente/explorar3d/modelo/requisitos.txt`.

- Cambió solo el visor o el mapa de capas: `npm run build3d`
- Cambió la forma o la pintura del carro: `npm run modelo3d` (tarda unos minutos)
- Revisar: `node pruebas/explorar3d.js`
- Sacar fotos del visor: `python3 pruebas/render3d.py pasos.json /tmp/foto_ 1568 800`

Comprobado el 2026-12-28: desde una copia limpia del proyecto, `npm run modelo3d` vuelve a producir exactamente los mismos archivos de `x3d/`.

**Obligatorio:** el crédito "2018 Honda Accord por roflowhale (CC BY 4.0)" debe seguir visible debajo del visor.

## Pendientes conocidos del carro 3D

Ondas del escaneo en la lámina, zonas pálidas en el cofre, parche gris detrás de las ruedas traseras, espejos/manijas/rines/calaveras tal como salen del escaneo, triangulito junto a la luz de niebla, emblemas con una "H" genérica, nunca probado en un celular real. Los de la tienda y la app están en `docs/AUDITORIA.md`.
