"""
exportar_premiere.py — gera uma SEQUENCIA PRONTA do Premiere (FCP7 XML) para o
video finalizado, usando OpenTimelineIO + otio-fcp-adapter (adapter "fcp_xml").

Entrada (pasta):
    video_completo.mp4            -> V1
    video_completo_voz.wav        -> A1
    video_completo_sfx.wav        -> A2   (ou, se existirem,
    video_completo_sfx_ambiente.wav -> A2 e video_completo_sfx_pontual.wav -> A3)
    video_completo_musica.wav     -> proxima faixa (A3, ou A4 com ambiente/pontual)
    video_completo_capitulos.txt  -> marcadores da sequencia (um por capitulo)

Tudo comeca em 0; duracoes vem do ffprobe. Caminhos absolutos (file:///) para o
Premiere religar sozinho. Sequencia 1920x1080, 30 fps.

Uso:
    python exportar_premiere.py "D:\\animeif\\NN- nome\\edicao" [-o saida.xml]
                                [--cues cues.json] [--nome "Sequencia"] [--fps 30]

    --cues: JSON com lista [{"t": 12.5, "nome": "piada"}, ...]  (t em segundos
            ou "m:ss.xx"); vira marcador extra na sequencia.

No Premiere: Arquivo > Importar... > escolher o .xml  -> aparece uma pasta/bin
com a sequencia pronta (V1 + faixas de audio + marcadores dos capitulos).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import opentimelineio as otio

LARG, ALT = 1920, 1080
SR = 48000
BASE = "video_completo"


# ---------------------------------------------------------------- utilidades
def ffprobe_dur(caminho: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(caminho)],
        capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def ffprobe_canais(caminho: Path) -> int:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=channels", "-of", "default=nw=1:nk=1",
         str(caminho)], capture_output=True, text=True).stdout.strip()
    try:
        return int(out.splitlines()[0])
    except (ValueError, IndexError):
        return 0


def tempo_para_seg(txt) -> float:
    """Aceita 12.5, "12.5", "1:02.33" ou "1:02:03.5"."""
    if isinstance(txt, (int, float)):
        return float(txt)
    seg = 0.0
    for parte in str(txt).strip().split(":"):
        seg = seg * 60 + float(parte)
    return seg


def ler_capitulos(arq: Path):
    """Linhas tipo '1:02.33  sec02  How it happened  (75.8 s)'."""
    caps = []
    if not arq.exists():
        return caps
    rx = re.compile(r"^\s*(\d+(?::\d+)*(?:\.\d+)?)\s+(\S+)\s+(.*?)\s*(?:\(\s*[\d.]+\s*s\s*\))?\s*$")
    for linha in arq.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        if not linha.strip() or linha.strip().lower().startswith("total"):
            continue
        m = rx.match(linha)
        if not m:
            continue
        caps.append((tempo_para_seg(m.group(1)), m.group(3).strip() or m.group(2), m.group(2)))
    return caps


def ler_cues(arq: Path):
    dados = json.loads(arq.read_text(encoding="utf-8-sig"))
    if isinstance(dados, dict):  # aceita {"cues": [...]} tambem
        dados = dados.get("cues", [])
    return [(tempo_para_seg(c["t"]), str(c.get("nome", "cue"))) for c in dados]


def frames(seg: float, fps: int) -> int:
    return int(round(seg * fps))


# ------------------------------------------------------------- montagem OTIO
def ffprobe_quadros_video(caminho: Path, fps: int) -> int:
    """Quadros reais do stream de video (o format=duration inclui o audio e
    pode passar do fim do video -> quadros 'offline' no Premiere)."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=nb_frames,duration", "-of", "default=nw=1",
         str(caminho)], capture_output=True, text=True).stdout
    d = dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
    if d.get("nb_frames", "N/A").isdigit():
        return int(d["nb_frames"])
    try:
        return int(float(d["duration"]) * fps)
    except (KeyError, ValueError):
        return int(ffprobe_dur(caminho) * fps)


