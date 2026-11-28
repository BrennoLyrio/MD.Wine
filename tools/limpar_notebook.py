"""Versão "limpa" do notebook: troca os textos longos por explicações curtas e deixa tabelas e gráficos compactos.

Uso (depois de tools/gerar_notebook.py):
    python tools/limpar_notebook.py notebooks/wine_quality_mineracao.ipynb
O código e os resultados não mudam; só os textos (markdown) e a aparência.
"""
import sys
import nbformat

p = sys.argv[1]
nb = nbformat.read(p, 4)
C = nb.cells

MD = {}

MD[0] = r"""
# Qualidade de Vinhos Tintos — Mineração de Dados com LLM via API
**Brenno Rosa Lyrio de Oliveira · 6º DSM · Fatec São José dos Campos**

> **Pergunta:** quais características físico-químicas estão mais associadas à qualidade dos vinhos tintos e quais amostras têm avaliações diferentes das esperadas para o seu perfil?

| Etapa | O que é feito | Técnicas |
|---|---|---|
| 1. Dataset | fonte e adequação | — |
| 2. Entendimento | atributos, notas, distribuições | estatística descritiva |
| 3. Preparação | limpeza, seleção, novos atributos, outliers, escala | qualidade dos dados · seleção · engenharia de atributos · Z-Score · IQR · Isolation Forest · log + padronização |
| 4. Mineração | associações e notas inesperadas | correlação de Spearman · distância euclidiana · 10 vizinhos |
| 5. Resultado | tabela-síntese + resumo JSON | agregações |
| 6. LLM | prompt, API (Groq), resposta | integração com LLM |
| 7. Conclusão | conferência da LLM e conclusão própria | — |

**Regra:** o Python produz os resultados; a LLM só interpreta um resumo. O CSV nunca vai para a API.
"""

MD[1] = r"""
# Etapa 0 — Configuração
Bibliotecas, pastas e estilo compacto das tabelas e gráficos.

| Função | O que faz |
|---|---|
| `salvar` | salva gráficos em `outputs/figuras/` |
| `nota_esperada(k)` | média das notas dos *k* vinhos mais parecidos |
| `comparar_com_vizinhos(i)` | compara um vinho com seus vizinhos |
| `r`, `casos_exemplo` | montam o resumo para a LLM |
| `numeros` | extrai números da resposta da LLM para conferir |
| `tabela` | exporta tabelas para o site |
"""

MD[3] = r"""
# Etapa 1 — Escolha do dataset
**Red Wine Quality** (Cortez et al., 2009) · [UCI](https://doi.org/10.24432/C56S3T) · [Kaggle](https://www.kaggle.com/datasets/uciml/red-wine-quality-cortez-et-al-2009) · arquivo `data/winequality-red.csv` (separador `;`).

Por que serve: CSV simples · 1.599 linhas · 11 atributos + nota · atributos compreensíveis · **sem dados pessoais**.
"""

MD[5] = r"""
# Etapa 2 — Entendimento dos dados
## 2.1 O que cada linha representa
Cada linha é **um vinho**: 11 medidas de laboratório + `quality` (nota 0–10, mediana de ≥ 3 especialistas).

| Atributo | Significado | | Atributo | Significado |
|---|---|---|---|---|
| fixed acidity | acidez fixa | | free sulfur dioxide | SO₂ livre |
| volatile acidity | acidez volátil (vinagre) | | total sulfur dioxide | SO₂ total |
| citric acid | ácido cítrico | | density | densidade |
| residual sugar | açúcar residual | | pH | pH |
| chlorides | cloretos (sal) | | sulphates | sulfatos |
| alcohol | teor alcoólico | | **quality** | **nota (alvo)** |
"""

MD[10] = r"""
➜ **Desbalanceado:** notas 5 e 6 ≈ 82% dos vinhos. Isso vai influenciar a "nota esperada" na Etapa 4.
"""

MD[14] = r"""
➜ Cloretos, açúcar, sulfatos e SO₂ têm **cauda longa** (assimetria > 1) e as **escalas são muito diferentes** → usar Spearman, log e padronização.
"""

MD[15] = r"""
## 2.5 As 4 perguntas "Antes de começar"
| Pergunta | Resposta |
|---|---|
| O que é cada linha? | um vinho |
| Atributos úteis? | os associados à nota (Etapa 3.3) |
| Pergunta? | o que acompanha a nota e quais notas fogem do esperado |
| Técnica? | correlação, distância euclidiana, outliers, padronização |
"""

MD[16] = r"""
# Etapa 3 — Preparação dos dados
## 3.1 Qualidade dos dados
Checagem de ausentes, duplicatas e valores impossíveis.
"""

MD[18] = r"""
➜ **Decisão: remover as 240 duplicatas.** Uma cópia seria sempre a "vizinha" mais próxima da outra (distância 0) e contaminaria a nota esperada. Nenhuma tinha nota diferente.
"""

MD[20] = r"""
## 3.2 Faixas de qualidade
Notas agrupadas em **baixa (3–4)**, **média (5–6)** e **alta (7–8)**, já sem duplicatas.
"""

