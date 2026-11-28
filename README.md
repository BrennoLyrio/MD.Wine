# Análise de Características Físico-Químicas e Qualidade de Vinhos Tintos

Projeto Final Individual — Mineração de Dados com apoio de LLM via API (Fatec SJC · 6º DSM).

**Pergunta:** Quais características físico-químicas estão mais associadas à qualidade dos vinhos tintos e quais amostras apresentam avaliações diferentes das esperadas com base nos padrões identificados?

## As 7 etapas (iguais no notebook e no site)
1. Escolha do dataset
2. Entendimento dos dados
3. Preparação dos dados: qualidade, seleção e engenharia de atributos, outliers (Z-Score, IQR, Isolation Forest), log + padronização
4. Mineração / Análise: correlação de Spearman, similaridade e distância euclidiana (10 vizinhos), notas inesperadas
5. Resultado estruturado: tabela de achados + resumo JSON
6. LLM via API (Groq): prompt, chamada e resposta
7. Conclusão do aluno: verificação, avaliação crítica e conclusão

## Dataset
Red Wine Quality — Cortez et al. (2009).
- UCI: https://archive.ics.uci.edu/dataset/186/wine+quality (DOI 10.24432/C56S3T)
- Kaggle: https://www.kaggle.com/datasets/uciml/red-wine-quality-cortez-et-al-2009

Arquivo em `data/winequality-red.csv` (versão UCI, separador `;`).

## Estrutura
| Caminho | Conteúdo |
|---|---|
| `notebooks/wine_quality_mineracao.ipynb` | **entrega principal**: código, justificativas, resultados, prompt, resposta da LLM e conclusão |
| `site/index.html` | site de apresentação (abre direto no navegador) |
| `site/gerar_site.py` | gera o site a partir de `outputs/` (não calcula nada) |
| `outputs/resumo_mineracao.json` | resumo agregado enviado à LLM |
| `outputs/prompt_enviado.txt` | prompt completo (system + user) |
| `outputs/resposta_llm.md` | resposta da LLM |
| `outputs/principais_achados.csv` | tabela-síntese dos resultados |
| `outputs/resultados_por_amostra.csv` | nota esperada, divergência e marcações de outlier por amostra |
| `outputs/figuras/` | gráficos |
| `Guia_de_Estudo_e_Apresentacao.pdf` | guia para estudar e preparar a apresentação (não precisa ser entregue) |
| `tools/gerar_notebook.py` + `tools/limpar_notebook.py` | scripts auxiliares que geraram o notebook e deixaram os textos enxutos (não precisam ser executados; sobrescrevem o notebook) |
| `Roteiro_Apresentacao_Site.pdf` / `Roteiro_Apresentacao_Notebook.pdf` | roteiros de fala para apresentar pelo site ou pelo notebook |

## Como executar
```
pip install -r requirements.txt
copy .env.example .env      # e coloque sua GROQ_API_KEY no .env
jupyter notebook notebooks/wine_quality_mineracao.ipynb
python site/gerar_site.py
```
**Site em http://localhost:3000:** dê dois cliques em `iniciar_site.bat` (no Explorador de Arquivos). Ele sobe o servidor e abre o navegador; para parar, feche a janela preta. Alternativa no terminal: `python -m http.server 3000 --directory site`. O `site/index.html` também abre direto, com dois cliques, sem servidor.

Execute todas as células do notebook. A resposta da LLM já salva é reaproveitada; para chamar a API de novo, use `NOVA_CHAMADA = True` na Etapa 6.2. Sem a chave, a análise roda normalmente.

A chave de API **não** é entregue. **Apague o arquivo `.env` antes de compactar/enviar a pasta.**
