"""Gera notebooks/wine_quality_mineracao.ipynb a partir de células definidas aqui."""
import sys
import nbformat as nbf

cells = []
def md(s): cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))
def code(s): cells.append(nbf.v4.new_code_cell(s.strip("\n")))

# ---------------------------------------------------------------- 0. Capa
md(r"""
# Análise de Características Físico-Químicas e Qualidade de Vinhos Tintos
**Projeto Final Individual — Mineração de Dados com apoio de LLM via API**
Fatec São José dos Campos · Desenvolvimento de Software Multiplataforma · 6º DSM
Aluno: Brenno Rosa Lyrio de Oliveira

## Pergunta principal
> **Quais características físico-químicas estão mais associadas à qualidade dos vinhos tintos e quais amostras apresentam avaliações diferentes das esperadas com base nos padrões identificados?**

## Roteiro: as 7 etapas do projeto

| Etapa | O que é feito | Conteúdos da disciplina utilizados |
|---|---|---|
| **0. Configuração** | bibliotecas, pastas e funções do projeto | — |
| **1. Escolha do dataset** | fonte pública, adequação ao escopo, privacidade | — |
| **2. Entendimento dos dados** | o que cada linha representa, atributos, tipos, distribuições | análise com Pandas (estatísticas descritivas) |
| **3. Preparação dos dados** | ausentes, duplicidades, inconsistências, seleção de atributos, outliers, transformação | qualidade dos dados · seleção de atributos · outliers (Z-Score, IQR) · transformação (log, padronização) |
| **4. Mineração / Análise** | associações com a nota, similaridade entre vinhos, nota esperada e notas inesperadas | correlação · similaridade e distância (euclidiana, k vizinhos) · filtros e agregações |
| **5. Resultado estruturado** | tabela de achados e resumo JSON | agregações com Pandas |
| **6. LLM via API** | prompt, chamada ao Groq e resposta | integração com LLM |
| **7. Conclusão do aluno** | verificação da resposta, avaliação crítica e conclusão própria | — |
| **Entregas** | checklist dos 5 itens exigidos | — |

Regra central seguida: **o Python produz todos os resultados; a LLM só interpreta o resumo gerado pelo código.** O CSV nunca é enviado à API.

Conteúdos da disciplina utilizados: qualidade dos dados (ausentes, duplicidades, inconsistências), análise com Pandas (filtros, agregações, tabelas), seleção de atributos, detecção de outliers (Z-Score e IQR), transformações (log e padronização Z-Score) e similaridade/distância (distância euclidiana).
""")

# ---------------------------------------------------------------- Etapa 0
md(r"""
# Etapa 0 — Configuração do ambiente

Importação das bibliotecas, definição das pastas do projeto e do padrão visual dos gráficos.

**Funções criadas neste notebook**

| Função | Onde é usada | O que faz |
|---|---|---|
| `salvar(fig, nome)` | todas as etapas | salva cada gráfico em `outputs/figuras/` |
| `nota_esperada(k)` | Etapa 4.2 | média das notas dos *k* vinhos mais próximos de cada amostra |
| `comparar_com_vizinhos(i)` | Etapa 4.8 e 5 | compara uma amostra com seus vizinhos e com o perfil das faixas |
| `r(x, n)` | Etapa 5 | arredonda valores para o resumo |
| `casos_exemplo(tab)` | Etapa 5 | seleciona casos robustos de notas inesperadas para enviar à LLM |
| `numeros(texto)` | Etapa 7.1 | extrai os números citados pela LLM para conferir com o resumo |
| `tabela(d)` | Anexo | converte tabelas para o arquivo de dados do site |
""")
code(r"""
import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.spatial.distance import cdist

pd.set_option("display.max_columns", 30)
pd.set_option("display.width", 200)

# Pastas do projeto (o notebook fica em notebooks/)
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
DATA = ROOT / "data" / "winequality-red.csv"
OUT = ROOT / "outputs"
FIG = OUT / "figuras"
FIG.mkdir(parents=True, exist_ok=True)

# Paleta (cores categóricas em ordem fixa + cinza neutro para contexto)
AZUL, LARANJA, VERDE_AGUA, CINZA = "#2a78d6", "#eb6834", "#1baf7a", "#b4b2a9"
CORES_FAIXA = {"baixa": LARANJA, "media": CINZA, "alta": AZUL}
plt.rcParams.update({
    "figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e5e0", "grid.linewidth": 0.8,
    "axes.axisbelow": True, "font.size": 10,
})

def salvar(fig, nome):
    fig.savefig(FIG / f"{nome}.png", bbox_inches="tight", dpi=130)
""")

# ---------------------------------------------------------------- Etapas 1-2
md(r"""
# Etapa 1 — Escolha do dataset

**Dataset:** Red Wine Quality — Cortez et al. (2009).
- Fonte original: UCI Machine Learning Repository, DOI [10.24432/C56S3T](https://doi.org/10.24432/C56S3T)
- Kaggle: <https://www.kaggle.com/datasets/uciml/red-wine-quality-cortez-et-al-2009>
- Arquivo: `data/winequality-red.csv`, baixado do UCI. Tem o mesmo conteúdo do Kaggle; muda só o separador (`;` no UCI, `,` no Kaggle).

**Por que é adequado ao projeto?** Atende às recomendações do professor:

| Critério do professor | Este dataset |
|---|---|
| arquivo CSV / tabela simples | 1 arquivo CSV, só colunas numéricas |
| algumas centenas a poucos milhares de linhas | 1.599 linhas |
| cerca de 5 a 20 atributos úteis | 11 atributos + a nota |
| atributos compreensíveis | medidas químicas com significado conhecido |
| sem informações pessoais | nenhum dado de pessoas |
| permite uma pergunta clara | relação entre medidas e nota de qualidade |
""")
code(r"""
df_original = pd.read_csv(DATA, sep=";")
ATRIBUTOS = [c for c in df_original.columns if c != "quality"]
print("Arquivo carregado:", DATA.name)
print("Dimensões (linhas, colunas):", df_original.shape)
""")

md(r"""
# Etapa 2 — Entendimento dos dados

## 2.1 O que cada linha representa?
Cada linha é **uma amostra de vinho tinto português** (variante "Vinho Verde") com 11 medições físico-químicas de laboratório e a nota sensorial (`quality`). A nota é a mediana de pelo menos 3 avaliações de especialistas, em escala de 0 a 10.

| Atributo | Significado | Unidade |
|---|---|---|
| fixed acidity | acidez fixa (ácido tartárico) | g/dm³ |
| volatile acidity | acidez volátil (ácido acético; em excesso lembra vinagre) | g/dm³ |
| citric acid | ácido cítrico | g/dm³ |
| residual sugar | açúcar residual | g/dm³ |
| chlorides | cloretos (sal) | g/dm³ |
| free sulfur dioxide | dióxido de enxofre livre | mg/dm³ |
| total sulfur dioxide | dióxido de enxofre total | mg/dm³ |
| density | densidade | g/cm³ |
| pH | pH | — |
| sulphates | sulfatos (sulfato de potássio) | g/dm³ |
| alcohol | teor alcoólico | % vol. |
| **quality** | **nota de qualidade (variável de referência)** | 0–10 |

**Pergunta:** quais atributos se associam à `quality` e quais vinhos têm nota diferente da de vinhos com medições parecidas?
""")
md("## 2.2 Tipos e primeiras linhas")
code(r"""
print("Tipos de dados:")
print(df_original.dtypes.value_counts().to_string())
df_original.head()
""")
md(r"""
## 2.3 Distribuição das notas de qualidade
""")
code(r"""
dist_orig = df_original["quality"].value_counts().sort_index()
display(pd.DataFrame({"amostras": dist_orig, "%": (dist_orig / len(df_original) * 100).round(1)}))

fig, ax = plt.subplots(figsize=(6.5, 3.2))
cores = [LARANJA if q <= 4 else (AZUL if q >= 7 else CINZA) for q in dist_orig.index]
ax.bar(dist_orig.index, dist_orig.values, color=cores, width=0.7)
for x, y in zip(dist_orig.index, dist_orig.values):
    ax.text(x, y + 8, str(y), ha="center", fontsize=9, color="#52514e")
ax.set_xlabel("nota de qualidade"); ax.set_ylabel("amostras")
ax.set_title("Distribuição das notas (laranja = 3–4, cinza = 5–6, azul = 7–8)", fontsize=10, loc="left")
ax.grid(axis="x", visible=False)
salvar(fig, "01_distribuicao_notas"); plt.show()
""")
md(r"""
**Leitura:** a distribuição é muito desbalanceada: a maioria das amostras tem nota 5 ou 6, e há poucos vinhos nos extremos. Isso tem duas consequências, que serão retomadas depois:
- qualquer método que "estime" a nota a partir de vinhos parecidos tenderá a puxar as estimativas para 5–6;
- os grupos de notas extremas são pequenos, então diferenças entre eles devem ser lidas com cautela.
""")

