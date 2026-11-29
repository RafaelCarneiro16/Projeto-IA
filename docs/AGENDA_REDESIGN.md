# Redesign de Minha Agenda — registro de verificação

## Referência e estado inicial

29/11/2026. Referência: `C:/Users/Rafael/Downloads/ELEVA_Referencias_Agenda.pdf`, seis páginas lidas e renderizadas em `.cache/agenda-reference/`. As instruções do pedido prevalecem sobre os exemplos e dados ilustrativos do PDF. Implementação local, sem publicação nem chamadas pagas. Checkout inicial limpo, HEAD `d924105`.

Antes de modificar a implementação, foram inspecionados os templates, serviços, modelos, rotas e consumidores abaixo. Referência: **128 testes em 159,105s, OK, um teste opcional de navegador de temas desativado** (`.cache/agenda-redesign-baseline.log`). Inclui jornadas Chrome de agenda, perfil e aprendizagem. As capturas reais das cinco views anteriores foram inspecionadas e preservadas em `.cache/agenda-before/`. O mapeamento e a execução de referência precederam as alterações da implementação.

## Mapa dos registros e consumidores

| Integração | Origem → agenda | Agenda → origem | Contratos preservados / verificação necessária |
|---|---|---|---|
| Assistente | CalendarProposal e PlanProposal só aplicam após confirmação; `attach_confirmed_proposal` vincula sessões, tarefas e metas | Contexto recupera Event, rotina, disponibilidade, tarefas e execução atuais | UUID, versão, operações, confirmação atômica e idempotente; interpretação simulada nos testes locais |
| Planos | StudyTask altera título/estado do Event vinculado | Event.save sincroniza título/estado da tarefa, progresso derivado por StudyPlan.progress | OneToOne study_task, prazo da tarefa, período do plano, solicitação de replanejamento |
| Metas | DailyGoal referencia uma única StudyTask; data acompanha prazo quando não agendada | Event.save atualiza data da meta ao início da sessão | Meta não deve aparecer como obrigação adicional à mesma sessão/tarefa |
| Semestre | Subject / avaliações / aulas usam Event | Provas e entregas atualizam demanda; acompanhamento referencia a mesma aula | category, subject_id e rotas acadêmicas |
| Perfil | RoutineCommitment materializa Event; AvailabilityWindow informa planejamento | Editar ocorrência define override; configuração salva preferências no perfil | save_series/remove_series/RoutineException, questionários e disponibilidade explícita |
| Acompanhamento | Início e checklist nos detalhes do Event | set_status / task_status gravam ExecutionRecord e sincronizam tarefas | Tempo desconhecido continua null; conclusão não equivale a aprendizagem |
| Revisões | Reflection gera proposta; confirm_review cria Event somente com confirmação | Resultado cria ReviewAttempt e nova recomendação opcional | Controle de versão, horário candidato e regras de disponibilidade |
| Evolução | Métricas consultam Event, ExecutionRecord e resultados | Mudanças de estado/tempo e início entram no histórico | Sem duplicar obrigação vinculada e sem inferir tempo ausente |
| Navegação e temas | appShell e tokens semânticos globais | Agenda compacta não deve substituir preferência global | Cinco views, parâmetros date/filter, IDs/data attributes e temas existentes |
| Segurança | Usuário autenticado determina todos os querysets | Escritas exigem proprietário, CSRF e serviços transacionais | Endpoints atuais, conflito, versão antiga e isolamento entre usuários |

## Problemas anteriores identificados na inspeção

