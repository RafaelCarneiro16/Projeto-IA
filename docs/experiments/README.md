# Avaliação exploratória dos materiais — 28/11/2026

O [manifesto](materials.json) contém três PDFs reais de cursos do MIT OpenCourseWare:
Cálculo diferencial (7 páginas), Cinemática (6) e Estatística aplicada à Economia (4).
Os arquivos baixados ficam em `.cache/academic-corpus/`, fora do Git. As referências
preliminares de conceitos e pré-requisitos estão explicitamente pendentes de revisão
humana independente; não foram certificadas por um professor.

## Execução e resultados

O usuário autorizou explicitamente até **US$ 0,05** para o conjunto de avaliações.
O gasto total real estimado registrado, **incluindo diagnósticos que falharam**, foi
**US$ 0,01510240** (13 chamadas). Não houve compra de créditos, alteração do saldo
autorizado ou aumento de orçamento financeiro. Todas as chamadas tiveram uso informado.

O [resumo de resultados](results.json) registra fontes, hashes, páginas, conceitos,
questões/alíneas e estados das duas abordagens. Os três materiais terminaram com
todos os trechos de texto processados; a comparação direta com a LLM também terminou
nos três. Isso não comprova interpretação integral das representações visuais.

Foram comparados exploratoriamente:

1. Extração e correspondência lexical local (zero tokens/custo externo).
2. LLM direta com o texto completo, conhecimentos, questões e relações de pré-requisito.
3. Interpretação estruturada, validação de fontes, fechamento e agrupamento local,
   cache e metadados de cobertura da ELEVA.

A comparação direta tem uma saída mais resumida. Na execução final, a arquitetura
híbrida reaproveita cache aquecido. Portanto **não é um estudo controlado**, e os
tempos finais não são comparáveis como prova de superioridade de uma abordagem.
Correspondência por nomes/aliases é apenas um proxy: diferenças de granularidade
fazem conceitos corretos aparecerem como não mapeados. Eles devem ser revisados,
não classificados automaticamente como erros.

## Falhas reais encontradas e corrigidas

- Resposta estruturada truncada pelo limite de saída de uma resposta curta:
  saída de interpretação separada/configurável, seções menores e diagnóstico explícito.
- A LLM reconstruiu o símbolo de derivada de uma fonte mal extraída, tornando a
  citação diferente do texto original: seleção de trechos por ID e citação literal
  obtida diretamente pelo backend, sem confiar em transcrição do modelo.
- Pré-requisitos foram nomeados sem nós correspondentes: fechamento determinístico,
  com fonte herdada e alta incerteza, sem inventar descrições acadêmicas detalhadas.
- Um material exigiu mais seções que o limite da interação: retomada do cache parcial
  sem repetir as seções concluídas, preservando cotas e saldo.
- PDF de Economia retornava caracteres corrompidos com comprimento suficiente para
  passar pela checagem antiga: detecção de corrupção e OCR local recuperaram o texto.

## Reproduzir

Baixe os PDFs dos links exatos do manifesto para os caminhos indicados. Para executar
somente a extração e o baseline local, sem chamada externa:

```powershell
.\.venv\Scripts\python.exe manage.py evaluate_materials docs/experiments/materials.json --output .cache/local-evaluation.json
```

A execução paga é separada e não deve ser repetida automaticamente. Depois de uma
nova autorização específica, informe uma conta ativa e o teto aprovado:

```powershell
.\.venv\Scripts\python.exe manage.py evaluate_materials docs/experiments/materials.json --output .cache/paid-evaluation.json --confirm-paid-test --compare-direct --user ID_DA_CONTA --max-cost-usd 0.05
```

O teto deste comando só pode restringir, nunca ampliar o orçamento global.
Ao repetir diagnósticos, desconte o que já foi gasto da autorização acumulada.
Os relatórios detalhados desta sessão permanecem em `.cache/academic-corpus/paid-evaluation*.json`;
o arquivo `paid-evaluation-repair.json` documenta o reuso local de uma resposta real.
As chamadas/custos também estão no painel administrativo.

## Pendências de avaliação humana

### Execução híbrida de 28–29/11/2026

O ensaio das duas etapas teve autorização separada de US$ 0,50 cumulativos,
encerrada com US$ 0,03740350 registrados em 93 chamadas. Não amplia a autorização
para repetir os comandos acima. Os resultados finais estão em
[hybrid-night-results.json](hybrid-night-results.json) e no
[relatório de entrega](../HYBRID_FINAL_REPORT.md). O relatório
[hybrid-stage1-results.json](hybrid-stage1-results.json) preserva o marco anterior.

Um formato inválido e uma pergunta repetida constam dos resultados negativos;
comparações são exploratórias e não demonstram eficácia pedagógica.

Revisar referências por questão (conteúdos exigidos versus complementares), citações,
inferências, pré-requisitos e conceitos omitidos/indevidos. Conferir diagramas e fórmulas
nos PDFs originais. Produzir estimativas independentes de esforço por conteúdo, rubrica
cega de qualidade do plano e avaliação de resultados reais com estudantes.

Os coeficientes do planejador não foram ajustados para aparentar eficácia sem essas
referências. Tempos continuam experimentais; testes de conflitos, disponibilidade e
dependências verificam restrições de software, não eficácia pedagógica.