# ---------------------------------------------------------------- Etapa 2.4
md("## 2.4 Distribuição dos atributos físico-químicos")
code(r"""
desc = df_original[ATRIBUTOS].describe().T
desc["assimetria"] = df_original[ATRIBUTOS].skew()
desc.round(3)
""")
code(r"""
fig, axes = plt.subplots(3, 4, figsize=(12, 7.5))
for ax, col in zip(axes.flat, ATRIBUTOS):
    ax.hist(df_original[col], bins=30, color=AZUL, edgecolor="white", linewidth=0.5)
    ax.set_title(f"{col}  (assim. {df_original[col].skew():.2f})", fontsize=9, loc="left")
    ax.grid(axis="x", visible=False)
axes.flat[-1].axis("off")
fig.suptitle("Histogramas dos atributos", x=0.01, ha="left", fontsize=11)
fig.tight_layout()
salvar(fig, "02_histogramas"); plt.show()
""")
md(r"""
**Leitura:** atributos como `chlorides`, `residual sugar`, `sulphates` e os dióxidos de enxofre têm **forte assimetria à direita** (cauda longa de valores altos). Isso orienta duas decisões:
1. usar **correlação de Spearman** (baseada em postos), menos sensível a caudas longas e valores extremos do que a de Pearson;
2. aplicar **transformação logarítmica** nesses atributos antes de calcular distâncias (Etapa 3.6).

As escalas também são muito diferentes (densidade ≈ 1; SO₂ total chega a centenas), o que exige **padronização** antes de medir distâncias.
""")
md(r"""
## 2.5 Respostas às 4 perguntas "Antes de começar" (orientação do professor)

| Pergunta | Resposta |
|---|---|
| **1. O que cada linha representa?** | Uma amostra de vinho tinto, com 11 medições de laboratório e uma nota sensorial (0–10). |
| **2. Quais atributos são úteis?** | Os que se associam à nota. A seleção é feita na Etapa 3.3 pela correlação de Spearman, e 7 dos 11 atributos são mantidos. |
| **3. Qual pergunta quero investigar?** | Quais atributos se associam à qualidade e quais vinhos têm nota diferente da esperada para o seu perfil. |
| **4. Que técnica estudada ajuda a responder?** | Correlação com análise em Pandas, para a 1ª parte. Similaridade e distância euclidiana (vinhos mais parecidos), para a 2ª parte. Outliers (Z-Score, IQR, Isolation Forest), para separar "medição incomum" de "nota inesperada". Padronização, para a distância ser justa entre atributos. |
""")

# ---------------------------------------------------------------- Etapa 3.1
md(r"""
# Etapa 3 — Preparação dos dados

## 3.1 Qualidade dos dados: ausentes, duplicidades e inconsistências

Mesmo uma base "limpa" precisa ser verificada. Checamos: **valores ausentes**, **duplicidades** e **inconsistências** (valores fisicamente impossíveis ou contraditórios).
""")
code(r"""
ausentes = df_original.isna().sum()
print("Valores ausentes por coluna (total):", int(ausentes.sum()))

n_dup = int(df_original.duplicated().sum())
print("Linhas totalmente duplicadas:", n_dup)

# As duplicatas têm sempre a mesma nota? (perfil igual com nota diferente seria um conflito)
conflitos = int((df_original.groupby(ATRIBUTOS)["quality"].nunique() > 1).sum())
print("Perfis físico-químicos idênticos com notas diferentes:", conflitos)

# Inconsistências: valores negativos, pH fora de 0-14, SO2 livre maior que o SO2 total
inconsist = {
    "valores negativos": int((df_original[ATRIBUTOS] < 0).sum().sum()),
    "pH fora de [0, 14]": int((~df_original["pH"].between(0, 14)).sum()),
    "SO2 livre > SO2 total": int((df_original["free sulfur dioxide"] > df_original["total sulfur dioxide"]).sum()),
    "nota fora de [0, 10]": int((~df_original["quality"].between(0, 10)).sum()),
}
pd.Series(inconsist, name="ocorrências").to_frame()
""")
md(r"""
**Decisão — remover as linhas duplicadas.**
Não há ausentes nem inconsistências, mas existem linhas repetidas (mesmos 11 atributos e mesma nota). Elas são removidas porque:
1. não acrescentam informação nova e dão peso dobrado a alguns perfis nas estatísticas e correlações;
2. **prejudicariam diretamente a etapa de similaridade**: uma cópia seria sempre a vizinha mais próxima da outra (distância 0), e a "nota esperada" de um vinho seria calculada a partir dele mesmo.

Como nenhuma duplicata tem notas conflitantes, a remoção não descarta nenhuma divergência real de avaliação.
""")
code(r"""
df = df_original.drop_duplicates().reset_index(drop=True)
df.index.name = "amostra"
print(f"Registros antes: {len(df_original)} | removidos: {n_dup} | analisados: {len(df)}")
""")

# ---------------------------------------------------------------- Etapa 3.2
md(r"""
## 3.2 Base preparada e faixas de qualidade

Para comparar grupos, as notas foram agrupadas em três faixas: **baixa (3–4)**, **média (5–6)** e **alta (7–8)**. As faixas seguem a escala original e isolam os extremos, que são justamente os casos mais raros e interessantes para a pergunta. As contagens abaixo já são da base sem duplicatas.
""")
code(r"""
df["faixa"] = pd.cut(df["quality"], bins=[0, 4, 6, 10], labels=["baixa", "media", "alta"])

dist_nota = df["quality"].value_counts().sort_index()
display(pd.DataFrame({"amostras": dist_nota, "%": (dist_nota / len(df) * 100).round(1)}))
dist_faixa = df["faixa"].value_counts().reindex(["baixa", "media", "alta"])
display(pd.DataFrame({"amostras": dist_faixa, "%": (dist_faixa / len(df) * 100).round(1)}))
""")

# ---------------------------------------------------------------- Etapa 3.3
md(r"""
## 3.3 Seleção de atributos pela correlação com a nota

A nota é uma variável **ordinal** (3, 4, …, 8) e vários atributos são assimétricos. Por isso a medida principal é a **correlação de Spearman**; a de Pearson é mostrada apenas para comparação.
Correlação indica **associação**, não **causa**.
""")
code(r"""
corr = pd.DataFrame({
    "spearman": df[ATRIBUTOS].corrwith(df["quality"], method="spearman"),
    "pearson": df[ATRIBUTOS].corrwith(df["quality"], method="pearson"),
})
corr["|spearman|"] = corr["spearman"].abs()
corr = corr.sort_values("|spearman|", ascending=False)
corr.round(3)
""")
md(r"""
### Critério de seleção

Para comparar perfis de vinhos (Etapa 4), só faz sentido usar atributos que **têm relação com a nota**. Incluir atributos sem associação (ex.: açúcar residual) faria a distância considerar "parecidos" ou "diferentes" vinhos por características que não se relacionam com a avaliação, adicionando ruído.

**Critério:** manter atributos com |Spearman| ≥ 0,15 (associação ao menos fraca). É um limiar simples, explícito e reprodutível.
""")
code(r"""
LIMIAR = 0.15
SELECIONADOS = corr.index[corr["|spearman|"] >= LIMIAR].tolist()
DESCARTADOS = [c for c in ATRIBUTOS if c not in SELECIONADOS]
print("Selecionados:", SELECIONADOS)
print("Descartados :", DESCARTADOS)
print("\nCorrelação de Spearman entre os atributos selecionados (redundância):")
df[SELECIONADOS].corr(method="spearman").round(2)
""")
md(r"""
**Redundância:** nenhum par de atributos selecionados é quase idêntico (|ρ| bem abaixo de 0,8), então todos foram mantidos. As maiores relações entre eles (acidez volátil × ácido cítrico; densidade × álcool) são esperadas quimicamente — o álcool é menos denso que a água — e devem ser lembradas na interpretação: parte da associação da densidade com a nota provavelmente reflete o teor alcoólico.
""")

