# Agenda e central de execução

Pedido vigente: [ajustes e continuidade autorizada](specifications/AJUSTES_PERFIL_E_NOVA_AGENDA.md),
complementando a [especificação original](specifications/PERFIL_PROGRESSIVO_E_AGENDA.md).
A aprovação intermediária foi dispensada pelo usuário; a próxima avaliação é da
entrega completa. Não houve reformulação conversacional do agente ou da administração.

## Acesso e utilização

| Endereço | Função |
| --- | --- |
| `/agenda/` | Meu dia, linha do tempo, filtros, checks e indicadores reais |
| `/agenda/?view=week` | Sete dias, horários, compromissos e disponibilidade declarada |
| `/agenda/?view=month` | Organização mensal; selecionar uma data abre Meu dia |
| `/agenda/?view=commitments` | Pesquisa, período, categoria, situação, recorrência e paginação |
| `/agenda/?view=routine` | A mesma rotina do perfil, com configuração manual ou assistida |
| `/agenda/eventos/novo/` | Compromisso, tarefa, estudo, prova, entrega, aula, pausa ou pessoal |
| `/agenda/eventos/<id>/` | Checklist, execução parcial, minutos informados, dificuldades e percepção |
| `/planos/<id>/` | Objetivo, prazo, dias restantes, progresso, etapas e sessões vinculadas |

O cadastro de rotina oferece repetição semanal, vigência explícita, dias visuais,
atalhos e segundo período para intervalos. Compromissos fixos não exigem conclusão.
Na agenda semanal, atividades flexíveis podem ser arrastadas com confirmação;
edição manual também está disponível. Séries, eventos fixos e sessões do planejador
conservam suas restrições. Conflitos e versões desatualizadas não alteram horários.

O mês omite compromissos habituais para manter legibilidade; consulte semana/dia.
As células usam limite compacto e expansão de itens adicionais. A API retorna até
1000 registros por intervalo, com aviso quando a cobertura é limitada.

## Execução e integridade

`Event.study_task` é um vínculo único à atividade existente de um plano. Conclusão,
situação e título são sincronizados nos dois sentidos. Parcial não conta como
concluído. Checklist acompanha subetapas sem concluir silenciosamente a sessão.
Conclusão não comprova domínio de conteúdo ou conquista definitiva do objetivo.

Minutos realizados permanecem desconhecidos até serem informados. Nunca se converte
tempo previsto em realizado. Os indicadores mostram soma informada e quantidade de
registros sem informação. Limpar o campo retorna a desconhecido. Tempo previsto
considera a interseção com o dia; tempo informado é atribuído ao dia de início da
atividade, sem inventar uma repartição entre dias.

Agendar/reagendar não altera o prazo da atividade. O horário precisa respeitar o
período do plano e o prazo da tarefa. Atrasos são indicados sem classificar
automaticamente a atividade como não cumprida. O usuário pode marcar concluída,
parcial, adiada ou não cumprida e informar dificuldades/percepção opcionalmente.

Pedidos de replanejamento registram o motivo, sem alterar o calendário. Reenvios
idênticos de pedidos pendentes não inflam a contagem; a revisão pode ser concluída
explicitamente. Para aplicar novos horários, edite uma atividade flexível ou revise
e confirme uma proposta pelo fluxo existente da ELEVA. Não há novo agente ou
consulta paga automática nesta operação.

Ocorrência recorrente editada é preservada em alterações da série; exclusões
individuais geram exceções. Excluir uma série preserva ocorrências alteradas como
eventos independentes. Disponibilidade parte somente de AvailabilityWindow e
subtrai ocupações. Uma lacuna na agenda nunca vira disponibilidade presumida.

## Integrações e dados

- `Event`: execução, flexibilidade, prioridade, minutos, dificuldade, percepção,
  vínculo à tarefa e chave idempotente de criação.
- `ActivityChecklist`: subetapas pertencentes ao mesmo evento/usuário.
- `ExecutionRecord`: ação, data, proveniência e estados antes/depois, sem inferir
  aprendizagem, saúde ou causalidade. Relações anuláveis preservam histórico.
