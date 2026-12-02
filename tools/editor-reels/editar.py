"""Edita un vídeo en bruto y deja la pieza madre lista para variaciones.

Uso:
  python editar.py BRUTO.mp4 --out proyecto/ --hook "Texto del gancho" [--srt subs.srt]
                   [--no-cut] [--no-zoom] [--no-sfx] [--silence-db -35] [--min-silence 0.4]
  python editar.py BRUTO.mp4 --out proyecto/ --solo-textos   (tras retocar proyecto/subs.ass)

Crea en --out:
  base.mp4          vídeo cortado, en vertical, con zooms y audio normalizado, SIN textos
  reel_editado.mp4  base + subtítulos + gancho en pantalla + sonidos en los cortes
  subs.ass          subtítulos y gancho (se pueden retocar a mano)
  proyecto.json     datos que usa la skill de trial reels
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reelkit as rk  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("--out", default="proyecto")
    ap.add_argument("--hook", default="")
    ap.add_argument("--srt")
    ap.add_argument("--no-cut", action="store_true")
    ap.add_argument("--no-zoom", action="store_true")
    ap.add_argument("--no-sfx", action="store_true")
    ap.add_argument("--silence-db", type=float, default=-35)
    ap.add_argument("--min-silence", type=float, default=0.4)
    ap.add_argument("--solo-textos", action="store_true",
                    help="no vuelve a cortar: re-renderiza reel_editado.mp4 con el subs.ass ya retocado")
    a = ap.parse_args()

    rk.need_ffmpeg()
    if a.solo_textos:
        proj = rk.load_json(os.path.join(a.out, "proyecto.json"))
        final = os.path.join(a.out, "reel_editado.mp4")
        rk.render_final(os.path.join(a.out, "base.mp4"), final, os.path.join(a.out, "subs.ass"),
                        sfx_times=None if a.no_sfx else proj["cortes"])
        print(f"OK  {final} (solo textos)")
        return
    os.makedirs(a.out, exist_ok=True)
    info = rk.probe(a.raw)

    if a.no_cut or not info["has_audio"]:
        segments = [(0.0, info["duration"])]
    else:
        sil = rk.detect_silences(a.raw, a.silence_db, a.min_silence)
        segments = rk.keep_segments(info["duration"], sil)

    base = os.path.join(a.out, "base.mp4")
    mapping = rk.render_base(a.raw, base, segments, zoom=None if a.no_zoom else 1.12)
    base_dur = rk.probe(base)["duration"]

    subs_source = "ninguna"
    cues = None
    if a.srt:
        cues = rk.chunk_cues(rk.remap_cues(rk.parse_srt(a.srt), mapping))
        subs_source = "srt"
    else:
        words = rk.transcribe(base)
        if words:
            cues = rk.words_to_cues(words)
            subs_source = "whisper"

    cuts = rk.cut_points(mapping)
    ass = os.path.join(a.out, "subs.ass")
    rk.write_ass(ass, cues, hook=a.hook or None)
    final = os.path.join(a.out, "reel_editado.mp4")
    rk.render_final(base, final, ass, sfx_times=None if a.no_sfx else cuts)

    rk.save_json(os.path.join(a.out, "proyecto.json"), {
        "base": "base.mp4", "duracion_original": round(info["duration"], 2),
        "duracion_editada": round(base_dur, 2), "cortes": cuts, "hook": a.hook,
        "subtitulos": subs_source, "cues": cues or [],
    })
    print(f"OK  {final}")
    print(f"    {info['duration']:.1f}s -> {base_dur:.1f}s, {len(segments)} tramos, subtítulos: {subs_source}")


if __name__ == "__main__":
    main()
