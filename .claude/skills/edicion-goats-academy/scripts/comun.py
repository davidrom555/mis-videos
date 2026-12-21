"""Utilidades compartidas: ffmpeg, duración, audio, Whisper y fuentes."""
import os, re, shutil, subprocess, sys, unicodedata
import numpy as np

FF = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FP = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"Falló: {' '.join(cmd[:6])}...\n{r.stderr[-1500:]}")
    return r


def dur(p):
    return float(subprocess.run([FP, "-v", "0", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout.strip())


def info(p):
    o = subprocess.run([FP, "-v", "0", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                        "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip().split(",")
    n, d = o[2].split("/")
    return int(o[0]), int(o[1]), float(n) / float(d)


def tiene_audio(p):
    return bool(subprocess.run([FP, "-v", "0", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", p],
                               capture_output=True, text=True).stdout.strip())


def audio(p, sr=16000):
    return np.frombuffer(subprocess.run([FF, "-v", "error", "-i", p, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                                        capture_output=True).stdout, np.float32).copy()


_modelo = None


def palabras(p, idioma="es"):
    """[(inicio, fin, palabra)] con faster-whisper (modelo small por defecto; WHISPER=large-v3 para más precisión)."""
    global _modelo
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")   # descarga HTTP común: xet usa hosts que la nube bloquea
    from faster_whisper import WhisperModel
    if _modelo is None:
        _modelo = WhisperModel(os.environ.get("WHISPER", "small"), device="cpu", compute_type="int8")
    segs, _ = _modelo.transcribe(p, language=idioma, word_timestamps=True, vad_filter=True,
                                 condition_on_previous_text=False)
    out = []
    for s in segs:
        for w in s.words or []:
            t = w.word.strip()
            if t:
                out.append((round(w.start, 2), round(w.end, 2), t))
    return out


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ ]", " ", s).split()


def fuente(tam, negra=True):
    from PIL import ImageFont
    nombres = (["Arial Black.ttf", "ariblk.ttf"] if negra else []) + ["Arial Bold.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"]
    carpetas = ["/System/Library/Fonts/Supplemental", "/Library/Fonts", "/System/Library/Fonts",
                os.path.expanduser("~/Library/Fonts"), "/usr/share/fonts/truetype/dejavu", "C:/Windows/Fonts"]
    for n in nombres:
        for c in carpetas:
            f = os.path.join(c, n)
            if os.path.exists(f):
                return ImageFont.truetype(f, tam)
    return ImageFont.load_default()


def leer_cuadros(p, w, h):
    proc = subprocess.Popen([FF, "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        b = proc.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    proc.wait()


def escritor(out, w, h, fps, audio_de=None):
    cmd = [FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", f"{fps}", "-i", "-"]
    if audio_de and tiene_audio(audio_de):
        cmd += ["-i", audio_de, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-shortest", "-movflags", "+faststart", out]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)
