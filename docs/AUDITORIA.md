# Registro de auditorías

Última auditoría: **2026-12-25**, commit revisado `4ef3567` (rama `main`). Anterior: 2026-11-30, `17641ed`.
Informe completo: documento "Auditoría Piezas Accord" en Claude.
Correcciones: rama `correcciones-2026-11-05`, detalle en `docs/CAMBIOS-2026-11-05.md`. Publicado el 2026-11-05 (versión 20261105-0235): reglas de Firestore primero, luego `main`. Respaldo previo descargado en la computadora de Alan.

## Pendientes

| ID | Nivel | Hallazgo | Estado | Prueba |
|---|---|---|---|---|
| C1 | Crítico | Se cobran piezas sin existencia o más de las que hay (`checkout`) | Publicado 2026-11-05 | `pruebas/auditoria.js` doble-venta, sobreventa |
| C2 | Crítico | Un lote ya subido reaparece en otro teléfono y revive piezas vendidas | Publicado 2026-11-05 | `pruebas/lote.js` |
| C3 | Crítico | El vendedor cambia el precio por línea y salta el tope de 10 % | Publicado 2026-11-05 | `pruebas/auditoria.js` vendedor-precio |
| C4 | Crítico | PIN de 4 dígitos; vendedor puede leer clientes y cambiar el WhatsApp de la tienda | Publicado 2026-11-05 | Revisión de reglas |
| I1 | Importante | Respaldo limitado a 2,000 ventas y 60 cortes | Publicado 2026-11-05 | Código `backup()` |
| I2 | Importante | Cancelar venta la borra sin rastro | Publicado 2026-11-05 | Código `delSale()` |
| I3 | Importante | La tienda puede publicarse con datos viejos de la caché | Publicado 2026-11-05 | Código `pubSync()` |
| I4 | Importante | "Todo en el carro" publica todo el catálogo como disponible | Publicado 2026-11-05 | `pruebas/auditoria.js` publico-def-esta |
| I5 | Importante | Todas las fotos se descargan al abrir la app (lecturas de Firestore) | Publicado 2026-11-05 (fotos por pantalla) | `pruebas/auditoria.js` fotos-indice, fotos-nuevas |
| I6 | Importante | Diagramas `p/` y `d/` nunca se actualizan en teléfonos | Publicado 2026-11-05 | `fuente/sw.js` |
| I7 | Importante | Clientes pueden editar sus puntos | Publicado 2026-11-05 | Reglas `clientes` |
| I8 | Importante | Accord 2021–2022 se trata como 2020 | Publicado 2026-11-05 | `pruebas/auditoria.js` accord-2021 |
| M1–M7 | Mejora | Historial, cantidad, solicitudes, restaurar, tienda sin señal, limpieza, pruebas | Publicado 2026-11-05 (M1–M7) | Ver CAMBIOS |
| N1 | Innovación | Apartar pieza | Publicado 2026-11-05 | `pruebas/auditoria.js` apartar |
| N2–N5 | Innovación | Utilidad por carro, QR, precios bajos, buscadas sin existencia | Pendiente | — |
| Cat-1 | Catálogo | 2018/2019 y piezas CVT asumidas iguales en 2.0T sin verificar | Pendiente (requiere catálogo Honda) | — |

## Script de revisión del catálogo

```bash
python3 - <<'E'
import json,collections
D=json.load(open('data.json'));P=D['parts']
c=collections.Counter(p['pn'] for p in P)
print('renglones',len(P),'números',len(c),'repetidos',sum(1 for v in c.values() if v>1))
print('sin inglés',sum(1 for p in P if not p['en']))
E
```

## 2026-11-09 — Fotos desaparecidas
La lista ligera `indice/fotos` quedó vacía: la app y la tienda mostraban 0 fotos aunque todas seguían en `fotos/`. Causa: la lista solo se completaba "de la última fecha en adelante" y no se rehacía nunca; además la app quitaba fotos de la lista cuando una lectura fallaba. Arreglo (rama `arregla-fotos-2026-11-09`): el dueño revisa la lista completa al abrir si está vacía y cada 24 h; ya no se borran fotos de la lista por una lectura fallida. Pruebas: `fotos-lista-vacia`, `fotos-no-borra`. No cambian las reglas.

## 2026-11-17 — Avísame cuando llegue y "por revisar" → dañadas
Rama `avisame-y-danadas`. (1) La tienda solo enseña lo confirmado: ya no hay "Por confirmar" y lo montado en el carro sale "Disponible". (2) En piezas sin existencia el cliente deja nombre, WhatsApp y correo (colección nueva `esperas`, **requiere publicar las reglas**). (3) Menú → "Clientes esperando piezas", agrupado por pieza, con WhatsApp ya escrito y "Atendido"; la ficha muestra quién espera. (4) Menú → "Pasar por revisar a dañadas": descarga respaldo y cambia todas de golpe. (5) En la ficha, "✅ La tengo · al carrito" en piezas dañadas / no está / por revisar. Cubre N5 (buscadas sin existencia). Pruebas: `pruebas/esperas.js`.

