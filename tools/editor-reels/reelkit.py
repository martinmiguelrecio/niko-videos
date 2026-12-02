"""reelkit: edición de reels verticales solo con ffmpeg.

Sin IA generativa de vídeo: cortes de silencio, zoom alterno, audio normalizado,
subtítulos dinámicos (ASS), gancho en pantalla, estilos visuales y sonidos de corte.
Todas las funciones trabajan con rutas de archivo y llaman a ffmpeg/ffprobe.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile

W, H, FPS = 1080, 1920, 30


# ---------------------------------------------------------------- utilidades

def need_ffmpeg():
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise SystemExit(f"Falta {tool}. Instálalo (apt install ffmpeg) o pide a Claude que lo instale.")


def run(cmd, quiet=True):
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        tail = "\n".join(res.stderr.strip().splitlines()[-25:])
        raise RuntimeError(f"ffmpeg falló:\n{tail}")
    return res


def probe(path):
    out = run(["ffprobe", "-v", "error", "-show_entries",
               "format=duration:stream=codec_type,width,height", "-of", "json", path]).stdout
    data = json.loads(out)
    dur = float(data["format"]["duration"])
    vid = next((s for s in data["streams"] if s.get("codec_type") == "video"), {})
    has_audio = any(s.get("codec_type") == "audio" for s in data["streams"])
    return {"duration": dur, "width": vid.get("width"), "height": vid.get("height"), "has_audio": has_audio}


def ffmpeg_filter(inputs, filter_text, maps, output, extra=None):
    """Ejecuta ffmpeg con el grafo de filtros en un archivo (evita límites de longitud)."""
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(filter_text)
        script = f.name
    cmd = ["ffmpeg", "-y", "-hide_banner"]
    for i in inputs:
        cmd += i if isinstance(i, list) else ["-i", i]
    cmd += ["-filter_complex_script", script]
    for m in maps:
        cmd += ["-map", m]
    cmd += ["-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
            "-movflags", "+faststart"]
    cmd += extra or []
    cmd.append(output)
    try:
        run(cmd)
    finally:
        os.unlink(script)


# ---------------------------------------------------------------- cortes

def detect_silences(path, noise_db=-35, min_silence=0.4):
    res = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af",
                          f"silencedetect=noise={noise_db}dB:d={min_silence}", "-f", "null", "-"],
                         capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", res.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", res.stderr)]
    sil = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else None
        sil.append((max(0.0, s), e))
    return sil


def keep_segments(duration, silences, pad=0.12, min_keep=0.3):
    """Tramos con voz, con un pequeño margen para no comerse sílabas."""
    keep, cur = [], 0.0
    for s, e in silences:
        end = min(duration, s + pad)
        if end - cur >= min_keep:
            keep.append((round(cur, 3), round(end, 3)))
        if e is None:
            cur = duration
            break
        cur = max(cur, e - pad)
    if duration - cur >= min_keep:
        keep.append((round(cur, 3), round(duration, 3)))
    return keep or [(0.0, duration)]


def cover_scale():
    return f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS}"


def render_base(src, out, segments=None, zoom=1.12, zoom_every=2, loudnorm=True):
    """Corta, encuadra a 1080x1920, aplica zoom alterno y normaliza el audio.

    Devuelve el mapa de tiempos [(ini_original, fin_original, ini_nuevo)].
    """
    info = probe(src)
    segments = segments or [(0.0, info["duration"])]
    parts, mapping, t = [], [], 0.0
    for i, (a, b) in enumerate(segments):
        v = f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,{cover_scale()}"
        if zoom and zoom > 1 and zoom_every and i % zoom_every == 1:
            v += f",crop=iw/{zoom}:ih/{zoom},scale={W}:{H},setsar=1"
        parts.append(v + f"[v{i}]")
        if info["has_audio"]:
            parts.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS[a{i}]")
        else:
            parts.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{b - a}[a{i}]")
        mapping.append((a, b, round(t, 3)))
        t += b - a
    n = len(segments)
    chain = "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a0]"
    audio = "[a0]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]" if loudnorm else "[a0]anull[a]"
    ffmpeg_filter([src], ";\n".join(parts + [chain, audio]), ["[v]", "[a]"], out)
    return mapping


def map_time(t, mapping):
    """Pasa un tiempo del vídeo original al vídeo ya cortado (o None si cae en un corte)."""
    for a, b, nt in mapping:
        if a <= t <= b:
            return round(nt + (t - a), 3)
    return None


def cut_points(mapping):
    return [nt for _, _, nt in mapping[1:]]


# ---------------------------------------------------------------- subtítulos

def parse_srt(path):
    text = open(path, encoding="utf-8-sig").read()
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.strip().splitlines()
        tl = next((l for l in lines if "-->" in l), None)
        if not tl:
            continue
        a, b = [_srt_t(x) for x in tl.split("-->")]
        words = " ".join(l for l in lines[lines.index(tl) + 1:]).strip()
        if words:
            cues.append({"start": a, "end": b, "text": words})
    return cues


def _srt_t(s):
    h, m, rest = s.strip().replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(rest)


def remap_cues(cues, mapping):
    out = []
    for c in cues:
        a, b = map_time(c["start"], mapping), map_time(c["end"], mapping)
        if a is None and b is None:
            continue
        a = a if a is not None else max(0.0, b - 1.0)
        b = b if b is not None else a + 1.0
        out.append({"start": a, "end": max(b, a + 0.3), "text": c["text"]})
    return out


def transcribe(path, language="es"):
    """Transcripción con marcas por palabra si faster-whisper está disponible."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(path, language=language, word_timestamps=True, vad_filter=True)
    words = []
    for s in segs:
        for w in s.words or []:
            words.append({"start": w.start, "end": w.end, "text": w.word.strip()})
    return words or None


