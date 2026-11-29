# Agente ELEVA — checkpoint de continuidade

## Pedido vigente — redesign de Minha Agenda (29/11/2026)

Implementação local das cinco views e preservação dos consumidores dos mesmos registros.
Mapeamento, baseline antes da implementação, defeitos anteriores reproduzidos, mudanças,
matriz e evidências em [AGENDA_REDESIGN.md](AGENDA_REDESIGN.md).
Implementação pronta para revisão visual: suíte ampla 389 casos OK (um benchmark opcional
ignorado), 35 dirigidos finais OK, 15 JavaScript OK, build/checks aprovados.
Chrome verificou as cinco views, integrações, temas e seis níveis de zoom real.
Capturas em [galeria](evidence/agenda-redesign/index.html).
Sem publicação, commit ou chamada paga; autorizações antigas não foram reutilizadas.

## Novo pedido vigente — entrega contextual concluída em 29/11/2026

Implementação de conversa contextual, simulação contínua e diagnóstico por etapas.
Escopo: [CONVERSA_CONTEXTUAL.md](specifications/CONVERSA_CONTEXTUAL.md) e
[SIMULACAO_CONTINUA.md](specifications/SIMULACAO_CONTINUA.md), com a rubrica adicional
recebida no chat. [Relatório desta execução](CONTEXTUAL_CONVERSATION_REPORT.md).

Implementados estado versionado, cartões, seleção/confirmacão de materiais,
preservação de tarefa em dúvidas laterais, metas vinculadas às tarefas e proposta
conjunta transacional. Diagnóstico preserva entrada, cortes, contrato, saída e
persistência; não classifica automaticamente erro como incapacidade do Luna.
Migrações assistant.0017 e study_plans.0005 aplicadas. Nenhuma configuração de
modelo/custo foi elevada; a autorização e o custo dos ensaios reais estão abaixo.

Corrigidos a corrida de leitura do histórico, o encaminhamento de múltiplas intenções,
a distinção entre aceite de escopo e gravação, a coleta que bloqueava por dados
opcionais e o vínculo de entidades do mesmo objetivo. Repetição Chrome passou
com seis cartões, teclado, recarga e meta visível na agenda/planos. Resultados
finais aprovados estão abaixo; resultados negativos foram preservados no relatório.

O responsável concedeu autorização adicional de até US$ 0,05 acumulados. Ensaios
encerrados com US$ 0,03667750 em 71 chamadas, incluindo falhas/reproduções, sem uso
desconhecido. Modelo e limites mantidos; nenhuma compra/redefinição. A autorização
noturna anterior não foi reutilizada. Não realizar novas chamadas automaticamente.

**Resultado final:** 369 testes em 369,916 s, OK (2 opcionais ignorados), incluindo
seis fluxos Chrome. Depois, 67 testes em 50,032 s, OK; 98 testes em 17,227 s, OK;
última conferência de cartões móveis: 1 teste Chrome em 14,914 s, OK. 15 testes JS,
build, sintaxe, Django/migrações e diff check aprovados. Capturas inspecionadas.

Com Luna real: rotina de seis séries/63 ocorrências e aceite repetido sem duplicação;
plano com pergunta lateral e correção; meta sem evento inventado, com conclusão;
prova/lista/sessões em um plano e uma demanda; PDF sintético com confirmação de escopo;
explicação sem rotina; jornada HTTP/fila/worker/Chrome com sete eventos. Banco conferido.
Nenhuma conta sintética ativa nem interação experimental inacabada. Evidências:
[contextual-conversation-results.json](experiments/contextual-conversation-results.json).
Diagnósticos e recomendações proporcionais no relatório; sem alegação de incapacidade
persistente do Luna ou validação pedagógica universal. Sem tarefa desta execução pendente.
Os registros abaixo preservam a entrega anterior e não são o estado deste pedido.

## Estado vigente — entrega encerrada em 29/11/2026, 01h54 BRT

Etapas 1 e 2 implementadas e validadas tecnicamente, disponíveis para revisão final
do responsável. Suíte combinada: **341 testes em 296,533 s, OK (2 opcionais ignorados)**,
incluindo cinco fluxos do Chrome. Depois: **70 testes direcionados em 10,119 s, OK**.
15 testes JavaScript, build, sintaxe, migrações, Django check e diff check aprovados.
O último ajuste preserva orientação preventiva junto às perguntas indispensáveis,
campos desconhecidos no editor e coerência de contagem para atividades parciais.
Evidência: [hybrid-final-validation.json](experiments/hybrid-final-validation.json).
Não há nova tarefa de desenvolvimento ou ensaio pago pendente nesta execução.

Entrega e critérios: [HYBRID_FINAL_REPORT.md](HYBRID_FINAL_REPORT.md).
Escopo vigente: [INTELIGENCIA_HIBRIDA.md](specifications/INTELIGENCIA_HIBRIDA.md)
e [AUTORIZACAO_NOTURNA.md](specifications/AUTORIZACAO_NOTURNA.md).
Autorização integral até 05h00 BRT de 29/11, sem aprovação intermediária.
US$ 0,03740350 acumulados em 93 chamadas às 01h47, sem uso desconhecido;
teto de US$ 0,50 entre ambas as etapas. Ensaios pagos encerrados.
Nenhuma redefinição Codex utilizada/observada; nenhuma compra ou aumento de limites.

