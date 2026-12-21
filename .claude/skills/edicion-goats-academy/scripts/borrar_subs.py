"""Borra subtítulos quemados (letras claras con borde oscuro) de una franja del video y rellena el fondo.
Uso: borrar_subs.py in.mp4 out.mp4 [--franja 0.62-0.85] [--prueba] [--fuerza 1.0]
  --franja: zona del alto donde están los subtítulos (0 = arriba, 1 = abajo). Mirar un cuadro antes para medirla.
  --prueba: procesa solo 10 s desde el segundo 5 para revisar antes de hacer todo.
  --fuerza: >1 borra más agresivo (letras finas), <1 más conservador.
Nunca usa blur: reconstruye el fondo (inpaint). Lo que es parte de la imagen (envases, carteles) no se toca."""
import argparse, os, subprocess, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C

p = argparse.ArgumentParser()
p.add_argument("inp"); p.add_argument("out")
p.add_argument("--franja", default="0.62-0.85"); p.add_argument("--prueba", action="store_true")
p.add_argument("--fuerza", type=float, default=1.0)
a = p.parse_args()
src = a.inp
if a.prueba:
    src = os.path.splitext(a.out)[0] + "_tramo.mp4"
    C.run([C.FF, "-v", "error", "-y", "-ss", "5", "-t", "10", "-i", a.inp, "-c:v", "libx264", "-crf", "16", "-c:a", "aac", src])
w, h, fps = C.info(src)
y0, y1 = [int(float(x) * h) for x in a.franja.split("-")]
k3 = np.ones((3, 3), np.uint8)
umbral_claro = int(200 - 25 * (a.fuerza - 1))


def limpiar(fr):
    zona = fr[y0:y1]
    hsv = cv2.cvtColor(zona, cv2.COLOR_RGB2HSV)
    v, s, hh = hsv[..., 2], hsv[..., 1], hsv[..., 0]
    blanco = (v > umbral_claro) & (s < 70)
    amarillo = (v > 170) & (s > 90) & (hh > 18) & (hh < 38)
    claro = (blanco | amarillo).astype(np.uint8)
    oscuro = (v < 70).astype(np.uint8)
    borde = cv2.dilate(oscuro, k3, iterations=2)
    letras = claro & borde                                   # letra clara pegada a un borde oscuro = subtítulo
    letras = cv2.morphologyEx(letras, cv2.MORPH_CLOSE, k3, iterations=2)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(letras)
    m = np.zeros_like(letras)
    for i in range(1, n):
        x, y, ww, hh2, area = stats[i]
        if 6 <= hh2 <= (y1 - y0) * 0.5 and area >= 12:       # tamaño de letra, no manchas grandes del fondo
            m[lab == i] = 1
    if m.sum() < 30:
        return fr
    m = cv2.dilate(m, k3, iterations=int(3 * a.fuerza) + 1) * 255  # incluye el borde negro
    out = fr.copy()
    out[y0:y1] = cv2.inpaint(np.ascontiguousarray(zona), m, 5, cv2.INPAINT_TELEA)
    return out


wr = C.escritor(a.out, w, h, fps, audio_de=src)
n = 0
for fr in C.leer_cuadros(src, w, h):
    wr.stdin.write(limpiar(fr).tobytes()); n += 1
wr.stdin.close(); wr.wait()
print(f"OK {a.out} · {n} cuadros · franja {y0}-{y1}px" + (" (PRUEBA de 10 s: revisala antes de hacer todo)" if a.prueba else ""))