## 2026-11-23 — Mercado Libre y apps viejas
Pruebas `prueba`, `auditoria`, `lote` y `esperas`: todo OK. Cambios publicados en `main`:
- Enlace con Mercado Libre: tarjeta por pieza en la app (`config/negocio.ml`), lista pública aparte `publico/ml` (solo el dueño la escribe) y botón amarillo "Comprar en Mercado Libre" en la tienda. Al cobrar, el ticket avisa qué piezas pausar en ML.
- Números de ML como alternos (una vez, marca `config/negocio.mlAlt`).
- **Corregido:** la búsqueda no encontraba números alternos escritos con guiones.
- **Corregido:** una app con versión vieja seguía publicando `publico/inventario` y tapaba campos nuevos (la tienda perdía los enlaces de ML). Ahora la app que sabe que hay versión nueva no publica, y se actualiza sola si no hay carrito ni ventana abierta (una vez por versión, sin ciclo).
- Precios de 49 piezas igualados a Mercado Libre (desde la app, como dueño).
Pendiente (RECOMENDACIÓN): exigir `v >= 4` en las reglas de `publico/inventario` para bloquear del todo a las apps de antes de este cambio.

## 2026-11-30 — Auditoría completa (rama `auditoria-2026-11-30`)
Revisado: cambios desde `3f981a8` (buzón de quejas, piezas agregadas en varios carros, QR, fotos) + página publicada en vivo (versión 20261125-0151).
Pruebas `prueba`, `auditoria` (20), `lote`, `esperas`, `quejas`, `fotos-lista` y la nueva `extras-carros`: todo OK. Pendientes C1–C4, I1–I8, N1 siguen corregidos.

| ID | Tipo | Hallazgo | Estado |
|---|---|---|---|
| A30-1 | CONFIRMADO | En vivo, la app falló al guardar la tienda pública (`IndexedDB … Locally write mutations failed`) y no reintentaba: la tienda se quedaba vieja hasta el siguiente cambio | Corregido: reintenta sola 3 veces (15/30/45 s) y solo avisa si sigue fallando |
| A30-2 | CONFIRMADO | `og:image` relativo: WhatsApp/Facebook no muestran el logo al compartir la liga de la tienda | Corregido: dirección completa + `og:url` y `og:type` |
| A30-3 | CONFIRMADO | Piezas agregadas en varios carros salían "A2, A1" (orden de captura) | Corregido: orden A1, A2…, Bodega al final |
| A30-4 | CONFIRMADO | WhatsApp del buzón no limpiaba guiones/espacios del teléfono | Corregido |
| A30-5 | CONFIRMADO | `pruebas/lote.js` fallaba a veces por tiempo de espera fijo | Corregido: espera a que aparezca el botón |
| A30-6 | RIESGO | Las reglas no impiden que un vendedor con conocimientos cambie el precio de piezas agregadas (`extras`), los precios de `publico/inventario` o el subtotal de una venta (la app sí lo impide) | Pendiente (requiere cambiar reglas; pocas personas podrían) |
| A30-7 | RECOMENDACIÓN | Actualizar el SDK de Firebase 10.12.2 (los errores de IndexedDB están corregidos en versiones nuevas) | Pendiente: probar en teléfonos antes |
| A30-8 | RECOMENDACIÓN | Nombre mezclado (Piezas Accord / Yonke Chihuahua / Trío Accord) | Corregido 2026-11-30: todo es "Rey del Norte Autopartes" con logo nuevo |
| A30-9 | RECOMENDACIÓN | El QR se genera con un servicio externo (api.qrserver.com): sin internet no sale | Pendiente |
| Cat-2 | Catálogo | 69 números de parte repetidos, 34 piezas sin nombre en inglés | Sigue (sin cambio) |

## 2026-11-30 (noche) — Rey del Norte y precios
- Nombre, eslogan ("Si no lo tiene el Rey, no existe"), logo nuevo (`logo-rey.webp`, `logo-rey-sm.png`, `logo-rey-og.jpg`, íconos).
- Precio sugerido = % del precio nuevo de agencia (base 40%, se cambia en Menú → Precios). Antes: sugerido viejo +50%, con 499 piezas más caras que nuevas.

## 2026-11-30 (noche 2) — Precios en la tienda y edición del dueño
- Tienda: precio de ML menos su comisión (53 piezas, precios leídos de la cuenta de ML el 30-nov), o el precio guardado por el dueño; las demás "Precio a consultar" + botón "Pregunta el precio por WhatsApp". Ya no se muestran sugeridos.
- El dueño (correo principal o rol dueño) edita el precio desde la ficha de la tienda; se guarda en `precios/` o `config/negocio.mlp` y se actualiza `publico/inventario` al momento. Prueba `precios-tienda`.
- Corregido: buscar por número de parte en la tienda tronaba con piezas que tienen 2 números por versión (`y` con lista).

