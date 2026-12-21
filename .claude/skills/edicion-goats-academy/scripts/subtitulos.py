"""Subtítulos estilo GOATS: frase entera, grande, palabra clave en color, sin tapar caras. Opcional: gancho (banner rojo arriba).
Uso: subtitulos.py in.mp4 out.mp4 [--color amarillo|celeste|#RRGGBB] [--zona 0.70] [--sin-subs]
                   [--gancho "LINEA 1|LINEA 2"] [--gancho-seg 4] [--texto guion.txt]
  --zona: altura del centro del subtítulo (0 = arriba, 1 = abajo). Si hay una cara ahí, se corre solo.
  --texto: archivo con el texto correcto (corrige lo que Whisper entienda mal, misma cantidad de palabras aprox.).
Guarda <out>_palabras.json con los tiempos (para revisar o corregir y volver a correr con --palabras)."""
import argparse, json, os, re, sys
import cv2, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C

p = argparse.ArgumentParser()
p.add_argument("inp"); p.add_argument("out")
p.add_argument("--color", default="amarillo"); p.add_argument("--zona", type=float, default=0.70)
p.add_argument("--sin-subs", action="store_true"); p.add_argument("--gancho"); p.add_argument("--gancho-seg", type=float, default=4)
p.add_argument("--palabras"); p.add_argument("--texto")
a = p.parse_args()
COL = {"amarillo": (255, 212, 0), "celeste": (63, 224, 255)}.get(a.color) or tuple(int(a.color[i:i + 2], 16) for i in (1, 3, 5))
w, h, fps = C.info(a.inp)

# ---------- palabras ----------
if a.palabras:
    pal = [tuple(x) for x in json.load(open(a.palabras))]
elif a.sin_subs:
    pal = []
else:
    pal = C.palabras(a.inp)
    if a.texto:   # reemplaza las palabras de Whisper por las del guion, repartiendo los tiempos
        buenas = open(a.texto).read().split()
        if pal and buenas:
            t0, t1 = pal[0][0], pal[-1][1]
            idx = np.linspace(0, len(pal) - 1, len(buenas)).round().astype(int)
            pal = [(pal[i][0], pal[min(i, len(pal) - 1)][1], b) for i, b in zip(idx, buenas)]
    json.dump(pal, open(os.path.splitext(a.out)[0] + "_palabras.json", "w"), ensure_ascii=False)

# ---------- agrupar en frases ----------
MAXC = 20   # caracteres por renglón (después se achica la letra si no entra)
grupos, g = [], []
for i, (s, e, t) in enumerate(pal):
    g.append((s, e, t))
    pausa = i + 1 < len(pal) and pal[i + 1][0] - e > 0.35
    texto = " ".join(x[2] for x in g)
    if re.search(r"[.?!…]$", t) or pausa or len(texto) > MAXC * 1.6 or len(g) >= 7:
        grupos.append(g); g = []
if g: grupos.append(g)
frases = []
for k, g in enumerate(grupos):
    ini = g[0][0]; fin = max(g[-1][1], ini + 0.6)
    if k + 1 < len(grupos): fin = min(fin + 0.25, grupos[k + 1][0][0])
    frases.append((ini, fin, [re.sub(r"[¿?¡!.,;:…\"«»]", "", x[2]).upper() for x in g]))

TAM = int(w * 0.062)
F = C.fuente(TAM)


def lineas(ws):
    out, cur = [], ""
    for x in ws:
        if cur and len(cur) + 1 + len(x) > MAXC: out.append(cur); cur = x
        else: cur = f"{cur} {x}".strip()
    return out + ([cur] if cur else [])


def ajustar(d, textos, tam, ancho):
    """Achica la letra hasta que todos los renglones entren en el ancho."""
    while tam > 20:
        f = C.fuente(tam)
        if max(d.textlength(x, font=f) for x in textos) <= ancho:
            return f, tam
        tam -= 2
    return C.fuente(tam), tam


