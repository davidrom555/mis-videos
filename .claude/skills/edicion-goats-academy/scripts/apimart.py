"""Cliente mínimo de ApiMart para Edición GOATS Academy.
La clave sale de la variable de entorno APIMART_API_KEY (nunca escribirla en archivos).

Uso:
  apimart.py saldo
  apimart.py imagen --prompt "..." [--ref a.png --ref b.png] [--modelo banana|gpt] [--formato 9:16] --out img.png
  apimart.py video  --prompt "..." --img cuadro.png [--modelo wan|omni|veo|muse] [--seg 6] [--res 480p|360p|720p] --out clip.mp4
  apimart.py bajar  URL out.mp4          (si una descarga falló: bajar de nuevo, NUNCA regenerar)
Cada generación queda anotada con su costo en costos.jsonl (en la carpeta del --out)."""
import argparse, json, os, subprocess, sys, time, urllib.request, urllib.error

API = "https://api.apimart.ai/v1"
VIDEO = {"wan": "wan3.0-video", "omni": "gemini-omni-1.2-flash-ext", "veo": "veo3.1-fast", "muse": "muse-video-ext"}
IMAGEN = {"banana": "gemini-nano-banana-2.1-ext", "gpt": "gpt-image-2"}


def key():
    k = os.environ.get("APIMART_API_KEY")
    if not k:
        sys.exit("Falta APIMART_API_KEY. Guardala en ~/.zshrc (export APIMART_API_KEY=\"sk-...\") y corré con zsh -ic \"...\"")
    return k


