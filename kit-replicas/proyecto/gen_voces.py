"""Genera las voces con la API de ElevenLabs (clave en .env, cuenta del usuario).
Lee GUIONES/tramos_voz.json (tramo -> voz + texto con etiquetas v4) y guarda VOCES/<video>/tNN.mp3.
Retomable: salta lo que ya existe. Uso: python3 gen_voces.py [V01 V02 ...]"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.abspath(__file__))

# la clave vive en .env (no se imprime): se carga al entorno antes de crear el cliente
for linea in open(f'{R}/.env'):
    if '=' in linea and not linea.lstrip().startswith('#'):
        k, v = linea.strip().split('=', 1); os.environ.setdefault(k, v.strip().strip('"').strip("'"))
from elevenlabs import ElevenLabs, VoiceSettings
cli = ElevenLabs()

T = json.load(open(f'{R}/GUIONES/tramos_voz.json'))


def generar(v, i, c):
    out = f'{R}/VOCES/{v}/t{i:02d}.mp3'
    if os.path.exists(out) and os.path.getsize(out) > 1000: return f'{v} {i} ya estaba'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    for intento in range(3):
        try:
            audio = cli.text_to_speech.convert(text=c['txt'], voice_id=c['voz'], model_id='eleven_v4', language_code='es',
                                               output_format='mp3_44100_128',
                                               voice_settings=VoiceSettings(stability=0.45, similarity_boost=0.8, style=0.35))
            with open(out + '.tmp', 'wb') as f:
                for ch in audio: f.write(ch)
            os.replace(out + '.tmp', out)
            return f'{v} {i} OK'
        except Exception as e:
            err = str(e)[:200]
            if '429' in err or 'concurrent' in err.lower(): time.sleep(5 * (intento + 1)); continue
            return f'{v} {i} ERROR {err}'
    return f'{v} {i} ERROR reintentos agotados'


if __name__ == '__main__':
    vs = sys.argv[1:] or sorted(T)
    trabajos = [(v, i, c) for v in vs for i, c in enumerate(T[v])]
    with ThreadPoolExecutor(max_workers=3) as ex:  # el plan Starter admite pocas generaciones simultáneas
        for r in ex.map(lambda a: generar(*a), trabajos): print(r, flush=True)
