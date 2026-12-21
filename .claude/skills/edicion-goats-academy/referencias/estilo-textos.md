# Estilo de textos

## Subtítulos (subtitulos.py)
- Frase entera de una (no palabra por palabra que se corta), 1 o 2 renglones, letra gruesa blanca con borde negro.
- La palabra clave de cada frase (la más larga / la que pega) en color: amarillo (#FFD400) para mininovelas, celeste neón (#3FE0FF) para marca personal.
- Tamaño grande (≈ 6 % del ancho por letra). Zona por defecto: entre el 62 % y el 80 % del alto.
- NUNCA sobre la cara: el script detecta caras y sube o baja el texto.

## Gancho
- Banner rojo (#E01B1B) arriba, letras blancas, mayúsculas, 2 renglones máximo, los primeros 3–4 s.
- Cuenta el final de la historia o el golpe más fuerte («GRITÓ EL GOL Y LE DIO UN INFARTO»).

## Marcas de tiempo y oferta
- «Día 14», «Día 30»: chip blanco arriba a la izquierda, 2 s.
- Tarjeta de oferta al final: fondo oscuro, precio tachado + precio nuevo grande, «2x1», CTA corto.
- Cifras grandes arriba cuando se dicen (no texto fijo todo el video).

## Fuentes
- Mac: Arial Black / Arial Bold (vienen con el sistema). Si no están, DejaVu Sans Bold.
- ffmpeg de Homebrew no trae `drawtext`/`ass`: los textos se dibujan con Pillow (lo hacen los scripts).