def png_frase(ws):
    clave = max(ws, key=lambda x: (len(x) > 3, len(x))) if ws else ""
    ls = lineas(ws)
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    f, tam = ajustar(d0, ls, TAM, w * 0.88)
    alto = int(tam * 1.22)
    im = Image.new("RGBA", (w, alto * len(ls) + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for n, l in enumerate(ls):
        partes = l.split(" ")
        anchos = [d.textlength(x + " ", font=f) for x in partes]
        x = (w - sum(anchos) + d.textlength(" ", font=f)) / 2
        for pw, an in zip(partes, anchos):
            d.text((x, 10 + n * alto), pw, font=f, fill=COL if pw == clave else (255, 255, 255),
                   stroke_width=max(4, tam // 9), stroke_fill=(0, 0, 0))
            x += an
    return np.array(im)


def png_gancho(txt):
    ls = [x.strip().upper() for x in txt.split("|")]
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    f, t = ajustar(d0, ls, int(w * 0.058), w * 0.84)
    alto = int(t * 1.3) * len(ls) + 40
    im = Image.new("RGBA", (w, alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    anchomax = max(d.textlength(l, font=f) for l in ls)
    x0 = max(int(w * 0.03), int((w - anchomax) / 2 - 30))
    d.rounded_rectangle([x0, 0, w - x0, alto], radius=18, fill=(224, 27, 27, 255))
    for n, l in enumerate(ls):
        d.text(((w - d.textlength(l, font=f)) / 2, 20 + n * int(t * 1.3)), l, font=f, fill="white")
    return np.array(im)


def pegar(fr, rgba, y):
    hh = rgba.shape[0]; y = max(0, min(h - hh, int(y)))
    al = rgba[..., 3:4].astype(np.float32) / 255
    zona = fr[y:y + hh].astype(np.float32)
    fr[y:y + hh] = (zona * (1 - al) + rgba[..., :3] * al).astype(np.uint8)


caras = None
if hasattr(cv2, "CascadeClassifier"):
    caras = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
else:
    print("Aviso: esta versión de OpenCV no detecta caras (instalá opencv-python-headless<5); el texto queda fijo en --zona.")
cache, gan = {}, (png_gancho(a.gancho) if a.gancho else None)
ultima_cara, y_actual = [], None
wr = C.escritor(a.out, w, h, fps, audio_de=a.inp)
for n, fr in enumerate(C.leer_cuadros(a.inp, w, h)):
    t = n / fps
    fr = fr.copy()
    if caras is not None and n % max(1, int(fps / 2)) == 0:   # caras cada medio segundo
        g = cv2.cvtColor(cv2.resize(fr, (w // 3, h // 3)), cv2.COLOR_RGB2GRAY)
        ultima_cara = [(y * 3, (y + hh) * 3) for x, y, ww, hh in caras.detectMultiScale(g, 1.15, 6, minSize=(w // 18, w // 18))]
    f = next((k for k, x in enumerate(frases) if x[0] <= t < x[1]), None)
    if f is not None:
        if f not in cache: cache[f] = png_frase(frases[f][2])
        im = cache[f]; hh = im.shape[0]
        y = a.zona * h - hh / 2
        for c0, c1 in ultima_cara:
            if y < c1 and y + hh > c0:                         # tapa una cara → abajo de la cara o arriba de todo
                y = c1 + 20 if c1 + 20 + hh < h * 0.9 else max(h * 0.12, c0 - hh - 20)
        y_actual = y if y_actual is None or abs(y - y_actual) > h * 0.05 else y_actual
        pegar(fr, im, y_actual)
    if gan is not None and t < a.gancho_seg:
        pegar(fr, gan, h * 0.07)
    wr.stdin.write(fr.tobytes())
wr.stdin.close(); wr.wait()
print(f"OK {a.out} · {len(frases)} frases")
