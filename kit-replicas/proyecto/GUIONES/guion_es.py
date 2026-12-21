# Guiones en español (rioplatense con voseo) de los videos a replicar.
# Cada línea: (segundo del original en que arranca, personaje, texto con etiquetas de eleven_v4).
# Claude completa este archivo con cada video nuevo. Este es solo un ejemplo.

V = dict(  # voces de ElevenLabs: poné el Voice ID de cada voz que agregues a tu cuenta (Voice Library)
    narrador='PEGAR_VOICE_ID',
    mujer='PEGAR_VOICE_ID',
)

REPARTO = {  # personaje -> voz, por video
    'V01': {'narrador': 'narrador', 'ella': 'mujer'},
}

GANCHO = {  # texto rojo de los primeros 5,5 s
    'V01': 'LO QUE NADIE TE CUENTA',
}

G = {}

G['V01'] = [
    (0.0, 'narrador', '[excited] Esto es un ejemplo de cómo se escribe el guion.'),
    (3.2, 'ella', '[softly] Cada línea arranca en el segundo en que hablan en el original.'),
]