Servidor e worker locais ativos; `/healthz/` retornou HTTP 200. Migrações aplicadas,
`check` e `makemigrations --check --dry-run` sem problemas. Demais registros abaixo
são históricos e não substituem este estado. Preservar todas as alterações locais.
Execução encerrada antes do prazo porque ambas as etapas foram entregues; não
ocupar o período restante com funcionalidades adicionais. Limitações científicas,
falhas remotas ocasionais e avaliação humana pendente constam do relatório final.

## Histórico anterior à evolução híbrida

Atualizado em 28/11/2026, fuso America/Sao_Paulo. Alterações locais, sem commit,
push ou deploy. Guias: [relatório técnico](AGENT_COMPLETION_REPORT.md),
[base científica](SCIENTIFIC_BASE_GUIDE.md), [OpenAI](OPENAI_ACTIVATION.md).

## Estado anterior de 28/11

Pedido mais recente: `docs/specifications/AJUSTES_PERFIL_E_NOVA_AGENDA.md`.
O usuário autorizou corrigir o perfil e **prosseguir automaticamente para a nova
agenda**, sem aprovação intermediária. Implementação concluída e disponível para
avaliação da entrega completa em `http://127.0.0.1:8000/agenda/`. Não reformular
Assistente IA principal, módulo de hábitos ou administração. Nenhum teste pago novo.
Os checkpoints de aprovação abaixo são históricos e foram superados por essa autorização.

Ajustes do perfil concluídos: 28 itens comportamentais e 15 de aprendizagem,
autosave, resultados normalizados e ausência de dados respeitada; metodologia em
`docs/QUESTIONARIOS_V2.md`; sete etapas reais, campos de duração/limites removidos
dos formulários sem apagar valores legados; múltiplas formações/catálogo pesquisável;
atalhos de dias e dois períodos fixos. Lógica de sidebar centralizada em shell.css/app.js.
6 testes funcionais e Chrome (três temas, 1440/1024/768/390/320) aprovados.
Migrações academics.0003 e accounts.0006 aplicadas. Iniciada a nova agenda conforme
autorização, reutilizando Event, séries e planos existentes. Nenhum teste pago.

Agenda implementada: cinco visualizações, conclusão/checklist, parcial/adiamento,
tempo informado e dificuldades, integração bidirecional Event/StudyTask, detalhe do
plano, pedidos/revisão de replanejamento e histórico de execução. FullCalendar
reutilizado para semana/mês, disponibilidade apenas declarada. Chave idempotente
de criação e versão para alterações concorrentes. 46 testes focados aprovados;
Chrome da agenda aprovado (cinco telas, execução, planos e responsividade).
Migrações calendar_app.0005–0007 e study_plans.0002–0003 aplicadas. Guia: docs/AGENDA.md.
Regressão integrada com Chrome concluída em `.cache/agenda-final-tests.log`:
263 testes executados, 261 aprovados e 2 opcionais ignorados. Verificações finais
direcionadas também aprovadas; consulte o checkpoint de entrega no fim deste arquivo.
Teste de regressão anterior identificou expectativas antigas de questionário único
e limites editáveis: atualizadas para o requisito novo. Compatibilidade de POST de
eventos sem prioridade nova foi corrigida. Não repetir testes pagos.

### Histórico da primeira entrega do perfil

Nova especificação recebida: `docs/specifications/PERFIL_PROGRESSIVO_E_AGENDA.md`.
Concluída tecnicamente e disponível para a primeira aprovação: **Etapa 1 — Perfil
inteligente, cadastro progressivo e configuração da rotina**. Não iniciar a nova Etapa 2 (redesign da agenda) sem
aprovação explícita. A autorização anterior de Etapa 2 refere-se ao projeto anterior.
Não fazer novos testes pagos: a autorização MIT anterior foi específica e encerrada.

Diagnóstico e implementação concluídos: identidade Django e StudentProfile,
AvailabilityWindow, 12 StudyStyleAnswer, Event, Semester e StudyPlan reutilizados.
Perfil em sete seções; 12 itens próprios complementam os 12 existentes (24 total),
sem escores inventados. Hábitos declarados e histórico privado versionado separados
de status de execução. Rotina recorrente canônica gera Event na agenda atual,
com confirmação, conflitos, vigência explícita e exceções por ocorrência.
Migrações accounts.0004, accounts.0005 e calendar_app.0004 aplicadas sem remover
dados anteriores. Guia da entrega: `docs/PERFIL_INTELIGENTE.md`.
Regressão completa: 242 testes, 240 aprovados e 2 opcionais ignorados. Após os últimos
ajustes, 23 testes direcionados com Chrome e mais 3 verificações específicas passaram.
15 testes JavaScript, build e checagens Django/migrações/diff aprovados.
Servidor e worker reiniciados com os modelos atuais; acesso em `http://127.0.0.1:8000/`.
Nenhum teste pago novo. Parar aqui e aguardar aprovação explícita desta Etapa 1.

### Entrega anterior (histórico)

