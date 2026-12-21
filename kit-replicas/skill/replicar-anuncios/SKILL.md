---
name: replicar-anuncios
description: Replicar anuncios extranjeros al español de punta a punta en la Mac: borrar los subtítulos quemados (VideoWipe DBNet + borrado por letras), traducir y adaptar el guion, doblar con voces de ElevenLabs, poner música de ElevenLabs según el clima, subtítulos nuevos en cajas que tapan los originales, gancho rojo y tarjeta de oferta. Usar al pedir replicar, traducir, doblar o adaptar anuncios, o limpiar subtítulos de un video.
---

# Replicar anuncios al español


## Herramientas instaladas (las deja `instalar.sh`; no reinstalar)

| Qué | Dónde |
|---|---|
| Python con todo (VideoWipe, OpenCV, librosa, elevenlabs) | `~/videowipe/.venv/bin/python` (usarlo para TODOS los scripts) |
| VideoWipe (detector de texto DBNet) | `~/videowipe` · pesos en `~/.videowipe/weights/` |
| ffmpeg con libass (subtítulos) | `ffmpeg` (del sistema, en el PATH) |
| whisper (tiempos por palabra) | `whisper-cli` + `~/.cache/whisper-cpp/ggml-large-v3-turbo.bin` |
| ElevenLabs | clave en `~/REPLICAS/.env` como `ELEVENLABS_API_KEY=...` |

**Clave:** nunca abrir, imprimir ni mostrar `.env`; nunca pedir la clave en el chat ni ponerla en el código. Si falta, pedirle al usuario que la cargue él en `.env`.

## Proyecto

Todo vive en `~/REPLICAS/`:

| Archivo | Qué hace |
|---|---|
| `borrar_texto.py V01 [--t1 10]` | borra subtítulos → `LIMPIOS/V01_limpio.mp4`, `V01_cajas.json`, `V01_zona.json` |
| `GUIONES/guion_es.py` | voces (`V`), reparto (`REPARTO`), ganchos (`GANCHO`) y guion (`G`) por video |
| `guion_a_tramos.py` | pasa el guion a `GUIONES/tramos_voz.json` |
| `gen_voces.py V01` | voces → `VOCES/V01/tNN.mp3` (retomable) |
| `gen_musica.py` | pistas de música → `MUSICA/<clima>.mp3` |
| `armar.py V01` | arma el final → `FINALES/REPLICA_V01_ES.mp4` (dentro: `MUSICA`, `VOL_MUS`, `TAPAR`, `TEXTOS`) |
| `PRUEBAS/hoja_fin.py V01` | hoja de 12 cuadros del final para revisar |
| `PRUEBAS/huecos.py V01` | busca silencios de voz > 2 s con whisper |

Correr todo desde `~/REPLICAS` con `~/videowipe/.venv/bin/python`. Los originales nunca se tocan: se copian a `ORIGINALES/V01.mp4`, `V02.mp4`... y se anota en `nombres_originales.txt` qué archivo es cada uno.

## Flujo

1. **Copiar** los videos a `ORIGINALES/` con nombres cortos (V01, V02...). Ver cada uno (hojas de cuadros con ffmpeg) para entender historia, personajes, textos en pantalla y producto.
2. **Transcribir** el original con whisper (`-l auto`, salida JSON por segmentos, `-mc 0` para que no repita frases). Si hay varias personas, medir el tono de voz (F0 con librosa) para saber si es hombre o mujer.
3. **Borrar subtítulos**: prueba de 10 s (`--t1 10`) y revisar el cuadro antes del video entero. La zona de subtítulos se detecta sola; si toma otra cosa (texto del envase), escribir `LIMPIOS/V01_zona.json` a mano `[y0, y1]` en px de 720p y repetir. Textos fuera de esa franja (gancho arriba, carteles): agregarlos en `GUIONES/zonas_extra.json` como `{"V01": [[t0, t1, y0, y1]]}`. Se puede correr en segundo plano con `screen -dmS borrar caffeinate -is ...`.
4. **Guion** en `GUIONES/guion_es.py`: una línea por frase `(segundo del original, personaje, texto)`, español rioplatense con voseo salvo que el usuario pida otro. Traducir y adaptar, sin inventar precios, beneficios ni testimonios. Cambiar la marca por la del usuario. Avisar si hay precios, sellos ("Made in USA", "FDA") o escasez falsa y adaptarlos. Etiquetas de ElevenLabs v4 permitidas: `[excited]`, `[softly]`, `[sad]`, `[whispers]`, `[laughs]`...
5. **Voces**: elegir en ElevenLabs (Voice Library, español latino/argentino) una voz por personaje con el género y la edad correctos, agregarla a la cuenta y poner su ID en `V`. Correr `guion_a_tramos.py` y `gen_voces.py`. Modelo `eleven_v4`, `mp3_44100_128`, 3 hilos como máximo.
6. **Música**: `gen_musica.py` (editar `TEMAS` si hace falta otro clima) y asignar en `armar.py` → `MUSICA`.
7. **Armar**: `armar.py V01`. Cada frase arranca en el segundo en que hablan en el original; si la voz es más larga se estira el video, si es más corta se acelera hasta 1,33x (nunca silencios largos). Subtítulos Futura en mayúsculas, palabra activa en amarillo, caja negra que cubre lo que había. Gancho rojo los primeros 5,5 s. Tarjeta de oferta los últimos 4,5 s.
8. **Carteles en otro idioma que son parte de la imagen** (botones "Shop now", ofertas al final): taparlos con paneles rojos en `TAPAR` (segundos del original, coordenadas en 1080x1920, líneas de texto). Los envases del producto no se tapan: avisar al usuario.

## Control final (obligatorio)

Por cada video: `PRUEBAS/hoja_fin.py` y mirar la hoja (que no quede texto del idioma original, que nada asome detrás de los paneles), `PRUEBAS/huecos.py` (silencios), y revisar el final. Informar solo lo verificado. Avisar si hay contenido que Meta podría rechazar.

## Notas

- Un video de 5 min tarda 30-60 min en el borrado; las voces y el armado son minutos.
- Si ElevenLabs responde que faltan créditos, frenar y avisar: el plan Creator alcanza para unos 3 lotes de 9 videos.
- No borrar nunca originales ni finales sin permiso del usuario.