# ---------------------------------------------------------------- Etapa 3.4 (engenharia)
md(r"""
## 3.4 Engenharia de atributos

Engenharia de atributos é **criar novas representações úteis a partir dos atributos existentes**. Criamos quatro candidatos com significado químico e medimos se eles se associam à nota melhor do que os atributos originais:

| Atributo criado | Fórmula | Ideia |
|---|---|---|
| `acidez_total` | acidez fixa + acidez volátil + ácido cítrico | acidez geral do vinho |
| `prop_so2_livre` | SO₂ livre ÷ SO₂ total | fração do conservante que está "ativa" |
| `so2_ligado` | SO₂ total − SO₂ livre | parte do SO₂ ligada a outros compostos |
| `alcool_por_densidade` | teor alcoólico ÷ densidade | combinação de álcool e densidade |
""")
code(r"""
ENG = pd.DataFrame(index=df.index)
ENG["acidez_total"] = df["fixed acidity"] + df["volatile acidity"] + df["citric acid"]
ENG["prop_so2_livre"] = df["free sulfur dioxide"] / df["total sulfur dioxide"]
ENG["so2_ligado"] = df["total sulfur dioxide"] - df["free sulfur dioxide"]
ENG["alcool_por_densidade"] = df["alcohol"] / df["density"]

origem = {"acidez_total": ["fixed acidity", "volatile acidity", "citric acid"],
          "prop_so2_livre": ["free sulfur dioxide", "total sulfur dioxide"],
          "so2_ligado": ["total sulfur dioxide", "free sulfur dioxide"],
          "alcool_por_densidade": ["alcohol", "density"]}
tab_eng = pd.DataFrame({
    "spearman com a nota": ENG.corrwith(df["quality"], method="spearman"),
    "maior |spearman| entre seus atributos de origem": [corr.loc[origem[c], "|spearman|"].max() for c in ENG.columns],
    "|spearman| com o atributo de origem mais parecido": [
        max(abs(ENG[c].corr(df[o], method="spearman")) for o in origem[c]) for c in ENG.columns],
})
tab_eng.round(3)
""")
md(r"""
**Leitura e decisão:**
- `prop_so2_livre` (ρ ≈ +0,22) e `so2_ligado` (ρ ≈ −0,23) se associam à nota **mais** do que o SO₂ livre isolado (ρ ≈ −0,06). A forma como o enxofre está distribuído parece mais relacionada à qualidade do que a quantidade de SO₂ livre. Esse é um **achado da engenharia de atributos**.
- `alcool_por_densidade` tem associação alta, mas é praticamente uma cópia do teor alcoólico (ρ ≈ 1,00 com a origem). `so2_ligado` também é quase uma cópia do SO₂ total (ρ ≈ 0,94). Nenhum dos dois acrescenta informação nova.
- `acidez_total` tem associação fraca (ρ ≈ 0,09), abaixo do limiar de 0,15.
- `prop_so2_livre` é o único que **traz informação nova** (ρ ≈ 0,36 com o atributo de origem mais parecido).

**Decisão:** os atributos criados **não entram no cálculo de distância** da Etapa 4.
- `alcool_por_densidade` e `so2_ligado` contariam a mesma informação duas vezes, dando peso extra ao álcool e ao enxofre.
- `prop_so2_livre` ficou de fora por escolha de simplicidade: a distância usa só medidas originais de laboratório, mais fáceis de interpretar e de explicar. Incluí-la é uma **possível melhoria**, registrada nas limitações (Etapa 7.4).
- Os quatro ficam registrados como achado complementar da análise de associação.

Outros atributos criados pelo próprio processo e usados nas próximas etapas:
- `faixa`: discretização da nota (Etapa 3.2);
- `outlier_z`, `outlier_iqr` e `outlier_iforest`: marcações de medição atípica (Etapas 3.5 e 3.7);
- `nota_esperada` e `divergencia`: resultado da similaridade (Etapa 4.2).
""")

# ---------------------------------------------------------------- Etapa 3.5
md(r"""
## 3.5 Detecção de outliers físico-químicos (Z-Score × IQR)

Aqui buscamos amostras com **medições incomuns** — isso é diferente de **avaliação inesperada** (Etapa 4). Aplicamos dois métodos estudados nos atributos selecionados, na escala original:
- **Z-Score:** |z| > 3, com z = (x − média) / desvio padrão. Pressupõe distribuição aproximadamente simétrica.
- **IQR:** valor abaixo de Q1 − 1,5·IQR ou acima de Q3 + 1,5·IQR. Usa quartis, por isso é mais robusto a assimetria.
""")
code(r"""
X = df[SELECIONADOS]
z = (X - X.mean()) / X.std(ddof=0)
out_z = z.abs() > 3

q1, q3 = X.quantile(0.25), X.quantile(0.75)
iqr = q3 - q1
out_iqr = (X < q1 - 1.5 * iqr) | (X > q3 + 1.5 * iqr)

tab_out = pd.DataFrame({"Z-Score (|z|>3)": out_z.sum(), "IQR (1,5·IQR)": out_iqr.sum()})
display(tab_out)

df["outlier_z"] = out_z.any(axis=1)
df["outlier_iqr"] = out_iqr.any(axis=1)
df["n_atributos_atipicos"] = out_iqr.sum(axis=1)
ambos = int((df["outlier_z"] & df["outlier_iqr"]).sum())
print(f"Amostras com ao menos um valor atípico -> Z-Score: {df['outlier_z'].sum()} | IQR: {df['outlier_iqr'].sum()} | ambos: {ambos}")
""")
code(r"""
display(pd.crosstab(df["faixa"], df["outlier_iqr"], normalize="index").mul(100).round(1)
        .rename(columns={False: "% sem outlier", True: "% com outlier (IQR)"}))
""")
md(r"""
**Leitura e decisão:**
- O IQR marca bem mais amostras que o Z-Score. Isso é esperado: em atributos assimétricos (cloretos, sulfatos, SO₂ total) a cauda longa infla o desvio padrão, e o Z-Score passa a exigir valores muito extremos. Todas as amostras marcadas pelo Z-Score também foram marcadas pelo IQR.
- **Os outliers não serão removidos.** São medições plausíveis de laboratório, não erros de digitação, e removê-los poderia apagar justamente os vinhos incomuns que a pergunta quer investigar. Eles ficam **marcados** para serem cruzados com as avaliações inesperadas.
""")

# ---------------------------------------------------------------- Etapa 3.6
md(r"""
## 3.6 Transformação: logaritmo + padronização (Z-Score)

A distância euclidiana soma diferenças entre atributos. Sem tratamento:
- `total sulfur dioxide` (dezenas a centenas) dominaria a distância, e `density` (variações na 3ª casa decimal) seria ignorada → **padronização**;
- em atributos com cauda longa, poucos valores extremos ficariam "muito longe" de todos → **log** antes de padronizar, para aproximar as distribuições de uma forma simétrica.

O log é aplicado somente aos selecionados com assimetria > 1. Todos esses valores são positivos, então `log(x)` é válido.

**Por que padronização (Z-Score) e não normalização Min-Max?** As duas colocam os atributos em escala comparável. A Min-Max (0 a 1) usa o **mínimo e o máximo**, então um único valor extremo define a escala inteira. Por exemplo, o maior valor de cloretos (0,611) é quase 8 vezes a mediana (0,079), e com Min-Max quase todos os vinhos ficariam espremidos perto de 0 nesse atributo. A padronização usa média e desvio padrão de todos os valores e, depois do log, é bem menos afetada por esses extremos. A célula seguinte compara as duas na prática.
""")
code(r"""
ASSIMETRICOS = [c for c in SELECIONADOS if abs(df[c].skew()) > 1]
print("Recebem log:", ASSIMETRICOS)

T = df[SELECIONADOS].copy()
for c in ASSIMETRICOS:
    T[c] = np.log(T[c])
Z = (T - T.mean()) / T.std(ddof=0)

pd.DataFrame({
    "assimetria original": df[SELECIONADOS].skew(),
    "assimetria após transformação": Z.skew(),
    "média após": Z.mean(),
    "desvio após": Z.std(ddof=0),
}).round(2)
""")
code(r"""
# Comparação: onde fica a MEDIANA de cada atributo depois de cada transformação?
# Na Min-Max, uma mediana muito perto de 0 indica que um valor extremo "esticou" a escala.
minmax = (df[SELECIONADOS] - df[SELECIONADOS].min()) / (df[SELECIONADOS].max() - df[SELECIONADOS].min())
pd.DataFrame({
    "mediana após Min-Max (0 a 1)": minmax.median(),
    "mediana após log + Z-Score": Z.median(),
    "amplitude após log + Z-Score (máx - mín)": Z.max() - Z.min(),
}).round(3)
""")
md(r"""
Na Min-Max, a mediana de cloretos (0,11), SO₂ total (0,11) e sulfatos (0,17) fica muito perto de 0: metade dos vinhos se espreme no primeiro décimo da escala, porque poucos valores extremos definem o máximo. Com log + Z-Score, a mediana de todos os atributos fica perto de 0 (o centro), e cada diferença é medida em "desvios padrão", uma unidade comum. Os cloretos ainda têm a maior amplitude, por causa de alguns valores muito altos, mas o efeito é bem menor do que sem transformação.

## 3.7 Outliers multivariados: Isolation Forest

O Z-Score e o IQR olham **um atributo por vez**. O **Isolation Forest** olha **todos os atributos juntos** e marca vinhos cuja **combinação** de medidas é rara, mesmo que nenhum valor isolado seja extremo. Ele usa o espaço padronizado acima.

Parâmetros:
- `contamination = 0.05`: pedimos ao modelo que sinalize cerca de 5% das amostras como candidatas. É uma proporção próxima à obtida pelos métodos univariados (77 pelo Z-Score ≈ 5,7%) e é uma escolha do analista, assim como os limites de 3 desvios e de 1,5·IQR;
- `random_state = 42`: garante o mesmo resultado a cada execução.

Como nas atividades da disciplina, o modelo **sinaliza candidatos**; ele **não decide remover** nada.
""")
code(r"""
from sklearn.ensemble import IsolationForest

iforest = IsolationForest(n_estimators=200, contamination=0.05, random_state=42)
df["outlier_iforest"] = iforest.fit_predict(Z) == -1

comp = pd.DataFrame({
    "amostras sinalizadas": [int(df["outlier_z"].sum()), int(df["outlier_iqr"].sum()), int(df["outlier_iforest"].sum())],
    "também sinalizadas pelo IQR": [int((df["outlier_z"] & df["outlier_iqr"]).sum()), int(df["outlier_iqr"].sum()),
                                    int((df["outlier_iforest"] & df["outlier_iqr"]).sum())],
}, index=["Z-Score (|z|>3, por atributo)", "IQR (1,5·IQR, por atributo)", "Isolation Forest (multivariado)"])
display(comp)
so_iforest = df["outlier_iforest"] & ~df["outlier_iqr"]
print(f"Sinalizados SOMENTE pelo Isolation Forest (combinação rara sem valor extremo isolado): {int(so_iforest.sum())}")
""")
md(r"""
**Leitura:** a maior parte dos vinhos sinalizados pelo Isolation Forest também tem algum valor extremo no IQR. Os métodos concordam no essencial. Os que só ele encontra são vinhos com **combinações** pouco comuns de medidas. Como na decisão da Etapa 3.5, nenhum outlier é removido: as três marcações são usadas na Etapa 4.7 para comparar "medição incomum" com "nota inesperada".
""")