Página Início e ajustes da Etapa 1 concluídos. A Etapa 2 foi explicitamente
**autorizada** pelo usuário em 28/11/2026 e sua implementação técnica está disponível
localmente para a segunda avaliação. Consulte o checkpoint mais recente no fim do arquivo.
A conta local ID 1 já foi promovida com autorização; senha preservada.
Os registros de 26/11 abaixo são históricos. Não repetir seus testes de conectividade.
As chamadas externas estão habilitadas no ambiente e sujeitas à política persistente,
cotas e saldo. A autorização específica dos experimentos MIT foi de US$ 0,05;
o custo total, incluindo falhas diagnosticadas, foi US$ 0,01510240. Não agendar novas
chamadas pagas automaticamente. Ciência, rubricas e calibração aguardam revisão humana.

## Única chamada real autorizada — concluída, não repetir

- `gpt-6-luna`, 26/11/2026 às 22:19, sem ferramentas/documentos, teto de 96 tokens.
- Interação `3c41c067-990b-436b-83e4-0acca162854f`; status `succeeded`.
- Entrada 182, saída 32, total 214 tokens informados pela API.
- Custo estimado US$ 0,00003420; saldo estimado US$ 4,99996580.
- Disponível para novas chamadas, descontada a margem: US$ 4,74996580.
- **AGENT_EXTERNAL_CALLS_ENABLED=False**. A autorização inicial foi utilizada;
  novas chamadas ou testes extensivos precisam de nova autorização explícita.
- Recibo local: `.cache/initial-real-probe-attempt.json`. Não contém a chave.

## Funcionalidades concluídas

| Etapa | Implementação e evidência técnica |
| --- | --- |
| Diagnóstico/arquitetura | Django/PostgreSQL preservados; serviços em `apps/assistant`, sem troca de stack |
| Fundação | Orquestração seletiva, intenções, escopo, contexto incremental e logs por interação/componente |
| LLM | Responses API, schemas, ferramenta permitida de leitura, sugestões estruturadas a confirmar, mock identificado e teste real único |
| Finanças | Créditos cumulativos imutáveis, US$ 5 iniciais, teto US$ 4,75, margem US$ 0,25, reservas concorrentes, alertas e compras manuais |
| Documentos | Até dez PDFs por mensagem, múltiplas mensagens, worker, extração, OCR, páginas, progresso, cache, limites de tempo/memória |
| Semântica | Modelo neural multilíngue ONNX em CPU, embeddings locais, recuperação híbrida, cache e fallback lexical explícito |
| Análise local | Agrupamentos, redundâncias, possíveis dependências e estimativas experimentais de complexidade/esforço |
| Ciência | Cadastro/importação, bibliografia, tags, categorias, candidatos literais, aprovação/rejeição, rastreabilidade e versões |
| Planejamento | Objetivo/prazo/disponibilidade/conteúdos obrigatórios, perfil, eventos, preferências, esforço, dependências, revisões e limitações |
| Chat/calendário | Histórico privado, fontes, ajuste de dificuldade/conhecimento, prévia, confirmação explícita, cancelamento e replanejamento |
| Administração | Tokens/custos por usuário/mensagem/componente, tempos, saldo, alertas, limites, modelo, ciência e auditoria |
| Avaliação | Baseline igualitário, avaliador independente de cobertura/eficiência/conflitos/prazos e importação de resultados LLM reais |

## Decisões relevantes

- Algoritmos locais tomam decisões estruturadas. A LLM não escreve no banco.
- Nenhum horário é inferido como disponível só por estar livre no calendário.
- Propostas não alteram eventos. Confirmação revalida proprietário, disponibilidade,
  conflitos, parâmetros e referências. Mudanças posteriores exigem nova prévia.
- OCR usa pt-BR do Windows neste ambiente; Linux pode usar Tesseract por/eng.
- Embeddings usam `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`,
  pesos ONNX quantizados públicos, revisão `faf4aa4225822f3b…`, 384 dimensões.
  O runtime usa somente arquivos locais, sem enviar documentos/consultas para APIs.
- Fragmentos são segmentados antes de embeddings, evitando truncamento do início.
- Evidências candidatas são literais e não aprovadas. Nunca viram ciência por
  inferência automática. Mudança de fonte revoga aprovações e preserva versões.
- Sem evidências institucionais, o plano informa que usa heurísticas provisórias.
- Reservas e custos de todos os meses permanecem comprometidos; excluir conversa
  não pode apagar chamadas e recompor saldo. Não existe recarga automática.
- PDFs são dados não confiáveis; OCR e parser não executam instruções do material.
  Job Object/limites do SO protegem memória e encerramento dos filhos do parser.

## Testes e resultados

- **Suíte completa final: 173 testes Python aprovados em 89,579 segundos**, sem
  skips, com navegador e benchmark de 700 páginas habilitados.
- Execuções intermediárias e direcionadas identificaram/corrigiram problemas antes
  da regressão final; nenhum teste utiliza créditos reais.
- **14 testes JavaScript aprovados**. Build CSS, sintaxe JS, `pip check`, checks
  Django e `makemigrations --check --dry-run` aprovados.
- OCR real em PDF digitalizado sintético recuperou texto em português.
- Busca neural sem palavras idênticas, isolamento privado, fallback, cache,
  revisão, rejeição, versões e alterações de regras após prévia testados.
- **10 PDFs × 70 páginas = 700 páginas** sintéticas processadas integralmente.
  Primeira medição: 26,144 s; zero chamadas externas. Não é experimento pedagógico.
