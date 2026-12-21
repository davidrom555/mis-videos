"""Música para los videos replicados (ElevenLabs music_v2_5, instrumental, clima parejo para poder repetirla en videos largos)."""
import os, time
R = os.path.dirname(os.path.abspath(__file__))
for linea in open(f'{R}/.env'):
    if '=' in linea and not linea.lstrip().startswith('#'):
        k, v = linea.strip().split('=', 1); os.environ.setdefault(k, v.strip().strip('"').strip("'"))
from elevenlabs import ElevenLabs
cli = ElevenLabs()
TEMAS = {
 'tristeza': (240, "Sad, intimate cinematic underscore for an emotional drama: slow felt piano, soft cello and warm string pads, melancholic and reflective, with a subtle hopeful undertone, steady and even dynamics throughout with no big drops, around 70 BPM, premium film production, seamless and loopable."),
 'drama_familiar': (240, "Emotional family drama film score: tender piano, swelling strings and soft low percussion, sad and heartfelt with moments of quiet tension and dignity, steady dynamics without sudden silences, around 75 BPM, premium cinematic production, loopable."),
 'tension': (240, "Gritty suspenseful cinematic underscore for a drama in a hospital : low pulsing synth bass, muted electric guitar swells, ticking percussion and tense strings, serious and intriguing, steady even intensity with a warm undertone, around 90 BPM, premium production, loopable."),
 'sensual': (240, "Smooth sultry slow R&B instrumental: warm Rhodes keys, deep soft bass, gentle finger snaps and laid-back drums, intimate and seductive with a confident playful vibe, steady groove throughout, around 80 BPM, premium polished production, loopable."),
 'intriga': (240, "Light playful intrigue underscore for a gossip conversation between neighbors: soft pizzicato strings, muted piano, brushed drums and warm upright bass, curious, secretive and a little cheeky, steady even dynamics, around 95 BPM, premium production, loopable."),
 'transformacion': (240, "Cinematic transformation underscore: melancholic piano and soft pulsing synths that steadily build into a confident motivational groove with modern drums and warm strings, determined and hopeful, even dynamics without long silences, around 95 BPM, premium production, loopable."),
 'documental': (240, "Calm informative documentary underscore: soft piano, light ambient pads and gentle pulsing percussion, curious and trustworthy, steady even dynamics, around 85 BPM, premium production, loopable."),
 'promo': (240, "Upbeat energetic commercial music for a sale promo: punchy modern drums, bright synths and claps, exciting and fun, steady high energy, around 120 BPM, premium production, loopable."),
}
for nombre, (seg, prompt) in TEMAS.items():
    out = f'{R}/MUSICA/{nombre}.mp3'
    if os.path.exists(out) and os.path.getsize(out) > 10000: print(nombre, 'ya estaba', flush=True); continue
    for intento in range(3):
        try:
            audio = cli.music.compose(prompt=prompt, music_length_ms=seg * 1000, model_id='music_v2_5', force_instrumental=True)
            with open(out + '.tmp', 'wb') as f:
                for ch in audio: f.write(ch)
            os.replace(out + '.tmp', out); print(nombre, 'OK', flush=True); break
        except Exception as e:
            print(nombre, 'ERROR', getattr(e, 'status_code', ''), str(getattr(e, 'body', e))[:300], flush=True); time.sleep(10)
