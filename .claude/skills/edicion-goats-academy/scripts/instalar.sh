#!/bin/bash
# Instala todo lo que necesita Edición GOATS Academy (Mac o Linux). Se corre una sola vez.
set -e
if [ "$(uname)" = "Linux" ]; then
  # Nube / Linux: apt en vez de Homebrew
  if ! command -v ffmpeg >/dev/null || ! command -v bc >/dev/null || ! python3 -c "import ensurepip" 2>/dev/null; then
    apt-get update -qq && apt-get install -y -qq ffmpeg bc python3-venv
  fi
  PYB=/usr/bin/python3
else
  if ! command -v brew >/dev/null; then
    echo "Falta Homebrew. Instalalo desde https://brew.sh y volvé a correr este script."; exit 1
  fi
  brew list ffmpeg >/dev/null 2>&1 || brew install ffmpeg
  brew list python@3.12 >/dev/null 2>&1 || brew install python@3.12
  PYB=$(brew --prefix python@3.12)/bin/python3.12
fi
[ -d ~/.venvs/goats ] || "$PYB" -m venv ~/.venvs/goats
~/.venvs/goats/bin/pip install -q --upgrade pip
~/.venvs/goats/bin/pip install -q pillow numpy "opencv-python-headless<5" faster-whisper "av<19"
echo
if [ "$(uname)" = "Linux" ]; then
  echo "✔ Listo. En la nube la clave de ApiMart va como secreto de red de api.apimart.ai (ver SKILL.md, sección 0)."
  exit 0
fi
if grep -q APIMART_API_KEY ~/.zshrc 2>/dev/null; then
  echo "✔ La clave de ApiMart ya está en ~/.zshrc"
else
  echo "Falta la clave de ApiMart. Pegá en la Terminal (con tu clave):"
  echo "  echo 'export APIMART_API_KEY=\"sk-TU_CLAVE\"' >> ~/.zshrc && source ~/.zshrc"
fi
echo "✔ Listo. Probá: zsh -ic \"~/.venvs/goats/bin/python $(cd "$(dirname "$0")" && pwd)/apimart.py saldo\""
