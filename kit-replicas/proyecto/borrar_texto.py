"""Borra subtítulos quemados: DBNet (VideoWipe) -> máscara de letras -> inpaint TELEA + desenfoque mínimo
solo sobre el recuadro del texto (bordes suaves). Guarda las cajas detectadas por cuadro para que las cajas de los
subtítulos nuevos tapen por completo lo que había.
Uso: ~/videowipe/.venv/bin/python borrar_texto.py V01 [V02 ...] [--t1 10]  -> LIMPIOS/<video>_limpio.mp4 + LIMPIOS/<video>_cajas.json"""
import os, sys, json, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.expanduser('~/videowipe/src'))
from videowipe.detect import DBNetDetector
R = os.path.dirname(os.path.abspath(__file__))
D = DBNetDetector(os.path.expanduser('~/.videowipe/weights/ppocrv5_det_mob.onnx'), box_thresh=0.4)
# zonas extra (t0, t1, y0, y1) en px 720p: textos fuera de la franja de subtítulos (ganchos, carteles "Day 1")
EXTRA = json.load(open(f'{R}/GUIONES/zonas_extra.json')) if os.path.exists(f'{R}/GUIONES/zonas_extra.json') else {}


def cajas(f):
    out = []
    for b in D.detect(f):
        x0, y0 = b.points.min(0).astype(int); x1, y1 = b.points.max(0).astype(int)
        out.append((max(0, x0), max(0, y0), x1, y1))
    return out


def claro_m(hsv):  # blanco, amarillo o verde fuerte (palabra resaltada)
    return (hsv[..., 2] > 190) & ((hsv[..., 1] < 70) | ((hsv[..., 0] > 15) & (hsv[..., 0] < 40)) | ((hsv[..., 0] >= 40) & (hsv[..., 0] < 85) & (hsv[..., 1] > 120)))


def es_subtitulo(f, x0, y0, x1, y1, maxh=130):
    c = f[y0:y1, x0:x1]
    if c.size == 0 or (y1 - y0) < 12 or (y1 - y0) > maxh: return False
    return claro_m(cv2.cvtColor(c, cv2.COLOR_BGR2HSV)).mean() > 0.08


def zona_auto(v, n_muestras=80):
    cap = cv2.VideoCapture(f'{R}/ORIGINALES/{v}.mp4'); n = int(cap.get(7)); H = int(cap.get(4)); ys = []
    for k in np.linspace(10, n - 10, n_muestras).astype(int):
        cap.set(1, int(k)); ok, f = cap.read()
        if not ok: continue
        for x0, y0, x1, y1 in cajas(f):
            if abs((x0 + x1) / 2 - f.shape[1] / 2) < 120 and es_subtitulo(f, x0, y0, x1, y1): ys.append((y0 + y1) / 2)
    if not ys: return [0, H]
    h, e = np.histogram(ys, bins=40, range=(0, H)); c = e[h.argmax()] + H / 80
    sel = [y for y in ys if abs(y - c) < 80]
    return [int(min(sel) - 45), int(max(sel) + 45)]


def mascara_letras(f, x0, y0, x1, y1):
    c = f[y0:y1, x0:x1]; hsv = cv2.cvtColor(c, cv2.COLOR_BGR2HSV)
    claro = claro_m(hsv).astype(np.uint8); oscuro = (hsv[..., 2] < 80).astype(np.uint8); k = np.ones((3, 3), np.uint8)
    letras = cv2.dilate(claro, k, iterations=2)
    borde = cv2.dilate(letras, k, iterations=3) & oscuro
    return cv2.dilate(letras | borde, k, iterations=2) * 255


def procesar(v, t1=None):
    import time
    fin, tmp = f'{R}/LIMPIOS/{v}_limpio.mp4', f'{R}/LIMPIOS/{v}_limpio.mp4.tmp.mp4'
    if t1 is None and (os.path.exists(fin) or (os.path.exists(tmp) and time.time() - os.path.getmtime(tmp) < 120)):
        print(v, 'lo hace otro proceso o ya está', flush=True); return
    zf = f'{R}/LIMPIOS/{v}_zona.json'
    zona = json.load(open(zf)) if os.path.exists(zf) else zona_auto(v)
    os.makedirs(f'{R}/LIMPIOS', exist_ok=True); json.dump(zona, open(zf, 'w'))
    extra = EXTRA.get(v, [])
    print(v, 'zona', zona, 'extra', extra, flush=True)
    src = f'{R}/ORIGINALES/{v}.mp4'; out = f'{R}/LIMPIOS/{v}_limpio.mp4' if t1 is None else f'{R}/PRUEBAS/{v}_prueba_borrado.mp4'
    cap = cv2.VideoCapture(src); W, H = int(cap.get(3)), int(cap.get(4)); fps = cap.get(5); nmax = int(t1 * fps) if t1 else 10 ** 9
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', f'{fps}', '-i', '-',
                          '-c:v', 'libx264', '-crf', '14', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out + '.tmp.mp4'], stdin=subprocess.PIPE)
    prev = np.zeros((H, W), np.uint8); prevb = np.zeros((H, W), np.uint8); i = 0; reg = []
    while i < nmax:
        ok, f = cap.read()
        if not ok: break
        t = i / fps; m = np.zeros((H, W), np.uint8); bl = np.zeros((H, W), np.uint8); bxs = []
        zonas = [zona] + [[a, b] for t0, t1_, a, b in extra if t0 <= t <= t1_]
        for x0, y0, x1, y1 in cajas(f):
            cy = (y0 + y1) / 2
            if any(a <= cy <= b for a, b in zonas) and es_subtitulo(f, x0, y0, x1, y1, 200 if extra else 130):
                x0, y0 = max(0, x0 - 6), max(0, y0 - 6); x1, y1 = min(W, x1 + 6), min(H, y1 + 6)
                m[y0:y1, x0:x1] |= mascara_letras(f, x0, y0, x1, y1); bl[y0:y1, x0:x1] = 255; bxs.append([int(x0), int(y0), int(x1), int(y1)])
        mm = m | prev; bb = bl | prevb; prev, prevb = m, bl
        if mm.any():
            g = cv2.inpaint(f, mm, 5, cv2.INPAINT_TELEA)
            # desenfoque mínimo, solo dentro del recuadro del texto y con borde suave
            a = cv2.GaussianBlur(bb, (0, 0), 3).astype(np.float32)[..., None] / 255.0
            g = (g * (1 - a) + cv2.GaussianBlur(g, (0, 0), 4.5) * a).astype(np.uint8)
        else: g = f
        if bxs: reg.append([i] + bxs)
        p.stdin.write(g.tobytes()); i += 1
        if i % 1500 == 0: print(v, i, 'cuadros', flush=True)
    p.stdin.close(); p.wait(); os.replace(out + '.tmp.mp4', out)
    if t1 is None: json.dump({'fps': fps, 'W': W, 'H': H, 'cajas': reg}, open(f'{R}/LIMPIOS/{v}_cajas.json', 'w'))
    print(v, 'LISTO', i, 'cuadros', flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]; t1 = None
    if '--t1' in a: k = a.index('--t1'); t1 = float(a[k + 1]); a = a[:k] + a[k + 2:]
    for v in a: procesar(v, t1)
