---
name: edicion-goats-academy
description: Edición Pro IA de GOATS Academy. Hace anuncios y reels verticales 9:16 con video IA por ApiMart (Wan 3.0, Veo 3.1, Gemini Omni, Muse) y los edita con el estilo que vende - réplica plano por plano de un anuncio ganador, presupuesto antes de gastar, voces nativas en rioplatense, verificación con Whisper, corte de silencios y trabadas, borrado de subtítulos quemados, subtítulos con palabra resaltada fuera de la cara, gancho, música con sidechain y control de calidad cuadro a cuadro. ACTIVAR cuando el usuario diga "edición goats", "edición pro IA", "hacé este anuncio con IA", "replicá este anuncio", "copiá este ad plano por plano", "sacale los silencios", "borrale los subtítulos", "ponele subtítulos", "editá este reel", "conectá ApiMart" o pase un video de referencia para hacer otro igual.
---

# Edición GOATS Academy · Edición Pro IA

Kit para hacer anuncios con IA que **se vean caros y vendan**: se copia lo que ya funciona, se gasta solo lo necesario y nada sale sin revisar.

Scripts en `scripts/` (Python 3 + ffmpeg). Reglas finas en `referencias/`:
- `referencias/modelos-apimart.md` → qué modelo usar, precios y mañas de cada uno.
- `referencias/reglas-de-video.md` → todo lo que aprendimos a los golpes (leer antes de entregar).
- `referencias/estilo-textos.md` → subtítulos, gancho, banners y tarjetas.

## 0. Preparación (una sola vez por compu)

1. Correr `bash scripts/instalar.sh` → instala ffmpeg, whisper y un entorno Python en `~/.venvs/goats` (pillow, numpy, opencv, faster-whisper).
2. La clave de ApiMart va en la variable de entorno `APIMART_API_KEY` (en `~/.zshrc`). **Nunca** escribirla en archivos del proyecto, scripts ni en el chat. Si los comandos no la ven, correrlos con `zsh -ic "..."`.
3. Comprobar: `zsh -ic "~/.venvs/goats/bin/python scripts/apimart.py saldo"` → tiene que mostrar el saldo en US$.

**En la nube (Claude Code web, Linux):** no hay `~/.zshrc` ni hace falta `zsh -ic`. La clave se guarda como secreto de red de `api.apimart.ai` en el entorno y la conexión la agrega sola; a los comandos se les pasa un relleno: `APIMART_API_KEY=proxy-injected $PY $S/apimart.py saldo`. El entorno también tiene que permitir `catbox.moe` (subida de imágenes, quedan en una URL pública) y el host desde donde ApiMart entrega los resultados.

Variables de uso: `PY=~/.venvs/goats/bin/python` y `S=<carpeta de esta skill>/scripts`.

## Preferencias del usuario (valen siempre, salvo que pida otra cosa)
- **Formato 9:16 y entrega en 480×854.**
- **Tomas donde la persona se ve y habla: Wan 3.0 en 480P, por ApiMart** (`--modelo wan --res 480p`, ya es el valor por defecto). Nunca mandar una toma sin resolución: ApiMart cobraría 1080P. Otro modelo, 720p/1080p o `wan3.0-video-prime`, solo si el usuario lo aprueba.
- **Tomas sin nadie hablando (comida, manos, producto):** `--modelo muse`, lo más barato; llevar a 480×854. Si sale mal, proponer otra opción antes de gastar.
- **Imágenes:** las hace el usuario en Google Flow (Nano Banana 2); pasarle los textos, no generarlas por ApiMart sin su OK.
- **Gastar lo menos posible:** duración justa por toma, reutilizar planos e imágenes, y retomar solo lo que de verdad falla.
- **No generar nada sin el OK explícito del usuario.**
- Llevar cada toma a 480×854 **antes** de montar y poner textos, para que las letras salgan nítidas:
  `ffmpeg -i toma.mp4 -vf "scale=480:854:force_original_aspect_ratio=increase:flags=lanczos,crop=480:854,setsar=1" -c:v libx264 -crf 18 -c:a copy toma_480.mp4`

## 1. Flujo de un anuncio con IA

### Paso 1 · Desarmar la referencia (nunca saltear)
Si hay un anuncio de referencia, se copia **tal cual, plano por plano**. La transcripción sola NO alcanza: en el audio no se ven el auto, la peluquería o la pileta.
```
$PY $S/referencia.py ref.mp4 proyecto/ref
```
Genera: `cortes.json` (cada plano con inicio, fin y cuadro del medio), hojas de contacto `hoja_*.jpg` y `transcripcion.txt`. Mirar TODAS las hojas y armar la lista de planos: quién está, dónde, qué hace, qué dice, encuadre (general/medio/primer plano). Los fundidos suaves a veces no se detectan: si un plano dura mucho, mirarlo con `UMBRAL=0.12`.

### Paso 2 · Guion y lista de tomas
- Mismo orden, mismos golpes, mismas escenas que el original; solo se cambia lo pedido (país, producto, ciudad).
- Diálogo en **rioplatense con voseo** (vos, tenés, mirá). Nada de español neutro («vale», «tío», «coger»).
- Guiones fuertes: no suavizar el ángulo que vende. Único límite fijo: ningún personaje manda a dejar una medicación.
- Cada toma ≤ 10 s y **una sola persona que habla por toma** (los modelos cambian quién dice qué si hablan dos).
- ~2,5 palabras por segundo. Línea larga → partirla en dos tomas.

