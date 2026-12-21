"""Verifica que cada toma diga el texto pedido (Whisper).
Uso: verificar.py carpeta_clips tomas.json
  tomas.json = {"A1": "texto exacto que tiene que decir", "A2": "...", "B1": ""}   (vacío = toma muda)
Marca MAL si falta más del 15 % de las palabras o si una toma muda tiene voces. Rehacer solo las MAL que importan."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as C

carpeta, tomas = sys.argv[1], json.load(open(sys.argv[2]))
mal = []
for tid, esperado in tomas.items():
    clip = os.path.join(carpeta, f"{tid}.mp4")
    if not os.path.exists(clip):
        print(f"{tid:6s} FALTA"); mal.append(tid); continue
    oido = " ".join(w for _, _, w in C.palabras(clip))
    e, o = C.norm(esperado), C.norm(oido)
    if not e:
        estado = "OK" if len(o) <= 2 else "MAL (tenía que ser muda)"
    else:
        faltan = [x for x in e if x not in o]
        estado = "OK" if len(faltan) <= int(len(e) * 0.15) else f"MAL faltan: {' '.join(faltan)}"
    if estado != "OK": mal.append(tid)
    print(f"{tid:6s} {estado}\n       dice: {oido}")
print("\nPara revisar:", ", ".join(mal) if mal else "ninguna")