# ---------------------------------------------------------------- Etapa 4
md(r"""
# Etapa 4 — Mineração / Análise

Duas análises respondem às duas partes da pergunta:
- **4.1 Associações:** quais atributos acompanham a nota?
- **4.2 a 4.8 Similaridade e distância:** cada vinho é comparado com os mais parecidos com ele, para encontrar notas diferentes das esperadas.

## 4.1 Associação entre atributos e qualidade
""")
code(r"""
fig, ax = plt.subplots(figsize=(7, 4))
s = corr["spearman"].iloc[::-1]
ax.barh(s.index, s.values, color=[AZUL if v > 0 else LARANJA for v in s.values], height=0.6)
ax.axvline(0, color="#52514e", linewidth=0.8)
for lim in (-0.15, 0.15):
    ax.axvline(lim, color=CINZA, linestyle="--", linewidth=0.8)
for y, v in enumerate(s.values):
    ax.text(v + (0.01 if v >= 0 else -0.01), y, f"{v:+.2f}", va="center",
            ha="left" if v >= 0 else "right", fontsize=8, color="#52514e")
ax.set_xlabel("correlação de Spearman com a nota")
ax.set_title("Associação com a qualidade (azul = positiva, laranja = negativa; tracejado = |0,15|)", fontsize=9.5, loc="left")
ax.grid(axis="y", visible=False); ax.set_xlim(-0.6, 0.6)
salvar(fig, "03_correlacoes_spearman"); plt.show()
""")
md("Comparando o perfil típico (mediana) de cada faixa de qualidade:")
code(r"""
medianas_faixa = df.groupby("faixa", observed=True)[ATRIBUTOS].median().T
medianas_faixa["variação alta vs baixa (%)"] = ((medianas_faixa["alta"] / medianas_faixa["baixa"] - 1) * 100).round(1)
medianas_faixa.round(3)
""")
code(r"""
top3 = corr.index[:3].tolist()
fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
for ax, col in zip(axes, top3):
    grupos = [df.loc[df["quality"] == q, col] for q in sorted(df["quality"].unique())]
    bp = ax.boxplot(grupos, tick_labels=sorted(df["quality"].unique()), patch_artist=True,
                    medianprops=dict(color="#0b0b0b"), flierprops=dict(markersize=3, markeredgecolor=CINZA))
    for patch, q in zip(bp["boxes"], sorted(df["quality"].unique())):
        patch.set_facecolor(AZUL if q >= 7 else (LARANJA if q <= 4 else CINZA)); patch.set_alpha(0.8)
    ax.set_title(col, fontsize=10, loc="left"); ax.set_xlabel("nota")
    ax.grid(axis="x", visible=False)
fig.suptitle("Atributos mais associados à nota, por nota de qualidade", x=0.01, ha="left", fontsize=11)
fig.tight_layout()
salvar(fig, "04_boxplots_top3"); plt.show()
""")
md(r"""
**Leitura dos resultados:**
- `alcohol` é o atributo com maior associação (positiva): vinhos com notas mais altas tendem a ter teor alcoólico maior.
- `volatile acidity` tem associação negativa: notas mais altas aparecem com acidez volátil menor.
- `sulphates` tem associação positiva. A diferença entre Spearman e Pearson nesse atributo é a maior da tabela — sinal de que a relação não é linear e/ou sofre influência de valores extremos (justificando o uso de Spearman).
- `citric acid`, `chlorides`, `total sulfur dioxide` e `density` têm associação fraca, mas não desprezível.
- `residual sugar`, `pH`, `free sulfur dioxide` e `fixed acidity` praticamente não se associam à nota.

Os boxplots mostram também que **há grande sobreposição entre as notas**: nenhum atributo sozinho separa bons e maus vinhos. Isso já antecipa que existirão vinhos com nota "fora do padrão".
""")
md(r"""
## 4.2 Similaridade e distância: nota esperada e notas inesperadas

### Critério adotado
Uma nota é "inesperada" quando **difere bastante das notas de vinhos com perfil físico-químico parecido**:
1. calcular a **distância euclidiana** entre todos os pares de vinhos, no espaço padronizado da Etapa 3.6;
2. para cada vinho, encontrar os **k = 10 vizinhos mais próximos** (excluindo ele mesmo);
3. **nota esperada** = média das notas desses vizinhos;
4. **divergência** = nota real − nota esperada (positiva = nota acima do esperado; negativa = abaixo);
5. marcar como **avaliação inesperada** quando |divergência| ≥ 1,5 ponto.

Por que isso responde à pergunta: compara cada vinho diretamente com os que mais se parecem com ele, sem precisar de um modelo complexo. Usa apenas o conteúdo de similaridade e distância da disciplina.

Por que k = 10: é pequeno o bastante para refletir a vizinhança local e grande o bastante para que a média não dependa de um único vizinho. A Etapa 4.4 testa k = 5 e k = 15 para verificar se a escolha muda as conclusões.
""")
code(r"""
D = cdist(Z.values, Z.values, metric="euclidean")
np.fill_diagonal(D, np.inf)          # um vinho não é vizinho de si mesmo
ORDEM = np.argsort(D, axis=1)
notas = df["quality"].to_numpy()

def nota_esperada(k):
    vizinhos = ORDEM[:, :k]
    return notas[vizinhos].mean(axis=1)

K = 10
LIMIAR_DIV = 1.5
df["nota_esperada"] = nota_esperada(K)
df["divergencia"] = df["quality"] - df["nota_esperada"]
df["dist_media_vizinhos"] = np.sort(D, axis=1)[:, :K].mean(axis=1)
df["inesperada"] = df["divergencia"].abs() >= LIMIAR_DIV

i_min = np.unravel_index(np.argmin(D), D.shape)
print(f"Par de vinhos mais semelhante: amostras {i_min[0]} e {i_min[1]} (distância {D[i_min]:.3f}; "
      f"notas {df.loc[i_min[0], 'quality']} e {df.loc[i_min[1], 'quality']}) - iguais nos 7 atributos selecionados, diferem só nos descartados")
print(f"Par mais distante: distância {D[np.isfinite(D)].max():.2f}")
print(f"Desvio padrão da divergência: {df['divergencia'].std():.3f}  ->  limiar de 1,5 equivale a ~{LIMIAR_DIV / df['divergencia'].std():.1f} desvios")
print(f"Avaliações inesperadas: {df['inesperada'].sum()} "
      f"({(df['divergencia'] >= LIMIAR_DIV).sum()} acima do esperado, {(df['divergencia'] <= -LIMIAR_DIV).sum()} abaixo)")
""")
md(r"""
### Conferindo a distância euclidiana passo a passo
A função `cdist` calcula milhões de distâncias de uma vez. Para mostrar que ela faz exatamente o que foi estudado, calculamos **à mão** a distância entre o vinho 383 e o seu vizinho mais próximo: diferença em cada atributo, ao quadrado, soma, raiz. Depois comparamos com o valor da matriz.
""")
code(r"""
a, b = 383, ORDEM[383, 0]
passo = pd.DataFrame({"vinho 383 (padronizado)": Z.loc[a], f"vinho {b} (padronizado)": Z.loc[b]})
passo["diferença"] = passo.iloc[:, 0] - passo.iloc[:, 1]
passo["diferença²"] = passo["diferença"] ** 2
display(passo.round(4))
d_manual = passo["diferença²"].sum() ** 0.5
print(f"Soma dos quadrados = {passo['diferença²'].sum():.4f}  ->  raiz = {d_manual:.4f}")
print(f"Distância na matriz (cdist) = {D[a, b]:.4f}  ->  iguais? {np.isclose(d_manual, D[a, b])}")
""")
md(r"""
### Matriz de distâncias de uma amostra de 5 vinhos
Recorte da matriz completa. A diagonal é sempre 0 (um vinho comparado com ele mesmo) e a matriz é simétrica: d(A, B) = d(B, A). Na análise, a diagonal foi trocada por "infinito" só para que um vinho não seja escolhido como vizinho de si mesmo.
""")
code(r"""
ids = [383, b, 718, 6, 1088]
matriz5 = pd.DataFrame(cdist(Z.loc[ids].values, Z.loc[ids].values), index=ids, columns=ids)
display(matriz5.round(3))
print("Diagonal só com zeros?", bool(np.allclose(np.diag(matriz5), 0)), "| Simétrica?", bool(np.allclose(matriz5, matriz5.T)))
""")
md(r"""
## 4.3 Os vizinhos realmente carregam informação sobre a nota?
Antes de usar a "nota esperada", verificamos se ela é melhor do que um palpite ingênuo (atribuir a todos a nota média geral). Medida: **erro absoluto médio (MAE)**.
""")
code(r"""
mae_vizinhos = (df["quality"] - df["nota_esperada"]).abs().mean()
mae_ingenuo = (df["quality"] - df["quality"].mean()).abs().mean()
print(f"MAE usando vizinhos (k={K}): {mae_vizinhos:.3f}")
print(f"MAE usando a média geral  : {mae_ingenuo:.3f}")
print(f"Redução do erro: {(1 - mae_vizinhos / mae_ingenuo) * 100:.1f}%")
""")
md(r"""
A nota dos vizinhos erra bem menos que a média geral. Portanto, **vinhos parecidos tendem a ter notas parecidas**, e faz sentido usar a vizinhança como referência do "esperado".
Mesmo assim, o erro não é zero. As medições físico-químicas explicam só parte da avaliação sensorial, que também depende de aroma, sabor e de fatores que o dataset não mede.

## 4.4 Sensibilidade à escolha de k
""")
code(r"""
sens = {}
marcados = {}
for k in (5, 10, 15):
    div_k = notas - nota_esperada(k)
    marcados[k] = set(np.where(np.abs(div_k) >= LIMIAR_DIV)[0])
    sens[k] = {"MAE": np.abs(div_k).mean(), "inesperadas": len(marcados[k])}
tab_sens = pd.DataFrame(sens).T
display(tab_sens.round(3))

ESTAVEIS = marcados[5] & marcados[10] & marcados[15]
df["estavel"] = df.index.isin(ESTAVEIS)
print(f"Amostras marcadas como inesperadas nos três valores de k (casos robustos): {len(ESTAVEIS)}")
""")
md(r"""
O número de casos varia pouco entre k = 5, 10 e 15, e um núcleo de amostras aparece em todos. Esses **casos robustos** são os mais confiáveis para interpretação, porque não dependem de um valor específico de k.

## 4.5 Quem são os vinhos com nota inesperada?
""")
code(r"""
display(pd.crosstab(df["quality"], df["inesperada"], margins=True)
        .rename(columns={False: "dentro do esperado", True: "inesperada", "All": "total"}))
""")
md(r"""
**Ponto crítico de metodologia:** os casos inesperados se concentram nas **notas extremas** (3, 4, 7 e 8), e nenhum vinho de nota 6 é marcado. Isso não significa necessariamente que os vinhos extremos são "anômalos". É, em parte, um **efeito do próprio método somado ao desbalanceamento**: como a maioria dos vizinhos de qualquer vinho tem nota 5 ou 6, a média dos vizinhos fica perto de 5,5. Um vinho nota 8 só tem vizinhos nota 8 se o seu perfil for muito distinto.

A leitura correta é: **vinhos de nota extrema cujos perfis físico-químicos se parecem com os de vinhos medianos**. É exatamente o fenômeno que a pergunta busca, mas o resultado não deve ser lido como "erro de avaliação".
""")
code(r"""
COLS_CASO = SELECIONADOS + ["quality", "nota_esperada", "divergencia", "estavel", "outlier_iqr"]
acima = df[df["divergencia"] >= LIMIAR_DIV].sort_values("divergencia", ascending=False)
abaixo = df[df["divergencia"] <= -LIMIAR_DIV].sort_values("divergencia")
print("Notas ACIMA do esperado (top 10):")
display(acima[COLS_CASO].head(10).round(2))
print("Notas ABAIXO do esperado (top 10):")
display(abaixo[COLS_CASO].head(10).round(2))
""")
md(r"""
## 4.6 Perfil dos casos inesperados × perfil típico da sua faixa
Os vinhos com nota **acima** do esperado se parecem mais com os bons vinhos ou com os medianos? E os vinhos com nota **abaixo**? Para responder, comparamos as medianas de cada grupo:
""")
code(r"""
grupos = {
    "faixa alta (todos)": df[df["faixa"] == "alta"],
    "alta e ACIMA do esperado": acima[acima["faixa"] == "alta"],
    "faixa média (todos)": df[df["faixa"] == "media"],
    "baixa e ABAIXO do esperado": abaixo[abaixo["faixa"] == "baixa"],
    "faixa baixa (todos)": df[df["faixa"] == "baixa"],
}
perfil_grupos = pd.DataFrame({nome: g[SELECIONADOS].median() for nome, g in grupos.items()})
perfil_grupos.loc["n amostras"] = [len(g) for g in grupos.values()]
perfil_grupos.round(3)
""")
md(r"""
**Leitura:**
- Os vinhos de **faixa alta com nota acima do esperado** têm mediana de álcool 10,5 (faixa alta: 11,6; média: 10,0), acidez volátil 0,55 (alta: 0,37; média: 0,535) e ácido cítrico 0,16 (alta: 0,40; média: 0,24). Nos três atributos mais associados à nota, o perfil deles fica **mais perto do perfil médio do que do perfil típico dos bons vinhos**. Por isso a vizinhança esperava uma nota menor.
- Os vinhos de **faixa baixa com nota abaixo do esperado** ficam **entre** o perfil baixo e o médio: acidez volátil 0,61 (baixa: 0,68; média: 0,535) e ácido cítrico 0,20 (baixa: 0,08; média: 0,24), mas sulfatos 0,57, próximo dos 0,56 da faixa baixa. As medições não indicam um perfil "ruim" tão claro quanto a nota recebida.
- Os grupos são pequenos (23 e 29 amostras), então essas medianas são indicativas, não conclusivas.

Essa tabela mostra **em quais atributos** os casos inesperados se afastam do perfil típico da sua própria faixa. Ela é a evidência principal para discutir esses casos. Ver também o gráfico abaixo, nos dois atributos mais associados à nota.
""")
code(r"""
a1, a2 = top3[0], top3[1]
fig, ax = plt.subplots(figsize=(7.5, 5))
normais = df[~df["inesperada"]]
ax.scatter(normais[a1], normais[a2], s=10, color=CINZA, alpha=0.5, label="dentro do esperado", linewidths=0)
ax.scatter(acima[a1], acima[a2], s=40, color=AZUL, edgecolor="white", linewidth=1, label="nota ACIMA do esperado")
ax.scatter(abaixo[a1], abaixo[a2], s=40, color=LARANJA, edgecolor="white", linewidth=1, label="nota ABAIXO do esperado")
ax.set_xlabel(a1); ax.set_ylabel(a2)
ax.set_title(f"Avaliações inesperadas no plano {a1} × {a2}", fontsize=10, loc="left")
ax.legend(frameon=False, fontsize=8.5, loc="upper right")
salvar(fig, "05_inesperadas_dispersao"); plt.show()
""")
md(r"""
## 4.7 Avaliação inesperada × outlier físico-químico
São fenômenos diferentes? Cruzamos as duas marcações:
""")
code(r"""
cruz = pd.crosstab(df["outlier_iqr"], df["inesperada"], margins=True)
cruz.index = ["sem outlier (IQR)", "com outlier (IQR)", "total"]
cruz.columns = ["nota dentro do esperado", "nota inesperada", "total"]
display(cruz)
taxa_out = df.loc[df["outlier_iqr"], "inesperada"].mean() * 100
taxa_normal = df.loc[~df["outlier_iqr"], "inesperada"].mean() * 100
print(f"% de notas inesperadas entre amostras COM outlier: {taxa_out:.1f}%  |  SEM outlier: {taxa_normal:.1f}%")

# Mesma comparação usando os três métodos de outlier
cruz_metodos = pd.DataFrame({
    m: {"outliers": int(df[c].sum()), "outliers com nota inesperada": int((df[c] & df["inesperada"]).sum()),
        "% inesperadas entre outliers": round(df.loc[df[c], "inesperada"].mean() * 100, 1),
        "% inesperadas entre não outliers": round(df.loc[~df[c], "inesperada"].mean() * 100, 1)}
    for m, c in [("Z-Score", "outlier_z"), ("IQR", "outlier_iqr"), ("Isolation Forest", "outlier_iforest")]
}).T
display(cruz_metodos)
""")
md(r"""
**Leitura:** a maior parte das avaliações inesperadas acontece em vinhos **sem** nenhum valor atípico, e a grande maioria dos outliers tem nota coerente com seus vizinhos. Isso confirma na prática a distinção da proposta: **outlier físico-químico ≠ avaliação inesperada**. Há uma taxa um pouco maior de notas inesperadas entre os outliers, mas a diferença é pequena e se baseia em poucos casos. A segunda tabela mostra que **o padrão se repete com os três métodos** (Z-Score, IQR e Isolation Forest), então a conclusão não depende do método de outlier escolhido.
""")
md("## 4.8 Exemplo detalhado: um caso robusto comparado aos seus vizinhos")
code(r"""
def comparar_com_vizinhos(i, k=K):
    viz = ORDEM[i, :k]
    tab = pd.DataFrame({
        "amostra": df.loc[i, SELECIONADOS],
        "mediana dos vizinhos": df.loc[viz, SELECIONADOS].median(),
        "mediana da faixa alta": df.loc[df["faixa"] == "alta", SELECIONADOS].median(),
        "mediana da faixa baixa": df.loc[df["faixa"] == "baixa", SELECIONADOS].median(),
    })
    notas_viz = sorted(df.loc[viz, "quality"].tolist())
    return tab, notas_viz

caso_acima = df[df["estavel"] & (df["divergencia"] > 0)].sort_values("divergencia", ascending=False).index[0]
caso_abaixo = df[df["estavel"] & (df["divergencia"] < 0)].sort_values("divergencia").index[0]
for i in (caso_acima, caso_abaixo):
    tab, nv = comparar_com_vizinhos(i)
    print(f"Amostra {i}: nota real {df.loc[i, 'quality']} | esperada {df.loc[i, 'nota_esperada']:.1f} | notas dos vizinhos: {nv}")
    display(tab.round(3))
""")

