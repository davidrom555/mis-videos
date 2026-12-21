"""Desarma un anuncio de referencia plano por plano.
Uso: referencia.py ref.mp4 carpeta_salida      (UMBRAL=0.2 por defecto; bajar a 0.12 para fundidos suaves)
Salida: cortes.json, cuadros/plano_NNN.jpg, hoja_N.jpg (20 planos por hoja, con número y tiempo) y transcripcion.txt"""
import json, os, re, subprocess, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C

ref, out = sys.argv[1], sys.argv[2]
os.makedirs(f"{out}/cuadros", exist_ok=True)
U = os.environ.get("UMBRAL", "0.2")
total = C.dur(ref)
txt = subprocess.run([C.FF, "-i", ref, "-vf", f"select='gt(scene\\,{U})',metadata=print:file=-", "-an", "-f", "null", "-"],
                     capture_output=True, text=True).stdout
ts = [0.0] + [float(x) for x in re.findall(r"pts_time:([\d.]+)", txt)]
ts = [t for i, t in enumerate(ts) if i == 0 or t - ts[i - 1] > 0.25] + [total]
planos = []
for i in range(len(ts) - 1):
    a, b = ts[i], ts[i + 1]
    m = (a + b) / 2
    jpg = f"{out}/cuadros/plano_{i + 1:03d}.jpg"
    subprocess.run([C.FF, "-v", "error", "-y", "-ss", f"{m:.2f}", "-i", ref, "-frames:v", "1", "-vf", "scale=360:-2", jpg])
    planos.append({"n": i + 1, "inicio": round(a, 2), "fin": round(b, 2), "dura": round(b - a, 2), "cuadro": jpg})

# Transcripción con tiempos y qué plano cae en cada frase
try:
    pal = C.palabras(ref)
except Exception as e:
    pal = []; print("Sin transcripción:", e)
for p in planos:
    p["dice"] = " ".join(w for a, b, w in pal if p["inicio"] <= (a + b) / 2 < p["fin"])
json.dump(planos, open(f"{out}/cortes.json", "w"), ensure_ascii=False, indent=1)
with open(f"{out}/transcripcion.txt", "w") as f:
    for p in planos:
        f.write(f"[{p['n']:03d}] {p['inicio']:6.2f}-{p['fin']:6.2f}  {p['dice']}\n")

# Hojas de contacto
F = C.fuente(22, negra=False)
for h in range(0, len(planos), 20):
    grupo = planos[h:h + 20]
    ims = [Image.open(p["cuadro"]) for p in grupo]
    w, hh = ims[0].size
    hoja = Image.new("RGB", (w * 5, (hh + 30) * ((len(ims) + 4) // 5)), "black")
    d = ImageDraw.Draw(hoja)
    for k, (im, p) in enumerate(zip(ims, grupo)):
        x, y = (k % 5) * w, (k // 5) * (hh + 30)
        hoja.paste(im, (x, y + 30))
        d.text((x + 6, y + 3), f"#{p['n']}  {p['inicio']:.1f}s ({p['dura']:.1f}s)", fill="yellow", font=F)
    hoja.save(f"{out}/hoja_{h // 20 + 1}.jpg", quality=85)
print(f"{len(planos)} planos en {total:.1f} s → {out}/cortes.json, hojas y transcripcion.txt")
print("Planos largos (>6 s, revisar si hay un fundido escondido):",
      [p["n"] for p in planos if p["dura"] > 6] or "ninguno")
