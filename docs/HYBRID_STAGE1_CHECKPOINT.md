# ELEVA — inteligência híbrida, execução de 28–29/11/2026

## Estado vigente de 29/11, 01h54 BRT — execução encerrada

Etapas 1 e 2 implementadas e validadas tecnicamente. Suíte final combinada: 341 testes,
296,533 s, OK (2 opcionais ignorados), incluindo os cinco fluxos do Chrome. Depois,
70 testes direcionados, 10,119 s, OK; 15 testes JS, build e verificações Django/migrações
aprovados. Sem novos ensaios pagos ou tarefas desta execução pendentes. Entrega consolidada:
[HYBRID_FINAL_REPORT.md](HYBRID_FINAL_REPORT.md). Custo acumulado US$ 0,03740350,
93 chamadas, sem uso desconhecido. Nenhuma redefinição Codex utilizada/observada.
Os marcos abaixo são históricos; não reiniciar a implementação por eles.

## Marco de 29/11, 00h11 BRT

### Atualização de 29/11, 01h03 BRT — Etapa 2 em validação

Implementados acompanhamento opcional de aulas, propostas/confirmacão de revisões,
tentativas e ajuste de intervalo por resultados informados; início explícito de
atividades; demandas únicas para avaliações, planos e replanejamentos; data opcional
de conhecimento; indicadores e gráfico mensal em Minha evolução; recomendações
construtivas; extrator interno de preparação para pesquisa com consentimento fresco.
Rotina centralizada na agenda; links antigos redirecionam para a área canônica e
para o assistente principal. Questionários concluídos abrem resultados diretamente.

Migrações aplicadas: assistant.0015/0016, calendar_app.0008/0009,
study_plans.0004. Backfill adicionou vínculos a cinco propostas/planos históricos,
sem inventar datas de conhecimento/início ou consumo. Dados anteriores preservados.
23 testes de acompanhamento/indicadores aprovados, incluindo isolamento, CSRF,
confirmação idempotente, histórico, consentimento e distinção entre planejamento
e tempo real. Mais 38 testes de perfil/rotas passaram após as mudanças de navegação.
Chrome novo em execução: aulas→revisão→tentativa→nova proposta, temas, resoluções e
75/90/100/110/125/150% emulados por viewport/DPR. Não declarar esta validação concluída
antes de conferir o log `.cache/learning-browser-tests.log` e inspecionar capturas.

Próximos: corrigir falhas visuais/funcionais do Chrome, ampliar regressão, conferir
integração do contexto de aprendizagem na LLM real (mesmo teto US$ 0,50), revisar
lacunas contra a especificação e finalizar documentação. Nenhuma redefinição usada.

Etapa 1 tecnicamente validada; Etapa 2 iniciada conforme autorização noturna.
Relatório: [HYBRID_STAGE1_REPORT.md](HYBRID_STAGE1_REPORT.md). Validação final:
301 testes / 162,683 s, OK (6 skips); depois 61 testes com os dois fluxos do Chrome
e segurança financeira / 32,409 s, OK. 15 testes JS aprovados.
Semestre e troca pontual também passaram em testes reais da LLM. Cards inspecionados
em três temas e 1440/390/320 px. Cálculo/física/economia tiveram o texto percorrido
pela interpretação, com incerteza explícita para conteúdo visual e fórmulas.
API às 00h08: US$ 0,02468930 acumulados; teto único US$ 0,50, sem recarga/reset.
Nenhuma redefinição Codex usada/observada. Próximo: manter execução local e implementar
lacunas da Etapa 2 (resultados diretos, rotina no agente principal, aulas, revisões,
registro único de demandas, evolução comportamental e prevenção), reutilizando agenda.

As seções abaixo preservam os marcos anteriores; este é o estado vigente.

## Autorização vigente

