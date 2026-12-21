#!/bin/bash
# Música de fondo que se escucha pero baja sola cuando hablan (sidechain).
# Uso: bash musica.sh video.mp4 musica.mp3 salida.mp4
#   MVOL=-9dB   volumen de la música (más negativo = más baja)
#   MRAT=4      cuánto baja al hablar (más alto = baja más)
#   MINI=0      segundo de la canción donde arranca
set -e
V="$1"; M="$2"; O="$3"
MVOL="${MVOL:--9dB}"; MRAT="${MRAT:-4}"; MINI="${MINI:-0}"
D=$(ffprobe -v 0 -show_entries format=duration -of csv=p=0 "$V")
ffmpeg -v error -y -i "$V" -ss "$MINI" -stream_loop -1 -i "$M" -filter_complex \
"[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[voz][sc];\
[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=$MVOL,atrim=0:$D,afade=t=out:st=$(echo "$D-1.2" | bc):d=1.2[mus];\
[mus][sc]sidechaincompress=threshold=0.03:ratio=$MRAT:attack=20:release=350[musd];\
[voz][musd]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[a]" \
-map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest "$O"
echo "OK $O"
