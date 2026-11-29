# ELEVA — relatório da inteligência híbrida, Etapa 1

Marco técnico de 29/11/2026, Brasília. Desenvolvimento autorizado continua para a
Etapa 2 após a validação; aprovação intermediária foi dispensada pela autorização
[noturna](specifications/AUTORIZACAO_NOTURNA.md). O limite final continua às 05h00.

## Resultado implementado

A LLM compreende intenções, referências, correções, conteúdos e requisitos.
O backend determina esforço, estratégias, distribuição, disponibilidade e ações.
Planejamento e alterações são propostas até a confirmação explícita por texto ou botão.

- Uma chamada estruturada substitui classificação, extração fragmentada e chamadas
  extras de contexto nas conversas usuais. Operações têm esquemas discriminados.
- Memória cumulativa, perguntas pendentes e fatos incrementais persistidos na
  conversa. Correções invalidam prévias antigas, preservando os demais dados.
- Contexto seletivo para planejamento, agenda ou interação simples; somente dados
  da conta atual. Datas dos eventos são entregues à LLM no fuso local explícito.
- Aviso de perfil incompleto uma vez por conversa, estimativas configuradas e
  continuação efetiva sem preenchimento. Perguntas de planejamento exigem somente
  objetivo, prazo, conteúdos e disponibilidade; conhecimento prévio permanece incerto.
- Interpretação conceitual de PDFs preservada, com páginas, questões, conceitos
  implícitos, pré-requisitos, cache privado e retomada de seções restantes.
- Estratégias por natureza do conteúdo; fontes revisadas existentes para prática
  e recuperação. Sequências de implementação e minutos são heurísticas identificadas.
- Intervalo de esforço e carga total declarada, inclusive dez horas. A classificação
  de urgência considera capacidade, prazo, dificuldade, conhecimento desconhecido e
  carga não agendada; não diagnostica procrastinação.
- Planejamento semanal de manutenção semestral, com disciplinas já cadastradas,
  progresso por semana e limite de 500 sessões. Não representa domínio de um currículo.
- Criação, edição, remoção, séries e exceções usam os serviços existentes, transações,
  isolamento, versões, conflitos e auditoria. Não há SQL ou HTML executado pela LLM.
- Troca pontual de estudo escolhe horário localmente, respeita disponibilidade,
  duração, limite diário, dependências e prazo. As outras sessões são preservadas;
  identidade do evento mantém o progresso após a mudança.
- Mensagens generativas entram na fila imediatamente. Heartbeat, recuperação de
  jobs expirados e interrupção liberam o chat sem repetir chamadas pagas. Uma ação
  já aplicada não pode ser apresentada como cancelada por uma corrida de requisições.

## Diagnóstico e decisões

O roteamento anterior pedia conteúdos já presentes e tratava confirmação sem
contexto como assunto externo. O fluxo anterior de rotina não verificava dias e
intervalo de almoço no cenário de trabalho 7h–17h. Perguntas opcionais bloqueavam
planejamentos completos. Os ensaios reais também revelaram convenção errada de
dias, escopo de academia restritivo e mistura entre horário antigo e novo em edições.

Foi escolhido um snapshot construído por requisição a partir do PostgreSQL.
Cache compartilhado exigiria invalidar alterações em agenda, perfil, questionários,
planos e semestre; um JSON persistente paralelo acrescentaria sincronização e
possibilidade de confirmar com dados antigos. Consultas limitadas e seletivas
mantêm a fonte oficial única. O cache de documentos/interpretações continua privado,
versionado e invalidado pelo conteúdo. Memória conversacional não substitui cadastro.

Foram reutilizados o Django, PostgreSQL, worker, cotas, ledger, componentes e temas.
Migrações 0013/0014 são aditivas. Nenhuma reescrita de aplicação, compra, aumento de
limite financeiro, alteração de credenciais, commit, push ou deploy foi realizado.

## Medições e comparação

Dados reproduzíveis: [resultados JSON](experiments/hybrid-stage1-results.json).

Na ablação do mesmo cenário de rotina, n=3 por configuração, a mediana passou de
3036 para 1844 ms e o P95 por posto mais próximo de 6036 para 2022 ms. Chamadas:
2 por resposta no roteamento anterior e 1 no atual. O contexto estruturado aumentou
os tokens: entrada total 3114→5394; saída 302→420 nos três pedidos. É uma troca
medida entre compreensão/contexto e número de chamadas, sem alegação de economia
de tokens. A amostra é pequena e não demonstra significância estatística.