# ---------------------------------------------------------------- Etapa 5
md(r"""
# Etapa 5 — Resultado estruturado

## 5.1 Principais achados (tabela-síntese)
Todos os valores abaixo foram calculados nas etapas anteriores.
""")
code(r"""
rho = corr["spearman"]
achados = pd.DataFrame([
    ("Registros analisados (sem duplicatas)", f"{len(df)} de {len(df_original)}"),
    ("Atributo mais associado à nota", f"alcohol (Spearman {rho['alcohol']:+.3f})"),
    ("2º e 3º mais associados", f"volatile acidity ({rho['volatile acidity']:+.3f}); sulphates ({rho['sulphates']:+.3f})"),
    ("Atributos selecionados", f"{len(SELECIONADOS)}: " + ", ".join(SELECIONADOS)),
    ("Amostras com outlier (Z-Score | IQR)", f"{int(df['outlier_z'].sum())} | {int(df['outlier_iqr'].sum())}"),
    ("Erro médio da nota esperada (vizinhos | média geral)", f"{mae_vizinhos:.3f} | {mae_ingenuo:.3f}"),
    ("Notas inesperadas (|divergência| >= 1,5)", f"{int(df['inesperada'].sum())} ({len(acima)} acima, {len(abaixo)} abaixo)"),
    ("Casos robustos (k = 5, 10 e 15)", str(len(ESTAVEIS))),
    ("Notas inesperadas em vinhos SEM outlier", f"{int((~df['outlier_iqr'] & df['inesperada']).sum())} de {int(df['inesperada'].sum())}"),
], columns=["Achado", "Resultado"])
achados.to_csv(OUT / "principais_achados.csv", index=False)
achados.set_index("Achado")
""")
md(r"""
## 5.2 Resumo estruturado (JSON) para a LLM

Seguindo a orientação do professor, a LLM recebe **somente resultados agregados produzidos acima**: contagens, correlações, medianas por grupo e um pequeno número de casos de exemplo, identificados apenas pelo índice da amostra. **Nenhuma linha do CSV é enviada integralmente.** O resumo também é salvo em `outputs/resumo_mineracao.json` para rastreabilidade.
""")
code(r"""
def r(x, n=3):
    return round(float(x), n)

def casos_exemplo(tab, n=5):
    lista = []
    for i in tab[tab["estavel"]].head(n).index:
        _, nv = comparar_com_vizinhos(i)
        lista.append({
            "amostra": int(i),
            "nota_real": int(df.loc[i, "quality"]),
            "nota_esperada_vizinhos": r(df.loc[i, "nota_esperada"], 1),
            "notas_dos_10_vizinhos": nv,
            "outlier_fisico_quimico_iqr": bool(df.loc[i, "outlier_iqr"]),
            "atributos": {c: r(df.loc[i, c]) for c in SELECIONADOS},
        })
    return lista

resumo = {
    "dataset": "Red Wine Quality (Cortez et al., 2009) - amostras de vinho tinto, 11 medidas fisico-quimicas e nota sensorial (0-10, mediana de >=3 especialistas)",
    "registros_originais": int(len(df_original)),
    "duplicatas_removidas": n_dup,
    "registros_analisados": int(len(df)),
    "valores_ausentes": int(ausentes.sum()),
    "distribuicao_notas": {int(k): int(v) for k, v in dist_nota.items()},
    "faixas": {"baixa (3-4)": int(dist_faixa["baixa"]), "media (5-6)": int(dist_faixa["media"]), "alta (7-8)": int(dist_faixa["alta"])},
    "correlacao_spearman_com_nota": {c: r(corr.loc[c, "spearman"]) for c in corr.index},
    "atributos_selecionados (|spearman|>=0.15)": SELECIONADOS,
    "medianas_por_faixa": {f: {c: r(medianas_faixa.loc[c, f]) for c in SELECIONADOS} for f in ["baixa", "media", "alta"]},
    "outliers": {
        "amostras_com_outlier_zscore(|z|>3)": int(df["outlier_z"].sum()),
        "amostras_com_outlier_iqr(1.5)": int(df["outlier_iqr"].sum()),
        "decisao": "outliers mantidos e apenas marcados (medicoes plausiveis)",
    },
    "metodo_nota_esperada": f"media das notas dos {K} vizinhos mais proximos (distancia euclidiana sobre atributos selecionados, log nos assimetricos + padronizacao z-score); inesperada se |nota real - esperada| >= {LIMIAR_DIV}",
    "validacao": {"MAE_vizinhos": r(mae_vizinhos), "MAE_media_geral": r(mae_ingenuo)},
    "avaliacoes_inesperadas": {
        "total": int(df["inesperada"].sum()),
        "acima_do_esperado": int(len(acima)),
        "abaixo_do_esperado": int(len(abaixo)),
        "robustas_em_k_5_10_15": int(len(ESTAVEIS)),
        "por_nota_real": {int(k): int(v) for k, v in df[df["inesperada"]]["quality"].value_counts().sort_index().items()},
        "pct_inesperadas_entre_outliers_iqr": r(taxa_out, 1),
        "pct_inesperadas_entre_nao_outliers": r(taxa_normal, 1),
    },
    "medianas_grupos_inesperados": {g: {c: r(perfil_grupos.loc[c, g]) for c in SELECIONADOS} | {"n": int(perfil_grupos.loc["n amostras", g])}
                                    for g in perfil_grupos.columns},
    "exemplos_nota_acima_do_esperado": casos_exemplo(acima),
    "exemplos_nota_abaixo_do_esperado": casos_exemplo(abaixo),
    "observacao_metodologica": "a maioria das amostras tem nota 5 ou 6, o que puxa a nota esperada para o centro; notas extremas tendem a aparecer como inesperadas",
}

(OUT / "resumo_mineracao.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
df.to_csv(OUT / "resultados_por_amostra.csv", index=True)
print(json.dumps(resumo, ensure_ascii=False, indent=2)[:3000], "\n...")
""")