### Paso 3 · Presupuesto ANTES de generar
Calcular y pasarle al usuario el costo completo (imágenes + todas las tomas + un 30 % de retomas) y el saldo actual. **No generar nada sin su OK.** No ahorrar de formas que rompan el resultado (fotos con zoom en vez de video, una cara distinta por escena, mezclar modelos que no pegan). Sí ahorrar reutilizando: planos repetidos, el mismo personaje en varias variantes, clips reales del cliente en vez de IA.

### Paso 4 · Personajes y escenas (imágenes)
- Un retrato fijo por personaje, aprobado, y **siempre las mismas referencias** para que la cara no cambie.
- Cada escena = primer cuadro de la toma, armado con los retratos como referencia.
```
$PY $S/apimart.py imagen --prompt "..." --ref retrato.png --out img/escena_A.png
```
Mirar cada imagen antes de animarla (caras, manos, gente de más, texto inventado).

### Paso 5 · Tomas de video
```
$PY $S/apimart.py video --modelo wan --res 480p --img img/escena_A.png --seg 6 --prompt "..." --out clips/A1.mp4
```
- El diálogo va **dentro del prompt, entre comillas, exacto**, para que el personaje hable con su voz nativa y labios sincronizados. Nada de voz aparte + lip-sync: se nota falso.
- Describir la voz igual en todas las tomas del personaje («voz grave de hombre de 70 años, porteño, pausado»).
- Correr las tomas en paralelo (`&` en bash o un loop con `xargs -P 6`). Si el filtro bloquea una toma, no cobra: reformular y reintentar.
- Si se corta la descarga, **bajarla de nuevo, nunca regenerar** (sería pagar dos veces).

### Paso 6 · Verificar cada toma
```
$PY $S/verificar.py clips/ guion_tomas.json
```
Compara lo que dice cada toma (Whisper) con el texto pedido. Rehacer solo si faltan palabras que importan o cambió la cara. Errores de transcripción sueltos («salil» por «S-alil») no son motivo de retoma.

### Paso 7 · Montaje y edición
Unir las tomas en orden y aplicar la edición (sección 2). Recortar el aire de cada toma: que ningún personaje se quede mudo mirando a cámara.

### Paso 8 · Control de calidad y entrega
```
$PY $S/hoja.py FINAL.mp4
```
Mirar la hoja completa (caras que cambian, cuadros rotos, texto sobre la cara, planos que faltan vs. el original). Escuchar el arranque y el final. Recién ahí entregar, con: duración, costo real gastado y saldo que queda.

## 2. Edición (sirve también para videos grabados)

| Qué | Comando | Notas |
|---|---|---|
| Sacar silencios | `$PY $S/silencios.py in.mp4 out.mp4` | -34 dB, deja 0,08 s de aire después de la última palabra. Nunca cortar palabras. Microcortes < 0,18 s y tramos < 0,6 s se ven trabados: el script los evita. |
| Trabadas / frases repetidas | `$PY $S/silencios.py in.mp4 out.mp4 --quitar 12.3-14.1,30.0-31.2` | Leer la transcripción, marcar a mano las repeticiones y pasarlas en `--quitar`. |
| Borrar subtítulos quemados | `$PY $S/borrar_subs.py in.mp4 out.mp4 --franja 0.62-0.85` | Borra letras blancas/amarillas con borde en esa franja (alto del video, 0 = arriba) y rellena el fondo. Nunca blur. Probar 10 s antes (`--prueba`). Si los subtítulos tienen **caja de fondo**, las letras se van pero la caja queda: en ese caso recortar el video (subir el encuadre) o tapar la franja con los subtítulos nuevos. |
| Subtítulos | `$PY $S/subtitulos.py in.mp4 out.mp4` | Frase entera de una, grande, palabra clave resaltada. Se corre solo hacia arriba o abajo para no tapar caras. `--color celeste` / `amarillo`. |
| Gancho (banner arriba) | `$PY $S/subtitulos.py in.mp4 out.mp4 --gancho "LE COMPRÉ TODAS LAS MANZANAS\|A UN ABUELO DE 98" --gancho-seg 4` | Banner rojo con letras blancas los primeros segundos. |
| Música | `bash $S/musica.sh video.mp4 musica.mp3 out.mp4` | La música se escucha pero baja sola cuando hablan (sidechain). `MVOL=-12dB` para más baja. |
| Control final | `$PY $S/hoja.py out.mp4` | Hoja de cuadros cada 1,5 s. |

Orden recomendado: borrar subtítulos → sacar silencios → subtítulos/gancho → música → hoja.

## 3. Reglas que no se negocian
1. **Copiar el ganador plano por plano.** Si el original muestra el ataque, el auto o la transformación, se ven. No resumir escenas.
2. **Presupuesto real antes de gastar** y avisar el saldo después de cada tanda.
3. **Caras fijas**: mismas referencias para el mismo personaje en todo el video.
4. **Voces nativas en rioplatense** dentro de la toma; una voz descripta igual siempre.
5. **Nada de texto sobre la cara.** Subtítulos y textos en el espacio libre.
6. **Sin silencios ni colas**: nadie queda callado mirando, nada de cabeza gacha leyendo el celular.
7. **Todo vertical 9:16 a pantalla llena.** Nunca un horizontal con fondo desenfocado.
8. **Revisar antes de entregar** (hoja + escuchar). Lo que no se pudo arreglar, se avisa.
9. **No borrar archivos**: lo descartado va a `descartes/`.
