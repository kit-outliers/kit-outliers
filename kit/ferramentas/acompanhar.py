"""Planilha diária dos outliers dos perfis da watchlist.txt, pela API oficial e grátis da Meta (Business Discovery).

Comandos:
  conferir   testa o token e a conta, e mostra até quando ele vale
  diaria     monta a planilha do dia (uma vez por dia), com os outliers dos últimos 14 dias
Com --agendado (usado pelo Windows), escreve em diario/log.txt e mostra um aviso na tela só se algo der errado.
"""
import argparse
import datetime as dt
import json
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from buscar_perfis import DIAS, KIT, MIN_VIEWS, MULT, PEQUENA, RESERVA, ler_lista, ler_segredo, parar, salvar_planilha

API = "https://graph.facebook.com"
DIARIO = KIT / "diario"
N_REELS, PAGINAS = 30, 3  # 3 consultas por perfil: com 50 perfis, cabe nas cerca de 200 por hora do app da Meta
ESPERA_REDE = 60
HOJE = dt.date.today()
RENOVAR = "Siga a etapa do token na Parte 4 do roteiro para gerar outro."


class ErroMeta(Exception):
    def __init__(self, codigo):
        super().__init__(codigo)
        self.codigo = codigo


def chamar(caminho, **params):
    token = ler_segredo("META_TOKEN_KIT")
    if not token:
        parar("o token da Meta não está guardado neste computador. Use o arquivo 'Guardar token da Meta'.")
    if caminho == "debug_token":
        params["input_token"] = token
    req = urllib.request.Request(f"{API}/{caminho}?{urllib.parse.urlencode(params)}",
                                 headers={"Authorization": f"Bearer {token}"})
    for n in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            try:
                codigo = json.loads(e.read().decode("utf-8", "replace"))["error"]["code"]
            except (ValueError, KeyError, TypeError):
                codigo = e.code
            if codigo == 190:
                parar("o token da Meta venceu ou foi cancelado. " + RENOVAR)
            if e.code >= 500 and codigo in (1, 2, e.code) and n < 2:
                time.sleep(5)
                continue
            raise ErroMeta(codigo) from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError):
            if n < 4:
                time.sleep(ESPERA_REDE)  # o computador pode ter acabado de ligar
    parar("sem internet ou sem resposta da Meta. Quando a internet voltar, abra o kit e peça: acompanhar")


def conferir_token():
    """Devolve (id da conta do Instagram, nome, data em que o token vence)."""
    try:
        info = chamar("debug_token").get("data", {})
        if not info.get("is_valid"):
            parar("o token da Meta não vale mais. " + RENOVAR)
        paginas = chamar("me/accounts", fields="instagram_business_account{username}", limit=100).get("data", [])
    except ErroMeta as e:
        parar(f"a Meta recusou a conferência do token (código {e.codigo}). Se for 4, espere uma hora.")
    contas = [p["instagram_business_account"] for p in paginas if p.get("instagram_business_account")]
    if not contas:
        parar("o token não traz nenhum Instagram ligado a uma Página. " + RENOVAR)
    vence = dt.date.fromtimestamp(info["expires_at"]) if info.get("expires_at") else None
    return contas[0]["id"], contas[0].get("username"), vence


def reels_do_perfil(ig_id, usuario):
    """(seguidores, últimos Reels com visualizações, quantos vieram sem o número)"""
    reels, depois, seguidores, sem_views = [], None, 0, 0
    for _ in range(PAGINAS):
        pag = f".after({depois})" if depois else ""
        r = chamar(ig_id, fields=f"business_discovery.username({usuario}){{followers_count,media.limit(50){pag}"
                                 "{timestamp,media_product_type,view_count,like_count,comments_count,caption,permalink}}")
        bd = r["business_discovery"]
        seguidores, media = bd.get("followers_count") or 0, bd.get("media", {})
        for m in media.get("data", []):
            if m.get("media_product_type") == "REELS":
                if m.get("view_count") is None:
                    sem_views += 1
                else:
                    reels.append(m)
        novo = media.get("paging", {}).get("cursors", {}).get("after")
        if len(reels) >= N_REELS or not novo or novo == depois or not media.get("data"):
            break
        depois = novo
    return seguidores, reels[:N_REELS], sem_views


def motivo(codigo):
    if codigo in (100, 110):
        return "perfil não encontrado: o nome mudou ou a conta não é profissional"
    return f"a Meta não deixou ler este perfil (código {codigo})"


