"""Mede um vídeo para o /breakdown: baixa, transcreve, tira fotos de tela, acha os cortes e mede o áudio.

Uso:
  medir_video.py LINK                              baixa (sem login e sem cookies) e mede tudo
  medir_video.py --arquivo VIDEO.mp4               mede um vídeo que já está no computador
  medir_video.py --metricas PASTA                  refaz as contas depois de corrigir o cortes.json
  medir_video.py --transcrever PASTA [--modelo M]  transcreve de novo, com outro modelo
Saída: videos/AAAA-MM-DD_perfil_id/. Se parar no meio, rode o mesmo comando: o que já foi feito não se repete.
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

KIT = pathlib.Path(__file__).resolve().parent.parent
VIDEOS = KIT / "videos"
MODELO = "small"      # modelo do Whisper, cerca de 500 MB; o large-v3 acerta um pouco mais, mas tem 3 GB
LIMIAR_CORTE = 0.30   # sensibilidade da detecção de corte (0 a 1); sempre conferir pelas fotos


def parar(msg):
    sys.exit(f"PAROU: {msg}")


def achar_ffmpeg():
    """O winget instala o ffmpeg, mas um programa já aberto não enxerga o caminho novo: procurar também na pasta dele."""
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        winget = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet"
        for exe in [*winget.glob("Packages/*FFmpeg*/*/bin/ffmpeg.exe"), *winget.glob("Links/ffmpeg.exe")]:
            if (exe.parent / "ffprobe.exe").exists():
                os.environ["PATH"] = f"{exe.parent}{os.pathsep}{os.environ['PATH']}"
                return
        parar("FFMPEG NAO ENCONTRADO")


def rodar(cmd, obrigatorio=False):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if obrigatorio and r.returncode:
        parar(f"o ffmpeg não conseguiu ler o vídeo: {r.stderr.strip()[-300:]}")
    return r


def ler(arq, padrao=None):
    return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else padrao


def gravar(arq, dados):
    arq.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")


def duracao(video):
    r = rodar(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video], True)
    return float(r.stdout.strip())


def baixar(link):
    import yt_dlp
    opts = {"quiet": True, "no_warnings": True, "noprogress": True}
    try:
        with yt_dlp.YoutubeDL(opts) as y:
            info = y.extract_info(link, download=False)
        data = info.get("upload_date") or dt.date.today().strftime("%Y%m%d")
        perfil = re.sub(r"[^\w.-]", "", info.get("channel") or info.get("uploader_id") or info.get("uploader") or "") or "perfil"
        pasta = VIDEOS / f"{data[:4]}-{data[4:6]}-{data[6:]}_{perfil}_{info['id']}"
        pasta.mkdir(parents=True, exist_ok=True)
        video = pasta / "video.mp4"
        if not video.exists():
            with yt_dlp.YoutubeDL({**opts, "format": "best[ext=mp4]/best", "outtmpl": str(video)}) as y:
                y.download([link])
    except yt_dlp.utils.DownloadError as e:
        parar(f"NAO BAIXOU (sem login e sem cookies). Detalhe: {str(e)[:300]}")
    gravar(pasta / "info.json", {k: info.get(k) for k in (
        "webpage_url", "description", "uploader", "channel", "upload_date", "duration", "view_count", "like_count",
        "comment_count", "width", "height")})
    return pasta


def importar(arquivo):
    origem = pathlib.Path(arquivo)
    if not origem.exists():
        parar(f"não achei o arquivo {origem}")
    nome = re.sub(r"[^\w.-]", "-", origem.stem)
    pasta = VIDEOS / f"{dt.date.today():%Y-%m-%d}_{nome}"
    pasta.mkdir(parents=True, exist_ok=True)
    if not (pasta / "video.mp4").exists():
        rodar(["ffmpeg", "-v", "error", "-y", "-i", origem, "-c", "copy", pasta / "video.mp4"], True)
    return pasta


def transcrever(pasta, modelo, refazer=False):
    import numpy as np
    from faster_whisper import WhisperModel
    arq = pasta / "transcricao.json"
    if arq.exists() and not refazer:
        return ler(arq)["segmentos"]
    # O áudio vai pronto do ffmpeg: assim não depende do leitor de áudio do próprio Whisper
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(pasta / "video.mp4"), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True).stdout
    audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    if audio.size == 0:
        print("O vídeo não tem áudio: sem transcrição.")
        gravar(arq, {"idioma": None, "modelo": modelo, "segmentos": []})
        return []
    print(f"Transcrevendo com o modelo {modelo}. Na primeira vez ele é baixado, e isso pode demorar.", flush=True)
    w = WhisperModel(modelo, device="cpu", compute_type="int8", download_root=str(KIT / ".modelos"))
    teste, _ = w.transcribe(audio[:16000 * 5])
    print(f"Teste dos primeiros 5 s: {' '.join(s.text.strip() for s in teste) or '(sem fala)'}", flush=True)
    segs, info = w.transcribe(audio, word_timestamps=True)
    out = [{"inicio": round(s.start, 2), "fim": round(s.end, 2), "texto": s.text.strip(),
            "palavras": [{"p": p.word.strip(), "i": round(p.start, 2), "f": round(p.end, 2)} for p in s.words or []]}
           for s in segs]
    gravar(arq, {"idioma": info.language, "modelo": modelo, "segmentos": out})
    (pasta / "transcricao.txt").write_text(
        "\n".join(f"[{s['inicio']:6.2f} - {s['fim']:6.2f}] {s['texto']}" for s in out), encoding="utf-8")
    return out


def foto(video, t, arq):
    rodar(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-q:v", "3", arq])


def fotos(pasta, dur):
    video, ini, geral = pasta / "video.mp4", pasta / "fotos_inicio", pasta / "fotos_2_por_seg"
    if (pasta / "folha_01.jpg").exists():
        return
    ini.mkdir(exist_ok=True)
    geral.mkdir(exist_ok=True)
    for k in range(7):  # de 0 a 3 s, a cada meio segundo
        if k * 0.5 < dur:
            foto(video, k * 0.5, ini / f"t{k * 0.5:05.2f}.jpg")
    rodar(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", "fps=2", "-q:v", "4", geral / "f%04d.jpg"], True)
    # Folhas com 20 fotos (10 s cada) e o tempo escrito, para conferir os cortes
    fonte = (os.environ.get("WINDIR", "C:/Windows") + "/Fonts/arial.ttf").replace("\\", "/").replace(":", "\\:")
    rodar(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf",
           f"fps=2,scale=216:-1,drawtext=fontfile='{fonte}':text='%{{pts\\:hms}}':x=4:y=4:fontsize=18:"
           "fontcolor=yellow:box=1:boxcolor=black@0.6,tile=5x4", "-q:v", "4", pasta / "folha_%02d.jpg"], True)


def cortes(pasta, dur):
    arq = pasta / "cortes.json"
    if arq.exists():  # pode já ter a correção feita pelas fotos
        return
    video = pasta / "video.mp4"
    r = rodar(["ffmpeg", "-i", video, "-vf", f"select='gt(scene,{LIMIAR_CORTE})',showinfo", "-an", "-f", "null", "-"], True)
    ts = [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    (pasta / "fotos_cortes").mkdir(exist_ok=True)
    for t in ts:
        foto(video, min(t + 0.05, dur - 0.05), pasta / "fotos_cortes" / f"corte_{t:07.2f}.jpg")
    gravar(arq, {"detectados": ts, "corrigidos": None, "obs": "Conferir pelas fotos e preencher 'corrigidos'"})


def audio(pasta, segs):
    """Volume a cada meio segundo e trechos de silêncio, para estimar música e efeitos: o Claude não ouve o vídeo."""
    video = pasta / "video.mp4"
    r = rodar(["ffmpeg", "-i", video, "-af", "aresample=16000,asetnsamples=8000,astats=metadata=1:reset=1,"
               "ametadata=print:key=lavfi.astats.Overall.RMS_level", "-f", "null", "-"])
    niveis = [-99.0 if "inf" in v else round(float(v), 1) for v in re.findall(r"RMS_level=(-?[\d.]+|-?inf)", r.stderr)]
    s = rodar(["ffmpeg", "-i", video, "-af", "silencedetect=noise=-45dB:d=0.4", "-f", "null", "-"]).stderr
    silencios = [[float(a), float(b)] for a, b in zip(re.findall(r"silence_start: ([\d.]+)", s), re.findall(r"silence_end: ([\d.]+)", s))]

    def media(com_fala):
        v = [n for i, n in enumerate(niveis) if n > -99 and any(s["inicio"] <= i * 0.5 + 0.25 <= s["fim"] for s in segs) == com_fala]
        return round(sum(v) / len(v), 1) if v else None
    return {"volume_db_a_cada_meio_segundo": niveis, "silencios": silencios,
            "volume_medio_com_fala": media(True), "volume_medio_sem_fala": media(False)}


def metricas(pasta):
    pasta = pathlib.Path(pasta)
    if not (pasta / "cortes.json").exists():
        parar(f"a pasta {pasta} ainda não foi medida.")
    dur, c = duracao(pasta / "video.mp4"), ler(pasta / "cortes.json")
    conferido = c.get("corrigidos") is not None
    lista = sorted(c["corrigidos"] if conferido else c["detectados"])
    segs = ler(pasta / "transcricao.json", {"segmentos": []})["segmentos"]
    palavras = [p for s in segs for p in s["palavras"]]
    fala = sum(s["fim"] - s["inicio"] for s in segs)
    pausas = [(round(b["i"] - a["f"], 2), a["f"]) for a, b in zip(palavras, palavras[1:])]
    planos = [round(b - a, 2) for a, b in zip([0, *lista], [*lista, dur])]
    m = {"duracao_s": round(dur, 2), "cortes_usados": "conferidos" if conferido else "detectados, ainda sem conferência",
         "n_cortes": len(lista), "cortes_por_10s": round(len(lista) / dur * 10, 2),
         "cortes_em_cada_10s": [sum(k <= t < k + 10 for t in lista) for k in range(0, int(dur) + 1, 10)],
         "plano_mais_curto_s": min(planos), "plano_mais_longo_s": max(planos),
         "n_palavras": len(palavras), "palavras_por_minuto_no_video": round(len(palavras) / dur * 60),
         "palavras_por_minuto_falando": round(len(palavras) / fala * 60) if fala else None,
         "maior_pausa_s": max(pausas)[0] if pausas else None, "maior_pausa_em_s": max(pausas)[1] if pausas else None}
    gravar(pasta / "metricas.json", {**ler(pasta / "metricas.json", {}), **m})
    print(json.dumps(m, ensure_ascii=False, indent=1))


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("link", nargs="?")
    ap.add_argument("--arquivo")
    ap.add_argument("--metricas")
    ap.add_argument("--transcrever")
    ap.add_argument("--modelo", default=MODELO)
    a = ap.parse_args()
    achar_ffmpeg()
    if a.metricas:
        return metricas(a.metricas)
    if a.transcrever:
        transcrever(pathlib.Path(a.transcrever), a.modelo, refazer=True)
        return metricas(a.transcrever)
    if not (a.link or a.arquivo):
        ap.error("informe o link ou o --arquivo")
    pasta = importar(a.arquivo) if a.arquivo else baixar(a.link)
    dur = duracao(pasta / "video.mp4")
    print(f"Pasta: {pasta}\nDuração: {dur:.1f} s", flush=True)
    segs = transcrever(pasta, a.modelo)
    fotos(pasta, dur)
    cortes(pasta, dur)
    gravar(pasta / "metricas.json", {"audio": audio(pasta, segs)})
    metricas(pasta)
    print("PRONTO. Falta conferir os cortes nas folhas de fotos.")


if __name__ == "__main__":
    main()