def chunk_cues(cues, max_words=3):
    """Parte las frases en golpes de 1-3 palabras (estilo subtítulo de reel)."""
    out = []
    for c in cues:
        words = c["text"].split()
        if len(words) <= max_words:
            out.append(c)
            continue
        groups = [words[i:i + max_words] for i in range(0, len(words), max_words)]
        step = (c["end"] - c["start"]) / len(groups)
        for i, g in enumerate(groups):
            out.append({"start": c["start"] + i * step, "end": c["start"] + (i + 1) * step, "text": " ".join(g)})
    return out


def words_to_cues(words, max_words=3, max_gap=0.6):
    cues, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or w["start"] - cur[-1]["end"] > max_gap):
            cues.append({"start": cur[0]["start"], "end": cur[-1]["end"], "text": " ".join(x["text"] for x in cur)})
            cur = []
        cur.append(w)
    if cur:
        cues.append({"start": cur[0]["start"], "end": cur[-1]["end"], "text": " ".join(x["text"] for x in cur)})
    return cues


def offset_cues(cues, dt):
    return [{**c, "start": c["start"] + dt, "end": c["end"] + dt} for c in cues]


def _ass_t(t):
    t = max(0.0, t)
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _ass_esc(s):
    return s.replace("\\", "\\\\").replace("{", "(").replace("}", ")").replace("\n", "\\N")


def wrap(text, width=18):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return "\n".join(lines)


