"""Arma un anuncio replicado en español rioplatense: video sin los subtítulos en inglés, voces ElevenLabs
encajadas en el tiempo de cada línea, música según el clima con ducking, subtítulos palabra por palabra dentro de cajas
que tapan por completo el lugar donde estaban los originales, gancho rojo, carteles traducidos y tarjeta de oferta.
Uso: ~/videowipe/.venv/bin/python armar.py V01 [V02 ...]  (V01 = ORIGINALES/V01.mp4)"""
import json, os, re, subprocess, sys, difflib, unicodedata, importlib.util
import cv2
R = os.path.dirname(os.path.abspath(__file__))
FF='ffmpeg'; FP='ffprobe'
WH = ['whisper-cli', '-m', os.path.expanduser('~/.cache/whisper-cpp/ggml-large-v3-turbo.bin'), '-l', 'es']
spec = importlib.util.spec_from_file_location('g', f'{R}/GUIONES/guion_es.py'); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
T = json.load(open(f'{R}/GUIONES/tramos_voz.json'))
# clima de música por video (archivo MUSICA/<nombre>.mp3); si un video no figura usa 'drama_familiar'
MUSICA = {'V01': 'tristeza'}
VOL_MUS = {}  # volumen de la música en dB por video (por defecto -18)
# carteles en inglés que son parte de la imagen: (t0, t1 en segundos del original, x0, y0, x1, y1 en 1080x1920, [líneas])
TAPAR = {
    # 'V01': [(95.0, 999, 90, 1330, 990, 1670, ['BLACK FRIDAY 2x1', '¡COMPRÁ AHORA!'])],
}
# textos sueltos traducidos: (t0, t1 del original, x, y en 1080, texto, estilo)
TEXTOS = {}  # ej: {'V01': [(10.0, 14.0, 540, 960, '6 SEMANAS', 'Cartel')]}
AMARILLO, ROJO, MAX_TEMPO = '&H0000D7FF&', '&H002A1FE0&', 1.12
ESC = 1.5  # 720p -> 1080p


def sh(*a): subprocess.run(a, check=True)
def dur(p): return float(subprocess.check_output([FP, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))
def ts(t): return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
def limpio_txt(t): return re.sub(r'\[[^\]]*\]', ' ', t).replace('...', ' ').strip()
def redondo(x0, y0, x1, y1, r=28):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1); r = int(min(r, (y1 - y0) / 2, (x1 - x0) / 2))
    return (f"m {x0+r} {y0} l {x1-r} {y0} b {x1} {y0} {x1} {y0} {x1} {y0+r} l {x1} {y1-r} b {x1} {y1} {x1} {y1} {x1-r} {y1} "
            f"l {x0+r} {y1} b {x0} {y1} {x0} {y1} {x0} {y1-r} l {x0} {y0+r} b {x0} {y0} {x0} {y0} {x0+r} {y0}")
def ancho_txt(s, size=66): return sum(0.36 if c in ' .,:;!¡?¿\'' else 0.52 if c in 'IJ1' else 0.66 for c in s) * size


def carteles_n01(v, cajas, fps):
    """Ejemplo para un video con carteles tipo 'Day 1' (se activa solo para el video llamado N01). carteles negros 'Day 1', 'Six weeks earlier'... -> los mismos en español (centro y etiqueta arriba a la izquierda)"""
    if v != 'N01': return []
    cap = cv2.VideoCapture(f'{R}/ORIGINALES/{v}.mp4')
    def oscuro(fr): cap.set(1, fr); ok, f = cap.read(); return ok and f.mean() < 18
    ev, centro, arriba = [], [], []
    for fila in cajas:
        fr, bxs = fila[0], fila[1:]
        if any(590 <= (b[1] + b[3]) / 2 <= 700 for b in bxs): centro.append(fr)
        if any(65 <= (b[1] + b[3]) / 2 <= 145 and b[2] < 260 for b in bxs): arriba.append(fr)
    def tramos(frs):
        out = []
        for f in frs:
            if out and f - out[-1][1] <= 3: out[-1][1] = f
            else: out.append([f, f])
        return [(a / fps, (b + 1) / fps) for a, b in out if b - a >= 8]
    nombres = ['SEIS SEMANAS ANTES', 'DÍA 1', 'DÍA 3', 'DÍA 7', 'DÍA 10', 'DÍA 14', 'DÍA 21', 'DÍA 30', 'DÍA 42', 'SEIS SEMANAS DESPUÉS']
    cs = [(a, b) for a, b in tramos(centro) if oscuro(int((a + b) / 2 * fps))]
    for (a, b), n in zip(cs, nombres): ev.append((a, b, 540, 960, n.capitalize() if 'SEMANAS' in n else n.replace('DÍA', 'Día'), 'CartelN'))
    for a, b in tramos(arriba):
        prev = [n for (c0, c1), n in zip(cs, nombres) if c0 <= a]
        if prev and prev[-1].startswith('DÍA'): ev.append((a, b, 60, 160, prev[-1].replace('DÍA', 'Día'), 'Etiqueta'))
    return ev


