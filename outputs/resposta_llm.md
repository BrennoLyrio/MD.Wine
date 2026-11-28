<!-- modelo: openai/gpt-oss-120b -->
## 1. Principais associações  
- **Correlação de Spearman com a nota** (valor absoluto ≥ 0.15):  
  - *Alcohol* = +0.488 (maior teor alcoólico tende a estar associado a notas mais altas).  
  - *Volatile acidity* = ‑0.387 (acidez volátil maior está associada a notas mais baixas).  
  - *Sulphates* = +0.381 (maior teor de sulfatos acompanha notas mais altas).  
  - *Citric acid* = +0.219, *Chlorides* = ‑0.204, *Total sulfur dioxide* = ‑0.197, *Density* = ‑0.184.  
- Os atributos acima foram os **selecionados** para a modelagem (7 variáveis).  

## 2. Perfil dos vinhos mais bem e mais mal avaliados  
| Faixa | Alcohol | Volatile acidity | Sulphates | Citric acid | Chlorides | Total SO₂ | Density |
|-------|---------|------------------|-----------|-------------|-----------|-----------|---------|
| **Alta (nota 7‑8, n = 184)** | 11.6 | 0.37 | 0.74 | 0.40 | 0.071 | 26.5 | 0.996 |
| **Baixa (nota 3‑4, n = 63)** | 10.0 | 0.68 | 0.56 | 0.08 | 0.08 | 26.0 | 0.997 |

- Vinhos de alta qualidade apresentam **mais álcool e sulfatos**, **menor acidez volátil**, **menor densidade** e **menor cloreto** que os de baixa qualidade.  
- A diferença de citric acid é notável (0.40 vs 0.08), indicando maior presença em vinhos bem avaliados.

## 3. Avaliações inesperadas (exemplos)  
### Acima do esperado (23 casos)  
- **Exemplo 383**: nota 8 vs esperado 5.8; atributos: álcool 9.8 (abaixo da mediana alta), sulfatos 0.82 (acima da mediana alta), citric 0.72 (muito acima). Não é outlier IQR.  
- **Exemplo 927**: nota 8 vs esperado 6.0; álcool 11.8 (acima da mediana alta), sulfatos 0.63 (próximo à mediana alta), total SO₂ 74 (acima da mediana alta). Não outlier.  
- **Exemplo 6**: nota 7 vs esperado 5.1; álcool 10.0 (mediana média), sulfatos 0.47 (abaixo da mediana alta), citric 0.0 (baixo). Não outlier.  
- **Exemplo 434**: nota 8 vs esperado 6.1; álcool 11.0, sulfatos 0.65, citric 0.53. Não outlier.  
- **Exemplo 554**: nota 7 vs esperado 5.1; álcool 10.2, volatile 0.915 (alto), sulfatos 0.65, cloreto 0.143 (alto). **É outlier IQR**.  

### Abaixo do esperado (38 casos)  
- **Exemplo 718**: nota 3 vs esperado 5.8; álcool 9.9, sulfatos 0.86 (alto), citric 0.42, cloreto 0.145 (alto). **Outlier IQR**.  
- **Exemplo 1088**: nota 4 vs esperado 6.8; álcool 12.0 (alto), sulfatos 0.56 (mediano), total SO₂ 10 (baixo). Não outlier.  
- **Exemplo 450**: nota 3 vs esperado 5.7; álcool 8.4 (baixo), sulfatos 0.63, cloreto 0.20 (alto). **Outlier IQR**.  
- **Exemplo 1165**: nota 3 vs esperado 5.4; álcool 9.8, volatile 0.815 (alto), cloreto 0.267 (alto). **Outlier IQR**.  
- **Exemplo 956**: nota 4 vs esperado 6.3; álcool 11.5, sulfatos 0.62, total SO₂ 13 (baixo). Não outlier.  

Os casos acima do esperado costumam apresentar **sulfatos elevados** e, em alguns, **citric acid** alto, enquanto os abaixo do esperado frequentemente têm **volatile acidity** ou **chlorides** elevados e, em alguns, álcool abaixo da mediana alta.

## 4. Outliers físico‑químicos x avaliações inesperadas  
- **Outliers IQR**: 198 amostras (mantidas).  
- **% de avaliações inesperadas entre outliers IQR**: 7.1 % (≈ 14 das 198).  
- **% de avaliações inesperadas entre não‑outliers**: 4.0 % (≈ 47 das 1161).  
- Portanto, avaliações inesperadas são quase **dobro** da taxa observada em amostras que não são outliers, sugerindo alguma relação entre medições atípicas e divergência de nota.

## 5. Hipóteses interpretativas  
- **Hipótese 1** – Vinhos com maior teor alcoólico e sulfatos tendem a receber notas mais altas porque esses compostos podem intensificar percepção de corpo e aroma.  
- **Hipótese 2** – Elevada acidez volátil e cloretos podem reduzir a percepção de qualidade, refletindo nas notas mais baixas.  
- **Hipótese 3** – Algumas amostras com atributos “normais” (não outliers) ainda recebem notas inesperadamente altas ou baixas, possivelmente devido a fatores não capturados pelos 7 atributos (ex.: perfil aromático, técnicas de vinificação).  
- **Hipótese 4** – Outliers IQR podem representar vinhos com características extremas que desafiam a expectativa baseada nos vizinhos, gerando maior frequência de avaliações inesperadas.

## 6. Limitações da análise  
- Correlações de Spearman são **associativas**, não indicam causalidade.  
- Apenas 7 atributos foram considerados; outras 4 medidas do dataset foram excluídas.  
- O método de nota esperada usa distância euclidiana sobre atributos transformados; escolhas de log e padronização podem influenciar o cálculo.  
- A definição de “inesperado” (diferença ≥ 1.5) é arbitrária e pode rotular como inesperado casos que simplesmente refletem variabilidade natural.  
- Outliers foram **mantidos**, o que pode inflar a taxa de avaliações inesperadas.

## 7. Conclusão  
As notas de qualidade estão mais associadas a álcool, sulfatos e citric acid positivos e a volatile acidity, chlorides e total SO₂ negativos. Vinhos de alta qualidade apresentam perfis químicos mais “fortes” nesses sentidos. Avaliações inesperadas ocorrem com maior frequência entre outliers IQR, indicando que medições atípicas podem levar a divergências de percepção. As hipóteses levantadas precisam de validação com dados adicionais e análise multivariada.