"""Saca la matriz de trial reels: ganchos x estilos.

Uso:
  python variantes.py proyecto/ --hooks ganchos.json --out reels/ [--styles ABCDE]
                      [--hook-clips g1.mp4 g2.mp4 ...]

ganchos.json: lista de textos, uno por gancho (máx. 6), p. ej. ["Estás cobrando poco", ...]
--hook-clips: opcional, un clip grabado por gancho, en el mismo orden. Se pone delante del vídeo.

Crea en --out un MP4 por combinación (G1-A.mp4 ... G6-E.mp4) y registro.csv para anotar resultados.
"""
import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reelkit as rk  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("proyecto")
    ap.add_argument("--hooks", required=True)
    ap.add_argument("--out", default="reels")
    ap.add_argument("--styles", default="ABCDE")
    ap.add_argument("--hook-clips", nargs="*")
    a = ap.parse_args()

    rk.need_ffmpeg()
    proj = rk.load_json(os.path.join(a.proyecto, "proyecto.json"))
    base = os.path.join(a.proyecto, proj["base"])
    body_cues = proj.get("cues") or []
    body_cuts = proj.get("cortes") or []
    hooks = rk.load_json(a.hooks)[:6]
    styles = [s for s in a.styles.upper() if s in rk.STYLES]
    clips = a.hook_clips or []
    if clips and len(clips) != len(hooks):
        raise SystemExit("Pon un clip por gancho, en el mismo orden que ganchos.json.")

    os.makedirs(a.out, exist_ok=True)
    tmp = os.path.join(a.out, "_tmp")
    os.makedirs(tmp, exist_ok=True)
    rows = []

    for gi, hook in enumerate(hooks, 1):
        body, cues, cuts = base, body_cues, body_cuts
        if clips:
            raw = clips[gi - 1]
            info = rk.probe(raw)
            seg = rk.keep_segments(info["duration"], rk.detect_silences(raw)) if info["has_audio"] else None
            hb = os.path.join(tmp, f"G{gi}_gancho.mp4")
            rk.render_base(raw, hb, seg, zoom=None)
            hd = rk.probe(hb)["duration"]
            words = rk.transcribe(hb)
            hook_cues = rk.words_to_cues(words) if words else []
            body = os.path.join(tmp, f"G{gi}_cuerpo.mp4")
            rk.concat([hb, base], body)
            cues = hook_cues + rk.offset_cues(body_cues, hd)
            cuts = [hd] + [t + hd for t in body_cuts]

        for s in styles:
            st = rk.STYLES[s]
            ass = os.path.join(tmp, f"G{gi}-{s}.ass")
            rk.write_ass(ass, cues, hook=hook, sub_color=st["sub_color"], sub_box=st.get("sub_box", False))
            name = f"G{gi}-{s}.mp4"
            rk.render_final(body, os.path.join(a.out, name), ass, vf=st["vf"], speed=st["speed"],
                            sfx_times=cuts if st["sfx"] else None, progress=st.get("progress", False))
            rows.append([name, f"G{gi}", hook, s, st["name"], "", "", "", "", ""])
            print(f"OK  {name}")

    reg = os.path.join(a.out, "registro.csv")
    header = ["archivo", "gancho", "texto_gancho", "estilo", "nombre_estilo", "publicado",
              "visualizaciones_24h", "tiempo_medio_s", "compartidos", "guardados"]
    merged = {}
    if os.path.exists(reg):  # tandas: conserva lo de ejecuciones anteriores
        with open(reg, newline="", encoding="utf-8-sig") as f:
            for r in list(csv.reader(f))[1:]:
                if r:
                    merged[r[0]] = r
    for r in rows:
        merged.setdefault(r[0], r)
    with open(reg, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(sorted(merged.values(), key=lambda r: r[0]))
    print(f"Hecho: {len(rows)} reels en {a.out} + registro.csv")


if __name__ == "__main__":
    main()
