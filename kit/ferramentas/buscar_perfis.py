"""Busca mensal de perfis com vídeos outliers no Instagram, pela Apify.

Comandos, na ordem (os três do meio gastam crédito e só rodam com --sim; sem ele, mostram a estimativa):
  credito    confere a chave e mostra o crédito do mês (grátis)
  hashtags   etapa 1: coleta Reels das hashtags do meu-nicho.md e lista os perfis candidatos
  perfis     etapa 2: coleta os seguidores dos candidatos
  reels      etapa 3: coleta os últimos Reels dos perfis pequenos e monta a planilha
  planilha   refaz a planilha com o que já foi coletado (grátis)
  lista      mostra quais perfis entrariam na watchlist.txt; com --sim, grava (grátis)

Perfis fora do assunto vão no fora.txt (um por linha) e são ignorados em todas as etapas.
Uma coleta já paga nunca é repetida: o resultado fica em busca/AAAA-MM-DD/ e a busca continua de onde parou.
"""
import argparse
import datetime as dt
import json
import math
import os
import pathlib
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

KIT = pathlib.Path(__file__).resolve().parent.parent
BUSCA = KIT / "busca"
API = "https://api.apify.com/v2"
PRECO = 0.0026        # US$ por resultado no plano grátis (dez/2026), igual nos três coletores
TETO_BUSCA = 4.50     # US$ no máximo por busca completa
TETO_HASHTAGS = 1.60  # US$ no máximo na etapa 1
MAX_HASHTAGS, MAX_POR_HASHTAG = 15, 40
MAX_CANDIDATOS, MAX_PERFIS, REELS_POR_PERFIL = 80, 50, 20
MAX_LISTA = 50        # limite de consultas por hora do app da Meta, usado na planilha diária
MULT, MIN_VIEWS, DIAS, PEQUENA, RESERVA = 5, 25_000, 14, 25_000, 50_000
ESPERA = 15           # segundos entre as consultas de andamento


def parar(msg):
    sys.exit(f"PAROU: {msg}")