def diaria():
    """Monta a planilha do dia. Devolve a data em que o token vence, ou None se já tinha rodado hoje."""
    saida = DIARIO / f"outliers_{HOJE:%Y-%m-%d}.xlsx"
    if saida.exists():
        print(f"A planilha de hoje já existe: {saida}")
        return None
    usuarios = ler_lista("watchlist.txt")
    if not usuarios:
        parar("a watchlist.txt não existe ou está vazia. Faça antes a Parte 3, com /achar-perfis.")
    ig_id, _, vence = conferir_token()
    desde = HOJE - dt.timedelta(days=DIAS)
    outliers, perfis, erros = [], [], []
    for i, u in enumerate(usuarios):
        try:
            seg, reels, sem_views = reels_do_perfil(ig_id, u)
        except ErroMeta as e:
            if e.codigo == 4:
                if not perfis:
                    parar("o limite de consultas da Meta por hora já estava gasto. Espere uma hora e abra o kit e peça: acompanhar")
                erros += [[f"@{x}", "limite de consultas da Meta por hora; fica para amanhã"] for x in usuarios[i:]]
                print(f"Limite de consultas da Meta: {len(usuarios) - i} perfis ficaram para amanhã.")
                break
            erros.append([f"@{u}", motivo(e.codigo)])
            continue
        if len(reels) < 5:
            erros.append([f"@{u}", "a Meta não mostra as visualizações deste perfil" if sem_views
                          else f"só {len(reels)} Reels; são precisos 5 para saber o normal"])
            continue
        med = statistics.median(m["view_count"] for m in reels)
        faixa = "até 25 mil" if seg <= PEQUENA else "25 a 50 mil (reserva)" if seg <= RESERVA else "acima de 50 mil"
        n = 0
        for m in reels:
            mult = m["view_count"] / med if med else 0
            if dt.date.fromisoformat(m["timestamp"][:10]) >= desde and mult >= MULT and m["view_count"] >= MIN_VIEWS:
                n += 1
                outliers.append([faixa, f"@{u}", seg, round(med), m["view_count"], round(mult, 1), m["timestamp"][:10],
                                 m.get("like_count"), m.get("comments_count"),
                                 " ".join((m.get("caption") or "").split())[:150], m.get("permalink")])
        perfis.append([faixa, f"@{u}", seg, len(reels), round(med), max(m["view_count"] for m in reels), n,
                       f"https://www.instagram.com/{u}/"])
    outliers.sort(key=lambda x: -x[5])
    perfis.sort(key=lambda x: (-x[6], -x[5]))
    DIARIO.mkdir(exist_ok=True)
    salvar_planilha(saida, [
        ("Outliers", f"Reels com {MULT} vezes ou mais o normal do perfil e pelo menos 25 mil visualizações, desde {desde:%d/%m/%Y}",
         ["Seguidores (faixa)", "Perfil", "Seguidores", "Normal do perfil (mediana)", "Visualizações", "Vezes o normal",
          "Data", "Curtidas", "Comentários", "Legenda (início)", "Link"], outliers),
        ("Perfis", f"Perfis lidos hoje (normal calculado com os últimos {N_REELS} Reels)",
         ["Seguidores (faixa)", "Perfil", "Seguidores", "Reels analisados", "Normal do perfil (mediana)", "Maior Reel",
          "Nº de outliers", "Link"], perfis),
        ("Não lidos", "Perfis que não deu para ler hoje", ["Perfil", "Motivo"], erros)],
        [22, 45, 12, 26, 26, 15, 14, 12, 12, 70, 45])
    print(f"{len(perfis)} perfis lidos, {len(erros)} não lidos, {len(outliers)} outliers. Planilha: {saida}")
    for o in outliers[:10]:
        print(f"{o[1]} | {o[4]} views, {o[5]}x o normal | {o[6]} | {o[9][:80]} | {o[10]}")
    return vence


def avisar(msg):
    """Janela do Windows: quem não abre o log precisa saber que a planilha parou."""
    import ctypes
    ctypes.windll.user32.MessageBoxW(None, msg, "Kit Outliers", 0x40 | 0x10000)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comando", choices=["conferir", "diaria"])
    ap.add_argument("--agendado", action="store_true")
    a = ap.parse_args()
    if a.agendado:  # pelo pythonw não existe tela: tudo vai para o log
        DIARIO.mkdir(exist_ok=True)
        sys.stdout = sys.stderr = open(DIARIO / "log.txt", "a", encoding="utf-8", buffering=1)
        print(f"--- {dt.datetime.now():%d/%m/%Y %H:%M}")
    else:
        for s in (sys.stdout, sys.stderr):
            s.reconfigure(encoding="utf-8", errors="replace")
    try:
        if a.comando == "conferir":
            _, conta, vence = conferir_token()
            return print(f"Token certo. Conta: @{conta}. " + (f"Vale até {vence:%d/%m/%Y}." if vence else "Sem data para vencer."))
        vence = diaria()
        faltam = (vence - HOJE).days if vence else None
        if faltam is not None and faltam <= 7:
            msg = f"O token da Meta vence em {vence:%d/%m/%Y}. Depois disso, a planilha diária para. {RENOVAR}"
            print("AVISO: " + msg)
            if a.agendado:
                avisar(msg)
    except SystemExit as e:
        if a.agendado and isinstance(e.code, str):
            print(e.code)
            avisar("A planilha de hoje não saiu: " + e.code.removeprefix("PAROU: "))
            sys.exit(1)
        raise
    except Exception as e:
        if not a.agendado:
            raise
        import traceback
        traceback.print_exc()
        avisar(f"A planilha de hoje não saiu por um erro inesperado ({type(e).__name__}). Abra o kit e peça: acompanhar")
        sys.exit(1)


if __name__ == "__main__":
    main()