MD[22] = r"""
## 3.3 Seleção de atributos
Correlação de **Spearman** com a nota (a nota é ordenada e há cauda longa). Pearson só para comparar.
"""

MD[24] = r"""
**Critério:** manter |Spearman| ≥ 0,15. Atributos sem relação com a nota só atrapalhariam a comparação entre vinhos.
"""

MD[26] = r"""
➜ 7 atributos mantidos, sem pares redundantes (maior |ρ| entre eles = 0,61).
"""

MD[27] = r"""
## 3.4 Engenharia de atributos
Quatro atributos novos, testados contra a nota:
`acidez_total` = fixa + volátil + cítrico · `prop_so2_livre` = SO₂ livre ÷ total · `so2_ligado` = total − livre · `alcool_por_densidade` = álcool ÷ densidade
"""

MD[29] = r"""
➜ **Achado:** `prop_so2_livre` tem ρ = +0,22, contra −0,06 do SO₂ livre sozinho.
➜ `so2_ligado`, `alcool_por_densidade` e `acidez_total` são quase cópias da origem (última coluna ≈ 1).
➜ **Decisão:** não entram na distância (evita contar a mesma informação duas vezes). Incluir `prop_so2_livre` fica como melhoria.
"""

MD[30] = r"""
## 3.5 Outliers por atributo: Z-Score × IQR
- **Z-Score:** |z| > 3, com z = (x − média) / desvio
- **IQR:** fora de [Q1 − 1,5·IQR ; Q3 + 1,5·IQR]
"""

MD[33] = r"""
➜ IQR marca mais (a cauda longa infla o desvio e "esconde" outliers do Z-Score).
➜ **Decisão: manter e só marcar.** São medições reais, não erros.
"""

MD[34] = r"""
## 3.6 Transformação: log + padronização
**Log** nos atributos com assimetria > 1 e depois **Z-Score** (média 0, desvio 1), para que nenhum atributo domine a distância.
"""

MD[37] = r"""
➜ **Por que não Min-Max?** Com ela, a mediana de cloretos e SO₂ total fica em 0,11: um valor extremo espreme os demais. Log + Z-Score evita isso.

## 3.7 Outliers multivariados: Isolation Forest
Olha **todos os atributos juntos** e marca combinações raras. `contamination=0.05` (≈ 5% de candidatos), `random_state=42`.
"""

MD[39] = r"""
➜ 68 sinalizados, 55 também no IQR, **13 só por ele**. Nada é removido.
"""

MD[40] = r"""
# Etapa 4 — Mineração / Análise
## 4.1 Associação com a qualidade (1ª parte da pergunta)
"""

MD[42] = "Mediana de cada atributo por faixa de nota:"

MD[45] = r"""
➜ **Álcool** (+0,49), **acidez volátil** (−0,39) e **sulfatos** (+0,38) são os mais associados.
➜ Bons vinhos: mais álcool, menos acidez volátil, mais sulfatos e ácido cítrico.
➜ Mas os grupos se **sobrepõem** muito, e correlação **não é causa**.
"""

MD[46] = r"""
## 4.2 Similaridade e distância: nota esperada (2ª parte da pergunta)
1. **Distância euclidiana** entre todos os vinhos (atributos padronizados)
2. Os **10 vizinhos** mais próximos de cada vinho
3. **Nota esperada** = média das notas dos vizinhos
4. **Divergência** = nota real − esperada
5. **Inesperada** se |divergência| ≥ 1,5
"""

MD[48] = "**Conferência à mão** (como nas atividades): diferença → quadrado → soma → raiz."

MD[50] = "**Recorte da matriz de distâncias:** diagonal 0 e simétrica."

MD[52] = r"""
## 4.3 Validação: os vizinhos acertam mais que a média?
"""

MD[54] = r"""
➜ Erro 25% menor: vinhos parecidos têm notas parecidas.

## 4.4 Sensibilidade a k
"""

MD[56] = r"""
➜ Resultado estável; **38 casos robustos** aparecem com k = 5, 10 e 15.

## 4.5 Quem são os vinhos com nota inesperada?
"""

MD[58] = r"""
➜ **Ponto crítico:** quase todos são de **nota extrema** e nenhum de nota 6. Com 82% dos vinhos em 5–6, a nota esperada fica perto de 5,5.
➜ Leitura correta: vinhos extremos com **perfil de vinho mediano**, e **não** erro do avaliador.
"""

MD[60] = r"""
## 4.6 Perfil dos casos inesperados × sua faixa
"""

MD[62] = r"""
➜ Notas altas **acima** do esperado têm menos álcool (10,5 × 11,6) e menos ácido cítrico (0,16 × 0,40) que a faixa alta: perfil mais próximo do mediano.
"""

MD[64] = r"""
## 4.7 Nota inesperada × outlier
"""

MD[66] = r"""
➜ **47 das 61** notas inesperadas são de vinhos **sem** outlier, com os três métodos. **Outlier ≠ nota inesperada.**
"""

MD[67] = "## 4.8 Exemplo: o vinho 383 e seus vizinhos"

MD[69] = r"""
# Etapa 5 — Resultado estruturado
## 5.1 Tabela-síntese
"""

