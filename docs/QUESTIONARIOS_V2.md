# Questionários independentes — metodologia v2

Versão reproduzível: `eleva-context-v2`, em `apps/accounts/questionnaires.py`.
São questionários próprios de autorrelato, sem validação psicométrica ou uso clínico.
Não medem probabilidades, capacidade individual comprovada ou causalidade.

## Instrumentos e compatibilidade

- Conhecendo você: 28 itens (B01, B02, B08 e P01–P25), misturando situações,
  frequência e concordância. Os textos B01/B02/B08 não mudaram; respostas são reutilizadas.
- Como você aprende: 15 itens (Q01–Q12 e B04/B10/B12). Todos os textos e códigos
  anteriores desses itens são preservados, inclusive respostas múltiplas Q01.
- As outras respostas históricas continuam guardadas, mas não são reinterpretadas
  como respostas a perguntas novas. Pxx são chaves inéditas. Cada avaliação pode
  ser refeita independentemente, arquivando o retrato anterior no histórico privado.
- Qxx continuam em StudyStyleAnswer, Bxx/Pxx em BehavioralAnswer. Sem tabela
  paralela com cópias das mesmas respostas. O motor existente continua acessando
  os códigos originais; novos percentuais não alteram o planejamento automaticamente.

## Cálculo local transparente

O código de uma alternativa é inteiro de 1 a 5. Frequência e concordância seguem
a ordem exibida. Alternativas situacionais usam codificação ordinal experimental
explicitamente exposta no arquivo, sem alegação de distâncias psicométricas iguais.
Para cada dimensão, `dimensions` associa o item com direção +1 ou -1.

- Direção +1: `(resposta - 1) / 4 × 100`.
- Direção -1: `(5 - resposta) / 4 × 100`.
- Dimensão: média simples dos itens válidos respondidos, arredondada ao inteiro.
- Resultado só é exibido com pelo menos dois itens e 60% dos itens da dimensão
  (`max(2, ceil(total × .6))`). Não se preenchem nem imputam valores ausentes.
- Todos os itens elegíveis têm participação igual. Não há pesos aprendidos,
  probabilidades ou coeficientes de confiabilidade inventados.
- Faixas da interface: 0–33, 34–66 e 67–100. Convenção descritiva experimental,
  não pontos de corte clínicos ou limiares estatisticamente estabelecidos.
- Adiamento e distração são dimensões de dificuldade; nas demais, maior pontuação
  representa recurso relatado. O resumo usa essa direção e apenas resultados elegíveis.

Não se compara um usuário a uma população de referência. Barras não permitem
concluir desempenho futuro nem devem ser usadas como diagnóstico ou classificação
fixa. A estrutura retornada inclui versão, origem, cobertura e ausência de validação.

## Fundamentação e limites

Consultados os dossiês científicos locais já existentes, mantendo sua distinção entre
evidências revisadas e pendentes; o texto processado de Dunlosky também já foi
consultado na etapa anterior. Nenhuma nova evidência foi aprovada automaticamente.

| Dimensões | Base temática existente | Limite |
| --- | --- | --- |
| Procrastinação, motivação, iniciativa, frustração | Steel 2007 (ART-003) | Associações agregadas não validam os itens, alternativas ou interpretação individual. Perfeccionismo e reações cotidianas são exploração contextual. |
| Organização, consistência e gestão do tempo | Aeon et al. 2021 (ART-004) | Não converter correlações em coeficientes do planejador. |
| Concentração, ambiente, interrupções e estudo | Dunlosky 2013 (ART-001), Plant 2005 (ART-011) | Não são testes validados de atenção ou autocontrole digital; itens digitais são exploratórios. |
| Retomada, hábitos declarados, passos e adaptação | Gollwitzer/Sheeran 2006 (ART-012) | A literatura de intenções de implementação não valida uma escala de adaptabilidade ou persistência. |
| Cansaço, pausas e retorno | Albulescu et al. 2022 (ART-014) | Autorrelato contextual, sem inferir saúde ou diagnosticar sobrecarga. |
| Recuperação, revisão e exercícios | ART-001, Cepeda 2006 (ART-002), Karpicke/Roediger 2009 (ART-009) | Preferências e declarações não comprovam domínio ou eficácia individual. |
| Formatos preferidos | Pashler 2008 (ART-006) | Não classificar estilos fixos de aprendizagem nem alegar ganho ao combinar ensino ao formato. |

O mapeamento item/dimensão e a codificação de cenários são decisões de produto
experimentais, não uma metodologia extraída integralmente dos artigos. Sua validação
independente é uma pendência acadêmica. Resultados de aprendizagem exibem as
respostas, separadamente dos indicadores comportamentais.

## UX, privacidade e testes

Uma pergunta por página; seleção autosalva via POST/CSRF, navegação, pular,
retomar e refazer. Falha de salvamento é visível e impede navegar silenciosamente
para a próxima pergunta. A alternativa sem JavaScript usa o formulário normal.
Progresso é calculado por respostas válidas, com sete etapas independentes no Início.
Preferências e hábitos preservam os limites legados no banco, sem mostrar ou exigir
duração, limite diário ou meta semanal. A nova seção contém turno, ambiente e formatos.

Testes: `tests.test_profile_adjustments`, `tests.test_profile_browser` e regressão
do projeto. Nenhuma chamada paga é necessária para respostas, resultados ou cursos.