## 2026-11-30 (noche 3) — Fotos y portada
- Verificado en vivo: 148 fotos en `fotos/`, 148 en `indice/fotos`, 148 con `fotosfull` (1100 px). No se pierde ninguna (el arreglo del 25-nov funciona).
- Tienda: si la pieza tiene fotos reales, solo se enseñan esas (ya no el dibujo primero). 7 piezas sin dibujo de Honda ya no salen con imagen rota (📦).
- Portada y descripciones: Accord 2018–2022.
- Corregido: la ficha nunca cargaba la foto grande (`fotosfull`): comparaba vistas por objeto y la miniatura tapaba a la grande. Prueba `foto-grande`.

## 2026-12-25 — Auditoría de la tienda (rama `auditoria-2026-12-25`)
Revisado: cambios desde el 30-nov (ticket RONGTA y "Explorar el Accord" en 3D) + barrido de todas las pantallas de la tienda en tamaño celular (390) y computadora (1440): inicio, búsqueda, ficha, cotización, nosotros, privacidad, cuenta, quejas, reseña y 3D. Sin errores de consola, sin archivos faltantes, sin desbordes a lo ancho.
Pruebas (14): `prueba`, `auditoria`, `lote`, `esperas`, `quejas`, `fotos-lista`, `extras-carros`, `foto-grande`, `precios-tienda`, `clientes`, `varios-clientes`, `ticket-rongta`, `explorar3d` (449 piezas) y la nueva `cerrar-ficha`: todo OK. Reglas de Firestore: sin cambios desde el 30-nov.

| ID | Tipo | Hallazgo | Estado |
|---|---|---|---|
| D25-1 | CONFIRMADO | "‹ Regresar" y Esc de la ficha siempre retrocedían en el historial; si la ficha no tenía su marca (cerrar y abrir otra enseguida) el cliente salía de la tienda | Corregido en la rama (falta publicar): `cierraFicha()`; prueba `cerrar-ficha` (falla sin el arreglo) |
| D25-2 | CONFIRMADO | Al instalar en el teléfono la tienda se llamaba "Yonke Chihuahua" y la app "Piezas Accord" (`*.webmanifest`) | Corregido en la rama: "Rey del Norte Autopartes" / "Rey del Norte · Ventas" |
| D25-3 | CONFIRMADO | "‹ Regresar" de la ficha medía 21 px de alto (difícil de tocar) | Corregido en la rama: 40 px |
| D25-4 | RIESGO | El carro 3D cargaba la textura grande (4K) en teléfonos que no informan su memoria (iPhone) | Corregido en la rama: solo en pantallas grandes o equipos con 4 GB o más |
| D25-5 | RECOMENDACIÓN | En computadora la ficha deja la foto muy grande y el texto abajo; convendría foto a la izquierda y datos a la derecha | Pendiente |
| D25-6 | RECOMENDACIÓN | `logo-trio.png`, `logo-trio-sm.png` ya no se usan | Pendiente (borrar) |
| A30-6, A30-7, A30-9, Cat-1, Cat-2, N2–N4 | — | Sin cambio | Siguen pendientes |

## 2026-12-31 — La tienda no quedaba conectada con las ventas (rama `tienda-conectada`)
| ID | Estado | Qué pasaba | Arreglo |
|---|---|---|---|
| D31-1 | CONFIRMADO en vivo | Con la app abierta, `publico/inventario` se publicaba completa cada ~5 s sin cambios (Firestore regresa los campos en otro orden y la comparación nunca salía igual); gasta la cuota diaria | `pubTxt()` compara con los campos ordenados; fotos y piezas agregadas con la misma fecha se ordenan por id (4 piezas tenían fotos empatadas que cambiaban de lugar en cada vuelta) |
| D31-2 | CONFIRMADO en vivo | Con la base local del navegador dañada (`INTERNAL ASSERTION FAILED`), `setDoc` truena sin regresar promesa: no corría el plan B y la app no podía guardar nada | Plan B también en ese caso; `fsRota()`/`fsLimpia()` borran la copia dañada (solo si no hay cambios sin subir) y recargan una vez |
| D31-3 | CONFIRMADO en prueba | Si se guardaba el teléfono antes de 4 s de vender, la tienda no se publicaba | Se publica al ocultar la app y se revisa al volver |
| D31-4 | CONFIRMADO en vivo | Al mover una foto a otra pieza, su miniatura salía en blanco en ese equipo (la copia local solo traía el número) | Se pide completa a Firebase |
| D31-5 | CONFIRMADO con la librería real | La reparación se daba por fallida por un aviso pasajero («blocked») y el equipo se quedaba sin copia para trabajar sin señal | Espera hasta 4 s a que termine |

Pruebas nuevas: `tienda-conectada`, `venta-tienda` (vende y cancela las 39 piezas del lote con botones) y `base-real` (librería real de Firestore, sin tocar Firebase). Las 17: todo OK.
| D31-6 | CORREGIDO (pedido de Alan) | «‹ Regresar» desde una pieza abierta en «Lo nuevo» cerraba todo | Vuelve un solo paso y al mismo lugar de la lista, también con el atrás del teléfono. Prueba `regresar` |
