"""Gera site/index.html a partir dos resultados salvos pelo notebook (pasta outputs/).

O site NÃO calcula nada: apenas apresenta o que o notebook produziu.
Uso:  python site/gerar_site.py
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"

dados = json.loads((OUT / "dados_site.json").read_text(encoding="utf-8"))
resumo = json.loads((OUT / "resumo_mineracao.json").read_text(encoding="utf-8"))
prompt = (OUT / "prompt_enviado.txt").read_text(encoding="utf-8")
resp_arq = OUT / "resposta_llm.md"
resposta = resp_arq.read_text(encoding="utf-8") if resp_arq.exists() else ""
resposta = re.sub(r"<!--.*?-->\s*", "", resposta, flags=re.S)


# ------------------------------------------------------------------ Markdown -> HTML (subconjunto usado pela resposta)
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", t)
    return t


def md_to_html(texto):
    linhas = texto.replace("\r", "").split("\n")
    saida, i = [], 0
    while i < len(linhas):
        ln = linhas[i].rstrip()
        if not ln.strip():
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", ln)
        if m:
            nivel = min(len(m.group(1)) + 1, 5)
            saida.append(f"<h{nivel}>{inline(m.group(2))}</h{nivel}>")
            i += 1
            continue
        if ln.lstrip().startswith("|"):
            bloco = []
            while i < len(linhas) and linhas[i].strip().startswith("|"):
                bloco.append(linhas[i].strip())
                i += 1
            linhas_tab = [[c.strip() for c in b.strip("|").split("|")] for b in bloco if not re.match(r"^\|[\s:|-]+\|$", b)]
            cab, corpo = linhas_tab[0], linhas_tab[1:]
            h = "<div class='tabela-wrap'><table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in cab) + "</tr></thead><tbody>"
            h += "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in corpo)
            saida.append(h + "</tbody></table></div>")
            continue
        if re.match(r"^\s*[-*]\s+", ln):
            itens = []
            while i < len(linhas) and re.match(r"^\s*[-*]\s+", linhas[i]):
                recuo = len(linhas[i]) - len(linhas[i].lstrip())
                itens.append((recuo, re.sub(r"^\s*[-*]\s+", "", linhas[i].rstrip())))
                i += 1
            h, pilha = "", []
            for recuo, txt in itens:
                nivel = 0 if recuo < 2 else 1
                while len(pilha) < nivel + 1:
                    h += "<ul>"
                    pilha.append(1)
                while len(pilha) > nivel + 1:
                    h += "</ul>"
                    pilha.pop()
                h += f"<li>{inline(txt)}</li>"
            h += "</ul>" * len(pilha)
            saida.append(h)
            continue
        par = []
        while i < len(linhas) and linhas[i].strip() and not re.match(r"^(#{1,4}\s|\s*[-*]\s|\|)", linhas[i]):
            par.append(linhas[i].strip())
            i += 1
        saida.append(f"<p>{inline(' '.join(par))}</p>")
    return "\n".join(saida)


resposta_html = md_to_html(resposta) if resposta else "<p class='muted'>A resposta da LLM ainda não foi gerada. Execute a seção 13 do notebook.</p>"

# ------------------------------------------------------------------ números usados no texto
qd = dados["qualidade_dados"]
v = dados["verificacao"]
ai = resumo["avaliacoes_inesperadas"]
n_orig, n_anal = resumo["registros_originais"], resumo["registros_analisados"]
fmt = lambda x: f"{x:,}".replace(",", ".")
dec = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")

import csv
with open(OUT / "principais_achados.csv", encoding="utf-8") as f:
    linhas_ach = list(csv.reader(f))[1:]
achados_html = "".join(f"<tr><td>{html.escape(a)}</td><td style='text-align:left'>{html.escape(b)}</td></tr>" for a, b in linhas_ach)

TRECHO_API = """from openai import OpenAI          # a API do Groq é compatível com o SDK da OpenAI

cliente = OpenAI(api_key=GROQ_API_KEY,             # lida do arquivo .env (não entregue)
                 base_url="https://api.groq.com/openai/v1")
