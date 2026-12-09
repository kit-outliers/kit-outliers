"""Edita a gravação da pessoa (skill /editar): o ffmpeg corta e o HyperFrames monta os textos e os zooms.

Comandos, na ordem. PASTA é a do vídeo estudado, ou uma nova, dentro de videos/; tudo vai para PASTA/edicao/:
  preparar PASTA ARQUIVO [ARQUIVO ...]   junta as gravações, acerta cor, tamanho e volume, e numera as palavras
  cortar PASTA                           corta conforme o plano.json e confere se nenhuma palavra sumiu
  legendas PASTA                         divide a fala em legendas (legendas.json), para conferir antes de montar
  montar PASTA [--rascunho]              monta o vídeo final em PASTA/meu-video.mp4
                                         (--manter-projeto usa o edicao/projeto/index.html já alterado à mão)
  conferir PASTA                         põe 6 fotos do resultado ao lado das do vídeo estudado (comparacao.jpg)
O formato do plano.json está na skill /editar.
"""
import argparse
import difflib
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import unicodedata
import urllib.parse
import urllib.request

import medir_video as mv
from medir_video import KIT, gravar, ler, parar

LARG, ALT, FPS = 1080, 1920, 30
MOTOR = KIT / ".video"                       # Node: HyperFrames e GSAP, instalados pelo preparar.ps1 -Edicao
ADIANTA = 0.2                                # o modelo small marca o começo das frases de 0,1 a 0,4 s atrasado
FOLGA = 0.12                                 # segundos deixados antes e depois da fala, para não comer sílaba


def ffmpeg(*args):
    r = mv.rodar(["ffmpeg", "-v", "error", "-y", *args])
    if r.returncode:
        parar(f"o ffmpeg falhou: {r.stderr.strip()[-400:]}")


def info_video(arq):
    r = mv.rodar(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                  "stream=width,height,color_transfer,pix_fmt:stream_side_data=rotation", "-of", "json", arq])
    fluxos = json.loads(r.stdout or "{}").get("streams") or parar(f"não consegui ler o vídeo {arq}")
    s = fluxos[0]
    giro = next((abs(int(d["rotation"])) for d in s.get("side_data_list", []) if "rotation" in d), 0)
    l, a = (s["height"], s["width"]) if giro in (90, 270) else (s["width"], s["height"])
    return l, a, s.get("color_transfer", "")