MD[71] = r"""
## 5.2 Resumo JSON (o que vai para a LLM)
Só dados agregados + 10 casos de exemplo. Salvo em `outputs/resumo_mineracao.json`.
"""

MD[73] = r"""
# Etapa 6 — LLM via API
## 6.1 Prompt
| Parte | No prompt |
|---|---|
| Contexto | o que são os dados |
| Limites | só números do JSON · sem causalidade · sem julgar avaliadores · outlier ≠ inesperada |
| Saída | 7 seções em Markdown |
"""

MD[75] = r"""
## 6.2 Chamada à API (Groq · `openai/gpt-oss-120b` · temperatura 0,2)
Chave lida do `.env` (não entregue). A resposta salva é reaproveitada; `NOVA_CHAMADA = True` chama de novo.
"""

MD[79] = r"""
# Etapa 7 — Conclusão do aluno
## 7.1 Números citados pela LLM que não estão no resumo
"""

MD[81] = "## 7.2 Conferência das afirmações da LLM"

MD[83] = r"""
## 7.3 Avaliação crítica
| | Veredito |
|---|---|
| Números | ✅ corretos (47 e 1161 foram calculados por ela e conferem) |
| "Abaixo do esperado = acidez volátil alta" | ❌ falso no grupo todo (item B) |
| "Acima do esperado = sulfatos altos" | ⚠️ só em parte (item C) |
| Desbalanceamento | ❌ omitido, apesar de estar no resumo |
| Outliers | ❌ ênfase errada: 77% dos casos não têm outlier |
| Linguagem | ❌ causal ("podem levar a"), proibida no prompt |
| SO₂ total | ⚠️ tratado como linear; é maior nas notas 5–6 (item D) |

**Perguntas do professor:** descreveu os valores? sim; os padrões? em parte · inventou algo? só números derivados (corretos) · coerente? em parte · outra explicação? sim: método + desbalanceamento, variáveis não medidas, nota subjetiva.
"""

MD[84] = r"""
## 7.4 Conclusão
- **Padrões:** álcool, acidez volátil e sulfatos são os mais associados à nota, mas nenhum separa sozinho bons e maus vinhos.
- **Exceções:** 61 vinhos (38 robustos) têm nota diferente da de vinhos parecidos, quase todos de nota extrema com perfil mediano. Não é erro de avaliação.
- **Outlier ≠ nota inesperada:** 77% dos casos não têm medição atípica.
- **Engenharia de atributos:** a proporção de SO₂ livre se associa mais à nota do que o SO₂ livre sozinho.
- **LLM:** útil para redigir, mas precisou ser corrigida. A conclusão é do analista.

**Limitações:** associação ≠ causa · nota subjetiva · sem aroma/casta/safra · notas desbalanceadas · k = 10, 1,5 e 0,05 são escolhas (k e 1,5 testados) · melhoria: incluir `prop_so2_livre` e comparar vizinhos da mesma faixa.
"""

MD[85] = r"""
# Entregas
| # | Entrega | Onde |
|---|---|---|
| 1 | Código | este notebook |
| 2 | Dataset | `data/winequality-red.csv` + links da Etapa 1 |
| 3 | Resultados | Etapas 3–5 · `outputs/` |
| 4 | Prompt + resposta | Etapa 6 · `outputs/prompt_enviado.txt` · `outputs/resposta_llm.md` |
| 5 | Conclusão | Etapa 7 |

Chave de API **não** entregue (fica no `.env`).
"""

MD[86] = r"""
# Anexo — Dados para o site
Salva `outputs/dados_site.json`; o site é gerado por `python site/gerar_site.py`.
"""

# conferência: os índices precisam ser markdown e começar como esperado
for i, txt in MD.items():
    assert C[i].cell_type == "markdown", (i, C[i].source[:60])
    C[i].source = txt.strip("\n")

# ---------------------------------------------------------------- estilo compacto (célula de configuração)
CSS = r'''
# Estilo compacto: tabelas e textos menores
from IPython.display import HTML, display
display(HTML("""<style>
table.dataframe { font-size: 11.5px !important; }
table.dataframe td, table.dataframe th { padding: 2px 8px !important; }
.jp-RenderedMarkdown, .rendered_html, .markdown { font-size: 13.5px; }
.jp-RenderedMarkdown table, .rendered_html table { font-size: 12.5px; }
</style>"""))
pd.set_option("display.precision", 3)
plt.rcParams.update({"figure.dpi": 95, "font.size": 9})
'''
setup = C[2]
assert setup.cell_type == "code" and "import json" in setup.source
setup.source = setup.source.rstrip() + "\n" + CSS

# gráficos um pouco menores
for c in C:
    if c.cell_type == "code":
        c.source = (c.source.replace("figsize=(12, 7.5)", "figsize=(10, 6)")
                            .replace("figsize=(12, 3.6)", "figsize=(10, 3.2)")
                            .replace("figsize=(7.5, 5)", "figsize=(6.5, 4.3)")
                            .replace("figsize=(7, 4)", "figsize=(6.3, 3.6)"))

nbformat.write(nb, p)
print("ok", len(C), "células")