def ler_segredo(nome):
    """Lê uma chave guardada no Windows (pelo registro: vale mesmo se foi guardada com o aplicativo aberto). Nunca é mostrada."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return winreg.QueryValueEx(k, nome)[0].strip()
    except (ImportError, OSError):
        return os.environ.get(nome, "").strip()


def ler_chave():
    chave = ler_segredo("APIFY_TOKEN")
    if not chave:
        parar("a chave da Apify não está guardada neste computador. Use o arquivo 'Guardar chave da Apify'.")
    return chave


def chamar(caminho, corpo=None, tentativas=4):
    """Chama a API. Só repete consultas; iniciar uma coleta nunca é repetido sozinho, para não pagar duas vezes."""
    req = urllib.request.Request(f"{API}/{caminho}", headers={"Authorization": f"Bearer {ler_chave()}"})
    if corpo is not None:
        req.data = json.dumps(corpo).encode("utf-8")
        req.add_header("Content-Type", "application/json; charset=utf-8")
        tentativas = 1
    for n in range(1, tentativas + 1):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 401:
                parar("a Apify não aceitou a chave. Ela pode ter vencido: crie outra e guarde de novo.")
            if e.code in (402, 403):
                parar("a Apify recusou a coleta. O motivo mais comum é o crédito do mês ter acabado.")
            if (e.code < 500 and e.code != 429) or n == tentativas:
                parar(f"a Apify respondeu com o erro {e.code}.")
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as e:
            if n == tentativas:
                extra = " Antes de tentar de novo, veja em console.apify.com se a coleta começou." if corpo is not None else ""
                parar(f"sem resposta da Apify ({e}). Confira a internet.{extra}")
        time.sleep(min(5 * n, ESPERA))


def credito():
    d = chamar("users/me/limits")["data"]
    usado, limite = float(d["current"]["monthlyUsageUsd"]), float(d["limits"]["maxMonthlyUsageUsd"])
    fim = d["monthlyUsageCycle"]["endAt"][:10]
    return usado, limite, dt.date.fromisoformat(fim)


# --- arquivos da busca -------------------------------------------------------------------------------------------

def ler_json(arq, padrao=None):
    return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else padrao


def gravar_json(arq, dados):
    tmp = arq.with_suffix(".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    tmp.replace(arq)


def ultima_busca():
    pastas = sorted(p for p in BUSCA.glob("????-??-??") if p.is_dir()) if BUSCA.exists() else []
    return pastas[-1] if pastas else None


def exigir_busca(etapa):
    pasta = ultima_busca()
    if not pasta or not (pasta / f"{etapa}.json").exists():
        parar(f"falta a etapa '{etapa}'. Faça as etapas na ordem: hashtags, perfis, reels.")
    return pasta


def ler_lista(nome):
    arq = KIT / nome
    if not arq.exists():
        return []
    linhas = (l.split("#")[0].strip().lstrip("@").lower() for l in arq.read_text(encoding="utf-8-sig").splitlines())
    return list(dict.fromkeys(l for l in linhas if l))


def ler_hashtags():
    arq = KIT / "meu-nicho.md"
    if not arq.exists():
        parar("não achei o meu-nicho.md. Faça antes a Parte 2, com /meu-nicho.")
    partes = re.split(r"^## Hashtags da busca[^\n]*\n", arq.read_text(encoding="utf-8-sig"), flags=re.M)
    if len(partes) < 2:
        parar("o meu-nicho.md não tem a seção 'Hashtags da busca'.")
    secao = re.split(r"^## ", partes[1], flags=re.M)[0]
    tags = list(dict.fromkeys(t.lower() for t in re.findall(r"#(\w+)", secao)))
    if not tags:
        parar("a seção 'Hashtags da busca' do meu-nicho.md está vazia.")
    if len(tags) > MAX_HASHTAGS:
        parar(f"são {len(tags)} hashtags e o máximo é {MAX_HASHTAGS}. Tire algumas com /meu-nicho.")
    return tags


# --- coleta ------------------------------------------------------------------------------------------------------

def coletar(pasta, etapa, coletor, entrada, n_max, teto, sim):
    """Inicia (ou retoma) uma coleta, espera terminar e salva em <etapa>.json. Devolve False se faltou o --sim."""
    estado_arq = pasta / "estado.json"
    estado = ler_json(estado_arq, {})
    run_id = estado.get(etapa, {}).get("run")
    if not run_id:
        usado, limite, fim = credito()
        sobra = limite - usado
        custo = n_max * PRECO
        print(f"Crédito que sobra: US$ {sobra:.2f} de US$ {limite:.2f} (renova depois de {fim:%d/%m/%Y})")
        print(f"Esta etapa: até {n_max} resultados, custo máximo de cerca de US$ {custo:.2f}")
        if custo > sobra:
            parar("o crédito que sobra não dá para esta etapa.")
        if not sim:
            print("NADA FOI GASTO. Para coletar, rode o mesmo comando com --sim.")
            return False
        trava = math.ceil(min(custo, teto) * 100) / 100
        run = chamar(f"acts/{coletor}/runs?" + urllib.parse.urlencode({"maxTotalChargeUsd": trava}), entrada)["data"]
        run_id = run["id"]
        estado[etapa] = {"run": run_id, "data": dt.date.today().isoformat()}
        gravar_json(estado_arq, estado)  # antes de esperar: se a internet cair, a coleta paga não se perde
        print("Coleta iniciada. Pode levar vários minutos.", flush=True)
    else:
        print("Retomando a coleta que já tinha começado.", flush=True)
    inicio = time.time()
    while True:
        run = chamar(f"actor-runs/{run_id}")["data"]
        if run["status"] not in ("READY", "RUNNING", "TIMING-OUT", "ABORTING"):
            break
        if time.time() - inicio > 40 * 60:
            parar("a coleta passou de 40 minutos. Rode o mesmo comando mais tarde: ela continua de onde parou.")
        time.sleep(ESPERA)
    itens = chamar(f"datasets/{run['defaultDatasetId']}/items?clean=true&format=json")
    estado[etapa]["custo"] = round(float(run.get("usageTotalUsd") or 0), 4)
    if not itens:
        estado.pop(etapa)
        gravar_json(estado_arq, estado)
        parar(f"a coleta terminou sem nenhum resultado (situação: {run['status']}).")
    if run["status"] != "SUCCEEDED":
        print(f"AVISO: a coleta parou antes do fim ({run['status']}). Seguindo com o que chegou.")
    gravar_json(pasta / f"{etapa}.json", itens)
    gravar_json(estado_arq, estado)
    print(f"Coleta pronta: {len(itens)} resultados, US$ {estado[etapa]['custo']:.2f}")
    return True


def gasto(pasta):
    return sum(e.get("custo", 0) for e in ler_json(pasta / "estado.json", {}).values())


def candidatos(pasta):
    """Donos dos Reels das hashtags que postaram há pouco. O coletor traz os Reels de maior sucesso, até antigos."""
    fora = set(ler_lista("fora.txt"))
    ref = dt.date.fromisoformat(ler_json(pasta / "estado.json")["hashtags"]["data"])
    for dias in (DIAS, 30, 60):
        por = {}
        for r in ler_json(pasta / "hashtags.json"):
            dono, quando = (r.get("ownerUsername") or "").lower(), r.get("timestamp")
            if not dono or not quando or dono in fora or dt.date.fromisoformat(quando[:10]) < ref - dt.timedelta(days=dias):
                continue
            views = r.get("videoPlayCount") or 0
            if dono not in por or views > por[dono]["views"]:
                por[dono] = {"perfil": dono, "views": views, "data": quando[:10],
                             "hashtag": (r.get("inputUrl") or "").rstrip("/").split("/")[-1],
                             "legenda": " ".join((r.get("caption") or "").split())[:110]}
        if len(por) >= 30:
            break
    return sorted(por.values(), key=lambda c: -c["views"]), dias


def pequenos(pasta):
    """Perfis abertos de até 50 mil seguidores, os de até 25 mil primeiro; dentro da faixa, os de maior Reel."""
    fora = set(ler_lista("fora.txt"))
    views = {c["perfil"]: c["views"] for c in candidatos(pasta)[0]}
    ps = [p for p in ler_json(pasta / "perfis.json")
          if p.get("username") and p.get("followersCount") is not None and not p.get("private")
          and p["followersCount"] <= RESERVA and p["username"].lower() not in fora]
    return sorted(ps, key=lambda p: (p["followersCount"] > PEQUENA, -views.get(p["username"].lower(), 0)))


# --- comandos ----------------------------------------------------------------------------------------------------

def cmd_credito(a):
    usado, limite, fim = credito()
    print(f"Chave certa. Crédito usado: US$ {usado:.2f} de US$ {limite:.2f}. Renova depois de {fim:%d/%m/%Y}.")
    if limite - usado < 3:
        print("AVISO: sobra pouco para uma busca completa, que costuma usar de US$ 3 a US$ 4,50.")


def cmd_hashtags(a):
    pasta = ultima_busca()
    if pasta and (pasta / "reels.json").exists():
        idade = (dt.date.today() - dt.date.fromisoformat(pasta.name)).days
        if idade < 25 and not a.nova:
            parar(f"já existe uma busca completa de {idade} dia(s) atrás. Para gastar crédito em outra, use --nova.")
        pasta = None
    if not pasta:
        pasta = BUSCA / dt.date.today().isoformat()
        if (pasta / "reels.json").exists():
            parar("a busca de hoje já está completa.")
    if not (pasta / "hashtags.json").exists():
        tags = ler_hashtags()
        por_tag = min(MAX_POR_HASHTAG, int(TETO_HASHTAGS / PRECO / len(tags)))
        pasta.mkdir(parents=True, exist_ok=True)
        print(f"{len(tags)} hashtags, até {por_tag} Reels de cada: " + " ".join("#" + t for t in tags))
        if not coletar(pasta, "hashtags", "apify~instagram-hashtag-scraper",
                       {"hashtags": tags, "resultsType": "reels", "resultsLimit": por_tag},
                       por_tag * len(tags), TETO_HASHTAGS, a.sim):
            return
    cs, dias = candidatos(pasta)
    print(f"\n{len(cs)} perfis candidatos, com Reel nos últimos {dias} dias (perfil | hashtag | views | data | legenda):")
    for c in cs[:MAX_CANDIDATOS + 40]:
        print(f"@{c['perfil']} | #{c['hashtag']} | {c['views']} | {c['data']} | {c['legenda']}")
    print(f"\nA próxima etapa consulta os {MAX_CANDIDATOS} primeiros. Ponha no fora.txt os que não são do assunto.")


def cmd_perfis(a):
    pasta = exigir_busca("hashtags")
    if not (pasta / "perfis.json").exists():
        nomes = [c["perfil"] for c in candidatos(pasta)[0]][:MAX_CANDIDATOS]
        if not nomes:
            parar("não sobrou nenhum perfil candidato. Reveja as hashtags ou o fora.txt.")
        if not coletar(pasta, "perfis", "apify~instagram-profile-scraper", {"usernames": nomes},
                       len(nomes), TETO_BUSCA - gasto(pasta), a.sim):
            return
    ps = pequenos(pasta)
    n = sum(p["followersCount"] <= PEQUENA for p in ps)
    print(f"\n{len(ps)} perfis pequenos: {n} de até 25 mil seguidores e {len(ps) - n} de 25 a 50 mil "
          "(perfil | seguidores | nome | descrição):")
    for p in ps:
        bio = " ".join((p.get("biography") or "").split())[:140]
        print(f"@{p['username']} | {p['followersCount']} | {p.get('fullName') or ''} | {bio}")
    print(f"\nA próxima etapa usa os {MAX_PERFIS} primeiros. Ponha no fora.txt os que não são do assunto.")


def cmd_reels(a):
    pasta = exigir_busca("perfis")
    if not (pasta / "reels.json").exists():
        teto = TETO_BUSCA - gasto(pasta)
        usado, limite, _ = credito()
        cabem = int(min(teto, limite - usado) / PRECO / REELS_POR_PERFIL)
        nomes = [p["username"] for p in pequenos(pasta)][:min(MAX_PERFIS, cabem)]
        if not nomes:
            parar("não há perfis pequenos para analisar, ou o crédito acabou.")
        print(f"{len(nomes)} perfis, últimos {REELS_POR_PERFIL} Reels de cada um")
        if not coletar(pasta, "reels", "apify~instagram-reel-scraper",
                       {"username": nomes, "resultsLimit": REELS_POR_PERFIL, "skipPinnedPosts": True},
                       len(nomes) * REELS_POR_PERFIL, teto, a.sim):
            return
    cmd_planilha(a)


def analisar(pasta):
    perfis = {p["username"].lower(): p for p in pequenos(pasta)}
    ref = dt.date.fromisoformat(ler_json(pasta / "estado.json")["reels"]["data"])
    por = {}
    for r in ler_json(pasta / "reels.json"):
        dono = (r.get("ownerUsername") or "").lower()
        # Reels em parceria trazem outros donos junto: ficam fora, porque não há Reels suficientes deles
        if dono in perfis and r.get("videoPlayCount") is not None and r.get("timestamp"):
            por.setdefault(dono, {})[r.get("shortCode") or r.get("url")] = r
    linhas, outliers, quase = [], [], []
    for dono, reels in por.items():
        reels = list(reels.values())
        p, views = perfis[dono], [r["videoPlayCount"] for r in reels]
        med, seg = statistics.median(views), p["followersCount"]
        faixa = "até 25 mil" if seg <= PEQUENA else "25 a 50 mil (reserva)"
        n = 0
        for r in reels:
            mult = r["videoPlayCount"] / med if med else 0
            if dt.date.fromisoformat(r["timestamp"][:10]) < ref - dt.timedelta(days=DIAS) or mult < 3:
                continue
            item = [faixa, f"@{dono}", seg, round(med), r["videoPlayCount"], round(mult, 1), r["timestamp"][:10],
                    " ".join((r.get("caption") or "").split())[:150], r.get("url")]
            # Com menos de 5 Reels o normal do perfil não é confiável: o vídeo aparece só em Quase outliers
            if mult >= MULT and r["videoPlayCount"] >= MIN_VIEWS and len(reels) >= 5:
                outliers.append(item)
                n += 1
            else:
                quase.append(item)
        linhas.append([faixa, f"@{dono}", seg, len(reels), round(med), max(views), n,
                       " ".join((p.get("biography") or "").split())[:120], f"https://www.instagram.com/{dono}/"])
    ordem = {"até 25 mil": 0, "25 a 50 mil (reserva)": 1}
    outliers.sort(key=lambda x: (ordem[x[0]], -x[5]))
    quase.sort(key=lambda x: (ordem[x[0]], -x[5]))
    linhas.sort(key=lambda x: (-x[6], ordem[x[0]], -x[5] / max(x[4], 1)))
    return linhas, outliers, quase, ref


def salvar_planilha(saida, abas, larguras):
    """abas: lista de (nome, título, cabeçalho, linhas). Textos que são endereços viram links."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    for i, (nome, titulo, cab, linhas) in enumerate(abas):
        ws = wb.active if i == 0 else wb.create_sheet()
        ws.title = nome
        ws.append([titulo])
        ws["A1"].font = Font(bold=True, size=12)
        ws.append(cab)
        for c in ws[2]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="404040")
        for linha in linhas:
            ws.append(linha)
        for col, larg in enumerate(larguras, 1):
            ws.column_dimensions[get_column_letter(col)].width = larg
        for row in ws.iter_rows(min_row=3):
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("https://"):
                    c.hyperlink, c.font = c.value, Font(color="0563C1", underline="single")
                elif isinstance(c.value, str):
                    c.data_type = "s"  # legenda que começa com "=" não pode virar fórmula
                elif isinstance(c.value, int):
                    c.number_format = "#,##0"
        ws.freeze_panes = "A3"
    try:
        wb.save(saida)
    except PermissionError:
        parar(f"a planilha {saida.name} está aberta no Excel. Feche e tente de novo.")