- `ReplanningRequest`: pedido explícito, motivo e situação da revisão.
- `StudyTask.execution_state`: compatível com completed; migração preserva
  conclusões existentes. `StudyPlan` mantém objetivo, prazo e formação opcional.
- `EducationEnrollment`: fonte única para múltiplas formações, tipo, situação e
  principal. Catálogo local de sugestões pesquisáveis e entrada livre; não é
  registro oficial de acreditação. Períodos/planos referenciam o mesmo cadastro.

Novas confirmações de propostas do assistente somente vinculam seus eventos ao
módulo de planos. Não há mudança conversacional ou novas chamadas ao provedor.
`python manage.py link_confirmed_plans` informa propostas antigas sem vínculo;
`--apply` cria vínculos idempotentes, sem recriar eventos ou usar IA. Propostas
substituídas pausam o plano anterior.

O Início usa os registros reais depois da conclusão das sete etapas do perfil,
com atividades, compromissos, avaliações, planos e tempo informado. A evolução do
perfil separa os status registrados de autorrelatos e mostra os últimos 30 dias.
Não há modelo preditivo, treinamento automático ou consentimento presumido.

## Segurança e visual

Escritas: autenticação, POST, CSRF, proprietário da sessão e relações da própria
conta. Páginas privadas são no-store. Alterações usam bloqueios curtos e versão do
evento; a chave de criação impede repetir o mesmo formulário. Sobreposição manual
exige confirmação visível; drag and drop recusa conflito e reverte movimentos não
confirmados. A agenda não envia perfil, conversas ou documentos à IA.

Sidebar global centralizada em app.js/shell.css: expandida a partir de 1440 px,
compacta de 768 a 1439, oculta no celular. Assistente/agenda iniciam compactos sem
sobrescrever preferência manual. Em telas intermediárias a expansão é sobreposta,
com Escape, backdrop, foco contido e conteúdo inerte. Ícones possuem rótulos/tooltips;
não há expansão por hover. Agenda tem navegação contextual própria, adaptada no
celular. Rolagem horizontal semanal fica dentro do calendário. Temas e logo oficial
preservados, com barra preta no New Horizon.

## Arquivos e migrações

- Academics.0003 e accounts.0006/0007: formações e opção adicional de graduação
  em andamento, preservando o significado do valor legado “Ensino superior”.
- Study_plans.0002/0003: vínculos, situação e preservação de conclusões.
- Calendar_app.0005/0006/0007: execução, checklists, revisão e idempotência.
- Serviços: `apps/calendar_app/agenda.py`, `execution.py`, `activity_forms.py`,
  `activity_views.py`; modelos, URLs e views existentes integrados.
- Planos: `apps/study_plans/integration.py`, models/forms/views e detalhe;
  gancho de dados em `apps/assistant/actions.py`.
- UI: `templates/calendar/`, `templates/study_plans/detail.html`, perfil/Início,
  `static/css/agenda.css`, `static/js/calendar.js` e shell global.
- Questionários: [metodologia, pontuações e compatibilidade](QUESTIONARIOS_V2.md).

## Testes e limites

Testes de domínio: `tests.test_agenda`, `tests.test_profile_adjustments`, regressão
de perfil/rotina e testes existentes. Chrome: `RUN_AGENT_BROWSER=1` com
`tests.test_agenda_browser` e `tests.test_profile_browser`. Dados sintéticos ficam
no banco temporário; capturas `.cache/agenda-*.png` e `.cache/profile-*.png` são QA,
não dados de produção. Custos reais não são necessários para esses fluxos.

Limites: questionários próprios ainda sem validação psicométrica; catálogo sugestivo;
recorrência semanal com vigência (não RRULE ilimitada); mês omite rotina habitual;
pedidos de revisão não aplicam novos horários automaticamente. Evolução científica,
conversacional do agente, hábitos e administração continuam fora desta entrega.