Uma comparação exploratória independente de restrições usou o mesmo objetivo,
disponibilidade, conflito, dez horas declaradas e limites diário/de sessão. Cobertura
da carga sintética de referência: convencional 90%, híbrido 99,17%, LLM isolada 75%.
Os três tiveram zero conflitos e violações de disponibilidade nesse cenário.
Esses números não demonstram superioridade pedagógica: a carga de referência foi
definida para o teste de software, sem avaliação humana cega ou aprendizagem medida.
As primeiras comparações e resultados negativos foram preservados nos artefatos locais.

O tempo até primeiro token não foi medido: não há streaming nesta entrega.
Foram medidos tempos totais, chamadas, componentes, tokens e custos conhecidos.
O cliente recebe o identificador da fila antes da geração, sem esperar pela LLM.

## Validação

- Baseline: 269 testes, 180,208 s, OK, 5 opcionais não executados.
- Marco ampliado: 301 testes, 163,370 s, OK, 6 opcionais não executados.
- 31 testes específicos: memória, isolamento, confirmação, mudanças de disponibilidade,
  conflitos, recorrências, exceções, cancelamento, recuperação, semestre e troca pontual.
- Chrome real: fluxo anterior de plano→confirmação→agenda e novos cards→confirmação
  →continuação sem perfil. LLM simulada nesses testes; backend real e banco temporário.
  Cards conferidos em três temas e 1440/390/320 px; capturas inspecionadas visualmente.
- Testes reais da LLM: trabalho incompleto, prova com conteúdos, confirmação sem
  proposta, correção de disponibilidade, criação de academia, projeto de dez horas,
  semestre e troca de uma sessão. Contas sintéticas inativas, sem dados pessoais reais.
- PDFs reais do corpus local de cálculo, física e economia: texto extraído percorrido
  pela LLM, com conceitos e fontes. Física/economia precisaram de continuação com
  cache. Uma resposta inválida de economia foi registrada e a retomada concluiu o texto.
  Fórmulas, figuras e inferências ainda exigem conferência; texto completo não garante
  interpretação visual completa ou precisão conceitual de todos os itens.

## Custos e limites

Às 00h08 de 29/11, o ledger registrava US$ 0,02468930 para os experimentos desta
autorização, 126033 tokens de entrada e 24172 de saída, sem reservas desconhecidas.
O teto autorizado é cumulativo de US$ 0,50 para ambas as etapas. O valor atual pode
ser consultado pelo prefixo de contas sintéticas `hybrid-stage1-` no ledger.
O controle foi reforçado sob o lock da política para impedir ultrapassagem entre
comandos concorrentes. Custo é estimado com a versão de preços já cadastrada.

Nenhuma redefinição de limite Codex foi utilizada ou observada. Não foi encontrada
uma operação disponível que permita selecionar a redefinição com vencimento requerido.

Limites materiais e de tokens/calls existentes permanecem. Documentos longos podem
precisar de continuação explícita; a interface mostra essa opção e a cobertura real.
O ambiente atual tem contexto de 24000 tokens reserváveis e 20000 caracteres;
políticas menores podem recusar um schema/contexto, sem aumento automático de limite.

Precisão pedagógica, eficácia das adaptações e interpretação dos estudos continuam
dependendo de revisão humana. Não há modelo próprio treinado, diagnóstico, promessa
de aprendizagem ou percentuais de domínio inventados.

## Continuidade

Validação técnica final às 00h11: 301 testes em 162,683 s, OK, seis opcionais
ignorados (`.cache/hybrid-stage1-final-tests.log`). Em seguida, 61 testes direcionados
em 32,409 s, OK, incluindo os dois fluxos reais do Chrome, o teto cumulativo da API
e perguntas de replanejamento (`.cache/hybrid-stage1-final-browser.log`).
15 testes JavaScript aprovados. Etapa 1 tecnicamente validada para a transição;
limitações científicas e de generalização acima continuam explícitas.
Etapa 2 iniciada autonomamente conforme autorização noturna.