- Navegador headless: upload → worker → fontes → ajuste de dificuldade → prévia
  → confirmação → eventos no PostgreSQL temporário. Desktop/mobile/admin
  inspecionados; teste detecta erros de runtime e overflow horizontal a 390 px.
- Migrações aditivas `0005` a `0009` aplicadas; dependências diretas novas:
  pypdfium2, Pillow, FastEmbed. Lock Python atualizado sem trocar Django.
- Worker local atualizado (um único processo, PID atual em `.cache/agent-worker.pid`).
- Backup local de todo o estado, inclusive a única chamada financeira, em
  `.postgres/agent-complete-*.dump`. A base real contém zero artigos científicos.

Logs locais: `.cache/agent-delivery-tests.log`, `.cache/agent-complete-final-tests.log`,
`.cache/agent-continuity-final-focused.log`, `.cache/document-benchmark.json`.
Capturas: `.cache/agent-desktop.png`, `agent-mobile.png`, `agent-dashboard.png`.

## Erros corrigidos nesta continuidade

- Trava habilitada apenas no processo da chamada inicial, sem expor a chave ou
  ativar gastos contínuos. Erros de modelo indisponível agora têm diagnóstico seguro.
- Política PowerShell impedia o helper OCR: execução restrita ao processo do helper,
  sem mudar configurações permanentes do Windows.
- Ambiguidades locais de horários e coleta repetida: parser ampliado e dados
  pendentes persistidos; horários inválidos são recusados em vez de inventados.
- Cálculo do baseline preenchia tempo excedente: passou a distribuir o mesmo
  orçamento de estudo; cobertura desconsidera sessões inválidas ou conflitantes.
- Falha de embeddings não impede revisão científica ou recuperação lexical.
- Fonte/regra alterada após prévia impede confirmação desatualizada.
- Arquivos iguais reaproveitam extração e vetores dentro do limite privado da conta.

## Limitações e pendências externas

1. Equipe: disponibilizar artigos reais e metadados verificáveis.
2. Equipe: importar/processar e revisar/aprovar evidências reais no admin.
3. Responsáveis acadêmicos: calibrar e validar heurísticas, definir rubricas cegas,
   estimativas independentes de esforço e casos representativos.
4. Executar experimentos definitivos; autorizar separadamente avaliações extensivas
   da LLM real. Nenhum resultado científico foi inventado.

Limites normais do sistema, não alegações de cobertura completa:

- OCR não garante manuscritos, tabelas, fórmulas ou diagramas; sinais visuais e
  páginas ilegíveis exigem revisão. Busca semântica não equivale a leitura integral.
- Coleta local cobre padrões úteis; linguagem ambígua passa pelo formulário ou
  sugestões estruturadas. Qualidade da LLM além da conectividade não foi medida.
- 180 dias/500 sessões por proposta; limites configurados de arquivo/páginas,
  OCR e seleção de trechos protegem recursos.
- Monitor de editais, banco de questões e ML comportamental são escopo futuro
  expressamente excluído na especificação original.
- Publicação exige infraestrutura de hospedagem, supervisão e retenção privada
  no destino. Nenhum deploy foi solicitado ou realizado.

## Como retomar

1. Conferir este checkpoint e o relatório; não repetir o teste OpenAI inicial.
2. Manter a trava financeira False enquanto desenvolver/testar.
3. Seguir `SCIENTIFIC_BASE_GUIDE.md` quando chegarem os artigos, sem alterar código.
4. Rodar worker e reindexação local quando necessário; repetir testes direcionados
   após mudanças e a suíte completa antes de uma entrega.
5. Só mudar regras para “fundamentadas” após evidências reais aprovadas e validação.

## 2026-11-28 — Desenvolvimento em duas etapas (diretriz atual)

### Escopo e ponto de aprovação

- **Etapa 1 concluída, aguardando aprovação:** redesign do assistente, navegação compacta, histórico lateral,
  compositor, ferramentas, anexos, rolagem, temas e validação visual/funcional.
- **Etapa 2 aguardando aprovação explícita do usuário. Não iniciar automaticamente.**
- A aprovação 1 autoriza apenas então interpretação pedagógica estruturada, integração
  científica, calibração, administração própria em `/administracao/`, permissões e
  monitoramento ampliado. Preservar Django Admin, autenticação e componentes existentes.
- A especificação consolidada determina três níveis via Django (comum, administrador,
  superadministrador); somente superadministradores poderão gerenciar privilégios,
  orçamento global e ativação paga. Proteger o último superadministrador e auditar ações.
- Etapa 2 exige avaliação real de materiais de várias áreas, evidências científicas
  revisadas e autorizações financeiras agrupadas. Não confundir recuperação com
  compreensão pedagógica. Não aumentar orçamento automaticamente.
- Alterações de IA realizadas no pedido anterior permanecem no checkout. A Etapa 1
  não amplia essas alterações nem realiza novos testes pagos.

### Implementação visual concluída

- Layout dedicado de altura da janela; navegação global compacta apenas no assistente.
- Histórico pesquisável e recolhível; gaveta com foco isolado no celular.
- Área central conversacional, sugestões iniciais e formatação textual segura.
- Compositor com crescimento automático, anexos removíveis, arrastar PDFs,
  ferramentas e diálogo que reutiliza o formulário de planejamento existente.