def clip(caminho: Path, fps: int, nome_faixa: str):
    if caminho.suffix.lower() in (".wav", ".mp3", ".aif", ".aiff", ".m4a"):
        n = int(ffprobe_dur(caminho) * fps + 1e-6)  # piso: nunca passar do fim
    else:
        n = ffprobe_quadros_video(caminho, fps)
    dur = otio.opentime.RationalTime(n, fps)
    faixa = otio.opentime.TimeRange(otio.opentime.RationalTime(0, fps), dur)
    ref = otio.schema.ExternalReference(target_url=caminho.resolve().as_uri(),
                                        available_range=faixa)
    ref.name = caminho.name
    return otio.schema.Clip(name=caminho.name, media_reference=ref, source_range=faixa)


def montar(pasta: Path, fps: int, nome: str, cues_arq: Path | None):
    def arq(sufixo):
        p = pasta / f"{BASE}{sufixo}"
        return p if p.exists() else None

    video = arq(".mp4")
    voz = arq("_voz.wav")
    if not video or not voz:
        sys.exit(f"ERRO: faltam {BASE}.mp4 e/ou {BASE}_voz.wav em {pasta}")

    amb, pont, sfx = arq("_sfx_ambiente.wav"), arq("_sfx_pontual.wav"), arq("_sfx.wav")
    audios = [("Voz", voz)]
    if amb or pont:
        if amb:
            audios.append(("SFX ambiente", amb))
        if pont:
            audios.append(("SFX pontual", pont))
    elif sfx:
        audios.append(("SFX", sfx))
    mus = arq("_musica.wav")
    if mus:
        audios.append(("Musica", mus))

    tl = otio.schema.Timeline(name=nome)
    tl.global_start_time = otio.opentime.RationalTime(0, fps)

    v1 = otio.schema.Track(name="V1 Video", kind=otio.schema.TrackKind.Video)
    v1.append(clip(video, fps, "V1"))
    tl.tracks.append(v1)

    for i, (rotulo, p) in enumerate(audios, 1):
        tr = otio.schema.Track(name=f"A{i} {rotulo}", kind=otio.schema.TrackKind.Audio)
        tr.append(clip(p, fps, rotulo))
        tl.tracks.append(tr)

    caps = ler_capitulos(pasta / f"{BASE}_capitulos.txt")
    for seg, titulo, sec in caps:
        tl.tracks.markers.append(otio.schema.Marker(
            name=titulo,
            marked_range=otio.opentime.TimeRange(
                otio.opentime.RationalTime(frames(seg, fps), fps),
                otio.opentime.RationalTime(0, fps)),
            color=otio.schema.MarkerColor.RED,
            metadata={"capitulo": sec}))
    cues = ler_cues(cues_arq) if cues_arq else []
    for seg, titulo in cues:
        tl.tracks.markers.append(otio.schema.Marker(
            name=titulo,
            marked_range=otio.opentime.TimeRange(
                otio.opentime.RationalTime(frames(seg, fps), fps),
                otio.opentime.RationalTime(0, fps)),
            color=otio.schema.MarkerColor.GREEN))
    return tl, audios, caps, cues


# ------------------------------------------------- ajustes finos p/ Premiere
def _sub(pai, tag, texto=None):
    e = ET.SubElement(pai, tag)
    if texto is not None:
        e.text = str(texto)
    return e


def _rate(pai, fps):
    r = _sub(pai, "rate")
    _sub(r, "timebase", fps)
    _sub(r, "ntsc", "FALSE")
    return r