# ---------------------------------------------------------------- Etapa 6
md(r"""
# Etapa 6 — LLM via API

## 6.1 Prompt

O prompt segue a estrutura sugerida pelo professor:

| Parte | Onde está no prompt |
|---|---|
| **Contexto** (o que os dados representam) | 1º parágrafo: dataset, medidas físico-químicas e nota de especialistas |
| **Limites** (não inventar) | "Regras obrigatórias" 1 a 5: só números do JSON, sem causalidade, sem julgar avaliadores, outlier ≠ nota inesperada, dizer o que não dá para concluir |
| **Saída** (formato esperado) | 7 seções fixas em Markdown, com conclusão de no máximo 5 linhas |

O prompt é dividido em duas mensagens: `system`, com as instruções, e `user`, com o resumo JSON da Etapa 5.
""")
code(r"""
INSTRUCOES = '''Você é um assistente de análise de dados. Você receberá, em JSON, resultados produzidos
por um processo de Mineração de Dados em Python sobre o dataset Red Wine Quality
(amostras de vinho tinto com medidas físico-químicas de laboratório e uma nota sensorial
de 0 a 10 dada por especialistas).

Sua tarefa é INTERPRETAR exclusivamente os resultados fornecidos.

Regras obrigatórias:
1. Use apenas números que aparecem no JSON. Não invente valores, médias ou percentuais.
2. Correlação não é causalidade: descreva associações, nunca afirme que um atributo "causa"
   ou "determina" a qualidade.
3. Não afirme que uma avaliação inesperada esteja errada; trate-a como divergência em relação
   a vinhos de perfil semelhante, que pode ter outras explicações.
4. Diferencie "outlier físico-químico" (medição incomum) de "avaliação inesperada"
   (nota diferente da de vinhos parecidos).
5. Se algo não puder ser concluído com os dados fornecidos, diga isso explicitamente.

Responda em português, em Markdown, com exatamente estas seções:
## 1. Principais associações
## 2. Perfil dos vinhos mais bem e mais mal avaliados
## 3. Avaliações inesperadas (comente os exemplos fornecidos)
## 4. Outliers físico-químicos x avaliações inesperadas
## 5. Hipóteses interpretativas (marque claramente como hipóteses)
## 6. Limitações da análise
## 7. Conclusão (máximo 5 linhas)
'''

PROMPT_USUARIO = "Resultados da mineração (JSON):\n" + json.dumps(resumo, ensure_ascii=False, indent=2)
(OUT / "prompt_enviado.txt").write_text("=== SYSTEM ===\n" + INSTRUCOES + "\n=== USER ===\n" + PROMPT_USUARIO, encoding="utf-8")
print(f"Prompt salvo em outputs/prompt_enviado.txt ({len(INSTRUCOES) + len(PROMPT_USUARIO)} caracteres)")
""")
md(r"""
## 6.2 Chamada à API (Groq)

A API do Groq é compatível com o formato da OpenAI, então usamos o SDK `openai` apontando para o endereço do Groq.
A chave é lida do arquivo `.env` (variável `GROQ_API_KEY`), que **não é entregue**. Veja `.env.example`.
Usamos `temperature` baixa (0,2) para respostas mais estáveis e menos "criativas".
""")
code(r"""
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(ROOT / ".env")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODELO = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
ARQ_RESPOSTA = OUT / "resposta_llm.md"
# A resposta avaliada criticamente na Etapa 7 é a que está salva em outputs/resposta_llm.md.
# Para não substituí-la a cada execução, só chamamos a API de novo se NOVA_CHAMADA = True.
NOVA_CHAMADA = False

if ARQ_RESPOSTA.exists() and not NOVA_CHAMADA:
    resposta_llm = ARQ_RESPOSTA.read_text(encoding="utf-8")
    print("Usando a resposta já salva em outputs/resposta_llm.md (defina NOVA_CHAMADA = True para chamar a API novamente).")
elif not GROQ_API_KEY or GROQ_API_KEY == "coloque_sua_chave_aqui":
    print("GROQ_API_KEY não configurada: crie o arquivo .env a partir de .env.example e execute novamente esta célula.")
    resposta_llm = ARQ_RESPOSTA.read_text(encoding="utf-8") if ARQ_RESPOSTA.exists() else None
else:
    cliente = OpenAI(api_key=GROQ_API_KEY, base_url="https://api.groq.com/openai/v1")
    try:
        completion = cliente.chat.completions.create(
            model=MODELO,
            temperature=0.2,
            messages=[
                {"role": "system", "content": INSTRUCOES},
                {"role": "user", "content": PROMPT_USUARIO},
            ],
        )
        resposta_llm = completion.choices[0].message.content
        ARQ_RESPOSTA.write_text(f"<!-- modelo: {MODELO} -->\n" + resposta_llm, encoding="utf-8")
        print(f"Modelo: {MODELO} | tokens: {completion.usage.total_tokens}")
    except Exception as erro:
        print("Erro na chamada:", erro)
        print("Modelos disponíveis na sua conta:", [m.id for m in cliente.models.list().data])
        resposta_llm = None
""")
md("## 6.3 Resposta da LLM")
code(r"""
from IPython.display import Markdown
Markdown(resposta_llm) if resposta_llm else print("(sem resposta ainda)")
""")