- Rolagem independente e controle para voltar às mensagens recentes.
- CSS isolado e variáveis do registro de temas; manter New Horizon, claro, escuro e automático.
- Validação concluída, usando banco temporário e provedor local, sem API paga.

### Retomada

**PARADO PARA APROVAÇÃO VISUAL.** Aplicação disponível em
`http://127.0.0.1:8000/assistente/`, com servidor e worker locais ativos.
O usuário deve testar o redesign. Corrigir eventuais pontos solicitados dentro da
Etapa 1; aguardar aprovação explícita antes de começar qualquer módulo da Etapa 2.

### Validação e evidências da Etapa 1

- `manage.py check`: sem problemas.
- `npm run build`: concluído; JavaScript alterado validado com `node --check`.
- `manage.py test tests.test_ui tests.test_access tests.test_agent --noinput`:
  **46 testes aprovados** (19,045 s).
- `npm run test:js`: **15 testes aprovados**, incluindo temas e contraste.
- `RUN_AGENT_BROWSER=1 manage.py test tests.test_agent_browser --noinput`:
  **1 teste integrado de navegador aprovado** na versão final (16,662 s).
- Chrome real: envio por Enter, sugestões sem envio automático, busca e seleção
  de conversas, recolher histórico, upload/remoção de PDF, processamento local,
  formulário de planejamento, dificuldade preservada, prévia e confirmação
  explícita com eventos criados somente no PostgreSQL de teste.
- Interface: atualização durante processamento preserva rolagem e detalhes abertos;
  texto com HTML permanece inerte; Markdown básico é formatado com nós seguros.
  Estes cenários de UI usam uma resposta sintética no navegador, não são validação
  da interpretação pedagógica. A integração anterior usa o backend real de teste.
- New Horizon/claro/escuro/automático verificados; desktop 1440 px, celular 390 px
  e largura mínima de 320 px sem transbordamento horizontal. Gaveta móvel isola
  foco e fecha por Escape. Nova conversa restaura a tela inicial.
- Capturas inspecionadas em `.cache/assistant-redesign-welcome.png`,
  `.cache/assistant-redesign-dark.png`, `.cache/assistant-redesign-mobile-welcome.png`,
  `.cache/agent-desktop.png` e `.cache/agent-mobile.png`.
- Aplicação, CSS dedicado e JS retornam HTTP 200 no servidor local; URLs de assets
  incluem versão para evitar o cache da interface anterior.
- Nenhuma chamada paga executada nesta etapa; o teste de navegador confirma
  ausência de registros `LLMCall`. Nenhuma migração ou nova administração criada.

As três diretrizes estão consolidadas em
[docs/specifications/README.md](specifications/README.md), com cópias integrais
dos dois anexos. A especificação complementar administrativa é da **Etapa 2**.

### Ajustes solicitados antes da aprovação — lixeira e anexos

- Lixeira visível em cada conversa, com diálogo de confirmação/cancelamento.
- Endpoint POST autenticado e protegido por CSRF; somente o proprietário exclui,
  inclusive quando outra conta tem privilégios administrativos.
- Mensagens, contexto, nome, propostas e PDFs excluídos; arquivos removidos após
  confirmação da transação. Eventos já confirmados permanecem na agenda.
- Registro mínimo da conversa/mensagens preservado sem conteúdo para manter as
  relações de auditoria e consumo: tokens, custos e reservas não são apagados nem
  devolvidos. Conversas excluídas não aparecem no histórico e não podem ser retomadas.
- Exclusão repetida é idempotente; processamento em andamento impede exclusão
  até a resposta terminar. Exclusão e confirmação de agenda usam a mesma ordem
  de locks para evitar corrida entre as operações.
- Migração aditiva `assistant.0010_conversation_deleted_at` aplicada localmente.
- Botão de anexos do compositor agora usa o ícone de clipe; opção removida do
  menu Ferramentas. Seleção, remoção e envio de PDFs continuam funcionando.
- Validação: 40 testes de exclusão/finanças/interface aprovados e fluxo Chrome
  aprovado (16,156 s), incluindo cancelar/excluir chat e conferir o clipe fora
  de Ferramentas. Sem chamadas pagas. Captura `.cache/agent-desktop.png` atualizada.
- Etapa 2 continua aguardando aprovação explícita; estes ajustes são da Etapa 1.

## 2026-11-28 — Início e Etapa 2 autorizada

O usuário autorizou explicitamente: “Após fazer as correções acima, continue com a
implementação da Etapa 2”. Essa autorização substitui a espera registrada acima.
Não repetir a solicitação de aprovação visual intermediária.

- Início implementado na rota `/`: cinco itens na navegação, quatro cards,
  slogan oficial e composição New Horizon em SVG/CSS, sem a faixa cinza.
- Testes iniciais: 9 testes Python/navegador aprovados; capturas por tema/largura
  `.cache/eleva-home-*.png` inspecionadas (1440, 390 e 320 px).
- Etapa 2 em andamento. Diagnóstico: extração/OCR, busca semântica e resposta livre
  existem; ainda faltavam interpretação pedagógica estruturada persistente,
  integração automática dos conceitos com o plano e administração própria.
- Banco local: um PDF privado de pesquisa operacional, zero artigos/evidências
  institucionais e zero superadministradores. Não criar credenciais nem promover
  a única conta automaticamente. Preparar comando seguro de promoção e documentar.
