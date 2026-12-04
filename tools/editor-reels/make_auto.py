#!/usr/bin/env python3
# Usage: make_clip.py <drive_file_id> <start_s> <dur_s> <out_name> <saturation>
import sys, os, re, subprocess, numpy as np
from faster_whisper import WhisperModel

fid, start, dur, name, sat = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], float(sys.argv[5])
W = '/home/claude/scratch.0P2a/batch'
src = f'{W}/src_{fid}.mp4'
out_dir = '/home/claude/niko-videos/videos/2026-12-06/subs'
os.makedirs(out_dir, exist_ok=True)
out = f'{out_dir}/{name}.mp4'
ass = f'{W}/{name}.ass'

if not os.path.exists(src) or os.path.getsize(src) < 1000:
    subprocess.run(['curl', '-sL', '-o', src,
        f'https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t'], check=True)

# 1) audio for transcription (16 kHz mono float32)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-t', str(dur), '-i', src,
    '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

model = WhisperModel('/opt/whisper-medium', device='cpu', compute_type='int8', cpu_threads=2)
segs, _ = model.transcribe(audio, language='es', vad_filter=True, beam_size=5)

FIX = [(r'\bNico\b', 'Niko'), (r'\bposito\b', 'Pocito'), (r'\bCalzadas\b', 'Calzados'),
       (r'Saber Monde|Sabio Armandre', 'Cyber Monday')]
KEY = {'niko', 'calzados', 'zapatillas', 'sandalias', 'botas', 'cuotas', 'descuento', 'oferta', 'precio', 'local', 'san', 'juan'}

def ts(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'

lines = []
alltext = ''
for s in segs:
    txt = s.text.strip()
    if not txt or re.search(r'amara', txt, re.I):
        continue
    if s.avg_logprob < -2.2 or s.no_speech_prob > 0.9:
        continue  # ruido / confianza muy baja: no se quema
    for a, b in FIX:
        txt = re.sub(a, b, txt)
    alltext += ' ' + txt
    words = []
    for w in txt.split():
        core = re.sub(r'[^\wáéíóúñ]', '', w).lower()
        words.append(r'{\c&H000006E1&}' + w + r'{\c&HFFFFFF&}' if core in KEY else w)
    body = ' '.join(words)
    lines.append(f'Dialogue: 0,{ts(s.start)},{ts(min(s.end, dur))},Default,,0,0,0,,{body}')

RISK = r'sorteo|feria|ma[ñn]ana|lucas|\$|cuotas|descuento|oferta|promo|cyber|2x|3x|liquidaci|v[ií]a lola'
if re.search(RISK, alltext, re.I):
    print('SKIP_CONTENT (promo/fecha/precio sin confirmar):', re.search(RISK, alltext, re.I).group(0))
    sys.exit(3)

with open(ass, 'w', encoding='utf-8') as f:
    f.write('[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n')
    f.write('[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n')
    f.write('Style: Default,DejaVu Sans,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,1,2,60,60,380,1\n\n')
    f.write('[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n')
    f.write('\n'.join(lines) + '\n')

# 2) one encode pass: cut + vertical 1080x1920 + color variant + burned subtitles
vf = (f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p,"
      f"eq=saturation={sat}:contrast=1.03:brightness=0.01,ass={ass}")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-threads', '2', '-ss', str(start), '-t', str(dur), '-i', src,
    '-vf', vf, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22',
    '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', out], check=True)
print('OK', out, 'lines', len(lines))