1. Dia: quatro indicadores, objetivo depois dos indicadores, plano vencido pode ocupar “Próximo objetivo”; metas e tarefas sem sessão podem se repetir. Filtros não consultam as metas.
2. Semana: mensagem promete arrastar; objetos recebem `editable`, mas `durationEditable` permanece desativado. Altura usa constante `innerHeight-320`.
3. Mês: exclui séries, mas não possui filtro nem marcadores derivados de prazo/meta/plano.
4. Compromissos: lista de cards de ocorrências, sem tabela ou distinção de uma série única.
5. Rotina: colunas de cards, sem posicionamento temporal; não atende ao eixo de horários exigido.
6. Barra global: resize recalcula colapso e desfaz expansão manual na agenda.
7. Dois métodos `StudyTask.save`: o segundo substituía o primeiro, perdendo sincronização automática da data da meta ao editar tarefa fora do assistente. **Reproduzido antes da correção** (`.cache/agenda-redesign-prior-defects.log`, falha na comparação da data). Correção: um único método transacional; meta usa a data da sessão vinculada ou, sem sessão, o prazo da tarefa.
8. `save_series` recriava ocorrências passadas sem observações. **Reproduzido antes da correção** (mesmo log: `Event.DoesNotExist` ao consultar o ID antigo). Correção: passado também é preservado como ocorrência individual, mantendo ID, início e término. Teste de regressão acompanha edição da série.

## Implementação

- Meu dia: título e data, objetivo futuro com etapas/progresso/link, três indicadores na mesma base de minutos planejados, tempo real separado e desconhecidos preservados. Durações que cruzam a meia-noite são recortadas por dia. Metas sem sessão e tarefas sem horário não duplicam sessões vinculadas; metas vencidas continuam acessíveis como tarefas pendentes.
- Minha semana: FullCalendar com 24 horas acessíveis por rolagem, disponibilidade declarada, marcadores sem duração, altura calculada pela posição real do componente. Arraste e duração usam o endpoint de movimentação existente, com confirmação, versão e rollback visual; serviços do planejador e séries continuam protegidos.
- Calendário: foco inicial em avaliações, revisões e prazos; filtro aplicado ao queryset completo, não a um lote previamente cortado. Plano/tarefa/meta aparecem como projeções somente de leitura, sem criar Event. O limite de 1000 itens é sinalizado.
- Compromissos: tabela responsiva, pesquisa, período, categorias incluindo tipos de rotina, recorrência, estado e paginação preservando parâmetros. Uma linha por série normal; exceções separadas. Menu distingue ocorrência e série. Duplicação abre formulário novo, sem salvar automaticamente nem copiar tarefa, meta, resultados, execução ou identificadores da proposta.
- Minha rotina: grade semanal temporal do FullCalendar, com períodos proporcionais e continuação de domingo à noite na segunda. Séries e vigências continuam acessíveis abaixo da grade; editor de disponibilidade, exceções em datas reais e entrada no assistente principal preservados. Não há segundo chatbot, inferência de disponibilidade nem exclusão automática de feriados/férias.
- Navegação: data mantida entre views, Hoje usa o comportamento/data local, navegação contextual compacta em mobile. Expansão manual da barra global resiste a resize desktop sem sobrescrever a preferência global anterior.

### Arquivos principais

`apps/calendar_app/agenda.py`, `presentation.py` e `views.py`: consultas/projeções; `activity_views.py` e `routine_views.py`: duplicação editável. `routine_services.py` e `apps/study_plans/models.py`: correções localizadas dos dois defeitos anteriores. Rotas e relações existentes preservadas, sem migração.

`templates/calendar/views/`: componentes das cinco views. `base.html`, `activity_row.html`, `daily_goals.html`, `routine_week.html`, `activity_form.html`: composição e acesso aos fluxos anteriores. `static/css/agenda.css`, `static/js/calendar.js`, `static/js/app.js`: apresentação, calendário e navegação.

`tests/test_agenda_redesign.py`, `tests/test_agenda_browser.py`, `scripts/agenda-redesign-browser-flow.mjs`: verificações adicionais e jornadas. O executor de Chrome existente ganhou perfis temporários de zoom; não altera o perfil do navegador do usuário.

## Zoom real e resoluções