def pedir(metodo, ruta, cuerpo=None):
    req = urllib.request.Request(API + ruta, data=json.dumps(cuerpo).encode() if cuerpo else None, method=metodo,
                                 headers={"Authorization": f"Bearer {key()}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors="replace")[:400]
        ayuda = {401: "clave mal copiada", 402: "sin saldo: cargá crédito en ApiMart"}.get(e.code, "")
        sys.exit(f"ApiMart error {e.code} {ayuda}\n{txt}")


def saldo():
    return pedir("GET", "/user/balance").get("remain_balance")


def esperar(tid, maxw=3600):
    """Espera larga a propósito: cortar antes y reenviar = pagar dos veces."""
    t0 = time.time()
    while time.time() - t0 < maxw:
        d = pedir("GET", f"/tasks/{tid}")["data"]
        if d["status"] == "completed":
            return d
        if d["status"] == "failed":
            sys.exit(f"Falló la tarea {tid} (si fue el filtro de contenido no cobra: reformulá el prompt)\n{json.dumps(d)[:600]}")
        time.sleep(8)
    sys.exit(f"Se pasó el tiempo esperando {tid}. Consultala más tarde, no la reenvíes.")


def bajar(url, out):
    for _ in range(12):
        r = subprocess.run(["curl", "-sS", "-L", "-C", "-", "--connect-timeout", "20", "--max-time", "300", "-o", out + ".part", url])
        if r.returncode == 0 and os.path.exists(out + ".part") and os.path.getsize(out + ".part") > 10000:
            os.replace(out + ".part", out)
            return out
        time.sleep(10)
    sys.exit(f"DESCARGA FALLIDA (no regenerar): python3 apimart.py bajar '{url}' '{out}'")


_subidas = {}


def subir(path):
    """ApiMart pide URL pública: sube a catbox.moe (gratis)."""
    if path.startswith("http"):
        return path
    if path in _subidas:
        return _subidas[path]
    for _ in range(4):
        r = subprocess.run(["curl", "-s", "-F", "reqtype=fileupload", "-F", f"fileToUpload=@{path}",
                            "https://catbox.moe/user/api.php"], capture_output=True, text=True)
        u = r.stdout.strip()
        if u.startswith("http"):
            _subidas[path] = u
            return u
        time.sleep(5)
    sys.exit(f"No pude subir {path}: {r.stdout[:200]}")


def anotar(out, tid, d):
    with open(os.path.join(os.path.dirname(os.path.abspath(out)), "costos.jsonl"), "a") as f:
        f.write(json.dumps({"out": os.path.basename(out), "costo": d.get("cost"), "task": tid}) + "\n")
    print("OK", out, "· costo US$", d.get("cost"), flush=True)


def url_resultado(d, tipo):
    u = d["result"][tipo][0]["url"]
    return u[0] if isinstance(u, list) else u


def imagen(a):
    m = IMAGEN.get(a.modelo, a.modelo)
    if a.ref:
        m = IMAGEN["banana"] if a.modelo == "gpt" else m
        cuerpo = {"model": m, "prompt": a.prompt, "image_urls": [subir(r) for r in a.ref], "size": a.formato, "resolution": "2K"}
    else:
        cuerpo = {"model": m, "prompt": a.prompt, "size": a.formato, "n": 1}
    tid = pedir("POST", "/images/generations", cuerpo)["data"][0]["task_id"]
    d = esperar(tid, 900)
    bajar(url_resultado(d, "images"), a.out)
    anotar(a.out, tid, d)


def video(a):
    m = VIDEO.get(a.modelo, a.modelo)
    if m.startswith("wan3"):
        # resolución SIEMPRE explícita: si falta, ApiMart cobra 1080P (4 veces más caro que 480P)
        # prompt_extend=False: que no reescriba el prompt ni el diálogo
        cuerpo = {"model": m, "prompt": a.prompt, "duration": max(2, min(30, a.seg)), "resolution": (a.res or "480p").upper(),
                  "aspect_ratio": a.formato, "image_urls": [subir(a.img)], "generation_type": "frame",
                  "prompt_extend": False, "audio": True}
    elif m.startswith("veo"):
        cuerpo = {"model": m, "prompt": a.prompt, "duration": 8, "aspect_ratio": a.formato,
                  "image_urls": [subir(a.img)], "generation_type": "frame"}
    elif m == "muse-video-ext":
        cuerpo = {"model": m, "prompt": a.prompt, "duration": min(10, a.seg), "resolution": "720p",
                  "aspect_ratio": a.formato, "image_urls": [subir(a.img)]}
    else:
        cuerpo = {"model": m, "prompt": a.prompt, "duration": max(3, min(10, a.seg)), "resolution": a.res or "360p",
                  "aspect_ratio": a.formato, "first_frame_image": subir(a.img)}
    tid = pedir("POST", "/videos/generations", cuerpo)["data"][0]["task_id"]
    print("enviada", tid, flush=True)
    d = esperar(tid)
    bajar(url_resultado(d, "videos"), a.out)
    anotar(a.out, tid, d)


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("saldo")
    i = sp.add_parser("imagen")
    i.add_argument("--prompt", required=True); i.add_argument("--ref", action="append")
    i.add_argument("--modelo", default="banana"); i.add_argument("--formato", default="9:16"); i.add_argument("--out", required=True)
    v = sp.add_parser("video")
    v.add_argument("--prompt", required=True); v.add_argument("--img", required=True)
    v.add_argument("--modelo", default="wan"); v.add_argument("--seg", type=int, default=6)
    v.add_argument("--res"); v.add_argument("--formato", default="9:16"); v.add_argument("--out", required=True)
    b = sp.add_parser("bajar"); b.add_argument("url"); b.add_argument("out")
    a = p.parse_args()
    if a.cmd == "saldo":
        print(f"Saldo ApiMart: US$ {saldo()}")
    elif a.cmd == "bajar":
        bajar(a.url, a.out); print("OK", a.out)
    else:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        if os.path.exists(a.out):
            sys.exit(f"Ya existe {a.out}: movelo a descartes/ si querés rehacerlo (así no se paga dos veces sin querer).")
        imagen(a) if a.cmd == "imagen" else video(a)
        print(f"Saldo: US$ {saldo()}")


if __name__ == "__main__":
    main()
