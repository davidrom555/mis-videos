"""Hoja de control: un cuadro cada N segundos con su tiempo, para revisar antes de entregar.
Uso: hoja.py video.mp4 [cada_seg=1.5]   → video_hoja.jpg (y _hoja2, _hoja3... si es largo)"""
import os, subprocess, sys, tempfile
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C

v = sys.argv[1]; cada = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
d = C.dur(v); tmp = tempfile.mkdtemp()
subprocess.run([C.FF, "-v", "error", "-i", v, "-vf", f"fps=1/{cada},scale=240:-2", f"{tmp}/%04d.jpg"], check=True)
fs = sorted(os.listdir(tmp)); F = C.fuente(18, negra=False)
POR = 48
for h in range(0, len(fs), POR):
    ims = [Image.open(f"{tmp}/{f}") for f in fs[h:h + POR]]
    w, hh = ims[0].size; cols = 8
    hoja = Image.new("RGB", (w * cols, (hh + 24) * ((len(ims) + cols - 1) // cols)), "black")
    dr = ImageDraw.Draw(hoja)
    for k, im in enumerate(ims):
        x, y = (k % cols) * w, (k // cols) * (hh + 24)
        hoja.paste(im, (x, y + 24)); dr.text((x + 4, y + 2), f"{(h + k) * cada:.1f}s", fill="yellow", font=F)
    out = os.path.splitext(v)[0] + ("_hoja.jpg" if h == 0 else f"_hoja{h // POR + 1}.jpg")
    hoja.save(out, quality=82); print("OK", out)
print(f"Duración {d:.1f} s · revisá caras, manos, gente de más, texto sobre caras y cuadros rotos.")