def main(v):
    W = f'{R}/TRABAJO/{v}'; os.makedirs(W, exist_ok=True)
    src = f'{R}/LIMPIOS/{v}_limpio.mp4'; Tt = dur(f'{R}/ORIGINALES/{v}.mp4')
    caj = json.load(open(f'{R}/LIMPIOS/{v}_cajas.json')); fps0 = caj['fps']; cajas = caj['cajas']
    zona = json.load(open(f'{R}/LIMPIOS/{v}_zona.json')); yc = (zona[0] + zona[1]) / 2 * ESC
    # 1) un bloque por línea del guion, cada uno arranca cuando habla el original
    bloques = []
    for i, c in enumerate(T[v]):
        a = f'{R}/VOCES/{v}/t{i:02d}.mp3'
        if bloques and abs(c['ini'] - bloques[-1]['ini']) < 0.05: bloques[-1]['partes'].append(a); bloques[-1]['txt'].append(c['txt'])
        else: bloques.append({'ini': c['ini'], 'partes': [a], 'txt': [c['txt']]})
    segs, vozs, t_out = [], [], 0.0
    for k, b in enumerate(bloques):
        fin = bloques[k + 1]['ini'] if k + 1 < len(bloques) else Tt; ini = 0.0 if k == 0 else b['ini']; slot = max(0.4, fin - ini)
        lst = f'{W}/b{k:03d}.txt'; piezas = []
        for j, a in enumerate(b['partes']):
            c = f'{W}/b{k:03d}_{j}.wav'
            sh(FF, '-y', '-v', 'error', '-i', a, '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,silenceremove=stop_periods=-1:stop_duration=0.3:stop_threshold=-42dB,'
               'areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,aresample=48000,aformat=channel_layouts=mono', c)
            piezas.append(c)
        open(lst, 'w').write(''.join(f"file '{p}'\n" for p in piezas))
        c = f'{W}/v{k:03d}.wav'; sh(FF, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, c)
        L = dur(c); pre = (b['ini'] - ini + 0.1) if k == 0 else 0.08; need = L + pre + 0.12
        tempo = min(MAX_TEMPO, max(0.95, need / slot))
        if abs(tempo - 1.0) > 0.005: c2 = f'{W}/v{k:03d}_t.wav'; sh(FF, '-y', '-v', 'error', '-i', c, '-af', f'atempo={tempo:.4f}', c2); c = c2; L = dur(c)
        out = max(L + pre + 0.12, slot * 0.75); segs.append((ini, fin, out / slot, out)); vozs.append((c, t_out + pre, L)); t_out += out

    def t_out_de(t):
        acc = 0.0
        for ini, fin, fac, out in segs:
            if t < fin: return acc + max(0.0, t - ini) * fac
            acc += out
        return acc

    def t_orig_de(to):
        acc = 0.0
        for ini, fin, fac, out in segs:
            if to < acc + out: return ini + (to - acc) / fac
            acc += out
        return Tt
    # 2) video remapeado a 1080x1920
    parts = []
    for k, (ini, fin, fac, out) in enumerate(segs):
        p = f'{W}/s{k:03d}.mp4'
        sh(FF, '-y', '-v', 'error', '-ss', f'{ini:.3f}', '-t', f'{fin - ini + 0.05:.3f}', '-i', src, '-vf',
           f'setpts={fac:.4f}*(PTS-STARTPTS),scale=1080:1920:flags=lanczos,eq=contrast=1.03:saturation=1.05,fps=30', '-t', f'{out:.3f}', '-an',
           '-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', p); parts.append(p)
    open(f'{W}/lista.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts))
    vid = f'{W}/video.mp4'; sh(FF, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', f'{W}/lista.txt', '-c', 'copy', vid); total = dur(vid)
    # 3) voz (pista única) + música con ducking
    voz = f'{W}/voz.wav'
    lista_v = f'{W}/voz_lista.txt'; piezas, cur = [], 0.0
    for i, (c, st, L) in enumerate(vozs):
        if st - cur > 0.001:
            s = f'{W}/sil{i:03d}.wav'; sh(FF, '-y', '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-t', f'{st - cur:.3f}', s); piezas.append(s)
        piezas.append(c); cur = st + dur(c)
    open(lista_v, 'w').write(''.join(f"file '{p}'\n" for p in piezas))
    sh(FF, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lista_v, '-af', f'apad,atrim=0:{total:.3f},highpass=f=70,'
       'acompressor=threshold=-18dB:ratio=2.5:attack=5:release=120,equalizer=f=3500:t=q:w=1:g=2,aformat=channel_layouts=stereo', '-ar', '48000', voz)
    mix = f'{W}/mix.wav'; mus = f'{R}/MUSICA/{MUSICA.get(v, "drama_familiar")}.mp3'
    sh(FF, '-y', '-v', 'error', '-i', voz, '-stream_loop', '-1', '-i', mus, '-filter_complex',
       f"[1:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,aresample=48000,volume={VOL_MUS.get(v, -18)}dB,afade=t=in:d=0.5,afade=t=out:st={max(0, total - 2):.3f}:d=2[mu];"
       "[0:a]asplit[v1][v2];[mu][v2]sidechaincompress=threshold=0.04:ratio=5:attack=25:release=350[md];"
       "[v1][md]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[o]", '-map', '[o]', '-ac', '2', mix)
    # 4) subtítulos: texto del guion, tiempos de whisper
    sh(FF, '-y', '-v', 'error', '-i', voz, '-ar', '16000', '-ac', '1', f'{W}/voz16.wav')
    subprocess.run(WH + ['-f', f'{W}/voz16.wav', '-ml', '1', '-sow', '-mc', '0', '-oj', '-of', f'{W}/palabras'], capture_output=True, check=True)
    Wd = [(s['text'].strip(), s['offsets']['from'] / 1000, s['offsets']['to'] / 1000) for s in json.load(open(f'{W}/palabras.json'))['transcription'] if s['text'].strip()]
    def norm(x): return ''.join(ch for ch in unicodedata.normalize('NFD', x.lower()) if ch.isalnum())
    guion = ' '.join(limpio_txt(t) for b in bloques for t in b['txt']).split()
    gw, ww = [norm(x) for x in guion], [norm(x[0]) for x in Wd]; tiempos = [None] * len(guion)
    for m in difflib.SequenceMatcher(None, gw, ww, autojunk=False).get_matching_blocks():
        for j in range(m.size): tiempos[m.a + j] = (Wd[m.b + j][1], Wd[m.b + j][2])
    # las palabras sin match se reparten dentro del tramo de voz de su línea
    pos = 0; rango = []
    for k, b in enumerate(bloques):
        n = len(' '.join(limpio_txt(t) for t in b['txt']).split()); st, L = vozs[k][1], vozs[k][2]; rango += [(st, st + L)] * n
    for i in range(len(guion)):
        if tiempos[i] is None or not (rango[i][0] - 0.6 <= tiempos[i][0] <= rango[i][1] + 0.6):
            prev = next((tiempos[j][1] for j in range(i - 1, -1, -1) if tiempos[j] and rango[j] == rango[i]), rango[i][0])
            nxt = next((tiempos[j][0] for j in range(i + 1, len(guion)) if tiempos[j] and rango[j] == rango[i]), min(rango[i][1], prev + 0.4))
            tiempos[i] = (prev, max(prev + 0.05, min(nxt, prev + 0.4)))
    words = [(guion[i], *tiempos[i], rango[i]) for i in range(len(guion))]
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= 4 or sum(len(x[0]) for x in cur) + len(w[0]) > 18 or w[1] - cur[-1][2] > 0.45 or w[3] != cur[-1][3]): groups.append(cur); cur = []
        cur.append(w)
        if w[0][-1] in '.,:?!': groups.append(cur); cur = []
    if cur: groups.append(cur)
    # cajas de los subtítulos originales por cuadro (720p) -> para que la caja nueva las tape por completo
    por_cuadro = {}
    for fila in cajas:
        bb = [b for b in fila[1:] if zona[0] - 10 <= (b[1] + b[3]) / 2 <= zona[1] + 10]
        if bb: por_cuadro[fila[0]] = (min(b[0] for b in bb), min(b[1] for b in bb), max(b[2] for b in bb), max(b[3] for b in bb))
    def caja_orig(a, b):
        f0, f1 = int(t_orig_de(a) * fps0), int(t_orig_de(b) * fps0) + 1
        bs = [por_cuadro[f] for f in range(f0, f1 + 1) if f in por_cuadro]
        if not bs: return None
        return (min(x[0] for x in bs) * ESC, min(x[1] for x in bs) * ESC, max(x[2] for x in bs) * ESC, max(x[3] for x in bs) * ESC)
    ev = []
    for gi, gr in enumerate(groups):
        g1 = gr[-1][2] + 0.15
        if gi + 1 < len(groups): g1 = min(max(g1, gr[-1][2]), groups[gi + 1][0][1])
        g0 = gr[0][1]
        if g1 <= g0: continue
        linea = ' '.join(x[0].upper() for x in gr); tw = ancho_txt(linea)
        x0, x1, y0, y1 = 540 - tw / 2 - 30, 540 + tw / 2 + 30, yc - 52, yc + 52
        co = caja_orig(g0, g1)
        if co: x0, y0, x1, y1 = min(x0, co[0] - 16), min(y0, co[1] - 12), max(x1, co[2] + 16), max(y1, co[3] + 12)
        x0, x1 = max(18, x0), min(1062, x1)
        ev.append(f"Dialogue: 0,{ts(g0)},{ts(g1)},Caja,,0,0,0,,{{\\an7\\pos(0,0)\\p1}}{redondo(x0, y0, x1, y1, 22)}{{\\p0}}")
        ty = (y0 + y1) / 2
        for wi, w in enumerate(gr):
            a = w[1] if wi else g0; b = gr[wi + 1][1] if wi + 1 < len(gr) else g1
            if b <= a: continue
            txt = ' '.join(("{\\c" + AMARILLO + "}" + x[0].upper() + "{\\c&H00FFFFFF&}") if j == wi else x[0].upper() for j, x in enumerate(gr))
            pop = "{\\fscx106\\fscy106\\t(0,80,\\fscx100\\fscy100)}" if wi == 0 else ""
            ev.append(f"Dialogue: 1,{ts(a)},{ts(b)},Sub,,0,0,0,,{{\\an5\\pos(540,{int(ty)})}}{pop}{txt}")
    # gancho rojo los primeros 5,5 s (arriba, o abajo si los subtítulos están arriba)
    hk = g.GANCHO[v]; yh = 250 if yc > 700 else 1500
    def partir(t, maxc=22):
        if len(t) <= maxc: return [t]
        if '... ' in t: a, b = t.split('... ', 1); return [a + '...', b]
        pal = t.split(); mejor = min(range(1, len(pal)), key=lambda i: abs(len(' '.join(pal[:i])) - len(' '.join(pal[i:]))))
        return [' '.join(pal[:mejor]), ' '.join(pal[mejor:])]
    for j, l in enumerate([] if any(x[0] == 0 for x in TAPAR.get(v, [])) else partir(hk)):
        ev.append(f"Dialogue: 3,{ts(0.1)},{ts(min(5.5, total))},Hook,,0,0,0,,{{\\an5\\pos(540,{yh + j * 92})\\fad(150,200)}}{l}")
    # carteles en inglés tapados con recuadro rojo en español
    for t0, t1, x0, y0, x1, y1, lineas in TAPAR.get(v, []):
        a, b = t_out_de(t0), min(total, t_out_de(t1))
        ev.append(f"Dialogue: 6,{ts(a)},{ts(b)},Rojo,,0,0,0,,{{\\an7\\pos(0,0)\\p1}}{redondo(x0, y0, x1, y1, 36)}{{\\p0}}")
        h = (y1 - y0) / len(lineas)
        for j, l in enumerate(lineas):
            st = 'BotonBig' if ('2x1' in l and len(lineas) > 1) else 'BotonTxt'
            ev.append(f"Dialogue: 7,{ts(a)},{ts(b)},{st},,0,0,0,,{{\\an5\\pos({(x0 + x1) // 2},{int(y0 + h * (j + 0.5))})}}{l}")
    for t0, t1, x, y, txt, st in TEXTOS.get(v, []) + carteles_n01(v, cajas, fps0):
        a, b = t_out_de(t0), min(total, t_out_de(t1))
        an = 4 if st == 'Etiqueta' else 5
        ev.append(f"Dialogue: 5,{ts(a)},{ts(b)},{st},,0,0,0,,{{\\an{an}\\pos({x},{y})\\fad(120,120)}}{txt}")
    # tarjeta de oferta en los últimos 4,5 s (si no hay cartel propio tapado al final)
    if not any(x[1] > 900 for x in TAPAR.get(v, [])):
        c0 = max(0, total - 4.5); cy = 560 if yc > 820 else 1260
        ev.append(f"Dialogue: 4,{ts(c0)},{ts(total)},Tarjeta,,0,0,0,,{{\\an7\\pos(0,0)\\fad(250,0)\\p1}}{redondo(90, cy - 340, 990, cy + 340, 44)}{{\\p0}}")
        for j, (l, st) in enumerate([('BLACK FRIDAY', 'CardT'), ('2x1 | 50% OFF', 'CardBig'), ('LLEVÁ 2, PAGÁ 1', 'CardT'),
                                      ('GARANTÍA DE SATISFACCIÓN', 'CardS'), ('¡APROVECHÁ AHORA!', 'CardCTA')]):
            ev.append(f"Dialogue: 5,{ts(c0 + 0.1 * j)},{ts(total)},{st},,0,0,0,,{{\\an5\\pos(540,{cy - 240 + j * 120})\\fad(200,0)}}{l}")
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Futura,66,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,0,0,5,40,40,0,1
Style: Caja,Futura,20,&H50000000,&H50000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Hook,Futura,66,&H00FFFFFF,&H00FFFFFF,&H002A1FE0,&H002A1FE0,-1,0,0,0,100,100,0,0,3,22,0,5,40,40,0,1
Style: Tarjeta,Futura,20,&H00141414,&H00141414,&H002A1FE0,&H00000000,0,0,0,0,100,100,0,0,1,6,0,7,0,0,0,1
Style: Rojo,Futura,20,&H002A1FE0,&H002A1FE0,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: BotonTxt,Futura,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,0,0,5,40,40,0,1
Style: BotonBig,Futura,86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,0,0,5,40,40,0,1
Style: Cartel,Futura,92,&H0000D7FF,&H0000D7FF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,5,2,5,40,40,0,1
Style: CartelN,Futura,72,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,5,40,40,0,1
Style: Etiqueta,Futura,52,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,1,0,1,3,2,4,40,40,0,1
Style: CardT,Futura,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,3,0,5,40,40,0,1
Style: CardBig,Futura,104,&H0000D7FF,&H0000D7FF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,4,0,5,40,40,0,1
Style: CardS,Futura,44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,2,0,5,40,40,0,1
Style: CardCTA,Futura,62,&H00FFFFFF,&H00FFFFFF,&H002A1FE0,&H002A1FE0,-1,0,0,0,100,100,0,0,3,14,0,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open(f'{W}/sub.ass', 'w').write(head + '\n'.join(ev) + '\n')
    os.makedirs(f'{R}/FINALES', exist_ok=True); out = f'{R}/FINALES/REPLICA_{v}_ES.mp4'
    sh(FF, '-y', '-v', 'error', '-i', vid, '-i', mix, '-vf', f"ass={W}/sub.ass", '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium',
       '-crf', '18', '-r', '30', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-shortest', out)
    print(out, f'{dur(out):.1f}s', flush=True)
    for f in os.listdir(W):
        if f.endswith(('.mp4', '.wav')): os.remove(f'{W}/{f}')


if __name__ == '__main__':
    for a in sys.argv[1:]: main(a)
