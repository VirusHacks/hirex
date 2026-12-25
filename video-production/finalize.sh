#!/bin/zsh
# Final mix loudness + validation (from gen-ed/ClearAir finalize.sh). Video stream-copied; audio two-pass loudnorm to
# -15 LUFS / -1.5 dBTP, AAC 192k 48 kHz. Usage: ./finalize.sh <render.mp4>
set -e
cd "${0:A:h}"
IN=${1:-hyperframes-project/renders/final_raw.mp4}; OUT=output/HIREX_FILM.mp4
j=$(ffmpeg -hide_banner -i $IN -vn -af loudnorm=I=-15:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
read ii itp ilra ith off <<< "$(echo $j | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['input_i'],d['input_tp'],d['input_lra'],d['input_thresh'],d['target_offset'])")"
echo "input loudness ${ii} LUFS, true peak ${itp} dBTP"
ffmpeg -y -loglevel error -i $IN -map 0:v:0 -map 0:a:0 -c:v copy \
  -af "loudnorm=I=-15:TP=-1.5:LRA=11:measured_I=${ii}:measured_TP=${itp}:measured_LRA=${ilra}:measured_thresh=${ith}:offset=${off}:linear=true,aresample=48000" \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart $OUT
echo "== ffprobe"
ffprobe -v error -show_entries format=duration,size,bit_rate:stream=codec_name,profile,width,height,pix_fmt,r_frame_rate,display_aspect_ratio,sample_rate,channels -of default=nw=1 $OUT
echo "== loudness after"
ffmpeg -hide_banner -i $OUT -vn -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|LRA|Peak):" | tail -3
echo "== black frames (>0.5 s)"
ffmpeg -hide_banner -i $OUT -vf "blackdetect=d=0.5:pix_th=0.06" -an -f null - 2>&1 | grep blackdetect || echo none
echo "== silences (>2.5 s at -45 dB)"
ffmpeg -hide_banner -i $OUT -vn -af "silencedetect=n=-45dB:d=2.5" -f null - 2>&1 | grep -E "silence_(start|end)" || echo none
echo "== decode integrity"
ffmpeg -v error -i $OUT -f null - 2>&1 | head -5 || true
echo done