# ---------------------------------------------------------------- Etapa 7
md(r"""
# Etapa 7 — Conclusão do aluno

## 7.1 Verificação automática dos números citados pela LLM

"A última palavra é do analista." Antes de avaliar a resposta, uma checagem automática simples: **todo número citado pela LLM existe no resumo enviado?** Números que não aparecem no JSON são candidatos a valores inventados ou a cálculos feitos pela própria LLM, e precisam ser conferidos manualmente.
""")
code(r"""
def numeros(texto):
    texto = re.sub(r"<!--.*?-->", "", texto)   # ignora o cabeçalho com o nome do modelo
    achados = re.findall(r"-?\d+(?:[.,]\d+)?", texto)
    return {float(n.replace(",", ".")) for n in achados}

if resposta_llm:
    no_resumo = numeros(json.dumps(resumo))
    # ignora números de seção/listas (1 a 10)
    citados = {n for n in numeros(resposta_llm) if not (n.is_integer() and 0 <= n <= 10)}
    fora = sorted(n for n in citados if not any(abs(n - m) < 1e-9 or abs(abs(n) - abs(m)) < 1e-9 for m in no_resumo))
    print(f"Números citados pela LLM (exceto 0-10): {len(citados)}")
    print(f"Não encontrados no resumo enviado: {fora if fora else 'nenhum'}")
else:
    print("Execute a Etapa 6.2 com a chave configurada.")
""")
md(r"""
## 7.2 Conferência das afirmações da LLM com os dados

Algumas afirmações da resposta (modelo `openai/gpt-oss-120b`, salva em `outputs/resposta_llm.md`) não podem ser checadas só pelos números citados. Elas são generalizações. A célula abaixo confere cada uma diretamente nos resultados do Python.
""")
code(r"""
inesp_out = int((df["outlier_iqr"] & df["inesperada"]).sum())
inesp_nao_out = int((~df["outlier_iqr"] & df["inesperada"]).sum())
print("A) Números não presentes no resumo (47 e 1161) - foram calculados pela LLM a partir dos percentuais:")
print(f"   inesperadas entre NÃO outliers = {inesp_nao_out} de {int((~df['outlier_iqr']).sum())}; entre outliers = {inesp_out} de {int(df['outlier_iqr'].sum())}")
print(f"   -> das {int(df['inesperada'].sum())} notas inesperadas, {inesp_nao_out / df['inesperada'].sum() * 100:.0f}% ocorrem em vinhos SEM outlier")

print("\nB) 'Casos ABAIXO do esperado frequentemente têm acidez volátil ou cloretos elevados':")
print(f"   mediana da acidez volátil dos casos abaixo = {abaixo['volatile acidity'].median():.3f} "
      f"(faixa média: {medianas_faixa.loc['volatile acidity', 'media']:.3f}; faixa baixa: {medianas_faixa.loc['volatile acidity', 'baixa']:.3f})")
print(f"   % dos casos abaixo com acidez volátil > mediana da faixa baixa: {(abaixo['volatile acidity'] > medianas_faixa.loc['volatile acidity', 'baixa']).mean() * 100:.0f}%")
print(f"   mediana de cloretos dos casos abaixo = {abaixo['chlorides'].median():.3f} (todas as amostras: {df['chlorides'].median():.3f})")

print("\nC) 'Casos ACIMA do esperado costumam apresentar sulfatos elevados':")
print(f"   mediana de sulfatos dos casos acima = {acima['sulphates'].median():.2f} (todas: {df['sulphates'].median():.2f}; faixa alta: {medianas_faixa.loc['sulphates', 'alta']:.2f})")
print(f"   % dos casos acima com sulfatos > mediana da faixa alta: {(acima['sulphates'] > medianas_faixa.loc['sulphates', 'alta']).mean() * 100:.0f}%")

print("\nD) 'Total SO2 associado negativamente' - mediana de SO2 total por nota:")
print("  ", df.groupby("quality")["total sulfur dioxide"].median().to_dict())
""")
md(r"""
## 7.3 Avaliação crítica (perguntas do professor)

| Pergunta | Avaliação |
|---|---|
| **1. A LLM descreveu corretamente os valores e padrões?** | **Em grande parte, sim.** As correlações, as medianas por faixa, as contagens (61 / 23 / 38 / 198) e os atributos dos 10 exemplos foram reproduzidos corretamente. Mas duas **generalizações** feitas a partir dos exemplos não se sustentam no conjunto (célula acima, itens B e C). Os casos abaixo do esperado **não** têm acidez volátil elevada: a mediana deles fica próxima da faixa média, e só uma minoria passa da mediana da faixa baixa. Também não têm cloretos acima do geral. Nos casos acima do esperado, os sulfatos ficam acima da mediana geral, mas abaixo da faixa alta. A LLM generalizou a partir de 5 exemplos e ignorou a tabela de medianas dos grupos (`medianas_grupos_inesperados`), que mostra o contrário. |
| **2. Ela afirmou algo que não estava no resumo?** | A checagem automática encontrou 2 números ausentes do resumo: 47 e 1161. A LLM os **calculou** a partir dos percentuais, e eles estão **corretos** (item A). Além disso, as hipóteses 1 e 2 trazem conhecimento externo ("intensificar percepção de corpo e aroma"). Isso foi permitido, porque estão marcadas como hipóteses, mas não vem da análise. |
| **3. A interpretação é coerente com o contexto do dataset?** | **Parcialmente.** (a) A LLM **omitiu a observação metodológica enviada**: o desbalanceamento faz com que notas extremas apareçam como inesperadas, e nenhum vinho nota 6 foi marcado. Esse é o fator mais importante para ler os casos inesperados. (b) Ela destacou que a taxa de notas inesperadas é maior entre outliers (7,1% × 4,0%), mas não disse que **77% das notas inesperadas estão em vinhos sem outlier**, o que leva a ênfase para o lado errado. (c) A conclusão diz que "medições atípicas podem **levar a** divergências de percepção". É linguagem causal, contrária à regra 2 do prompt. (d) Ela lista o SO₂ total como associação negativa, mas as faixas alta e baixa têm a mesma mediana; o valor é maior nas notas 5–6 (item D), então a relação não é monotônica. |
| **4. Existe outra explicação possível para o resultado?** | Sim. (i) **Efeito do método e do desbalanceamento**: a média dos vizinhos fica perto de 5–6, então notas extremas tendem a parecer "inesperadas". (ii) **Variáveis não medidas**, como aroma, casta, safra e técnica de vinificação, que a própria LLM citou na hipótese 3. (iii) **Subjetividade da nota**, que é a mediana de poucos avaliadores. (iv) A maior taxa entre outliers se baseia em **apenas 14 casos** e pode ser variação aleatória. Também pode refletir que, em regiões pouco povoadas do espaço de atributos, os vizinhos estão mais distantes e são menos representativos. |
| **5. Qual conclusão o próprio analista sustenta com os dados?** | Ver 7.4. A LLM foi útil para **organizar e redigir** os achados, mas sua conclusão não pode ser aceita sem correções. |
""")
md(r"""
## 7.4 Conclusão do aluno

> Conclusão baseada **somente nos resultados calculados neste notebook**, já considerando a avaliação crítica da resposta da LLM.

**Atributos mais associados à qualidade.** Pela correlação de Spearman, o teor alcoólico é o atributo com maior associação positiva com a nota, seguido pela acidez volátil (associação negativa) e pelos sulfatos (positiva). Ácido cítrico, cloretos, SO₂ total e densidade têm associações fracas. Açúcar residual, pH, SO₂ livre e acidez fixa praticamente não se relacionam com a nota. Os vinhos da faixa alta têm, em mediana, mais álcool, menos acidez volátil e mais sulfatos do que os da faixa baixa. Mesmo assim, as distribuições se sobrepõem bastante, e nenhum atributo isolado separa os grupos.

**Avaliações diferentes das esperadas.** Comparando cada vinho com os 10 mais parecidos (distância euclidiana), a nota dos vizinhos aproxima a nota real bem melhor que a média geral, o que valida a ideia de "nota esperada". Mesmo assim, um grupo de amostras foge do padrão por pelo menos 1,5 ponto, e boa parte delas é estável para k = 5, 10 e 15. São principalmente vinhos de nota extrema (3–4 ou 7–8) com perfil físico-químico parecido com o de vinhos medianos.

**Engenharia de atributos.** A proporção de SO₂ livre (SO₂ livre ÷ total) se associa à nota (ρ ≈ +0,22) bem mais do que o SO₂ livre sozinho (ρ ≈ −0,06). Ou seja, a forma como o enxofre está distribuído parece mais relacionada à qualidade do que a quantidade isolada.

**Outlier ≠ avaliação inesperada.** A maioria das notas inesperadas ocorre em vinhos sem medições atípicas, e a maioria dos outliers tem nota coerente com seus vizinhos. Isso vale para os três métodos testados: Z-Score, IQR e Isolation Forest.

**Sobre a interpretação da LLM.** A LLM reproduziu corretamente os números, mas errou em três pontos: generalizou o perfil dos casos inesperados a partir de poucos exemplos, ignorou a observação sobre o desbalanceamento e usou linguagem causal na conclusão. Por isso, a conclusão acima é do analista, e a resposta da LLM serviu como apoio de redação e como ponto de partida para hipóteses.

**Limitações.**
- A nota é subjetiva e mediana de poucos avaliadores.
- O dataset não mede aroma, uva, safra nem preço.
- As classes são desbalanceadas, o que puxa a nota esperada para 5–6.
- O limiar de 1,5, k = 10 e `contamination = 0.05` são escolhas do analista (as duas primeiras foram testadas na análise de sensibilidade).
- Possível melhoria: testar a distância incluindo o atributo criado `prop_so2_livre` (Etapa 3.4), que se mostrou associado à nota.
- Os resultados são associações, **não relações de causa e efeito**.
- Uma nota inesperada indica que o vinho difere dos parecidos nos atributos medidos, **não** que a avaliação esteja errada.
""")