def tem_audio(arq):
    return bool(mv.rodar(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", arq]).stdout.strip())


def filtro_video(arq):
    """Tela em pé 1080x1920. Vídeo HDR do celular vira cor comum; sem isso a imagem fica acinzentada."""
    l, a, cor = info_video(arq)
    hdr = ("zscale=t=linear:npl=100,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv:p=bt709,"
           if cor in ("smpte2084", "arib-std-b67") else "")
    return f"{hdr}scale={LARG}:{ALT}:force_original_aspect_ratio=increase:flags=lanczos,crop={LARG}:{ALT},fps={FPS},format=yuv420p,setsar=1"


def som(arq):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def ouvir(arq, modelo):
    from faster_whisper import WhisperModel
    w = WhisperModel(modelo, device="cpu", compute_type="int8", download_root=str(KIT / ".modelos"))
    segs, _ = w.transcribe(som(arq), word_timestamps=True)
    return [{"p": p.word.strip(), "i": round(p.start, 2), "f": round(p.end, 2)} for s in segs for p in s.words or []]


def edicao(pasta, precisa=None):
    ed = pathlib.Path(pasta) / "edicao"
    if precisa and not (ed / precisa).exists():
        parar(f"falta o arquivo {precisa} em {ed}. Siga os comandos na ordem.")
    return ed


# --- 1. preparar ---------------------------------------------------------------------------------------------------

def preparar(pasta, arquivos, modelo):
    if not pathlib.Path(pasta).is_dir() and pathlib.Path(pasta).resolve().parent != mv.VIDEOS:
        parar(f"não achei a pasta {pasta}. Para um vídeo sem breakdown, use uma pasta nova dentro de videos/.")
    ed = edicao(pasta)
    ed.mkdir(parents=True, exist_ok=True)
    partes = []
    for n, arq in enumerate(map(pathlib.Path, arquivos), 1):
        if not arq.exists():
            parar(f"não achei o arquivo {arq}")
        if not tem_audio(arq):
            parar(f"{arq.name} não tem som. Se for só uma cena de apoio, ela entra em 'cenas' no plano.json.")
        l, a, _ = info_video(arq)
        if l > a:
            print(f"AVISO: {arq.name} foi gravado deitado; as laterais serão cortadas.")
        if min(l, a) < 720:
            print(f"AVISO: {arq.name} tem só {l}x{a}. Parece ter vindo pelo WhatsApp: a imagem vai ficar menos nítida.")
        parte = ed / f"parte_{n}.mp4"
        ffmpeg("-i", arq, "-map", "0:v:0", "-map", "0:a:0", "-vf", filtro_video(arq), "-af",
               "aresample=48000:async=1:first_pts=0,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000", "-ac", "2",
               "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-g", "15", "-c:a", "aac", "-b:a", "192k", parte)
        partes.append(parte)
    lista = ed / "partes.txt"
    lista.write_text("".join(f"file '{p.name}'\n" for p in partes), encoding="utf-8")
    ffmpeg("-f", "concat", "-i", lista, "-c", "copy", ed / "bruto.mp4")
    for p in [*partes, lista]:
        p.unlink()
    palavras = ouvir(ed / "bruto.mp4", modelo)
    gravar(ed / "bruto.json", palavras)
    print(f"Gravação pronta: {mv.duracao(ed / 'bruto.mp4'):.1f} s, {len(palavras)} palavras (número:palavra, com o tempo de cada linha):")
    for k in range(0, len(palavras), 10):
        print(f"[{palavras[k]['i']:6.2f}s] " + " ".join(f"{k + j}:{p['p']}" for j, p in enumerate(palavras[k:k + 10])))


# --- 2. cortar -----------------------------------------------------------------------------------------------------

def ponto_quieto(audio, a, b):
    """O instante de menor volume entre a e b: lugar seguro para separar duas palavras."""
    import numpy as np
    a, b = max(0, min(a, b) - 0.08), max(a, b) + 0.08
    passo = 160
    ini = int(a * 16000)
    blocos = [(float(np.mean(audio[k:k + 2 * passo] ** 2)), k + passo) for k in range(ini, max(ini + 1, int(b * 16000) - passo), passo)
              if k + passo < len(audio)]
    return min(blocos)[1] / 16000 if blocos else a


def trechos(palavras, manter, audio, pausa):
    """Transforma as palavras escolhidas em trechos de tempo, sem as pausas maiores que o permitido."""
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    fala = [(f["start"] / 16000, f["end"] / 16000) for f in get_speech_timestamps(
        audio, VadOptions(threshold=0.5, min_silence_duration_ms=100, speech_pad_ms=0, min_speech_duration_ms=60))]
    total, out = len(audio) / 16000, []
    for a, b in manter:
        ini = ponto_quieto(audio, palavras[a - 1]["f"], palavras[a]["i"]) if a else 0
        fim = ponto_quieto(audio, palavras[b]["f"], palavras[b + 1]["i"]) if b + 1 < len(palavras) else total
        dentro = [(max(i, ini), min(f, fim)) for i, f in fala if min(f, fim) - max(i, ini) > 0.03]
        for p in palavras[a:b + 1]:  # palavra que o detector de fala não viu não pode ser cortada
            if not any(i < p["f"] and f > p["i"] for i, f in dentro):
                dentro.append((max(p["i"], ini), min(p["f"], fim)))
        dentro.sort()
        juntos = []
        for i, f in dentro:
            if juntos and i - juntos[-1][1] <= pausa:
                juntos[-1][1] = max(juntos[-1][1], f)
            else:
                juntos.append([i, f])
        folga = min(FOLGA, pausa / 2) if pausa else 0
        out += [[max(ini, i - folga), min(fim, f + folga)] for i, f in juntos]
    return [[round(i * FPS) / FPS, round(f * FPS) / FPS] for i, f in out if f - i >= 2 / FPS]


def no_corte(t, ts, inicio):
    """Leva um instante da gravação para o tempo do vídeo cortado."""
    antes = 0
    for i, f in ts:
        if t < i:
            return antes if inicio else max(0, antes)
        if t <= f:
            return antes + t - i
        antes += f - i
    return antes


def simples(palavras):
    """Só as letras, sem acento: para comparar o que foi dito, e não como o programa escreveu."""
    texto = unicodedata.normalize("NFD", " ".join(p["p"] for p in palavras).lower())
    return re.findall(r"\w+", "".join(c for c in texto if not unicodedata.combining(c)))


def cortar(pasta, modelo):
    ed = edicao(pasta, "bruto.json")
    plano, palavras = ler(edicao(pasta, "plano.json") / "plano.json"), ler(ed / "bruto.json")
    manter = plano.get("manter") or parar("o plano.json não diz quais palavras manter.")
    for a, b in manter:
        if not 0 <= a <= b < len(palavras):
            parar(f"o trecho [{a}, {b}] do plano não existe: as palavras vão de 0 a {len(palavras) - 1}.")
    audio = som(ed / "bruto.mp4")
    ts = trechos(palavras, manter, audio, float(plano.get("pausa_maxima", 0.4)))
    partes = "".join(
        f"[0:v]trim={i:.4f}:{f:.4f},setpts=PTS-STARTPTS[v{n}];"
        f"[0:a]atrim={i:.4f}:{f:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={f - i - 0.01:.4f}:d=0.01[a{n}];"
        for n, (i, f) in enumerate(ts))
    partes += "".join(f"[v{n}][a{n}]" for n in range(len(ts))) + f"concat=n={len(ts)}:v=1:a=1[v][a]"
    ffmpeg("-i", ed / "bruto.mp4", "-filter_complex", partes, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "16",
           "-preset", "veryfast", "-g", "15", "-r", FPS, "-c:a", "aac", "-b:a", "192k", ed / "corte.mp4")
    certas = [{"p": palavras[k]["p"], "i": round(no_corte(palavras[k]["i"], ts, True), 2),
               "f": round(no_corte(palavras[k]["f"], ts, False), 2)} for a, b in manter for k in range(a, b + 1)]
    gravar(ed / "corte.json", {"trechos": ts, "palavras": certas})
    antes, depois = mv.duracao(ed / "bruto.mp4"), mv.duracao(ed / "corte.mp4")
    print(f"De {antes:.1f} s para {depois:.1f} s, em {len(ts)} trechos.")
    esp, ouv = simples(certas), simples(ouvir(ed / "corte.mp4", modelo))
    difs = [(" ".join(esp[a:b]) or "(nada)", " ".join(ouv[c:d]) or "(nada)") for op, a, b, c, d in
            difflib.SequenceMatcher(None, esp, ouv, autojunk=False).get_opcodes() if op != "equal"]
    if not difs:
        print("CONFERIDO: transcrevi o vídeo cortado de novo e todas as palavras estão lá.")
    else:
        print("ATENÇÃO, conferir estas diferenças entre o esperado e o que se ouve no vídeo cortado:")
        for e, o in difs:
            print(f"  esperado: {e} | ouvido: {o}")


# --- 3. legendas ---------------------------------------------------------------------------------------------------

# Palavras que pedem a seguinte: uma legenda não deve terminar nelas
LIGACAO = set("""a o as os um uma uns umas e ou mas que de do da dos das em no na nos nas por pelo pela pra pro para com sem
se não é são meu minha seu sua eu ele ela esse essa este esta muito mais""".split())


def dividir(oracao, maximo):
    """Divide uma oração em legendas de tamanho parecido, sem terminar em palavra de ligação."""
    n = len(oracao)
    melhor = [(0, [])] + [None] * n  # melhor[k]: (custo, cortes) para as primeiras k palavras
    ideal = n / -(-n // maximo)
    for k in range(1, n + 1):
        opcoes = []
        for j in range(max(0, k - maximo), k):
            solta = k < n and re.sub(r"\W", "", oracao[k - 1]["p"]).lower() in LIGACAO
            rapida = n > maximo and (oracao[k]["i"] if k < n else oracao[k - 1]["f"]) - oracao[j]["i"] < 0.7  # não dá tempo de ler
            custo = (k - j - ideal) ** 2 + (6 if solta else 0) + (8 if rapida else 0)
            opcoes.append((melhor[j][0] + custo, melhor[j][1] + [(j, k)]))
        melhor[k] = min(opcoes)
    return [oracao[j:k] for j, k in melhor[n][1]]


def legendas(pasta):
    ed = edicao(pasta, "corte.json")
    maximo = int(ler(ed / "plano.json").get("palavras_por_legenda", 5))
    palavras, total = ler(ed / "corte.json")["palavras"], mv.duracao(ed / "corte.mp4")
    grupos, oracao = [], []
    for k, p in enumerate(palavras):
        oracao.append(p)
        ultima = k + 1 == len(palavras)
        # vírgula separa legendas, menos depois de uma ou duas palavras ("Olá, tudo bem?")
        if ultima or p["p"][-1] in ".?!…" or (p["p"][-1] in ",;:" and len(oracao) > 2) or palavras[k + 1]["i"] - p["f"] > 0.5:
            grupos += dividir(oracao, maximo)
            oracao = []
    out = []
    for n, g in enumerate(grupos):
        seguinte = max(0, grupos[n + 1][0]["i"] - ADIANTA) if n + 1 < len(grupos) else total
        fim = seguinte if seguinte - g[-1]["f"] < 0.6 else g[-1]["f"] + 0.25
        out.append({"i": round(max(0, g[0]["i"] - ADIANTA), 2), "f": round(min(fim, total), 2), "texto": " ".join(p["p"] for p in g), "destaque": False})
    gravar(ed / "legendas.json", out)
    print(f"{len(out)} legendas em legendas.json:")
    for n, l in enumerate(out, 1):
        print(f"{n:2}. [{l['i']:5.2f} a {l['f']:5.2f}] {l['texto']}")


# --- 4. montar -----------------------------------------------------------------------------------------------------

def baixar_fonte(familia, peso):
    """Baixa a fonte grátis do Google Fonts na primeira vez e guarda em fontes/."""
    destino = KIT / "fontes" / f"{re.sub(r'[^A-Za-z0-9]', '', familia)}-{peso}.ttf"
    if not destino.exists():
        destino.parent.mkdir(exist_ok=True)
        try:
            url = "https://fonts.googleapis.com/css2?family=" + urllib.parse.quote(familia) + f":wght@{peso}"
            with urllib.request.urlopen(url, timeout=60) as r:
                achado = re.search(r"url\((https://fonts\.gstatic\.com/[^)]+\.ttf)\)", r.read().decode())
            with urllib.request.urlopen(achado[1], timeout=60) as r:
                destino.write_bytes(r.read())
        except (OSError, TypeError):
            parar(f"não consegui baixar a fonte {familia} no peso {peso} do Google Fonts. Confira o nome e a internet.")
    return destino


def achar_node():
    if not shutil.which("node"):
        pasta = pathlib.Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "nodejs"
        if not (pasta / "node.exe").exists():
            parar("NODE NAO ENCONTRADO")
        os.environ["PATH"] = f"{pasta}{os.pathsep}{os.environ['PATH']}"
    cli = MOTOR / "node_modules/hyperframes"
    if not cli.exists():
        parar("HYPERFRAMES NAO INSTALADO")
    bin_ = json.loads((cli / "package.json").read_text(encoding="utf-8"))["bin"]
    return ["node", str(cli / (bin_ if isinstance(bin_, str) else bin_["hyperframes"]))]


def hyperframes(*args, pasta):
    env = {**os.environ, "DO_NOT_TRACK": "1"}
    return subprocess.run([*achar_node(), *map(str, args)], cwd=pasta, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


ESTILO_PADRAO = {"fonte": "Montserrat", "peso": 700, "tamanho": 60, "cor": "#111111", "fundo": "#FFFFFF", "contorno": None,
                 "maiusculas": False, "y": 58}


def css_estilo(nome, e):
    linhas = [f"font-family:'{e['fonte']}-{e['peso']}',sans-serif", f"font-size:{e['tamanho']}px", f"color:{e['cor']}"]
    if e.get("fundo"):
        linhas += [f"background:{e['fundo']}", "padding:.12em .38em", "border-radius:.22em", "line-height:1.5"]
    else:
        linhas += ["line-height:1.2", "text-shadow:0 3px 14px rgba(0,0,0,.55)"]
    if e.get("contorno"):
        linhas += [f"-webkit-text-stroke:{max(4, e['tamanho'] // 8)}px {e['contorno']}", "paint-order:stroke fill"]
    if e.get("maiusculas"):
        linhas.append("text-transform:uppercase")
    return f".{nome} span{{{';'.join(linhas)}}}"


def criar_projeto(ed):
    """Escreve o projeto do HyperFrames (edicao/projeto/) a partir do plano.json e do legendas.json."""
    plano, falas, dur = ler(ed / "plano.json"), ler(ed / "legendas.json"), round(mv.duracao(ed / "corte.mp4"), 3)
    proj = ed / "projeto"
    if proj.exists():
        shutil.rmtree(proj)
    (proj / "assets/fonts").mkdir(parents=True)
    shutil.copy(ed / "corte.mp4", proj / "assets/corte.mp4")
    achar_node()
    shutil.copy(MOTOR / "node_modules/gsap/dist/gsap.min.js", proj / "assets/gsap.min.js")

    legenda = {**ESTILO_PADRAO, **plano.get("legenda", {})}
    destaque = {**legenda, "maiusculas": True, **plano.get("destaque", {})}
    estilos = {"legenda": legenda, "destaque": destaque}
    fontes = ""
    for familia, peso in sorted({(e["fonte"], e["peso"]) for e in estilos.values()}):
        arq = baixar_fonte(familia, peso)
        shutil.copy(arq, proj / "assets/fonts" / arq.name)
        fontes += f"@font-face{{font-family:'{familia}-{peso}';src:url('assets/fonts/{arq.name}')}}\n"

    corpo, anim = [], []

    def clip(id_, ini, fim, dentro, z, classe="", extra=""):
        fim = min(fim, dur)
        if fim - ini >= 0.05:
            corpo.append(f'<div id="{id_}" class="clip {classe}" data-start="{ini:.3f}" data-duration="{fim - ini:.3f}" '
                         f'data-track-index="{z}" style="z-index:{z};{extra}">{dentro}</div>')
            return True

    # Câmera: alterna o plano aberto e os recortes; "ate" faz um zoom lento dentro do trecho
    cx, cy = plano.get("centro_x", 50), plano.get("centro_y", 33)
    recortes = sorted(plano.get("recortes") or [{"inicio": 0, "zoom": 1}], key=lambda r: r["inicio"])
    for n, r in enumerate(recortes):
        fim = recortes[n + 1]["inicio"] if n + 1 < len(recortes) else dur
        if r["inicio"] >= dur:
            continue
        anim.append(f'tl.set("#camera",{{scale:{r.get("zoom", 1)}}},{r["inicio"]});')
        if r.get("ate"):
            anim.append(f'tl.to("#camera",{{scale:{r["ate"]},duration:{min(fim, dur) - r["inicio"]:.3f},ease:"none"}},{r["inicio"]});')

    cenas = ""
    for n, c in enumerate(plano.get("cenas", [])):
        origem, fim = pathlib.Path(c["arquivo"]), min(c["fim"], dur)
        if not origem.exists():
            parar(f"não achei a cena {origem}")
        ffmpeg("-ss", c.get("desde", 0), "-t", fim - c["inicio"] + 0.1, "-i", origem, "-an", "-vf", filtro_video(origem),
               "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-g", "15", proj / f"assets/cena{n}.mp4")
        cenas += (f'<video id="cena{n}" class="clip tela" src="assets/cena{n}.mp4" muted playsinline data-start="{c["inicio"]}" '
                  f'data-duration="{fim - c["inicio"]:.3f}" data-track-index="2" style="z-index:2"></video>\n')

    textos = plano.get("textos", [])
    for n, t in enumerate(textos):
        e = estilos[t.get("estilo", "destaque")]
        linhas = html.escape(t["texto"]).replace("\n", "<br>")
        tam = f' style="font-size:{t["tamanho"]}px"' if t.get("tamanho") else ""
        if clip(f"texto{n}", t["inicio"], t["fim"], f'<p id="t{n}"><span{tam}>{linhas}</span></p>', 6,
                f"linha {t.get('estilo', 'destaque')}", f"top:{t.get('y', e['y'])}%"):
            anim.append(f'tl.fromTo("#t{n}",{{scale:.8,opacity:0}},{{scale:1,opacity:1,duration:.16,ease:"back.out(2)"}},{t["inicio"]});')
    for n, l in enumerate(falas):
        # o texto em destaque ocupa o lugar da legenda; com "junto": true os dois aparecem
        ini, fim = l["i"], l["f"]
        for t in textos:
            if not t.get("junto") and t["inicio"] < fim and t["fim"] > ini:
                if t["inicio"] - ini >= fim - t["fim"]:
                    fim = t["inicio"]
                else:
                    ini = t["fim"]
        if fim - ini < 0.3:
            continue
        nome = "destaque" if l.get("destaque") else "legenda"
        clip(f"fala{n}", ini, fim, f'<p><span>{html.escape(l["texto"])}</span></p>', 5, f"linha {nome}", f"top:{legenda['y']}%")

    musica = plano.get("musica") or {}
    trilha = ""
    if musica.get("arquivo"):
        origem = pathlib.Path(musica["arquivo"])
        if not origem.exists():
            parar(f"não achei a música {origem}")
        ffmpeg("-stream_loop", "-1", "-i", origem, "-t", dur, "-vn", "-af",
               f"loudnorm=I=-15:TP=-1.5,afade=t=out:st={max(0, dur - 1):.2f}:d=1", "-ar", "48000", proj / "assets/musica.wav")
        trilha = (f'<audio id="musica" src="assets/musica.wav" data-start="0" data-duration="{dur}" data-track-index="9" '
                  f'data-volume="{musica.get("volume", 0.08)}"></audio>')

    (proj / "index.html").write_text(f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="UTF-8"><meta name="viewport" content="width={LARG}, height={ALT}">
<script src="assets/gsap.min.js"></script>
<style>
{fontes}*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{LARG}px;height:{ALT}px;overflow:hidden;background:#000}}
#root{{position:relative;width:{LARG}px;height:{ALT}px;overflow:hidden}}
#camera{{position:absolute;inset:0;transform-origin:{cx}% {cy}%;z-index:1}}
.tela{{position:absolute;left:0;top:0;width:{LARG}px;height:{ALT}px;object-fit:cover}}
.linha{{position:absolute;left:90px;right:90px;text-align:center}}
.linha p{{transform-origin:50% 50%}}
.linha span{{-webkit-box-decoration-break:clone;box-decoration-break:clone}}
{css_estilo("legenda", legenda)}
{css_estilo("destaque", destaque)}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{LARG}" data-height="{ALT}" data-fps="{FPS}">
<div id="camera"><video id="fala" class="clip tela" src="assets/corte.mp4" playsinline data-has-audio="true" data-start="0" data-duration="{dur}" data-track-index="0"></video></div>
{cenas}{chr(10).join(corpo)}
{trilha}
</div>
<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(anim)}
window.__timelines["main"] = tl;
</script></body></html>
""", encoding="utf-8")
    gravar(proj / "meta.json", {"id": "meu-video", "name": "meu-video"})


def montar(pasta, rascunho, manter):
    pasta = pathlib.Path(pasta)
    ed = edicao(pasta, "projeto/index.html" if manter else "legendas.json")
    if not manter:
        criar_projeto(ed)
    proj = ed / "projeto"
    achado = re.search(r'id="root"[^>]*data-duration="([\d.]+)"', (proj / "index.html").read_text(encoding="utf-8"))
    dur = float(achado[1]) if achado else mv.duracao(ed / "corte.mp4")
    r = hyperframes("lint", "--json", pasta=proj)
    try:
        erros = [a for a in json.loads(r.stdout[r.stdout.index("{"):]).get("findings", []) if a.get("severity") == "error"]
    except ValueError:
        erros = []
    for e in erros:
        print(f"AVISO do HyperFrames: {e.get('message')}")
    saida = pasta / ("rascunho.mp4" if rascunho else "meu-video.mp4")
    print("Montando o vídeo. Pode levar alguns minutos.", flush=True)
    r = hyperframes("render", "--quality", "draft" if rascunho else "delivery", "--fps", FPS, "--sdr", "-o", (ed / "montado.mp4").resolve(), pasta=proj)
    if r.returncode or not (ed / "montado.mp4").exists():
        (ed / "erro-montagem.txt").write_text(r.stdout + r.stderr, encoding="utf-8")
        parar(f"a montagem falhou. Detalhes em {ed / 'erro-montagem.txt'}")
    # Formato que abre em qualquer computador e no Instagram
    ffmpeg("-i", ed / "montado.mp4", "-c:v", "libx264", "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p", "-crf", "18",
           "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", saida)
    (ed / "montado.mp4").unlink()
    final = mv.duracao(saida)
    l, a, _ = info_video(saida)
    print(f"PRONTO: {saida} ({l}x{a}, {final:.1f} s, {saida.stat().st_size / 1e6:.1f} MB)")
    if abs(final - dur) > 0.2 or not tem_audio(saida):
        print("ATENÇÃO: a duração ou o som não bate com o corte. Conferir antes de entregar.")


# --- 5. conferir ---------------------------------------------------------------------------------------------------

def conferir(pasta):
    pasta = pathlib.Path(pasta)
    video = pasta / "meu-video.mp4"
    if not video.exists():
        video = pasta / "rascunho.mp4"
    if not video.exists():
        parar("ainda não há vídeo montado nesta pasta.")
    ed, dur, original = edicao(pasta), mv.duracao(video), pasta / "video.mp4"
    textos = ler(ed / "plano.json", {}).get("textos", [])
    momentos = [min(0.6, dur / 2), *(dur * k for k in (0.18, 0.36, 0.55, 0.75)), dur - 0.4]
    if textos:  # a primeira foto mostra o texto do gancho
        momentos[0] = (textos[0]["inicio"] + min(textos[0]["fim"], dur)) / 2
    fotos = ed / "fotos"
    if fotos.exists():
        shutil.rmtree(fotos)
    fotos.mkdir()
    dur_orig = mv.duracao(original) if original.exists() else 0
    for n, t in enumerate(momentos, 1):
        mv.foto(video, t, fotos / f"meu_{n}.jpg")
        if dur_orig:
            mv.foto(original, min(t / dur * dur_orig, dur_orig - 0.1), fotos / f"ref_{n}.jpg")
    linhas = ["meu"] + (["ref"] if dur_orig else [])
    entradas = [x for l in linhas for n in range(1, 7) for x in ("-i", fotos / f"{l}_{n}.jpg")]
    filtro = "".join(f"[{k}:v]scale=300:534:force_original_aspect_ratio=decrease,pad=310:544:(ow-iw)/2:(oh-ih)/2:white[f{k}];"
                     for k in range(6 * len(linhas)))
    for k in range(len(linhas)):
        filtro += "".join(f"[f{6 * k + n}]" for n in range(6)) + f"hstack=6[l{k}];"
    filtro += "".join(f"[l{k}]" for k in range(len(linhas))) + (f"vstack={len(linhas)}[s]" if len(linhas) > 1 else "null[s]")
    ffmpeg(*entradas, "-filter_complex", filtro, "-map", "[s]", "-frames:v", "1", "-q:v", "3", pasta / "comparacao.jpg")
    print(f"Fotos do resultado em {fotos} (meu_1 a meu_6), nos tempos " + ", ".join(f"{t:.1f}" for t in momentos))
    print(f"Comparação em {pasta / 'comparacao.jpg'}: em cima o seu vídeo, embaixo o estudado.")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comando", choices=["preparar", "cortar", "legendas", "montar", "conferir"])
    ap.add_argument("pasta")
    ap.add_argument("arquivos", nargs="*")
    ap.add_argument("--modelo", default=mv.MODELO)
    ap.add_argument("--rascunho", action="store_true")
    ap.add_argument("--manter-projeto", action="store_true")
    a = ap.parse_args()
    mv.achar_ffmpeg()
    if a.comando == "preparar":
        if not a.arquivos:
            ap.error("informe a gravação")
        preparar(a.pasta, a.arquivos, a.modelo)
    elif a.comando == "cortar":
        cortar(a.pasta, a.modelo)
    elif a.comando == "legendas":
        legendas(a.pasta)
    elif a.comando == "montar":
        montar(a.pasta, a.rascunho, a.manter_projeto)
    else:
        conferir(a.pasta)


if __name__ == "__main__":
    main()
