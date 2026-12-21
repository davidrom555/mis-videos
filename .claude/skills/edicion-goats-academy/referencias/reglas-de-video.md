# Reglas aprendidas (cada una salió de un video que hubo que rehacer)

## Copiar y planificar
- La primera réplica salió «comiéndose partes del original» porque se armó solo con la transcripción. Siempre detectar cortes y mirar hojas de contacto plano por plano.
- Revisar fundidos suaves: el detector no los ve y se pierden escenas (pasó con la escena del anillo).
- Si el original termina con el creador en la vida real, poner clips reales del cliente, no generar ese final con IA.
- Reutilizar planos repetidos o parecidos (otro tramo del mismo clip) en vez de generarlos de nuevo.

## Generación
- No mezclar fotos con zoom y video IA: se ve barato.
- Una imagen nueva del protagonista por escena = la cara cambia. Usar SIEMPRE el mismo retrato aprobado.
- Voz aparte (ElevenLabs) + lip-sync se ve falso. El personaje habla dentro de la toma.
- Revisar cada toma con Whisper: muse se come palabras («se convierte en», «sin olor»). Rehacer solo si falta algo que importa.
- Números raros que el modelo no dice bien («cincuenta por ciento») → reescribir la frase («dos por uno») y mostrar la cifra en una tarjeta.

## Edición
- Cortar al ras el final de cada frase, pero sin comerse la última sílaba (dejar ~0,08 s).
- Nadie se queda mudo mirando a cámara ni baja la cabeza a leer el celular. Si pasa, cortar o tapar con un gráfico a pantalla completa.
- No congelar cuadros en los cortes: se ve «trabado».
- Microcortes < 0,18 s o tramos < 0,6 s se ven trabados.
- Revisar trabadas (frases repetidas) aunque no haya silencio.
- Música: tiene que ESCUCHARSE el ritmo pero nunca tapar la voz (sidechain).
- Todo vertical a pantalla llena; con dos personas en plano, el encuadre sigue al que habla.
- Arrancar mostrando la cara (o el golpe más fuerte), no una escena vacía.
- Ruido de fondo (perro, tráfico): limpiar la voz antes de mezclar (DeepFilterNet si está instalado).

## Entrega
- Hoja de cuadros completa antes de mandar. Buscar: caras distintas, manos raras, gente de más, texto inventado, cuadros rotos (mosaico), texto sobre caras.
- Decir siempre duración, costo gastado y saldo que queda.
- Nunca borrar: mover a `descartes/`.
