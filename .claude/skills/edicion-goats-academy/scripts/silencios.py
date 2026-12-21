"""Saca silencios (y trabadas marcadas a mano) de un video hablado, sin comerse palabras.
Uso: silencios.py in.mp4 out.mp4 [--db -34] [--aire 0.08] [--quitar 12.3-14.1,30-31.2] [--ver]
  --quitar: tramos extra a sacar (frases repetidas, muletillas), en segundos del video original.
  --ver:    solo muestra qué cortaría, sin renderizar.
Evita microcortes (<0,18 s) y tramos que quedan muy cortos (<0,6 s), que se ven trabados."""
import argparse, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C

p = argparse.ArgumentParser()
p.add_argument("inp"); p.add_argument("out")
p.add_argument("--db", type=float, default=-34); p.add_argument("--aire", type=float, default=0.08)
p.add_argument("--antes", type=float, default=0.04); p.add_argument("--min-silencio", type=float, default=0.12)
p.add_argument("--quitar", default=""); p.add_argument("--ver", action="store_true")
a = p.parse_args()
MINCUT, MINKEEP = 0.18, 0.6
total = C.dur(a.inp)
err = subprocess.run([C.FF, "-i", a.inp, "-af", f"highpass=f=80,silencedetect=noise={a.db}dB:d={a.min_silencio}", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
if len(en) < len(st):
    en.append(total)
cortes = []
for s, e in zip(st, en):
    s2, e2 = (0.0 if s <= 0.05 else s + a.aire), (total if e >= total - 0.05 else e - a.antes)
    if e2 - s2 >= MINCUT:
        cortes.append([max(0, s2), min(total, e2)])
for t in filter(None, a.quitar.split(",")):
    x, y = map(float, t.split("-")); cortes.append([x, y])
cortes.sort()
unidos = []
for c in cortes:
    if unidos and c[0] - unidos[-1][1] < MINKEEP:   # tramo que quedaría muy corto → se une al corte
        unidos[-1][1] = max(unidos[-1][1], c[1])
    else:
        unidos.append(c)
quedan, t = [], 0.0
for x, y in unidos:
    if x - t > 0.01: quedan.append([round(t, 3), round(x, 3)])
    t = y
if total - t > 0.01: quedan.append([round(t, 3), round(total, 3)])
sacado = total - sum(b - a_ for a_, b in quedan)
print(f"Saca {sacado:.1f} s en {len(unidos)} cortes · queda {total - sacado:.1f} s de {total:.1f} s")
if a.ver:
    print(json.dumps(unidos)); sys.exit()
sel = "+".join(f"between(t,{x},{y})" for x, y in quedan)
vf = f"select='{sel}',setpts=N/FRAME_RATE/TB"
cmd = [C.FF, "-v", "error", "-y", "-i", a.inp, "-vf", vf]
if C.tiene_audio(a.inp):
    cmd += ["-af", f"aselect='{sel}',asetpts=N/SR/TB"]
cmd += ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", a.out]
C.run(cmd)
json.dump({"quedan": quedan, "cortes": unidos}, open(os.path.splitext(a.out)[0] + "_cortes.json", "w"))
print("OK", a.out, f"({C.dur(a.out):.1f} s)")