completion = cliente.chat.completions.create(
    model=MODELO,                                  # openai/gpt-oss-120b
    temperature=0.2,
    messages=[
        {"role": "system", "content": INSTRUCOES},   # contexto + limites + formato
        {"role": "user", "content": PROMPT_USUARIO}, # resumo JSON da mineração
    ],
)
resposta_llm = completion.choices[0].message.content"""

payload = json.dumps({"d": dados, "r": resumo}, ensure_ascii=False).replace("</", "<\\/")

HTML = f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vinhos Tintos: Qualidade</title>
<meta name="description" content="Projeto final de Mineração de Dados com LLM via API — Fatec SJC, 6º DSM">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,650&family=Source+Sans+3:wght@400;600;700&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
<style>
:root {{
  color-scheme: light;
  --bg: #f7f5f2; --surface: #fcfcfb; --surface-2: #f0ede8; --border: #e2ded6;
  --text: #1d1a17; --text-2: #52514e; --muted: #7a776f;
  --wine: #7a1f3d; --wine-soft: #f4e6eb;
  --s-blue: #2a78d6; --s-orange: #eb6834; --s-gray: #b4b2a9; --grid: #e6e5e0;
  --good: #1b7a4a; --good-soft: #e3f1e8; --bad: #b3261e; --bad-soft: #fbe9e7;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    color-scheme: dark;
    --bg: #141312; --surface: #1a1a19; --surface-2: #232220; --border: #34322e;
    --text: #f0efec; --text-2: #c3c2b7; --muted: #9a988f;
    --wine: #e48aa8; --wine-soft: #3a1d27;
    --s-blue: #3987e5; --s-orange: #d95926; --s-gray: #5f5d57; --grid: #2c2b28;
    --good: #6fcf97; --good-soft: #1c2e23; --bad: #f2a29b; --bad-soft: #3a1f1c;
  }}
}}
:root[data-theme="dark"] {{
  color-scheme: dark;
  --bg: #141312; --surface: #1a1a19; --surface-2: #232220; --border: #34322e;
  --text: #f0efec; --text-2: #c3c2b7; --muted: #9a988f;
  --wine: #e48aa8; --wine-soft: #3a1d27;
  --s-blue: #3987e5; --s-orange: #d95926; --s-gray: #5f5d57; --grid: #2c2b28;
  --good: #6fcf97; --good-soft: #1c2e23; --bad: #f2a29b; --bad-soft: #3a1f1c;
}}
* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
body {{ margin: 0; background: var(--bg); color: var(--text); font: 17px/1.6 "Source Sans 3", system-ui, sans-serif; }}
h1, h2, h3 {{ font-family: Fraunces, Georgia, serif; font-weight: 650; line-height: 1.2; letter-spacing: -0.01em; }}
h2 {{ font-size: 1.9rem; margin: 0 0 .4rem; }}
h3 {{ font-size: 1.2rem; margin: 1.8rem 0 .6rem; }}
p {{ margin: .6rem 0; }}
a {{ color: var(--wine); }}
code, pre {{ font-family: "JetBrains Mono", ui-monospace, monospace; font-size: .85em; }}
.muted {{ color: var(--muted); }}
.layout {{ display: grid; grid-template-columns: 240px minmax(0, 1fr); max-width: 1220px; margin: 0 auto; }}
nav.indice {{ position: sticky; top: 0; height: 100vh; overflow-y: auto; padding: 32px 20px; border-right: 1px solid var(--border); }}
nav.indice .marca {{ font-family: Fraunces, serif; font-weight: 650; color: var(--wine); font-size: 1.05rem; margin-bottom: 18px; display: block; text-decoration: none; }}
nav.indice ol {{ list-style: none; padding: 0; margin: 0; counter-reset: s; }}
nav.indice li a {{ display: block; padding: 6px 10px; border-radius: 6px; color: var(--text-2); text-decoration: none; font-size: .93rem; }}
nav.indice li a:hover, nav.indice li a.ativo {{ background: var(--wine-soft); color: var(--wine); }}
.tema {{ margin-top: 20px; font: inherit; font-size: .85rem; background: none; border: 1px solid var(--border); color: var(--text-2); border-radius: 6px; padding: 5px 10px; cursor: pointer; }}
main {{ padding: 0 48px 80px; min-width: 0; }}
section {{ padding: 56px 0 8px; border-bottom: 1px solid var(--border); }}
section:last-of-type {{ border-bottom: 0; }}
.etapa {{ font-size: .78rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--wine); }}
.lead {{ font-size: 1.12rem; color: var(--text-2); max-width: 68ch; }}
.hero {{ padding-top: 64px; }}
.hero h1 {{ font-size: clamp(2rem, 4.5vw, 3.1rem); margin: .6rem 0 1rem; max-width: 20ch; }}
.pergunta {{ border-left: 4px solid var(--wine); background: var(--surface); padding: 18px 22px; border-radius: 0 10px 10px 0; font-family: Fraunces, serif; font-size: 1.2rem; line-height: 1.45; margin: 26px 0; }}
.meta {{ color: var(--muted); font-size: .92rem; }}
.tiles {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 14px; margin: 26px 0; }}
.tile {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; }}
.tile .num {{ font-family: Fraunces, serif; font-size: 2.1rem; font-weight: 650; line-height: 1.1; }}
.tile .rot {{ color: var(--text-2); font-size: .9rem; }}
.fluxo {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 18px 0; padding: 0; list-style: none; }}
.fluxo li {{ background: var(--surface); border: 1px solid var(--border); border-radius: 999px; padding: 5px 14px; font-size: .88rem; }}
.fluxo li.llm {{ background: var(--wine-soft); border-color: transparent; color: var(--wine); font-weight: 600; }}
.card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 20px 22px; margin: 18px 0; }}
.card h4 {{ margin: 0 0 6px; font-size: 1rem; }}
.grid2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 18px; }}
.decisao {{ background: var(--wine-soft); border-radius: 10px; padding: 14px 18px; margin: 16px 0; }}
.decisao strong:first-child {{ color: var(--wine); }}
.tabela-wrap {{ overflow-x: auto; margin: 14px 0; border: 1px solid var(--border); border-radius: 10px; background: var(--surface); }}
table {{ border-collapse: collapse; width: 100%; font-size: .9rem; font-variant-numeric: tabular-nums; }}
th, td {{ padding: 8px 12px; text-align: right; border-bottom: 1px solid var(--border); white-space: nowrap; }}
th:first-child, td:first-child {{ text-align: left; }}
thead th {{ background: var(--surface-2); font-weight: 600; color: var(--text-2); }}
tbody tr:last-child td {{ border-bottom: 0; }}
td.dest {{ font-weight: 700; }}
.chart {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 16px 16px 8px; margin: 18px 0; position: relative; }}
.chart .titulo {{ font-weight: 600; margin: 0 0 2px; }}
.chart .sub {{ color: var(--muted); font-size: .85rem; margin: 0 0 8px; }}
.chart svg {{ display: block; width: 100%; height: auto; overflow: visible; }}
.chart svg text {{ fill: var(--text-2); font: 12px "Source Sans 3", sans-serif; }}
.legenda {{ display: flex; flex-wrap: wrap; gap: 14px; font-size: .85rem; color: var(--text-2); margin: 4px 0 6px; }}
.legenda span::before {{ content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; background: var(--c); vertical-align: -1px; }}
.tip {{ position: fixed; pointer-events: none; background: var(--text); color: var(--bg); padding: 7px 10px; border-radius: 8px; font-size: .82rem; line-height: 1.4; opacity: 0; transition: opacity .1s; z-index: 10; max-width: 260px; }}
.controles {{ display: flex; gap: 8px; align-items: center; font-size: .88rem; color: var(--text-2); flex-wrap: wrap; margin-bottom: 6px; }}
.controles button {{ font: inherit; border: 1px solid var(--border); background: var(--surface); color: var(--text-2); border-radius: 999px; padding: 4px 12px; cursor: pointer; }}
.controles button[aria-pressed="true"] {{ background: var(--wine); border-color: var(--wine); color: var(--surface); }}
.barra-in {{ display: inline-block; height: 8px; border-radius: 4px; background: var(--s-orange); vertical-align: middle; margin-left: 8px; }}
details {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; margin: 14px 0; }}
details summary {{ cursor: pointer; padding: 14px 18px; font-weight: 600; }}
details pre {{ margin: 0; padding: 0 18px 18px; white-space: pre-wrap; word-break: break-word; max-height: 460px; overflow: auto; color: var(--text-2); }}
.resposta {{ background: var(--surface); border: 1px solid var(--border); border-left: 4px solid var(--wine); border-radius: 0 12px 12px 0; padding: 6px 24px 14px; }}
.resposta h3 {{ font-size: 1.1rem; margin-top: 1.2rem; }}
.resposta h4 {{ margin: 1rem 0 .3rem; }}
.resposta ul {{ padding-left: 1.2rem; }}
.check {{ display: grid; grid-template-columns: 28px 1fr; gap: 10px; padding: 12px 0; border-bottom: 1px solid var(--border); }}
.check:last-child {{ border-bottom: 0; }}
.icone {{ width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center; font-weight: 700; font-size: .8rem; }}
.icone.ok {{ background: var(--good-soft); color: var(--good); }}
.icone.no {{ background: var(--bad-soft); color: var(--bad); }}
.icone.parcial {{ background: var(--wine-soft); color: var(--wine); }}
.pergs .card h4 {{ font-family: Fraunces, serif; font-size: 1.05rem; }}
.selo {{ display: inline-block; font-size: .75rem; font-weight: 700; border-radius: 999px; padding: 2px 10px; margin-left: 6px; vertical-align: 2px; }}
.selo.ok {{ background: var(--good-soft); color: var(--good); }}
.selo.parcial {{ background: var(--wine-soft); color: var(--wine); }}
.etapas {{ list-style: none; padding: 0; margin: 14px 0 22px; display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; }}
.etapas a {{ display: flex; flex-direction: column; gap: 4px; height: 100%; padding: 14px; background: var(--surface); border: 1px solid var(--border); border-radius: 12px; color: var(--text); text-decoration: none; transition: border-color .15s; }}
.etapas a:hover {{ border-color: var(--wine); }}
.etapas .n {{ width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; background: var(--wine); color: var(--surface); font-weight: 700; font-size: .9rem; }}
.etapas strong {{ font-size: .95rem; line-height: 1.25; }}
.etapas small {{ color: var(--muted); font-size: .8rem; line-height: 1.3; }}
.etapas li.llm a {{ background: var(--wine-soft); border-color: transparent; }}
section h3 {{ padding-top: 6px; }}
footer {{ padding: 40px 0; color: var(--muted); font-size: .9rem; }}
@media (max-width: 900px) {{
  .layout {{ grid-template-columns: 1fr; }}
  nav.indice {{ position: sticky; top: 0; height: auto; z-index: 5; background: var(--bg); padding: 10px 16px; border-right: 0; border-bottom: 1px solid var(--border); }}
  nav.indice .marca, nav.indice .tema {{ display: none; }}
  nav.indice ol {{ display: flex; gap: 4px; overflow-x: auto; }}
  nav.indice li a {{ white-space: nowrap; }}
  main {{ padding: 0 16px 60px; }}
  section {{ padding-top: 40px; }}
  h2 {{ font-size: 1.5rem; }}
}}
</style>
</head>
<body>
<div class="layout">
<nav class="indice" aria-label="Etapas">
  <a class="marca" href="#inicio">Vinhos Tintos · Qualidade</a>
  <ol>
    <li><a href="#inicio">Início</a></li>
    <li><a href="#etapa1">1. Escolha do dataset</a></li>
    <li><a href="#etapa2">2. Entendimento</a></li>
    <li><a href="#etapa3">3. Preparação</a></li>
    <li><a href="#etapa4">4. Mineração / Análise</a></li>
    <li><a href="#etapa5">5. Resultado estruturado</a></li>
    <li><a href="#etapa6">6. LLM via API</a></li>
    <li><a href="#etapa7">7. Conclusão do aluno</a></li>
    <li><a href="#entregas">Entregas</a></li>
  </ol>
  <button class="tema" id="tema" type="button">Alternar tema</button>
</nav>
<main>

<section id="inicio" class="hero">
  <div class="etapa">Projeto final · Mineração de Dados com LLM via API</div>
  <h1>Características físico-químicas e qualidade de vinhos tintos</h1>
  <p class="meta">Brenno Rosa Lyrio de Oliveira · 6º DSM · Fatec São José dos Campos</p>
  <div class="pergunta">Quais características físico-químicas estão mais associadas à qualidade dos vinhos tintos e quais amostras apresentam avaliações diferentes das esperadas com base nos padrões identificados?</div>
  <div class="tiles">
    <div class="tile"><div class="num">{fmt(n_anal)}</div><div class="rot">vinhos analisados (de {fmt(n_orig)}, sem duplicatas)</div></div>
    <div class="tile"><div class="num">+{dec(resumo['correlacao_spearman_com_nota']['alcohol'])}</div><div class="rot">teor alcoólico: a maior associação com a nota (Spearman)</div></div>
    <div class="tile"><div class="num">{ai['total']}</div><div class="rot">notas inesperadas ({ai['acima_do_esperado']} acima, {ai['abaixo_do_esperado']} abaixo)</div></div>
    <div class="tile"><div class="num">{v['pct_inesp_sem_outlier']:.0f}%</div><div class="rot">delas em vinhos <em>sem</em> medição atípica</div></div>
  </div>
  <h3>As 7 etapas do projeto</h3>
  <ol class="etapas">
    <li><a href="#etapa1"><span class="n">1</span><strong>Escolha do dataset</strong><small>Red Wine Quality, CSV público (UCI/Kaggle)</small></a></li>
    <li><a href="#etapa2"><span class="n">2</span><strong>Entendimento dos dados</strong><small>atributos, tamanho da base e pergunta</small></a></li>
    <li><a href="#etapa3"><span class="n">3</span><strong>Preparação dos dados</strong><small>ausentes, duplicidades, seleção, outliers, padronização</small></a></li>
    <li><a href="#etapa4"><span class="n">4</span><strong>Mineração / Análise</strong><small>correlação, similaridade e distância, notas inesperadas</small></a></li>
    <li><a href="#etapa5"><span class="n">5</span><strong>Resultado estruturado</strong><small>tabela de achados e resumo JSON</small></a></li>
    <li class="llm"><a href="#etapa6"><span class="n">6</span><strong>LLM via API</strong><small>Groq interpreta o resumo</small></a></li>
    <li><a href="#etapa7"><span class="n">7</span><strong>Conclusão do aluno</strong><small>avaliação crítica e conclusão própria</small></a></li>
  </ol>
  <div class="decisao"><strong>Importante:</strong> a LLM não substitui a mineração. O <strong>Python produz todos os resultados</strong>; a LLM recebe apenas um resumo agregado e só interpreta, e o CSV nunca é enviado à API. Este site não calcula nada: ele apresenta os resultados gerados pelo notebook.</div>
</section>

<section id="etapa1">
  <div class="etapa">Etapa 1</div>
  <h2>Escolha do dataset</h2>
  <div class="grid2">
    <div class="card"><h4>Fonte</h4><p>Red Wine Quality — Cortez et al. (2009). <a href="https://doi.org/10.24432/C56S3T">UCI Machine Learning Repository</a> · <a href="https://www.kaggle.com/datasets/uciml/red-wine-quality-cortez-et-al-2009">Kaggle</a></p><p class="muted">Arquivo <code>data/winequality-red.csv</code> · {fmt(n_orig)} linhas · 12 colunas</p></div>
    <div class="card"><h4>Privacidade</h4><p>Só medidas de laboratório e uma nota. Não há <strong>nenhum dado pessoal</strong> ou sensível.</p></div>
  </div>
  <h3>Por que é adequado ao projeto?</h3>
  <div class="tabela-wrap"><table><thead><tr><th>Critério do professor</th><th style="text-align:left">Este dataset</th></tr></thead><tbody>
    <tr><td>arquivo CSV / tabela simples</td><td style="text-align:left">1 arquivo CSV, só colunas numéricas</td></tr>
    <tr><td>algumas centenas a poucos milhares de linhas</td><td style="text-align:left">{fmt(n_orig)} linhas</td></tr>
    <tr><td>cerca de 5 a 20 atributos úteis</td><td style="text-align:left">11 atributos + a nota</td></tr>
    <tr><td>atributos compreensíveis</td><td style="text-align:left">medidas químicas com significado conhecido</td></tr>
    <tr><td>permite uma pergunta clara</td><td style="text-align:left">relação entre medidas e nota de qualidade</td></tr>
  </tbody></table></div>
</section>

<section id="etapa2">
  <div class="etapa">Etapa 2</div>
  <h2>Entendimento dos dados</h2>
  <p class="lead">Cada linha é <strong>uma amostra de vinho tinto português</strong> (Vinho Verde) com 11 medições de laboratório e uma nota sensorial de 0 a 10, a mediana de pelo menos 3 especialistas.</p>
  <h3>2.1 Atributos</h3>
  <div class="tabela-wrap"><table><thead><tr><th>Atributo</th><th style="text-align:left">Significado</th><th style="text-align:left">Unidade</th></tr></thead><tbody>
    <tr><td>fixed acidity</td><td style="text-align:left">acidez fixa (ácido tartárico)</td><td style="text-align:left">g/dm³</td></tr>
    <tr><td>volatile acidity</td><td style="text-align:left">acidez volátil (em excesso lembra vinagre)</td><td style="text-align:left">g/dm³</td></tr>
    <tr><td>citric acid</td><td style="text-align:left">ácido cítrico</td><td style="text-align:left">g/dm³</td></tr>
    <tr><td>residual sugar</td><td style="text-align:left">açúcar residual</td><td style="text-align:left">g/dm³</td></tr>
    <tr><td>chlorides</td><td style="text-align:left">cloretos (sal)</td><td style="text-align:left">g/dm³</td></tr>
    <tr><td>free sulfur dioxide</td><td style="text-align:left">dióxido de enxofre livre</td><td style="text-align:left">mg/dm³</td></tr>
    <tr><td>total sulfur dioxide</td><td style="text-align:left">dióxido de enxofre total</td><td style="text-align:left">mg/dm³</td></tr>
    <tr><td>density</td><td style="text-align:left">densidade</td><td style="text-align:left">g/cm³</td></tr>
    <tr><td>pH</td><td style="text-align:left">pH</td><td style="text-align:left">—</td></tr>
    <tr><td>sulphates</td><td style="text-align:left">sulfatos (sulfato de potássio)</td><td style="text-align:left">g/dm³</td></tr>
    <tr><td>alcohol</td><td style="text-align:left">teor alcoólico</td><td style="text-align:left">% vol.</td></tr>
    <tr><td><strong>quality</strong></td><td style="text-align:left"><strong>nota de qualidade (variável de referência)</strong></td><td style="text-align:left">0–10</td></tr>
  </tbody></table></div>
  <h3>2.2 Distribuição das notas</h3>
  <div class="chart" id="c-notas"><p class="titulo">Distribuição das notas de qualidade (base sem duplicatas)</p><p class="sub">Notas agrupadas em faixas: baixa (3–4), média (5–6) e alta (7–8)</p>
    <div class="legenda"><span style="--c:var(--s-orange)">baixa</span><span style="--c:var(--s-gray)">média</span><span style="--c:var(--s-blue)">alta</span></div></div>
  <div class="decisao"><strong>Atenção:</strong> as notas 5 e 6 somam cerca de 82% das amostras. Esse desbalanceamento influencia a análise de notas inesperadas (Etapa 4.3).</div>
  <h3>2.3 As 4 perguntas "Antes de começar"</h3>
  <div class="grid2">
    <div class="card"><h4>1. O que cada linha representa?</h4><p>Uma amostra de vinho tinto, com 11 medições de laboratório e uma nota sensorial.</p></div>
    <div class="card"><h4>2. Quais atributos são úteis?</h4><p>Os que se associam à nota: 7 dos 11, selecionados pela correlação (Etapa 3.2).</p></div>
    <div class="card"><h4>3. Qual pergunta quero investigar?</h4><p>Quais atributos se associam à qualidade e quais vinhos têm nota diferente da esperada para o seu perfil.</p></div>
    <div class="card"><h4>4. Que técnica estudada ajuda?</h4><p>Correlação com Pandas; similaridade e distância euclidiana; outliers (Z-Score, IQR, Isolation Forest); padronização; engenharia de atributos.</p></div>
  </div>
  <p>Vários atributos têm <strong>forte assimetria</strong> (cauda longa de valores altos): cloretos, açúcar residual, sulfatos e os dióxidos de enxofre. As escalas também são muito diferentes: a densidade fica perto de 1, e o SO₂ total chega a centenas. Isso orienta as decisões das Etapas 3 e 4.</p>
</section>

<section id="etapa3">
  <div class="etapa">Etapa 3</div>
  <h2>Preparação dos dados</h2>
  <h3>3.1 Qualidade dos dados</h3>
  <div class="tabela-wrap"><table><thead><tr><th>Verificação</th><th>Ocorrências</th></tr></thead><tbody>
    <tr><td>Valores ausentes</td><td>{qd['ausentes']}</td></tr>
    <tr><td>Linhas totalmente duplicadas</td><td class="dest">{qd['duplicatas']}</td></tr>
    <tr><td>Perfis idênticos com notas diferentes</td><td>{qd['conflitos']}</td></tr>
    <tr><td>Valores negativos</td><td>{qd['valores negativos']}</td></tr>
    <tr><td>pH fora de [0, 14]</td><td>{qd['pH fora de [0, 14]']}</td></tr>
    <tr><td>SO₂ livre maior que SO₂ total</td><td>{qd['SO2 livre > SO2 total']}</td></tr>
  </tbody></table></div>
  <div class="decisao"><strong>Decisão — remover as {qd['duplicatas']} duplicatas.</strong> Elas dariam peso dobrado a alguns perfis. Pior: na etapa de similaridade, cada cópia seria a vizinha mais próxima da outra (distância 0), e a nota esperada de um vinho viria dele mesmo. Como nenhuma duplicata tem nota conflitante, nenhuma divergência real foi perdida.</div>
  <h3>3.2 Seleção de atributos</h3>
  <p>Ficaram os atributos com |correlação de Spearman com a nota| ≥ 0,15: <strong>{', '.join(dados['selecionados'])}</strong>. Os descartados ({', '.join(dados['descartados'])}) praticamente não se relacionam com a nota e só acrescentariam ruído à distância entre vinhos. Os valores de correlação estão na Etapa 4.1.</p>
  <h3>3.3 Engenharia de atributos</h3>
  <p>Criamos quatro atributos com significado químico e medimos se eles se associam à nota:</p>
  <div id="t-eng"></div>
  <ul>
    <li><strong>Achado:</strong> a <strong>proporção de SO₂ livre</strong> (SO₂ livre ÷ total) se associa à nota bem mais do que o SO₂ livre sozinho (ρ = −0,06). A forma como o enxofre está distribuído parece importar mais do que a quantidade.</li>
    <li><code>alcool_por_densidade</code> e <code>so2_ligado</code> são quase cópias de atributos originais (última coluna perto de 1) e não acrescentam informação nova; <code>acidez_total</code> tem associação fraca.</li>
  </ul>
  <div class="decisao"><strong>Decisão — os atributos criados não entram na distância.</strong> Dois deles contariam a mesma informação duas vezes. A proporção de SO₂ livre ficou de fora para que a distância use só medidas originais de laboratório, mais fáceis de interpretar; incluí-la fica como possível melhoria. Outros atributos criados pelo processo: <code>faixa</code>, as marcações de outlier e a <code>nota_esperada</code> / <code>divergencia</code> da Etapa 4.</div>
  <h3>3.4 Outliers físico-químicos: Z-Score × IQR</h3>
  <p>O objetivo aqui é achar <strong>medições incomuns</strong>, o que é diferente de <strong>nota inesperada</strong>.</p>
  <div class="chart" id="c-out"><p class="titulo">Valores atípicos por atributo selecionado</p><p class="sub">Z-Score: |z| &gt; 3 · IQR: fora de [Q1 − 1,5·IQR, Q3 + 1,5·IQR]</p>
    <div class="legenda"><span style="--c:var(--s-blue)">Z-Score</span><span style="--c:var(--s-orange)">IQR</span></div></div>
  <p>O IQR marca <strong>{dados['outliers_linhas']['iqr']}</strong> amostras e o Z-Score marca <strong>{dados['outliers_linhas']['z']}</strong>, e todas as do Z-Score também estão no IQR. Em atributos com cauda longa, o desvio padrão fica inflado e o Z-Score passa a exigir valores muito extremos. Já o IQR usa quartis e é robusto à assimetria.</p>
  <div class="decisao"><strong>Decisão — manter e apenas marcar.</strong> São medições plausíveis, não erros. Removê-las poderia apagar justamente os vinhos incomuns que a pergunta quer investigar.</div>
  <h3>3.5 Transformação: log + padronização</h3>
  <p>Aplicamos <strong>log</strong> nos atributos com assimetria &gt; 1 ({', '.join(dados['assimetricos_log'])}) e depois <strong>padronização Z-Score</strong> (média 0, desvio 1). Sem isso, o SO₂ total dominaria a distância euclidiana e a densidade (variações na 3ª casa decimal) seria ignorada.</p>
  <p><strong>Por que não Min-Max?</strong> A Min-Max usa o mínimo e o máximo, então um único valor extremo define a escala. Com ela, metade dos vinhos ficaria espremida no primeiro décimo da escala em cloretos, SO₂ total e sulfatos. Com log + Z-Score, cada diferença é medida em desvios padrão, uma unidade comum a todos os atributos.</p>
  <h3>3.6 Outliers multivariados: Isolation Forest</h3>
  <p>O Z-Score e o IQR olham um atributo por vez. O <strong>Isolation Forest</strong> olha a <strong>combinação</strong> de todos os atributos padronizados (<code>contamination = 0.05</code>, <code>random_state = 42</code>).</p>
  <div class="tiles"><div class="tile"><div class="num">{dados['outliers_linhas']['iforest']}</div><div class="rot">vinhos sinalizados pelo Isolation Forest</div></div><div class="tile"><div class="num">{dados['outliers_linhas']['iforest_e_iqr']}</div><div class="rot">deles também sinalizados pelo IQR</div></div><div class="tile"><div class="num">{dados['outliers_linhas']['so_iforest']}</div><div class="rot">só pelo Isolation Forest (combinação rara, sem valor extremo isolado)</div></div></div>
  <p class="muted">Como nas atividades da disciplina, o modelo apenas <strong>sinaliza</strong> candidatos; nada é removido.</p>
</section>

<section id="etapa4">
  <div class="etapa">Etapa 4</div>
  <h2>Mineração / Análise</h2>
  <p class="lead">Duas análises respondem às duas partes da pergunta: <strong>4.1 associações</strong> (quais atributos acompanham a nota) e <strong>4.2–4.3 similaridade e distância</strong> (quais vinhos têm nota diferente da dos vinhos mais parecidos).</p>
  <h3>4.1 Associação entre atributos e qualidade</h3>
  <p>A nota é ordinal e vários atributos são assimétricos, por isso a medida principal é a correlação de <strong>Spearman</strong>. Correlação indica associação, não causa.</p>
  <div class="chart" id="c-corr"><p class="titulo">Correlação de Spearman com a nota</p><p class="sub">Passe o mouse para ver também o valor de Pearson. Barras claras = atributos descartados; tracejado = limiar |0,15|.</p>
    <div class="legenda"><span style="--c:var(--s-blue)">associação positiva</span><span style="--c:var(--s-orange)">associação negativa</span></div></div>
  <p><strong>Perfil típico (mediana) por faixa de qualidade</strong>. Em negrito, os atributos selecionados:</p>
  <div id="t-medianas"></div>
  <p>Os vinhos bem avaliados têm, em mediana, <strong>mais álcool</strong>, <strong>menos acidez volátil</strong>, <strong>mais sulfatos</strong> e <strong>mais ácido cítrico</strong>. As distribuições, porém, se sobrepõem bastante: nenhum atributo isolado separa bons e maus vinhos.</p>

  <h3>4.2 Similaridade e distância: a "nota esperada"</h3>
  <div class="grid2">
    <div class="card"><h4>Método</h4><ol style="padding-left:1.2rem;margin:.4rem 0">
      <li>Distância euclidiana entre todos os pares de vinhos (atributos da Etapa 3.5).</li>
      <li>Para cada vinho, os <strong>10 vizinhos</strong> mais próximos.</li>
      <li><strong>Nota esperada</strong> = média das notas desses vizinhos.</li>
      <li><strong>Divergência</strong> = nota real − esperada.</li>
      <li><strong>Inesperada</strong> se |divergência| ≥ 1,5.</li></ol></div>
    <div class="card"><h4>Os vizinhos informam algo?</h4>
      <div class="tiles" style="margin:8px 0"><div class="tile"><div class="num">{dec(dados['validacao']['mae_vizinhos'],3)}</div><div class="rot">erro médio usando vizinhos</div></div><div class="tile"><div class="num">{dec(dados['validacao']['mae_ingenuo'],3)}</div><div class="rot">erro médio usando a média geral</div></div></div>
      <p class="muted">Os vizinhos erram {(1 - dados['validacao']['mae_vizinhos'] / dados['validacao']['mae_ingenuo']) * 100:.0f}% menos: vinhos parecidos tendem a ter notas parecidas. O limiar de 1,5 equivale a cerca de 2,2 desvios padrão da divergência.</p></div>
  </div>
  <p><strong>Distância euclidiana passo a passo</strong>: o vinho {dados['distancia_manual']['a']} e o seu vizinho mais próximo, o {dados['distancia_manual']['b']}. Calculamos a diferença em cada atributo padronizado, elevamos ao quadrado, somamos e tiramos a raiz. O resultado ({dec(dados['distancia_manual']['valor'],4)}) é igual ao da matriz calculada pela <code>cdist</code>.</p>
  <div id="t-manual"></div>
  <p><strong>Recorte da matriz de distâncias (5 vinhos)</strong>: a diagonal é 0 e a matriz é simétrica, d(A, B) = d(B, A).</p>
  <div id="t-matriz"></div>
  <p><strong>Sensibilidade à escolha de k</strong></p>
  <div id="t-sens"></div>
  <p><strong>{dados['robustos']}</strong> amostras aparecem como inesperadas nos três valores de k. Esses são os <strong>casos robustos</strong>, que não dependem da escolha de k.</p>

  <h3>4.3 Vinhos com notas diferentes das esperadas</h3>
  <div class="chart" id="c-scatter"><p class="titulo">Notas inesperadas no espaço dos atributos</p>
    <div class="controles" role="group" aria-label="Eixo vertical">Eixo vertical:
      <button type="button" data-y="2" aria-pressed="true">acidez volátil</button><button type="button" data-y="3" aria-pressed="false">sulfatos</button></div>
    <div class="legenda"><span style="--c:var(--s-gray)">dentro do esperado</span><span style="--c:var(--s-blue)">nota ACIMA do esperado</span><span style="--c:var(--s-orange)">nota ABAIXO do esperado</span></div></div>
  <p><strong>Em quais notas elas aparecem?</strong></p>
  <div id="t-pornota"></div>
  <div class="decisao"><strong>Ponto crítico do método.</strong> Os casos se concentram nas notas extremas, e <strong>nenhum vinho nota 6</strong> foi marcado. Como quase todos os vizinhos têm nota 5 ou 6, a nota esperada fica perto de 5,5. A leitura correta é: <em>vinhos de nota extrema cujo perfil se parece com o de vinhos medianos</em>, e não "avaliações erradas".</div>
  <p><strong>Perfil dos casos inesperados × perfil da sua faixa (medianas)</strong></p>
  <div id="t-perfil"></div>
  <p>Os vinhos de nota alta <strong>acima do esperado</strong> têm menos álcool, mais acidez volátil e menos ácido cítrico que a faixa alta. O perfil deles fica mais próximo do mediano. Já os de nota baixa <strong>abaixo do esperado</strong> ficam entre o perfil baixo e o médio. Os grupos são pequenos, então essas medianas são indicativas.</p>
  <p><strong>Outlier físico-químico ≠ nota inesperada</strong></p>
  <div id="t-cruz"></div>
  <p>O padrão se repete com os três métodos de outlier:</p>
  <div id="t-metodos"></div>
  <p><strong>Maiores divergências</strong></p>
  <div class="grid2"><div><p class="muted">Notas acima do esperado</p><div id="t-acima"></div></div><div><p class="muted">Notas abaixo do esperado</p><div id="t-abaixo"></div></div></div>
</section>

<section id="etapa5">
  <div class="etapa">Etapa 5</div>
  <h2>Resultado estruturado</h2>
  <p class="lead">Os achados das etapas anteriores foram organizados numa tabela-síntese e num resumo JSON. <strong>Só esse resumo</strong> é enviado à LLM.</p>
  <div class="tabela-wrap"><table><thead><tr><th>Achado</th><th style="text-align:left">Resultado</th></tr></thead><tbody>{achados_html}</tbody></table></div>
  <details><summary>Ver o resumo JSON enviado à LLM (outputs/resumo_mineracao.json)</summary><pre>{html.escape(json.dumps(resumo, ensure_ascii=False, indent=2))}</pre></details>
</section>

<section id="etapa6">
  <div class="etapa">Etapa 6</div>
  <h2>LLM via API</h2>
  <p class="lead">O resumo JSON foi enviado ao <strong>Groq</strong> (modelo <code>{html.escape(dados['modelo_llm'])}</code>, temperatura 0,2). O prompt define o <strong>contexto</strong>, os <strong>limites</strong> (não inventar, não inferir causa, não julgar avaliadores) e o <strong>formato da saída</strong>.</p>
  <details><summary>6.1 Ver o prompt completo enviado</summary><pre>{html.escape(prompt)}</pre></details>
  <details><summary>6.2 Ver o trecho de código da chamada à API</summary><pre>{html.escape(TRECHO_API)}</pre></details>
  <h3>6.3 Resposta da LLM</h3>
  <div class="resposta">{resposta_html}</div>
</section>

<section id="etapa7">
  <div class="etapa">Etapa 7 · A última palavra é do aluno</div>
  <h2>Conclusão do aluno</h2>
  <h3>7.1 Conferência da resposta com os dados</h3>
  <div class="card">
    <div class="check"><div class="icone ok">✓</div><div><strong>Números reproduzidos corretamente.</strong> Correlações, medianas, contagens e atributos dos exemplos conferem. Os únicos números fora do resumo ({', '.join(str(int(x)) for x in v['fora_do_resumo']) or 'nenhum'}) foram calculados a partir dos percentuais e estão corretos.</div></div>
    <div class="check"><div class="icone no">✕</div><div><strong>"Os casos abaixo do esperado têm acidez volátil ou cloretos elevados."</strong> Isso não se sustenta. A mediana de acidez volátil desses casos é {dec(v['abaixo_va_mediana'],3)}, igual à da faixa média, e só {v['abaixo_va_pct_acima_baixa']:.0f}% passam da mediana da faixa baixa. Os cloretos ({dec(v['abaixo_cloretos'],3)}) são iguais aos do conjunto ({dec(v['cloretos_geral'],3)}).</div></div>
    <div class="check"><div class="icone parcial">~</div><div><strong>"Os casos acima do esperado costumam ter sulfatos elevados."</strong> Só em parte: a mediana é {dec(v['acima_sulfatos'])}, acima da geral ({dec(v['sulfatos_geral'])}) mas abaixo da faixa alta, e só {v['acima_sulfatos_pct']:.0f}% passam da mediana da faixa alta. A LLM generalizou a partir de 5 exemplos.</div></div>
    <div class="check"><div class="icone no">✕</div><div><strong>Omitiu a observação metodológica enviada:</strong> o desbalanceamento faz notas extremas parecerem inesperadas. É o fator mais importante para interpretar esses casos.</div></div>
    <div class="check"><div class="icone no">✕</div><div><strong>Ênfase enganosa sobre outliers.</strong> A LLM destacou a taxa maior entre outliers (7,1% × 4,0%), mas não disse que <strong>{v['pct_inesp_sem_outlier']:.0f}%</strong> das notas inesperadas estão em vinhos sem outlier. A diferença de taxa se baseia em só 14 casos.</div></div>
    <div class="check"><div class="icone no">✕</div><div><strong>Linguagem causal na conclusão</strong> ("medições atípicas podem <em>levar a</em> divergências"), o que o prompt proibia.</div></div>
    <div class="check"><div class="icone parcial">~</div><div><strong>SO₂ total tratado como associação negativa simples.</strong> As medianas por nota ({', '.join(f'{k}: {int(x)}' for k, x in v['so2_por_nota'].items())}) mostram uma relação não monotônica: o valor é maior nas notas médias, e as faixas alta e baixa são praticamente iguais.</div></div>
  </div>
  <h3>7.2 As perguntas do professor</h3>
  <div class="grid2 pergs">
    <div class="card"><h4>1. Descreveu corretamente os valores e padrões? <span class="selo parcial">em parte</span></h4><p>Os valores, sim. Os padrões, não totalmente: generalizou o perfil dos casos inesperados a partir de poucos exemplos e ignorou a tabela de medianas dos grupos.</p></div>
    <div class="card"><h4>2. Afirmou algo fora do resumo? <span class="selo ok">pouco</span></h4><p>Dois números derivados, corretos. As hipóteses 1 e 2 trazem conhecimento externo, aceitável porque estão marcadas como hipóteses.</p></div>
    <div class="card"><h4>3. É coerente com o contexto? <span class="selo parcial">em parte</span></h4><p>Omitiu o efeito do desbalanceamento, inverteu a ênfase sobre os outliers e usou linguagem causal.</p></div>
    <div class="card"><h4>4. Há outra explicação?</h4><p>Sim: o efeito do método e do desbalanceamento; variáveis não medidas (aroma, casta, safra, vinificação); a subjetividade da nota; e o acaso, já que a diferença entre outliers vem de só 14 casos.</p></div>
  </div>
  <h3>7.3 Conclusão</h3>
  <div class="card"><h4>Atributos associados à qualidade</h4><p>O teor alcoólico tem a maior associação positiva com a nota (ρ = +{dec(resumo['correlacao_spearman_com_nota']['alcohol'])}), seguido da acidez volátil (ρ = {dec(resumo['correlacao_spearman_com_nota']['volatile acidity'])}) e dos sulfatos (ρ = +{dec(resumo['correlacao_spearman_com_nota']['sulphates'])}). Açúcar residual, pH, SO₂ livre e acidez fixa praticamente não se relacionam com a nota. As faixas se sobrepõem bastante.</p></div>
  <div class="card"><h4>Notas diferentes das esperadas</h4><p>A nota dos 10 vizinhos mais parecidos aproxima bem a nota real. Ainda assim, {ai['total']} vinhos fogem do padrão por pelo menos 1,5 ponto, e {dados['robustos']} deles de forma robusta. São principalmente vinhos de nota extrema com perfil parecido com o de vinhos medianos.</p></div>
  <div class="card"><h4>Engenharia de atributos</h4><p>A proporção de SO₂ livre se associa à nota (ρ ≈ +0,22) bem mais do que o SO₂ livre sozinho (ρ ≈ −0,06): a forma como o enxofre está distribuído parece mais relacionada à qualidade do que a quantidade isolada.</p></div>
  <div class="card"><h4>Outlier ≠ avaliação inesperada</h4><p>{v['pct_inesp_sem_outlier']:.0f}% das notas inesperadas ocorrem em vinhos sem medições atípicas, e a maioria dos outliers tem nota coerente com os vizinhos. Isso vale para os três métodos: Z-Score, IQR e Isolation Forest.</p></div>
  <div class="card"><h4>Papel da LLM</h4><p>Útil para organizar e redigir os achados, mas a conclusão dela não pôde ser aceita sem correções. A conclusão final é sustentada pelos resultados do Python.</p></div>
  <h3>7.4 Limitações</h3>
  <ul>
    <li>A nota é subjetiva: é a mediana de poucos avaliadores.</li>
    <li>O dataset não mede aroma, casta, safra nem preço.</li>
    <li>As classes são desbalanceadas, o que puxa a nota esperada para 5–6.</li>
    <li>O limiar de 1,5, k = 10 e <code>contamination = 0.05</code> são escolhas do aluno; as duas primeiras foram testadas na análise de sensibilidade.</li>
    <li>Possível melhoria: incluir a proporção de SO₂ livre (atributo criado) no cálculo de distância.</li>
    <li>Os resultados são <strong>associações, não causa e efeito</strong>. Uma nota inesperada <strong>não</strong> significa avaliação errada.</li>
  </ul>
</section>

<section id="entregas">
  <div class="etapa">Checklist do professor</div>
  <h2>Entregas</h2>
  <div class="tabela-wrap"><table><thead><tr><th>#</th><th style="text-align:left">Entrega exigida</th><th style="text-align:left">Onde está</th></tr></thead><tbody>
    <tr><td>1</td><td style="text-align:left">Código Python organizado</td><td style="text-align:left"><code>notebooks/wine_quality_mineracao.ipynb</code></td></tr>
    <tr><td>2</td><td style="text-align:left">Dataset ou link</td><td style="text-align:left"><code>data/winequality-red.csv</code> + links da Etapa 1</td></tr>
    <tr><td>3</td><td style="text-align:left">Resultados da análise</td><td style="text-align:left">Etapas 3 a 5 · <code>outputs/principais_achados.csv</code> · <code>outputs/figuras/</code></td></tr>
    <tr><td>4</td><td style="text-align:left">Prompt + resposta da LLM</td><td style="text-align:left">Etapa 6 · <code>outputs/prompt_enviado.txt</code> · <code>outputs/resposta_llm.md</code></td></tr>
    <tr><td>5</td><td style="text-align:left">Conclusão crítica</td><td style="text-align:left">Etapa 7</td></tr>
  </tbody></table></div>
  <p class="muted">A chave de API não é entregue: ela fica no arquivo <code>.env</code>, que é ignorado.</p>
</section>

<footer>Gerado por <code>site/gerar_site.py</code> a partir dos resultados do notebook <code>notebooks/wine_quality_mineracao.ipynb</code>. Dados: Cortez, P. et al. (2009), Wine Quality, UCI ML Repository, DOI 10.24432/C56S3T.</footer>
</main>
</div>
<div class="tip" id="tip" role="tooltip"></div>

<script id="dados" type="application/json">{payload}</script>
<script>
const {{d: D, r: R}} = JSON.parse(document.getElementById("dados").textContent);
const NS = "http://www.w3.org/2000/svg";
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const br = (x, n = 2) => Number(x).toLocaleString("pt-BR", {{minimumFractionDigits: n, maximumFractionDigits: n}});
const tip = document.getElementById("tip");
function mostrar(e, h) {{ tip.innerHTML = h; tip.style.opacity = 1; const w = tip.offsetWidth;
  tip.style.left = Math.min(e.clientX + 14, innerWidth - w - 8) + "px"; tip.style.top = (e.clientY + 14) + "px"; }}
function esconder() {{ tip.style.opacity = 0; }}
function el(tag, attrs = {{}}, pai) {{ const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]); if (pai) pai.appendChild(e); return e; }}
function txt(pai, x, y, s, extra = {{}}) {{ const t = el("text", {{x, y, ...extra}}, pai); t.textContent = s; return t; }}
function hover(alvo, html) {{ alvo.addEventListener("mousemove", e => mostrar(e, html)); alvo.addEventListener("mouseleave", esconder);
  alvo.addEventListener("touchstart", e => mostrar(e.touches[0], html), {{passive: true}}); }}
function barraTopo(x, y, w, h, r) {{ r = Math.min(r, w / 2, h); return `M${{x}},${{y + h}}V${{y + r}}Q${{x}},${{y}} ${{x + r}},${{y}}H${{x + w - r}}Q${{x + w}},${{y}} ${{x + w}},${{y + r}}V${{y + h}}Z`; }}

const NOMES = {{"alcohol": "teor alcoólico", "volatile acidity": "acidez volátil", "sulphates": "sulfatos", "citric acid": "ácido cítrico",
  "chlorides": "cloretos", "total sulfur dioxide": "SO₂ total", "density": "densidade", "fixed acidity": "acidez fixa",
  "free sulfur dioxide": "SO₂ livre", "pH": "pH", "residual sugar": "açúcar residual", "quality": "nota",
  "nota_esperada": "esperada", "divergencia": "diverg.", "estavel": "robusto", "outlier_iqr": "outlier"}};
const nome = k => NOMES[k] || k;

// ---------- tabelas
function tabela(id, t, opts = {{}}) {{
  const dig = opts.dig ?? 3, cols = opts.cols ?? t.columns.map((c, i) => i);
  let h = "<div class='tabela-wrap'><table><thead><tr><th>" + (opts.canto || "") + "</th>" + cols.map(i => `<th>${{opts.nomeCol ? opts.nomeCol(t.columns[i]) : t.columns[i]}}</th>`).join("") + "</tr></thead><tbody>";
  t.data.forEach((row, ri) => {{
    h += `<tr><td>${{opts.nomeLin ? opts.nomeLin(t.index[ri]) : t.index[ri]}}</td>` + cols.map(i => {{
      const v = row[i]; let s = typeof v === "boolean" ? (v ? "sim" : "—") : (typeof v === "number" ? (Number.isInteger(v) && !opts.forcarDec ? v.toLocaleString("pt-BR") : br(v, dig)) : v);
      return `<td${{opts.dest && opts.dest(ri, i) ? " class='dest'" : ""}}>${{s}}</td>`; }}).join("") + "</tr>"; }});
  document.getElementById(id).innerHTML = h + "</tbody></table></div>";
}}
const mf = D.medianas_faixa;
tabela("t-medianas", mf, {{canto: "atributo", nomeLin: nome, cols: [0, 1, 2], nomeCol: c => "faixa " + c.replace("media", "média"),
  dest: (ri) => D.selecionados.includes(mf.index[ri])}});
tabela("t-sens", D.sensibilidade, {{canto: "k vizinhos", nomeCol: c => c === "MAE" ? "erro médio (MAE)" : "notas inesperadas"}});
const pn = D.inesperadas_por_nota;
document.getElementById("t-pornota").innerHTML = "<div class='tabela-wrap'><table><thead><tr><th>nota real</th><th>dentro do esperado</th><th>inesperadas</th><th style='text-align:left'>% inesperadas</th></tr></thead><tbody>" +
  pn.data.map((row, i) => {{ const p = row[1] / (row[0] + row[1]) * 100;
    return `<tr><td>${{pn.index[i]}}</td><td>${{row[0]}}</td><td class="dest">${{row[1]}}</td><td style="text-align:left">${{br(p, 0)}}%<span class="barra-in" style="width:${{p * 1.2}}px"></span></td></tr>`; }}).join("") + "</tbody></table></div>";
tabela("t-perfil", D.perfil_grupos, {{canto: "atributo", nomeLin: nome}});
tabela("t-eng", D.engenharia, {{canto: "atributo criado", nomeCol: c => ({{"spearman com a nota": "Spearman com a nota", "maior |spearman| entre seus atributos de origem": "melhor |Spearman| da origem", "|spearman| com o atributo de origem mais parecido": "semelhança com a origem"}})[c] || c}});
tabela("t-manual", D.distancia_manual.passos, {{canto: "atributo", nomeLin: nome, dig: 4}});
tabela("t-matriz", D.matriz5, {{canto: "vinho", forcarDec: true}});
tabela("t-metodos", D.cruz_metodos, {{canto: "método", dig: 1}});
const c = D.cruz_outlier;
document.getElementById("t-cruz").innerHTML = `<div class='tabela-wrap'><table><thead><tr><th></th><th>nota dentro do esperado</th><th>nota inesperada</th></tr></thead><tbody>
  <tr><td>sem outlier (IQR)</td><td>${{c.nao_out_ok}}</td><td class="dest">${{c.nao_out_inesp}}</td></tr>
  <tr><td>com outlier (IQR)</td><td>${{c.out_ok}}</td><td class="dest">${{c.out_inesp}}</td></tr></tbody></table></div>`;
const colsCaso = ["alcohol", "volatile acidity", "sulphates", "quality", "nota_esperada", "divergencia", "estavel"].map(k => D.casos_acima.columns.indexOf(k));
["acima", "abaixo"].forEach(s => tabela("t-" + s, D["casos_" + s], {{canto: "amostra", cols: colsCaso, nomeCol: nome, dig: 2}}));

// ---------- gráfico: distribuição das notas
function graficoNotas() {{
  const box = document.getElementById("c-notas"); box.querySelector("svg")?.remove();
  const W = 640, H = 240, m = {{l: 44, r: 10, t: 14, b: 32}}; const svg = el("svg", {{viewBox: `0 0 ${{W}} ${{H}}`, role: "img", "aria-label": "Gráfico de barras da distribuição das notas"}}, box);
  const notas = Object.keys(D.distribuicao_notas).map(Number), vals = notas.map(n => D.distribuicao_notas[n]), tot = vals.reduce((a, b) => a + b);
  const max = 600, y = v => m.t + (H - m.t - m.b) * (1 - v / max), bw = (W - m.l - m.r) / notas.length;
  [0, 200, 400, 600].forEach(t => {{ el("line", {{x1: m.l, x2: W - m.r, y1: y(t), y2: y(t), stroke: css("--grid")}}, svg); txt(svg, m.l - 8, y(t) + 4, t, {{"text-anchor": "end"}}); }});
  notas.forEach((n, i) => {{ const cor = n <= 4 ? css("--s-orange") : n >= 7 ? css("--s-blue") : css("--s-gray");
    const x = m.l + i * bw + bw * 0.2, w = bw * 0.6, h = y(0) - y(vals[i]);
    el("path", {{d: barraTopo(x, y(vals[i]), w, h, 4), fill: cor}}, svg);
    txt(svg, x + w / 2, y(vals[i]) - 6, vals[i], {{"text-anchor": "middle"}}); txt(svg, x + w / 2, H - 10, "nota " + n, {{"text-anchor": "middle"}});
    const hit = el("rect", {{x: m.l + i * bw, y: m.t, width: bw, height: H - m.t - m.b, fill: "transparent"}}, svg);
    hover(hit, `<strong>Nota ${{n}}</strong><br>${{vals[i]}} amostras (${{br(vals[i] / tot * 100, 1)}}%)`); }});
}}

// ---------- gráfico: correlações (divergente)
function graficoCorr() {{
  const box = document.getElementById("c-corr"); box.querySelector("svg")?.remove();
  const t = D.correlacoes, n = t.index.length, W = 640, lh = 26, m = {{l: 130, r: 50, t: 10, b: 26}}, H = m.t + m.b + n * lh;
  const svg = el("svg", {{viewBox: `0 0 ${{W}} ${{H}}`, role: "img", "aria-label": "Correlação de Spearman de cada atributo com a nota"}}, box);
  const x = v => m.l + (W - m.l - m.r) * (v + 0.6) / 1.2;
  [-0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6].forEach(tk => {{ el("line", {{x1: x(tk), x2: x(tk), y1: m.t, y2: H - m.b, stroke: tk === 0 ? css("--text-2") : css("--grid")}}, svg);
    txt(svg, x(tk), H - 8, br(tk, 1), {{"text-anchor": "middle"}}); }});
  [-0.15, 0.15].forEach(tk => el("line", {{x1: x(tk), x2: x(tk), y1: m.t, y2: H - m.b, stroke: css("--muted"), "stroke-dasharray": "4 4"}}, svg));
  t.index.forEach((a, i) => {{ const v = t.data[i][0], p = t.data[i][1], yy = m.t + i * lh + 5, h = lh - 10;
    const x0 = Math.min(x(0), x(v)), w = Math.abs(x(v) - x(0));
    el("rect", {{x: x0, y: yy, width: w, height: h, rx: 3, fill: v > 0 ? css("--s-blue") : css("--s-orange"), opacity: D.selecionados.includes(a) ? 1 : 0.45}}, svg);
    txt(svg, m.l - 10, yy + h - 3, nome(a), {{"text-anchor": "end"}});
    txt(svg, v > 0 ? x(v) + 6 : x(v) - 6, yy + h - 3, (v > 0 ? "+" : "") + br(v), {{"text-anchor": v > 0 ? "start" : "end"}});
    const hit = el("rect", {{x: 0, y: m.t + i * lh, width: W, height: lh, fill: "transparent"}}, svg);
    hover(hit, `<strong>${{nome(a)}}</strong><br>Spearman: ${{br(v, 3)}}<br>Pearson: ${{br(p, 3)}}<br>${{D.selecionados.includes(a) ? "selecionado" : "descartado"}}`); }});
}}

// ---------- gráfico: outliers (barras agrupadas)
function graficoOut() {{
  const box = document.getElementById("c-out"); box.querySelector("svg")?.remove();
  const t = D.outliers_por_atributo, n = t.index.length, W = 640, H = 260, m = {{l: 36, r: 10, t: 14, b: 44}};
  const svg = el("svg", {{viewBox: `0 0 ${{W}} ${{H}}`, role: "img", "aria-label": "Outliers por atributo, Z-Score e IQR"}}, box);
  const max = 100, y = v => m.t + (H - m.t - m.b) * (1 - v / max), gw = (W - m.l - m.r) / n, bw = gw * 0.32;
  [0, 25, 50, 75, 100].forEach(tk => {{ el("line", {{x1: m.l, x2: W - m.r, y1: y(tk), y2: y(tk), stroke: css("--grid")}}, svg); txt(svg, m.l - 6, y(tk) + 4, tk, {{"text-anchor": "end"}}); }});
  t.index.forEach((a, i) => {{ const gx = m.l + i * gw + gw * 0.16;
    [0, 1].forEach(j => {{ const v = t.data[i][j]; el("path", {{d: barraTopo(gx + j * (bw + 2), y(v), bw, y(0) - y(v), 4), fill: j ? css("--s-orange") : css("--s-blue")}}, svg); }});
    const nm = nome(a).split(" "); txt(svg, m.l + i * gw + gw / 2, H - 26, nm[0], {{"text-anchor": "middle"}}); if (nm[1]) txt(svg, m.l + i * gw + gw / 2, H - 12, nm.slice(1).join(" "), {{"text-anchor": "middle"}});
    const hit = el("rect", {{x: m.l + i * gw, y: m.t, width: gw, height: H - m.t - m.b, fill: "transparent"}}, svg);
    hover(hit, `<strong>${{nome(a)}}</strong><br>Z-Score: ${{t.data[i][0]}} amostras<br>IQR: ${{t.data[i][1]}} amostras`); }});
}}

// ---------- gráfico: dispersão
let eixoY = 2;
function graficoScatter() {{
  const box = document.getElementById("c-scatter"); box.querySelector("svg")?.remove();
  const W = 640, H = 410, m = {{l: 48, r: 12, t: 26, b: 40}}; const P = D.pontos;  // [amostra, alcohol, va, sulph, nota, esperada, div, inesperada, outlier]
  const svg = el("svg", {{viewBox: `0 0 ${{W}} ${{H}}`, role: "img", "aria-label": "Dispersão de teor alcoólico versus atributo selecionado"}}, box);
  const ys = P.map(p => p[eixoY]), xs = P.map(p => p[1]);
  const x0 = 8, x1 = 15, y0 = 0, y1 = eixoY === 2 ? 1.6 : 2.0;
  const X = v => m.l + (W - m.l - m.r) * (v - x0) / (x1 - x0), Y = v => m.t + (H - m.t - m.b) * (1 - (v - y0) / (y1 - y0));
  for (let v = x0; v <= x1; v++) {{ el("line", {{x1: X(v), x2: X(v), y1: m.t, y2: H - m.b, stroke: css("--grid")}}, svg); txt(svg, X(v), H - m.b + 16, v, {{"text-anchor": "middle"}}); }}
  for (let v = 0; v <= y1 + 1e-9; v += 0.4) {{ el("line", {{x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), stroke: css("--grid")}}, svg); txt(svg, m.l - 6, Y(v) + 4, br(v, 1), {{"text-anchor": "end"}}); }}
  txt(svg, (W + m.l) / 2, H - 4, "teor alcoólico (% vol.)", {{"text-anchor": "middle"}});
  txt(svg, m.l, 12, (eixoY === 2 ? "acidez volátil (g/dm³)" : "sulfatos (g/dm³)"), {{"text-anchor": "start"}});
  const ordem = [...P].sort((a, b) => a[7] - b[7]);
  ordem.forEach(p => {{ const inesp = p[7], cor = !inesp ? css("--s-gray") : p[6] > 0 ? css("--s-blue") : css("--s-orange");
    const ci = el("circle", {{cx: X(p[1]), cy: Y(p[eixoY]), r: inesp ? 5 : 2.6, fill: cor, stroke: inesp ? css("--surface") : "none", "stroke-width": 1.5, opacity: inesp ? 1 : 0.6}}, svg);
    if (inesp) hover(ci, `<strong>Amostra ${{p[0]}}</strong><br>nota real: ${{p[4]}} · esperada: ${{br(p[5], 1)}}<br>divergência: ${{p[6] > 0 ? "+" : ""}}${{br(p[6], 1)}}<br>álcool ${{br(p[1], 1)}} · acidez vol. ${{br(p[2])}} · sulfatos ${{br(p[3])}}${{p[8] ? "<br>possui outlier (IQR)" : ""}}`);
    else {{ ci.style.pointerEvents = "none"; }} }});
}}
document.querySelectorAll("[data-y]").forEach(b => b.addEventListener("click", () => {{
  eixoY = Number(b.dataset.y); document.querySelectorAll("[data-y]").forEach(o => o.setAttribute("aria-pressed", o === b)); graficoScatter(); }}));

function desenhar() {{ graficoNotas(); graficoCorr(); graficoOut(); graficoScatter(); }}
desenhar();
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", desenhar);
document.getElementById("tema").addEventListener("click", () => {{
  const raiz = document.documentElement, escuro = raiz.dataset.theme ? raiz.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  raiz.dataset.theme = escuro ? "light" : "dark"; try {{ localStorage.setItem("tema", raiz.dataset.theme); }} catch (e) {{}} desenhar(); }});
try {{ const t = localStorage.getItem("tema"); if (t) {{ document.documentElement.dataset.theme = t; desenhar(); }} }} catch (e) {{}}

// índice ativo
const links = [...document.querySelectorAll("nav.indice a[href^='#']")].filter(a => !a.classList.contains("marca"));
new IntersectionObserver(es => es.forEach(e => {{ if (e.isIntersecting) links.forEach(a => a.classList.toggle("ativo", a.getAttribute("href") === "#" + e.target.id)); }}),
  {{rootMargin: "-40% 0px -55% 0px"}}).observe && document.querySelectorAll("section").forEach(s => new IntersectionObserver(es => es.forEach(e => {{
    if (e.isIntersecting) links.forEach(a => a.classList.toggle("ativo", a.getAttribute("href") === "#" + e.target.id)); }}), {{rootMargin: "-40% 0px -55% 0px"}}).observe(s));
</script>
</body>
</html>
"""

destino = Path(__file__).resolve().parent / "index.html"
destino.write_text(HTML, encoding="utf-8")
print("Site gerado em", destino)