# ---------------------------------------------------------------- Entregas
md(r"""
# Entregas — checklist do professor

| # | Entrega exigida | Onde está |
|---|---|---|
| 1 | Código Python organizado | este notebook (`notebooks/wine_quality_mineracao.ipynb`) |
| 2 | Dataset ou link | `data/winequality-red.csv` + links na Etapa 1 |
| 3 | Resultados da análise (tabelas, métricas) | Etapas 3 a 5 · `outputs/principais_achados.csv` · `outputs/resultados_por_amostra.csv` · `outputs/figuras/` |
| 4 | Prompt + resposta da LLM | Etapa 6 · `outputs/prompt_enviado.txt` · `outputs/resposta_llm.md` |
| 5 | Conclusão crítica | Etapa 7 |

Chave de API **não** entregue: fica no arquivo `.env` (ignorado), e o modelo de configuração é `.env.example`.

**Checklist final:**
- [x] Escolhi um dataset adequado ao prazo
- [x] Expliquei a pergunta que quero investigar
- [x] Verifiquei qualidade e tipos dos dados
- [x] Justifiquei atributos e transformações
- [x] Apliquei técnicas estudadas
- [x] Gerei resultados objetivos no Python
- [x] Enviei somente o resumo necessário à LLM
- [x] Registrei prompt e resposta
- [x] Escrevi minha própria conclusão crítica
""")

# ---------------------------------------------------------------- Anexo site
md(r"""
# Anexo — Exportação para o site de apresentação

As tabelas calculadas acima são salvas em `outputs/dados_site.json`. O script `site/gerar_site.py` lê esse arquivo, junto com o resumo, o prompt e a resposta da LLM, e gera `site/index.html`, uma página estática que abre direto no navegador.
Assim, o site **não calcula nada**: ele só apresenta os resultados produzidos aqui.
""")
code(r"""
def tabela(d, n=3):
    return json.loads(d.round(n).to_json(orient="split", force_ascii=False))

dados_site = {
    "modelo_llm": MODELO,
    "qualidade_dados": {"ausentes": int(ausentes.sum()), "duplicatas": n_dup, "conflitos": conflitos, **inconsist},
    "distribuicao_notas": {int(k): int(v) for k, v in dist_nota.items()},
    "correlacoes": tabela(corr[["spearman", "pearson"]]),
    "medianas_faixa": tabela(medianas_faixa),
    "selecionados": SELECIONADOS, "descartados": DESCARTADOS, "assimetricos_log": ASSIMETRICOS,
    "outliers_por_atributo": tabela(tab_out),
    "outliers_linhas": {"z": int(df["outlier_z"].sum()), "iqr": int(df["outlier_iqr"].sum()), "ambos": ambos,
                        "iforest": int(df["outlier_iforest"].sum()), "iforest_e_iqr": int((df["outlier_iforest"] & df["outlier_iqr"]).sum()),
                        "so_iforest": int(so_iforest.sum())},
    "engenharia": tabela(tab_eng),
    "cruz_metodos": tabela(cruz_metodos, 1),
    "distancia_manual": {"a": int(a), "b": int(b), "valor": r(d_manual, 4), "passos": tabela(passo, 4)},
    "matriz5": tabela(matriz5),
    "validacao": {"mae_vizinhos": r(mae_vizinhos), "mae_ingenuo": r(mae_ingenuo)},
    "sensibilidade": tabela(tab_sens),
    "robustos": len(ESTAVEIS),
    "inesperadas_por_nota": tabela(pd.crosstab(df["quality"], df["inesperada"]).rename(columns={False: "esperada", True: "inesperada"})),
    "cruz_outlier": {"out_inesp": inesp_out, "out_ok": int((df["outlier_iqr"] & ~df["inesperada"]).sum()),
                      "nao_out_inesp": inesp_nao_out, "nao_out_ok": int((~df["outlier_iqr"] & ~df["inesperada"]).sum())},
    "perfil_grupos": tabela(perfil_grupos),
    "casos_acima": tabela(acima[COLS_CASO].head(8)),
    "casos_abaixo": tabela(abaixo[COLS_CASO].head(8)),
    "pontos": df[["alcohol", "volatile acidity", "sulphates", "quality", "nota_esperada", "divergencia", "inesperada", "outlier_iqr"]]
                .round(3).reset_index().values.tolist(),
    "verificacao": {
        "fora_do_resumo": fora if resposta_llm else [],
        "abaixo_va_mediana": r(abaixo["volatile acidity"].median()),
        "abaixo_va_pct_acima_baixa": r((abaixo["volatile acidity"] > medianas_faixa.loc["volatile acidity", "baixa"]).mean() * 100, 0),
        "abaixo_cloretos": r(abaixo["chlorides"].median()), "cloretos_geral": r(df["chlorides"].median()),
        "acima_sulfatos": r(acima["sulphates"].median(), 2), "sulfatos_geral": r(df["sulphates"].median(), 2),
        "acima_sulfatos_pct": r((acima["sulphates"] > medianas_faixa.loc["sulphates", "alta"]).mean() * 100, 0),
        "so2_por_nota": {int(k): float(v) for k, v in df.groupby("quality")["total sulfur dioxide"].median().items()},
        "pct_inesp_sem_outlier": r(inesp_nao_out / df["inesperada"].sum() * 100, 0),
    },
}
(OUT / "dados_site.json").write_text(json.dumps(dados_site, ensure_ascii=False), encoding="utf-8")
print("outputs/dados_site.json salvo. Para gerar o site: python site/gerar_site.py")
""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"] = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                  "language_info": {"name": "python"}}
nbf.write(nb, sys.argv[1])
print("ok", len(cells), "células")