def pos_processar(xml_txt: str, fps: int, canais: dict) -> str:
    """O adapter deixa <format> vazio; o Premiere entao chuta a resolucao.
    Aqui gravamos 1920x1080 / 30p / 48 kHz na sequencia e nos arquivos."""
    raiz = ET.fromstring(xml_txt)
    for seq in raiz.iter("sequence"):
        video = seq.find("./media/video")
        fmt = video.find("format")
        if fmt is None:
            fmt = ET.SubElement(video, "format")
        if fmt.find("samplecharacteristics") is None:
            sc = _sub(fmt, "samplecharacteristics")
            _rate(sc, fps)
            _sub(sc, "width", LARG)
            _sub(sc, "height", ALT)
            _sub(sc, "anamorphic", "FALSE")
            _sub(sc, "pixelaspectratio", "square")
            _sub(sc, "fielddominance", "none")
        audio = seq.find("./media/audio")
        if audio is not None and audio.find("format") is None:
            af = ET.Element("format")
            asc = _sub(af, "samplecharacteristics")
            _sub(asc, "depth", 16)
            _sub(asc, "samplerate", SR)
            audio.insert(0, af)
            out = ET.Element("outputs")
            grp = _sub(out, "group")
            _sub(grp, "index", 1)
            _sub(grp, "numchannels", 2)
            _sub(grp, "downmix", 0)
            for ch in (1, 2):
                c = _sub(grp, "channel")
                _sub(c, "index", ch)
            audio.insert(1, out)

    # arquivos: caracteristicas de midia + canais de audio
    for f in raiz.iter("file"):
        media = f.find("media")
        if media is None:
            continue
        url = (f.findtext("pathurl") or "")
        e_audio = url.lower().endswith((".wav", ".mp3", ".aif", ".aiff", ".m4a"))
        v = media.find("video")
        if v is not None and e_audio:
            media.remove(v)
            v = None
        if v is not None and v.find("samplecharacteristics") is None:
            sc = _sub(v, "samplecharacteristics")
            _rate(sc, fps)
            _sub(sc, "width", LARG)
            _sub(sc, "height", ALT)
            _sub(sc, "anamorphic", "FALSE")
            _sub(sc, "pixelaspectratio", "square")
            _sub(sc, "fielddominance", "none")
        a = media.find("audio")
        if a is not None and a.find("samplecharacteristics") is None:
            sc = _sub(a, "samplecharacteristics")
            _sub(sc, "depth", 16)
            _sub(sc, "samplerate", SR)
            _sub(a, "channelcount", max(1, canais.get(url, 1)))

    # o adapter repete <rate> dentro do clipitem; deixar so um
    for ci in raiz.iter("clipitem"):
        for extra in ci.findall("rate")[1:]:
            ci.remove(extra)

    # clipitens de audio: dizer qual faixa da fonte usar (canal 1)
    for trilha in raiz.iter("audio"):
        for track in trilha.findall("track"):
            for ci in track.findall("clipitem"):
                if ci.find("sourcetrack") is None:
                    st = _sub(ci, "sourcetrack")
                    _sub(st, "mediatype", "audio")
                    _sub(st, "trackindex", 1)

    ET.indent(raiz, space="  ")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'
            + ET.tostring(raiz, encoding="unicode"))


# ---------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Exporta sequencia do Premiere (FCP7 XML).")
    ap.add_argument("pasta", help="pasta com video_completo.mp4 + wavs + capitulos")
    ap.add_argument("-o", "--saida", help="arquivo .xml (padrao: <pasta>/video_completo_premiere.xml)")
    ap.add_argument("--cues", help="JSON com [{t, nome}] para marcadores extras")
    ap.add_argument("--nome", help="nome da sequencia (padrao: nome da pasta do video)")
    ap.add_argument("--fps", type=int, default=30)
    a = ap.parse_args()

    pasta = Path(a.pasta).resolve()
    nome = a.nome or (pasta.parent.name if pasta.name.lower() == "edicao" else pasta.name)
    saida = Path(a.saida) if a.saida else pasta / f"{BASE}_premiere.xml"

    tl, audios, caps, cues = montar(pasta, a.fps, nome, Path(a.cues) if a.cues else None)

    canais = {}
    for _, p in audios:
        canais[p.resolve().as_uri()] = ffprobe_canais(p)

    xml_txt = otio.adapters.write_to_string(tl, adapter_name="fcp_xml")
    xml_txt = pos_processar(xml_txt, a.fps, canais)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(xml_txt, encoding="utf-8")

    # resumo
    print(f"OK -> {saida}")
    print(f"Sequencia '{nome}'  {LARG}x{ALT} @ {a.fps} fps  duracao {tl.duration().to_timecode()}")
    for tr in tl.tracks:
        c = tr[0]
        print(f"  {tr.name:<16} {c.name:<36} {c.duration().value:>6.0f} quadros "
              f"({c.duration().to_seconds():.2f} s)")
    print(f"  marcadores: {len(caps)} capitulos + {len(cues)} cues")


if __name__ == "__main__":
    main()