def cmd_planilha(a):
    pasta = exigir_busca("reels")
    linhas, outliers, quase, ref = analisar(pasta)
    cab = ["Seguidores (faixa)", "Perfil", "Seguidores", "Normal do perfil (mediana)", "Visualizações", "Vezes o normal",
           "Data", "Legenda (início)", "Link"]
    desde = ref - dt.timedelta(days=DIAS)
    abas = [("Outliers", f"Reels com {MULT} vezes ou mais o normal do perfil e pelo menos 25 mil visualizações, "
                         f"desde {desde:%d/%m/%Y}", cab, outliers),
            ("Quase outliers", "Reels com 3 vezes ou mais o normal que não chegaram à regra completa, ou de perfis "
                               "com menos de 5 Reels para comparar", cab, quase),
            ("Perfis", "Todos os perfis analisados",
             ["Seguidores (faixa)", "Perfil", "Seguidores", "Reels analisados", "Normal do perfil (mediana)", "Maior Reel",
              "Nº de outliers", "Descrição (início)", "Link"], linhas)]
    saida = pasta / f"outliers_{ref:%Y-%m-%d}.xlsx"
    salvar_planilha(saida, abas, [22, 28, 12, 26, 15, 15, 14, 70, 45])
    print(f"\n{len(linhas)} perfis analisados, {len(outliers)} outliers em {len({o[1] for o in outliers})} perfis, "
          f"{len(quase)} quase outliers. Gasto nesta busca: US$ {gasto(pasta):.2f}")
    print(f"Planilha: {saida}")
    for o in outliers:
        print(f"{o[1]} ({o[2]} seguidores) | {o[4]} views, {o[5]}x o normal | {o[6]} | {o[7][:80]} | {o[8]}")