- Preservar limites financeiros. Experimentos pagos novos precisam de autorização
  específica; revisões científicas e avaliações humanas ficam agrupadas.

### Progresso técnico da Etapa 2 (em validação)

- `/administracao/` implementado: nove módulos, filtros, gráficos por período,
  usuário/modelo/componente/solicitação, detalhes de chamadas e metadados privados.
- Grupos/permissões Django, promoção/revogação exclusivamente por superadministrador,
  cotas, ativação de contas, configuração financeira e pausa persistente do provedor.
- Proteção do último superadministrador também em `User.save/delete` e Django Admin;
  alterações de usuários/grupos/políticas financeiras auditadas.
- Conta local ID 1 promovida com autorização explícita recebida nesta sessão;
  hash da senha conferido e preservado. Não repetir promoção ou criar credenciais.
- 1 artigo real de Dunlosky et al. (2013), DOI 10.1177/1529100612453266, importado
  de cópia pública na WKU, metadados conferidos com a editora. 55 páginas processadas,
  150 candidatos a evidência, zero aprovações automáticas. Revisão humana pendente.
- Interpretação pedagógica com grafo em JSON, conceitos explícitos/inferidos,
  questões, habilidades, métodos, pré-requisitos, citações recuperadas de trechos
  identificados pelo backend, incerteza, cache privado versionado e integração com plano.
- Saída estruturada tem limite próprio configurável (4000), sujeito às mesmas cotas
  e orçamento global. Processamento por seções preserva progresso sob limites existentes.
- OCR detecta texto corrompido; FontTools 4.69.1 incluído e fixado no lock.
- Regressão intermediária: 214 testes Python aprovados, 3 testes opcionais ignorados.
  Chrome: 9 módulos administrativos, temas, home e responsividade validados separadamente.
- Usuário autorizou avaliação paga dos 3 PDFs MIT com teto TOTAL de US$ 0,05.
  Gastos das tentativas até `paid-evaluation-final.json`: US$ 0,00848650.
  `paid-evaluation-batched.json` está em execução com teto restante US$ 0,04151350.
  Não resetar o teto de US$ 0,05 em novas execuções.
- Falhas reais encontradas e corrigidas: saída truncada; citação reconstruída pelo modelo
  de símbolo ilegível (substituída por fonte literal selecionada por ID); pré-requisitos
  nomeados sem nós (fechamento determinístico com alta incerteza); tamanho da seção.
- Referências de avaliação são preliminares e aguardam revisão independente. Métricas
  por aliases são proxies, não precisão pedagógica comprovada. Não declarar eficácia.

### Entrega para segunda avaliação — 28/11/2026

- Início: `http://127.0.0.1:8000/`; assistente: `/assistente/`;
  painel próprio: `/administracao/`. Django Admin preservado em `/admin/`.
- Conta ID 1 promovida com autorização expressa; mesma senha. Procedimentos de
  criação e promoção documentados em `docs/ADMINISTRACAO.md`.
- Regressão completa com Chrome: 219 testes executados, 217 aprovados e 2 opcionais
  ignorados (`.cache/stage2-delivery-tests.log`). Após o ajuste final de preservação
  dos tópicos explicitamente escolhidos, 27 testes direcionados passaram
  (`.cache/stage2-targeted-delivery.log`).
- 15 testes JavaScript, build de assets, verificações Django, dependências e diff
  aprovados. Navegação, anexos, exclusão, planejamento, agenda, nove módulos,
  temas e larguras 1440/390/320 validados no Chrome.
- Verificação adicional da aplicação real em modo somente leitura: home, painel
  e base científica renderizados, sem novas chamadas pagas. Capturas locais:
  `.cache/eleva-live-home.png`, `.cache/eleva-live-administration.png` e
  `.cache/eleva-live-science.png`.
- Avaliação autorizada encerrada: três PDFs reais MIT, comparação direta e híbrida,
  13 chamadas incluindo falhas, custo total US$ 0,01510240 de US$ 0,05 autorizados.
  Relatório e limitações em `docs/experiments/README.md` e `results.json`.
  Nenhum experimento pago segue em execução; não reiniciar o orçamento autorizado.
- Servidor e worker reiniciados após os ajustes finais para carregar o código atual.
- Pendências agrupadas de revisão humana: 150 candidatos a evidência do artigo de
  Dunlosky; rubricas independentes dos materiais; calibração das estimativas de esforço
  e revisão de fórmulas/diagramas. Cobertura textual não comprova compreensão visual,
  precisão pedagógica ou eficácia. Sem aprovação científica automática.

## Entrega atual — Perfil progressivo, primeira aprovação — 28/11/2026

### Funcionalidades concluídas

- Cadastro preserva autenticação Django e entra diretamente no Início, sem impor
  questionário. Banner oficial e quatro acessos rápidos preservados.
- Cadastro progressivo com seis etapas, indicadores calculados do banco, estados
  Pendente/Em andamento/Concluído, adiamento por sete dias e retomada no perfil.
- Perfil em sete seções: pessoais, comportamento, rotina, hábitos, contexto acadêmico,
  objetivos e evolução. Contexto/objetivos reutilizam Meu Semestre e Planos de Estudo.
- Avaliação de 24 itens em quatro etapas: 12 respostas existentes reutilizadas e
  12 itens próprios, com salvamento parcial, retomada, alteração e histórico versionado.
  Sem notas agregadas, pesos inventados, diagnóstico ou instrumento validado declarado.