Início do marco noturno registrado às 23h42 de 28/11/2026 (Brasília).
As duas etapas estão autorizadas, em sequência, até 05h00 de 29/11/2026.
Após 04h50 não iniciar tarefas extensas. Etapa 2 depende da validação técnica
da Etapa 1; não depende mais de aprovação intermediária do usuário.
Até uma redefinição de limites Codex, somente se necessária e identificada
com vencimento em 30/11/2026. Nenhuma redefinição utilizada/observada até este marco.
Sem compra de créditos ou aumento de limites. API: US$ 0,50 cumulativos.

## Estado às 23h42

Etapa 1 em desenvolvimento; não declarar concluída. Alterações anteriores do
usuário preservadas. PostgreSQL é a fonte oficial. Não houve commit/push/deploy.

Implementados: compreensão semântica estruturada em uma chamada; snapshot seletivo
e fresco de contexto; memória cumulativa e proveniência; planejamento determinístico
com tipos semânticos, estratégias configuráveis, intervalo de esforço e capacidade;
propostas versionadas de alterações de agenda/rotina/exceções; validação transacional
reutilizando serviços de domínio; confirmação por texto e botão; aviso de perfil uma
vez por conversa e continuação sem cadastro; fila assíncrona para mensagens com LLM.
Migrações 0013 (propostas) e 0014 (heartbeat), ambas aditivas.

Em validação: recuperação automática de jobs expirados, interrupção pelo chat,
fluxo real de compromissos pessoais, documentos com novo roteamento, testes de navegador.

## Evidências disponíveis

- Baseline: 269 testes, 180,208 s, OK, 5 skips (`.cache/hybrid-baseline-tests.log`).
- Após primeiro marco: 292 testes, 166,295 s, OK, 5 skips (`.cache/hybrid-full-tests.log`).
- 23 testes novos de contratos/isolamento/agenda sem chamadas externas.
- Baseline real: `.cache/hybrid-baseline-real.json` (3 cenários).
- Primeiro ensaio real: `.cache/hybrid-after-real.json`; detectou perguntas redundantes
  e convenção incorreta dos dias. São resultados negativos preservados, não entrega.
- Segundo ensaio: `.cache/hybrid-after-real-v2.json`; planejamento, correção para
  sábado e confirmação textual funcionaram. Compromisso de academia ainda foi
  indevidamente bloqueado pelo escopo; instrução ajustada, falta repetir esse cenário.
- Mediana/P95 do segundo ensaio, n=9: 2021/2921 ms; amostra pequena e heterogênea.
  Não comparar esses agregados diretamente ao baseline de n=3 como ganho comprovado.
- Custos reais e reservas: ledger `LLMCall`, contas inativas sintéticas com prefixo
  `hybrid-stage1-`; custo do experimento usa soma cumulativa desses registros.

## Próxima atividade prioritária

1. Concluir cancelamento/heartbeat e testes direcionados (em execução).
2. Repetir apenas o cenário real de academia, sem repetir cenários aprovados à toa.
3. Validar documentos de áreas distintas pelo fluxo completo; preservar limitações.
4. Testar os cards/ações no Chrome em temas e larguras distintos, inspecionar capturas.
5. Avaliar comparação convencional/LLM/híbrido com restrições idênticas.
6. Rever criticamente requisitos de Etapa 1 e registrar lacunas antes da transição.

## Retomada

Código principal novo: `apps/assistant/dialogue.py`, `user_context.py`,
`calendar_actions.py`, `hybrid_planning.py`, `strategy_catalog.json`, `recovery.py`.
Testes: `tests/test_hybrid_agent.py`. Comando real explicitamente pago:
`manage.py evaluate_hybrid --confirm-paid-test --scenario routine_action`.
Não aumentar o teto cumulativo de US$ 0,50 nem reiniciá-lo ao retomar ou mudar etapa.
Consultar `AGENT_PROGRESS.md` e as especificações novas; textos antigos de pontos
de parada estão superados somente quanto às aprovações intermediárias.