def parados(atual):
    """Perfis da lista sem nenhum outlier nas planilhas diárias dos últimos 30 dias. Com menos de 14 planilhas, não dá para dizer."""
    from openpyxl import load_workbook
    com, lidos, planilhas = set(), set(), 0
    for arq in (KIT / "diario").glob("outliers_????-??-??.xlsx"):
        if (dt.date.today() - dt.date.fromisoformat(arq.stem[-10:])).days > 30:
            continue
        planilhas += 1
        wb = load_workbook(arq, read_only=True)
        for r in wb["Perfis"].iter_rows(min_row=3, values_only=True):
            if r and r[1]:
                lidos.add(r[1].lstrip("@").lower())
                if r[6]:
                    com.add(r[1].lstrip("@").lower())
        wb.close()
    if planilhas < 14:
        return planilhas, [], []
    return planilhas, [u for u in atual if u in lidos and u not in com], [u for u in atual if u not in lidos]


def cmd_lista(a):
    pasta = exigir_busca("reels")
    atual = ler_lista("watchlist.txt")
    novos = [l[1].lstrip("@") for l in analisar(pasta)[0] if l[1].lstrip("@") not in atual]
    vagas = max(0, MAX_LISTA - len(atual))
    entram, sobram = novos[:vagas], novos[vagas:]
    print(f"Na lista hoje: {len(atual)}. Entram {len(entram)} (limite de {MAX_LISTA} perfis): " + " ".join("@" + u for u in entram))
    if sobram:
        print(f"Ficam de fora por falta de vaga ({len(sobram)}): " + " ".join("@" + u for u in sobram))
    if atual:
        planilhas, sem, nunca = parados(atual)
        if planilhas < 14:
            print(f"Só há {planilhas} planilhas diárias nos últimos 30 dias: ainda é cedo para dizer quem parou de ter outliers.")
        else:
            print(f"Sem nenhum outlier em {planilhas} planilhas dos últimos 30 dias ({len(sem)}): " + " ".join("@" + u for u in sem))
            print(f"Nunca lidos nesse período ({len(nunca)}): " + " ".join("@" + u for u in nunca))
    if not a.sim:
        print("NADA FOI GRAVADO. Para gravar, rode com --sim.")
        return
    arq = KIT / "watchlist.txt"
    texto = arq.read_text(encoding="utf-8-sig").rstrip() if arq.exists() else \
        "# Perfis acompanhados todo dia, um por linha, sem @. Linhas com # são comentários."
    if entram:
        texto += f"\n# Entraram na busca de {dt.date.fromisoformat(pasta.name):%d/%m/%Y}\n" + "\n".join(entram)
    arq.write_text(texto + "\n", encoding="utf-8")
    print(f"Gravado: {len(atual) + len(entram)} perfis em watchlist.txt")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comando", choices=["credito", "hashtags", "perfis", "reels", "planilha", "lista"])
    ap.add_argument("--sim", action="store_true", help="confirma o gasto ou a gravação")
    ap.add_argument("--nova", action="store_true", help="começa outra busca mesmo com uma recente")
    a = ap.parse_args()
    globals()[f"cmd_{a.comando}"](a)


if __name__ == "__main__":
    main()