- Hábitos opcionais, duração, turno, ambiente, estratégias, formatos e dificuldades.
  Preferências não se tornam prova de melhor aprendizagem por formato.
- Descrição original opt-in e condições da rotina editáveis. Compromissos manuais e
  conversa local com dias/intervalos, perguntas de esclarecimento e proposta editável.
- Fallback externo explícito pelo gateway existente, componente `routine_setup`,
  ferramentas remotas desativadas e controles financeiros existentes. Nada é criado
  na agenda antes da confirmação explícita. Dados completos do perfil não são enviados.
- Séries recorrentes geram os mesmos Event da agenda, com vigência visível, suporte
  à meia-noite, prevenção de conflitos e duplicatas, transações e controle de versão.
  Ocorrências editadas/removidas são preservadas ao atualizar a série; exclusão da
  série mantém alterações individuais como eventos independentes.
- Requisições concorrentes não repetem interpretação. Não se seguram bloqueios de
  conta ou orçamento durante chamadas de rede. Recuperação de rascunho interrompido
  não repete consultas automaticamente.
- Resumo diário para perfil completo usa atividades/planos reais, com estados vazios.
  Evolução separa status registrados de autorrelatos; não inventa tempo realizado,
  domínio, regularidade ou inferências comportamentais.
- Interface interna de recuperação por seção com proveniência explícita, sem
  reformular o comportamento do assistente principal nesta etapa.

### Verificação final e evidências

- `.cache/profile-tests.log`: 31 testes iniciais aprovados.
- `.cache/profile-full-tests.log`: 242 testes em 172 s, OK, 2 opcionais ignorados.
- `.cache/profile-final-targeted.log`: 23 testes aprovados após os ajustes finais,
  incluindo Chrome; `.cache/profile-final-checks.log`: 3 testes específicos aprovados
  após a última correção do esquema de resposta e do resumo de compromissos.
- Chrome percorreu o fluxo de salvamento parcial, complemento dos dias, revisão,
  confirmação e calendário; conferiu nove telas nos temas Claro/Escuro/New Horizon,
  larguras 1440/390/320, sem rolagem horizontal da página ou ícones ausentes.
- Capturas `.cache/profile-*.png` inspecionadas visualmente. Corrigidos os rádios
  herdando tamanho de campos de texto e o retorno à página 1 ao salvar outra etapa.
- Prévia adicional das páginas reais por GET com sessão temporária removida:
  `.cache/profile-live-*.png`; contagem de LLMCall conferida antes/depois, inalterada.
- 15 testes JavaScript aprovados; build concluído; `manage.py check`,
  `migrate --check`, `makemigrations --check --dry-run` e `git diff --check` sem erros.
- Servidor/worker reiniciados usando `scripts/run-eleva.ps1`. Sem commit, push,
  deploy, credenciais novas ou mudanças de limite financeiro.

### Pendências e ponto de parada obrigatório

1. Avaliação do usuário desta Etapa 1 em `/`, `/contas/perfil/` e
   `/contas/perfil/rotina/eleva/`.
2. Revisão acadêmica dos itens próprios e de sua futura interpretação: autorrelato
   não equivale a instrumento psicométrico validado. Fontes/limitações no guia.
3. Validação real do novo fallback externo não executada: testes usam transporte
   controlado e ledger real no banco temporário. Novo teste pago exige autorização
   específica; a autorização antiga MIT não se aplica.
4. Nova Etapa 2 (agenda/central de execução) NÃO iniciada. Somente prosseguir após
   aprovação explícita posterior. Evolução do agente principal também fica para depois.

Arquivos, dados, arquitetura e instruções de uso: `docs/PERFIL_INTELIGENTE.md`.
Especificação integral: `docs/specifications/PERFIL_PROGRESSIVO_E_AGENDA.md`.

## Entrega vigente — Ajustes do perfil e agenda completa — 28/11/2026

- Pedido autorizado: `docs/specifications/AJUSTES_PERFIL_E_NOVA_AGENDA.md`.
  Todos os ajustes do perfil e as cinco áreas da nova agenda implementados.
  Ponto de parada: aguardar a avaliação do usuário da entrega completa.
- Questionários independentes: 28 itens comportamentais e 15 de aprendizagem,
  uma pergunta por tela, autosave, retomada, pular, refazer e resultados independentes.
  Respostas compatíveis preservadas; sete etapas reais no Início. Metodologia,
  cobertura mínima, codificação e limites em `docs/QUESTIONARIOS_V2.md`.
- Campos de duração/limites/meta semanal removidos da interface, dados legados
  preservados. Formações múltiplas, tipo, situação, principal, busca e entrada livre
  compartilham os registros de academics com períodos/planos. Graduação em andamento
  é opção própria; o valor antigo “higher” conserva “Ensino superior”.
- Rotina: atalhos visuais de dias, repetição semanal, dois períodos e os mesmos
  registros na agenda/perfil. Configuração assistida existente preservada.
- Agenda: Meu dia, semana, mês, compromissos e rotina; execução, checklist,
  parcial/adiamento, minutos informados, dificuldades, percepção e pedidos de revisão.
  Plano/atividade/sessão sincronizados; prazo não é alterado ao reagendar.