def write_ass(path, cues=None, hook=None, hook_secs=3.0, sub_color="&H00FFFFFF", font="Inter",
              uppercase=True, sub_box=False):
    """Un archivo ASS con dos estilos: Sub (abajo, por palabras) y Hook (arriba, primeros segundos)."""
    border = 3 if sub_box else 1
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{font},84,{sub_color},&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,{border},6,0,2,80,80,520,1
Style: Hook,{font},76,&H00FFFFFF,&H000000FF,&H22000000,&H22000000,-1,0,0,0,100,100,0,0,3,26,0,8,90,90,300,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    if hook:
        lines.append(f"Dialogue: 1,{_ass_t(0)},{_ass_t(hook_secs)},Hook,,0,0,0,,{_ass_esc(wrap(hook))}")
    for c in cues or []:
        txt = c["text"].upper() if uppercase else c["text"]
        pop = r"{\fscx80\fscy80\t(0,90,\fscx100\fscy100)}"
        lines.append(f"Dialogue: 0,{_ass_t(c['start'])},{_ass_t(c['end'])},Sub,,0,0,0,,{pop}{_ass_esc(txt)}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(lines) + "\n")


# ---------------------------------------------------------------- estilos

STYLES = {
    "A": {"name": "Limpio", "vf": "", "sub_color": "&H00FFFFFF", "speed": 1.0, "sfx": False},
    "B": {"name": "Ritmo alto", "vf": "eq=saturation=1.25:contrast=1.08", "sub_color": "&H0000E5FF",
          "speed": 1.08, "sfx": True},
    "C": {"name": "Espejo cálido", "vf": "hflip,colorbalance=rs=0.08:gs=0.02:bs=-0.08,eq=saturation=1.08",
          "sub_color": "&H00FFFFFF", "speed": 1.0, "sfx": False},
    "D": {"name": "Blanco y negro", "vf": "hue=s=0,eq=contrast=1.25:brightness=-0.02",
          "sub_color": "&H00FFFFFF", "speed": 1.0, "sfx": False},
    "E": {"name": "Tutorial", "vf": f"crop=iw/1.05:ih/1.05,scale={W}:{H},setsar=1",
          "sub_color": "&H00FFFFFF", "speed": 1.0, "sfx": False, "progress": True, "sub_box": True},
}


def render_final(base, out, ass_path=None, vf="", speed=1.0, sfx_times=None, progress=False,
                 progress_color="0x8E1F36"):
    """Aplica estilo -> textos -> barra de progreso -> sonidos -> velocidad."""
    info = probe(base)
    dur = info["duration"]
    inputs = [base]
    chain = ["[0:v]" + (vf + "," if vf else "") + "null"]
    v = ",".join(chain)
    if ass_path:
        p = ass_path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        v += f",ass='{p}'"
    graph = [v + "[vt]"]
    last_v = "[vt]"
    if progress:
        graph.append(f"color=c={progress_color}:s={W}x16:r={FPS}[bar]")
        graph.append(f"{last_v}[bar]overlay=x='-W+W*t/{dur:.3f}':y=H-16:shortest=1[vp]")
        last_v = "[vp]"
    last_a = "[0:a]"
    times = [t for t in (sfx_times or []) if 0.2 < t < dur - 0.1][:40]
    if times:
        inputs.append(["-f", "lavfi", "-t", "0.12", "-i",
                       "aevalsrc='0.35*sin(2*PI*900*t)*exp(-38*t)':s=48000:c=stereo"])
        n = len(times)
        graph.append(f"[1:a]asplit={n}" + "".join(f"[p{i}]" for i in range(n)))
        for i, t in enumerate(times):
            ms = int(t * 1000)
            graph.append(f"[p{i}]adelay={ms}|{ms}[d{i}]")
        graph.append("[0:a]" + "".join(f"[d{i}]" for i in range(n)) +
                     f"amix=inputs={n + 1}:normalize=0:duration=first[am]")
        last_a = "[am]"
    if speed and abs(speed - 1.0) > 1e-3:
        graph.append(f"{last_v}setpts=PTS/{speed}[vs]")
        graph.append(f"{last_a}atempo={speed}[as]")
        last_v, last_a = "[vs]", "[as]"
    else:
        graph.append(f"{last_a}anull[as]")
        last_a = "[as]"
    ffmpeg_filter(inputs, ";\n".join(graph), [last_v, last_a], out)


def concat(clips, out):
    n = len(clips)
    graph = "".join(f"[{i}:v][{i}:a]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
    ffmpeg_filter(clips, graph, ["[v]", "[a]"], out)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)