Primeira verificação de zoom real aprovada nos seis fatores: `.cache/agenda-redesign-zoom.log` e `.cache/agenda-zoom-{75,90,100,110,125,150}.json`. O Chrome recebeu uma preferência de zoom no perfil temporário, **sem** `Emulation.setDeviceMetricsOverride` nesse teste. Foram conferidos `devicePixelRatio` igual ao fator, `visualViewport.scale=1`, CSS `zoom=1`, largura interna variando inversamente ao fator e ausência de overflow da página. Isso é separado dos testes de viewport/DPR anteriores. A suíte final repete a verificação com registros de exemplo isolados.

Referência técnica do formato da preferência: [código do Chromium, ChromeZoomLevelPrefs](https://chromium.googlesource.com/chromium/src/+/lkgr/chrome/browser/ui/zoom/chrome_zoom_level_prefs.cc).

Viewport: 1920×1080, 1440×900, 1024×768, 768×1024, 390×844, 320×740; New Horizon, claro e escuro, nas combinações enumeradas no script. Não é afirmado um produto cartesiano de todos os temas com todas as dimensões. Grades de sete dias conservam texto legível e rolagem horizontal localizada em mobile.

## Critério de conclusão

Só será declarado concluído depois das jornadas funcionais e inspeção visual das cinco views, com matriz final de resultado e pendência por integração. Teste ausente não será marcado aprovado. Viewport e DPR não serão apresentados como zoom real do navegador. O Luna real não será validado sem nova autorização específica.

## Verificações intermediárias e correções

- Baseline: 128 testes, OK, um opcional desativado; antes de alterar a implementação.
- Reprodução dos dois defeitos anteriores: dois testes falharam no código anterior; ambos passaram depois da correção.
- Primeira rodada dirigida: 61 testes; uma asserção dependia do título anterior das metas. O título “Metas deste dia” foi mantido com complemento “sem horário”.
- Primeiras jornadas Chrome: dois testes, OK; depois uma jornada adicional confirmou arraste com mouse, cancelamento e redimensionamento.
- Primeira verificação de zoom real: um teste com seis subcasos, OK.
- Primeira suíte ampla: **388 testes, três falhas e um teste opcional ignorado** (`.cache/agenda-redesign-full.log`). Não é apresentada como aprovada. Causas: texto anterior do atalho da rotina (consumidor atualizado para o texto solicitado e URL validada); Enter enviado sem caractere no CDP (a automação foi corrigida, sem alterar a interação da interface); teste global de temas exigia `canvas` no Assistente embora `HEAD:static/css/assistant.css` já definisse `background:var(--surface)`. O teste passou a conferir as cores exatas de `surface` nessa página e de `canvas` nas demais, sem modificar o CSS do Assistente nem as paletas.
- A verificação nova de isolamento no Chrome usa um segundo usuário real de teste e um evento privado existente, e confere que tentativa de conclusão não o altera. Não se baseia apenas em um ID inexistente.

Após as correções, **18 verificações direcionadas passaram em 84,249s** (`.cache/agenda-redesign-corrections.log`): 15 testes novos de domínio/projeções, a jornada completa nova no Chrome, a jornada global de temas e o atalho da rotina. A suíte completa final está sendo repetida no código estabilizado.

Rodada ampla seguinte: 389 testes em 430,376s; uma falha na automação e um benchmark opcional ignorado (`.cache/agenda-redesign-final.log`). A automação lia a posição otimista do bloco e começava uma segunda movimentação antes de o redimensionamento anterior retornar a nova versão. O backend recusou corretamente a versão antiga com 409, sem perda de dados. A jornada passou a aguardar a versão persistida e o fim da atualização do calendário. Nenhuma proteção de versão foi removida. A repetição também cobre rotina das 23h às 06h e a continuação de domingo para segunda.

Repetição dirigida: **uma jornada Chrome, OK em 52,498s** (`.cache/agenda-redesign-night-and-persistence.log`), incluindo sono 23h–06h, visualização da continuação após meia-noite, dois períodos de trabalho, confirmação/cancelamento/redimensionamento e espera da versão persistida antes da operação seguinte.

**Aceitação ampla: 389 testes em 468,069s, OK, um benchmark opcional ignorado** (`.cache/agenda-redesign-acceptance.log`). Todos os navegadores opcionais de agenda/assistente/perfil/aprendizagem/temas foram habilitados. O único caso ignorado é o benchmark explícito de PDFs de 700 páginas, fora do escopo deste redesign.

Dois casos adicionais dirigidos fecham as datas: mover a sessão para outro dia deve mover a meta sem reescrever prazos da tarefa/plano; consultar um dia histórico não deve transformar um prazo já vencido em “próximo objetivo”. O objetivo usa como referência a mais recente entre hoje e o dia consultado; em consultas futuras, prazos anteriores são identificados como anteriores à data consultada, sem declarar vencimento atual. **35 testes dirigidos finais, OK em 33,291s** (`.cache/agenda-redesign-last-regressions.log`), cobrindo os 17 novos testes de domínio e os 18 testes anteriores de agenda.

## Fechamento da validação local

Implementação pronta para revisão visual do usuário, sem integração afetada conhecida quebrada nos casos executados. A aceitação ampla passou, e as alterações finais de datas passaram na repetição dirigida. Não foram feitas alterações de modelo de IA, configuração de custo, chamadas pagas, publicação ou commit.

- Django: suíte ampla de 389 casos, OK, um benchmark de documentos ignorado; mais 35 casos dirigidos após os últimos ajustes (inclui repetição dos anteriores). Os dois casos novos de datas não estavam na descoberta inicial da suíte ampla.
- Navegador: nove métodos de teste Chrome na aceitação, incluindo seis subcasos de zoom real. Agenda, assistente, cartões contextuais, perfil, aprendizagem e temas. Arraste, redimensionamento, confirmação, cancelamento e conflito usam gestos/diálogos reais; verificações do protocolo complementam as jornadas.
- JavaScript: 15 testes, 15 passaram; `npm run build` aprovado. Logs `.cache/agenda-redesign-js.log` e `.cache/agenda-redesign-build.log`.
- Django check, `migrate --check`, `makemigrations --check --dry-run` e `git diff --check` sem problemas. Sem migrações novas ou pendentes. Saúde local HTTP 200 após as verificações.
- Capturas finais de página inteira foram atualizadas após a jornada aprovada, nos viewports informados. A galeria e seus arquivos locais foram conferidos.
- Limites explícitos: interpretação do Luna real não reavaliada; benchmark de PDFs de 700 páginas não executado; aprovação estética do usuário ainda pendente. Nenhum desses itens é apresentado como teste aprovado.

## Matriz de preservação

Resultados abaixo referem-se aos casos executados e às contas isoladas de teste. A última suíte completa será registrada na seção de fechamento.

| Funcionalidade | Verificação executada | Resultado | Pendência |
|---|---|---|---|
| Assistente IA | Propostas corrigidas/substituídas, prévia sem gravação, confirmação explícita repetida sem duplicação; fluxo no Chrome; contexto atual lê eventos, tarefas, metas e execução após alteração na agenda | Integração e persistência aprovadas nos casos simulados | Interpretação do Luna real não reavaliada; nenhuma chamada paga autorizada para este pedido |
| Planos de Estudo | Agenda conclui/reabre/parcializa tarefa e muda progresso; reabrir pela tela do plano atualiza a sessão; criação de sessão vinculada não duplica tarefa; prazos/versões do planejador protegidos | Aprovado nos testes de serviço e Chrome, nos dois sentidos | Nenhuma falha aberta nos casos verificados |
| Metas diárias | Meta sem sessão não inventa Event; tarefa/meta/sessão não se repetem como obrigações; filtros; prazo da tarefa atualiza meta sem sessão, movimentação da sessão atualiza dia da meta; meta vencida continua acessível | Aprovado, com correção do defeito anterior de data | Nenhuma falha aberta nos casos verificados |
| Meu Semestre | Chrome cria prova pela origem com disciplina; agenda mostra o mesmo registro; correção para entrega e título pela agenda reaparece no Semestre; aula continua com acompanhamento/revisão | Aprovado, nos dois sentidos aplicáveis | Nenhuma falha aberta nos casos verificados |
| Meu Perfil | Chrome salva rotina com períodos separados; agenda reflete estrutura/ocorrências; edição de ocorrência conserva exceção ao editar série; disponibilidade salva pelo editor da agenda; retomada/respostas/resultados de questionários preservados | Aprovado; IDs/horários passados também protegidos por regressão automatizada | Nenhuma falha aberta nos casos verificados |
| Acompanhamento | Registrar início, checklist, parcial com 25 minutos/dificuldade, concluir e reabrir; persistência após recarga; ExecutionRecord; ausência de tempo permanece desconhecida | Aprovado em serviço e Chrome | Nenhuma falha aberta nos casos verificados |
| Revisões | Aula → relato → recomendação → prévia/horário → confirmação → Event → início → resultado de prática → próxima proposta; resultado não cria nova sessão sem confirmação | Aprovado na jornada Chrome de aprendizagem e nos testes de serviço | Nenhuma falha aberta nos casos verificados |
| Evolução | Ações de início/execução na agenda alimentam tempo informado e histórico; testes conferem métricas e contexto do agente; tela aberta após jornada de revisão; atividades parciais não viram conclusão | Aprovado no escopo descrito | Não é validação científica das heurísticas nem medição de domínio |
| Navegação e temas | Cinco views; restauração da preferência global ao sair; expansão manual resiste a resize desktop; contexto mantém data; teclado Enter/Tab no menu e Escape na navegação; temas claro/escuro/New Horizon e preferência entre páginas; zoom real nos seis fatores | Aprovado nas combinações registradas | Revisão estética final do usuário |
| Autenticação e permissões | Chrome tenta ler e concluir evento existente de outro usuário: 404 e registro privado intacto; testes cobrem CSRF, proprietário de relações, métodos HTTP, versão antiga, duplicação e conflitos | Aprovado nos casos executados | Nenhuma falha aberta nos casos verificados |

## Capturas e revisão visual

[Abrir galeria das cinco telas](evidence/agenda-redesign/index.html). São 15 capturas reais: desktop New Horizon, mobile New Horizon e desktop escuro para cada view, com dados sintéticos identificados pelas jornadas. As capturas não representam dados pessoais do usuário.

A galeria preserva também as cinco capturas anteriores ao redesign e [rotina após meia-noite](evidence/agenda-redesign/routine-night-00.png) / [rotina às 23h](evidence/agenda-redesign/routine-night-22.png). [Métricas das 30 verificações de zoom real](evidence/agenda-redesign/zoom.json).

| Tela | Desktop | Mobile | Tema escuro |
|---|---|---|---|
| Meu dia | [Captura](evidence/agenda-redesign/day-desktop.png) | [Captura](evidence/agenda-redesign/day-mobile.png) | [Captura](evidence/agenda-redesign/day-dark.png) |
| Minha semana | [Captura](evidence/agenda-redesign/week-desktop.png) | [Captura](evidence/agenda-redesign/week-mobile.png) | [Captura](evidence/agenda-redesign/week-dark.png) |
| Calendário | [Captura](evidence/agenda-redesign/month-desktop.png) | [Captura](evidence/agenda-redesign/month-mobile.png) | [Captura](evidence/agenda-redesign/month-dark.png) |
| Compromissos | [Captura](evidence/agenda-redesign/commitments-desktop.png) | [Captura](evidence/agenda-redesign/commitments-mobile.png) | [Captura](evidence/agenda-redesign/commitments-dark.png) |
| Minha rotina | [Captura](evidence/agenda-redesign/routine-desktop.png) | [Captura](evidence/agenda-redesign/routine-mobile.png) | [Captura](evidence/agenda-redesign/routine-dark.png) |

Aplicação local verificada: `http://127.0.0.1:8000/agenda/` (saúde HTTP 200). As jornadas automatizadas usam servidores Django e bancos de teste isolados, não escrevem nos dados pessoais locais.