- Navegação global compacta/expandida/oculta conforme largura; preferência manual
  preservada ao entrar/sair de páginas contextuais. Layout e logo oficial conferidos.
- Registros de execução com proveniência, idempotência de criação, versões de
  alteração, conflitos e isolamento de contas. Tempo desconhecido continua desconhecido.
- Integração das propostas confirmadas com planos é somente um vínculo de dados;
  nenhum novo comportamento conversacional do agente, módulo de hábitos ou painel
  administrativo foi iniciado. `link_confirmed_plans` informou zero propostas antigas
  sem vínculo no banco real; não houve necessidade de aplicar backfill.
- Migrações aplicadas: academics.0003; accounts.0006/0007;
  calendar_app.0005–0007; study_plans.0002/0003. Sem exclusão de dados anteriores.
- Validação: `.cache/agenda-final-tests.log` (263 testes, OK, 2 skips);
  `.cache/agenda-delivery-tests.log` (17 testes finais, OK);
  `.cache/agenda-version-tests.log` (3 de versão/sincronização, OK);
  `.cache/agenda-education-tests.log` (7 do perfil, OK);
  `.cache/agenda-final-visual.log` (Chrome, OK, incluindo logo no modo compacto).
- Chrome: cinco áreas da agenda e telas do perfil, três temas e larguras
  1440/1024/768/390/320. Fluxos de conclusão/plano, parcial, tempo, checklist,
  criação e navegação/overlay/preferência verificados. Capturas inspecionadas em
  `.cache/agenda-*.png` e `.cache/profile-*.png`; dados sintéticos só no banco de teste.
- Prévia real por GET das cinco áreas: `.cache/agenda-live-*.png`, sessão temporária
  removida, contagem de LLMCall inalterada. Nenhum teste pago novo ou aumento de limite.
- 15 testes JS, build, checagens de sintaxe, Django, migrações e diff aprovados.
  Servidor e worker reiniciados com a versão final para avaliação local.
- Guias/arquivos/migrações: `docs/AGENDA.md` e `docs/QUESTIONARIOS_V2.md`.
  Sem commit, push ou deploy. Alterações anteriores preservadas.

Limites/pêndencias: indicadores de autorrelato ainda sem validação psicométrica;
catálogo de cursos sugestivo; recorrência semanal com vigência explícita; mês omite
rotina habitual; pedido de replanejamento não muda horários automaticamente e exige
revisão/confirmacão. Revisão científica e futura evolução do agente permanecem
pendentes, sem autorizações financeiras novas. Não avançar além desta entrega
sem nova orientação do usuário.
# Evolução híbrida — autorização noturna vigente

**29/11/2026, 01h05 BRT — Etapa 2: fluxo de aprendizagem aprovado no Chrome.**
Aulas, proposta/confirmacão de revisão, início explícito, tentativa, nova proposta,
resultados diretos dos questionários, disponibilidade na agenda e Minha evolução
passaram no fluxo real com banco temporário: 40,184 s, OK. Testadas cinco páginas
da agenda, três temas, larguras 1440/1024/768/390/320 e zoom emulado 75/90/100/110/125/150%.
Capturas inspecionadas. Ajustando apresentação compacta dos editores de disponibilidade
e estado desconhecido de urgência; mantendo distinção entre cadastro/conhecimento/início.
23 testes de acompanhamento/indicadores também passaram. API acumulada permanece
US$ 0,02468930 até o último marco; sem redefinição ou nova compra.
Próximos: regressão ampla, novo ensaio real de contexto de aprendizagem, testes finais
do perfil e da agenda e revisão dos requisitos ainda pendentes. Prazo final 05h00.

**29/11/2026, 00h11 BRT — Etapa 1 validada tecnicamente; iniciando Etapa 2.**
Relatório: [HYBRID_STAGE1_REPORT.md](HYBRID_STAGE1_REPORT.md). 301 testes de regressão
em 162,683 s, OK (6 skips); depois 61 testes direcionados, incluindo os dois fluxos
do Chrome e limite cumulativo financeiro, em 32,409 s, OK; 15 testes JS.
Ensaios reais: semestre, troca pontual, projeto, rotina, confirmação, documentos de
cálculo/física/economia e continuidade. Métricas/limitações no relatório e JSON.
US$ 0,02468930 consumidos até 00h08; limite acumulado continua US$ 0,50.
Nenhuma redefinição utilizada/observada. Próximas lacunas: acompanhamento de aulas,
revisões adaptativas, registro único de demandas, indicadores e rotina centralizada.

28/11/2026, 23h42 BRT: continuar Etapa 1 e depois Etapa 2 após validação, sem
aprovação intermediária. Encerrar até 05h00 de 29/11/2026; após 04h50 não iniciar
tarefas extensas. API: US$ 0,50 acumulados, incluindo testes já executados.
Nenhuma redefinição Codex utilizada/observada. Máximo autorizado: uma, identificável
com vencimento em 30/11/2026; não comprar créditos/redefinições.

Checkpoint atual e retomada: [HYBRID_STAGE1_CHECKPOINT.md](HYBRID_STAGE1_CHECKPOINT.md).
Etapa 1 ainda em validação. 292 testes aprovados no primeiro marco ampliado;
resultados negativos dos ensaios reais preservados e correções em andamento.
Não confundir as etapas de pedidos anteriores abaixo com a ordem vigente.
