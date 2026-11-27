# Agente inteligente ELEVA

Implementação da prova de conceito integrada ao Django existente. O modo padrão
é **local**, sem chamadas pagas. Planejamento, histórico, documentos, confirmação
no calendário e métricas não exigem chave OpenAI. Respostas generativas exigem
ativação explícita do provedor.

## Executar

Na raiz, com o PostgreSQL ativo e `.env` configurado:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate --noinput
.\.venv\Scripts\python.exe manage.py agent_setup
npm run build
.\.venv\Scripts\python.exe manage.py runserver
```

Em outro terminal, mantenha o processamento de PDFs ativo:

```powershell
.\.venv\Scripts\python.exe manage.py agent_worker
```

Alternativa para desenvolvimento: `.\scripts\run-eleva.ps1` inicia servidor e
worker juntos. Ao encerrar o servidor, o script encerra o worker que criou. Os
logs do processamento ficam em `.cache/agent-worker*.log`.

O worker consulta a fila PostgreSQL a cada dois segundos. `--once` drena os itens
pendentes e termina. Após uma interrupção inesperada, `--recover-stale --once`
marca execuções paradas há mais de 15 minutos como falhas; não repete chamadas
pagas. Reservas com consumo desconhecido continuam comprometidas. Em produção,
use um supervisor de processos para reiniciar o worker.

Acesse `/assistente/`, entre com sua conta e use o painel “Preparar ou editar
planejamento”. Não são criadas contas administrativas nem senhas de demonstração.

## Demonstração completa

1. Inicie uma conversa e peça um cronograma. O assistente solicita objetivo,
   prazo, conteúdos e disponibilidade que ainda não estiverem disponíveis.
2. Preencha o painel do planejamento ou use mensagens explícitas, por exemplo:
   `Objetivo: prova de cálculo; conteúdos: limites, derivadas; prazo 2026-12-10`.
   Use uma data futura de até 180 dias. Uma janela pode ser informada como
   `segunda 18:00 até 19:00`. As janelas informadas na conversa substituem, para
   aquela conversa, a disponibilidade do cadastro.
3. Alternativamente, abra “Minha rotina”. A conversa permanece salva e pode ser
   retomada no histórico ao voltar. Orientações gerais não exigem cadastro completo.
4. Envie PDFs com texto selecionável, em até dez arquivos por mensagem. O limite
   é por mensagem; documentos anteriores continuam disponíveis em novas mensagens.
5. Aguarde o worker. O chat mostra estado, páginas e advertências. Tópicos
   candidatos podem ser adicionados ao formulário por botões. Cabeçalhos extraídos
   são candidatos, não uma lista de conteúdos pedagogicamente validada.
6. Gere a prévia. Confira datas, conteúdos, prioridades, tempo necessário,
   capacidade disponível e limitações. Nenhum evento é criado nessa etapa.
7. Edite objetivo, prazo, conteúdos ou janelas e gere outra prévia. As prévias
   pendentes anteriores são substituídas, sem alterar a agenda.
8. Use “Revisar confirmação” e depois “Confirmar e adicionar ao calendário”.
   O backend verifica novamente proprietário, horários, disponibilidade e conflitos.
9. Abra `/agenda/`. Repetir a confirmação não duplica eventos.
10. “Replanejar sessões futuras” gera uma nova proposta que desconta sessões
    cumpridas. Somente após confirmação substitui sessões futuras não concluídas
    do plano anterior. Eventos manuais, cumpridos ou passados são preservados.
11. Cancele uma proposta pendente: nenhum evento é criado ou removido.

## Organização e contratos

| Arquivo em `apps/assistant/` | Responsabilidade |
| --- | --- |
| `models.py` / `migrations/` | Conversas, mensagens, PDFs, evidências, propostas, política, cotas, preços, chamadas e auditoria |
| `views.py` / `urls.py` | APIs autenticadas, CSRF, idempotência, histórico e download privado |
| `orchestrator.py` | Seleção dos componentes, contexto incremental, perguntas e respostas estruturadas |
| `intents.py` | Normalização, regras locais de escopo, continuidade e manipulação |
| `providers.py` | Responses API, JSON Schema, simulação explícita e tratamento de falhas |
| `tools.py` | Ferramenta permitida de leitura do contexto da conta atual |
| `limits.py` | Reservas atômicas, cotas, consolidação de consumo e custos |
| `pdf_extract.py` / `documents.py` | Validação, subprocesso, páginas, trechos, deduplicação e recuperação lexical |
| `planning.py` | Disponibilidade, esforço, prioridades, dependências, sessões e revisões |
| `actions.py` | Confirmação/replanejamento transacional e revalidação |
| `admin.py` / `dashboard.py` | Gestão, indicadores reais, preços versionados, ciência e auditoria |
| `evaluation.py` | Avaliador independente e distribuição convencional |

A interface usa os templates, tokens visuais e CSS existentes. Todo texto dinâmico
é renderizado com `textContent`; nunca é executado HTML, JavaScript ou SQL
produzido por uma LLM. O modelo não recebe ferramentas de escrita.

As respostas têm `kind` (`message`, `questions`, `sources`, `proposal`, `blocked`,
`limit`, `unavailable`, `error`), `text` e campos específicos. Fontes incluem
documento/referência e página. Propostas armazenam os dados e parâmetros usados.

`POST /assistente/conversas/` recebe `message`, UUID `request_key`, opcionalmente
`conversation_id`, `facts` e `action` (`planning`, `replan`, `general`). Em multipart,
aceita vários campos `files`. Retentativas com a mesma chave retornam a execução
anterior. Uma conversa processa uma mensagem de cada vez. PDFs entram na fila;
mensagens simples podem responder durante a requisição HTTP.

## OpenAI e GPT-6 Luna

O identificador oficial verificado é **`gpt-6-luna`**. O modelo oferece Responses
API, chamadas de funções e saídas estruturadas. A disponibilidade depende da
conta e do nível de acesso; a verificação documental não substitui um teste real
com a conta do projeto. Fonte: [catálogo oficial](https://developers.openai.com/api/docs/models/gpt-6-luna).

1. Entre na [plataforma da OpenAI](https://platform.openai.com/), crie/selecione o
   projeto e configure o faturamento/créditos e os limites da conta.
2. Crie uma chave de API do projeto. Guarde-a apenas no `.env` ou no gerenciador
   de segredos do ambiente de hospedagem. Não envie a chave no chat ou ao Git.
3. Execute `agent_setup` e confira os preços e limites no admin.
4. Configure:

```dotenv
AGENT_PROVIDER=openai
AGENT_EXTERNAL_CALLS_ENABLED=False
OPENAI_API_KEY=sua_chave_no_arquivo_local
AGENT_MODEL=gpt-6-luna
AGENT_API_TIMEOUT=30
AGENT_PDF_TIMEOUT=40
```

5. Aguarde a confirmação do responsável antes de habilitar chamadas pagas. Somente
   após autorização, configure `AGENT_EXTERNAL_CALLS_ENABLED=True` e reinicie servidor
   e worker. Para uma única chamada explícita de baixo consumo, sem ferramentas:

```powershell
.\.venv\Scripts\python.exe manage.py agent_probe --user ID_DE_UMA_CONTA_ATIVA --confirm-paid-test
```

`agent_probe` registra execução e uso no painel. Não o execute com uma chave
fictícia. A implementação envia `store=false`, usa JSON Schema estrito, timeout
e não repete automaticamente chamadas que possam ter sido cobradas.
Fonte: [saídas estruturadas](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses).

`AGENT_PROVIDER=local` desativa geração externa. `mock` retorna respostas marcadas
**SIMULAÇÃO**, sem inventar tokens reais; serve para testes de integração e não
para comparar qualidade com uma LLM real. Os testes automatizados substituem o
transporte HTTP e não fazem chamadas pagas.

Não há busca externa de editais nesta versão. Datas e regras oficiais devem vir
de materiais oficiais fornecidos pelo usuário; conhecimento geral do modelo não
é apresentado como verificação de um edital atual.

## Limites, tokens e custos

Abra `/admin/` com uma conta autorizada e consulte **Assistente IA**.
O painel `/assistente/gestao/` exige `is_staff` e permissões `view_interaction`
e `view_llmcall`. Usuários comuns não podem consultar os registros de terceiros.
O painel não exibe conteúdo de conversas ou PDFs privados.

Se ainda não houver uma conta administrativa, crie-a no terminal com
`manage.py createsuperuser` usando o Python do ambiente virtual. O comando pede
suas próprias credenciais; nenhuma senha administrativa é criada no código.

Valores iniciais, experimentais e configuráveis em `AgentPolicy`:

| Controle | Padrão | Justificativa |
| --- | --- | --- |
| Entrada por chamada | 6.000 tokens reservados | Contexto seletivo e conservador |
| Saída por chamada | 1.000 tokens | Respostas concisas |
| Total por interação | 14.000 tokens | No máximo duas chamadas iniciais |
| Chamadas por interação | 2 | Evitar loops de ferramentas |
| Cota diária / mensal por conta | 30.000 / 200.000 tokens | Limitar gasto da prova de conceito |
| Global mensal de tokens | 2 milhões de tokens | Independente do orçamento financeiro |
| Saldo financeiro cumulativo | US$ 5 registrados manualmente | Não renova por mês |
| Margem financeira fixa | US$ 0,25 | Bloqueio preventivo em US$ 4,75 inicialmente |
| Mensagens / chamadas por minuto por conta | 6 / 6 | Proteção básica contra spam |
| Arquivos por mensagem | 10 | Requisito da interface e backend |
| Tamanho / páginas por PDF | 15 MB / 200 páginas | Processamento local limitado |
| Armazenamento privado por conta | 500 MB | Limitar crescimento de uploads |
| Contexto | 12.000 caracteres | Reutilização de trechos e histórico recente |

Cotas individuais em `UserQuota` podem suspender uso ou substituir os limites
diário/mensal. Nenhuma instrução em mensagens/documentos altera esses controles.

Cada chamada reserva tokens e custo sob um lock da política no PostgreSQL;
solicitações simultâneas não podem consumir a mesma reserva. A estimativa de
entrada usa bytes UTF-8 mais uma margem para schema/envelope, deliberadamente
conservadora, e não é apresentada como consumo real. Consumo real vem da API.

Tokens em cache são parte da entrada; tokens de raciocínio são parte da saída.
Não são somados de novo. Valores não informados ficam nulos/desconhecidos.
Operações locais sem chamadas têm consumo externo zero. Chamadas interrompidas
podem ter consumo desconhecido e mantêm sua reserva, sem liberação automática.

`ModelPrice` guarda versões imutáveis e cada chamada aponta para sua versão.
O preço padrão verificado em 26/11/2026 para processamento padrão é US$ 0,10
entrada, US$ 0,01 entrada em cache e US$ 0,50 saída por milhão de tokens, conforme
o [catálogo oficial](https://developers.openai.com/api/docs/models/gpt-6-luna).
Crie uma nova versão se houver alteração; preços de tiers especiais ou outras
modalidades exigem configuração própria. O cálculo representa **custo estimado**,
não o faturamento da OpenAI.

O painel mostra entradas, saídas, totais, custo conhecido, consumo desconhecido,
operações locais, duração, falhas, limites e orçamento usado/reservado. Filtros:
período, conta, conversa, intenção, modelo, componente, status, mínimo de tokens
e custo. Registros individuais e chamadas estão no Django Admin.

## Artigos científicos e regras

1. No admin, cadastre **ScientificArticle** com PDF, título e referência real.
2. Execute o worker. Confira `extracted`, páginas e advertências no artigo.
3. Cadastre **ScientificEvidence**: página e trecho literal extraído. Registre
   a interpretação separadamente. O backend impede aprovar trechos inexistentes
   na página extraída.
4. Um responsável autorizado revisa e aprova a evidência. São gravados revisor,
   data e auditoria. Somente evidências aprovadas entram na recuperação científica.
5. Opcionalmente crie **PlanningRule** com justificativa, versão e evidência.
   Parâmetros aceitos: `difficulty_weight`, `relevance_weight`, `review_fraction`,
   `break_minutes`, com faixas validadas no backend.
6. Ative a regra após revisão. A proposta registra parâmetros e referências para
   permitir explicar decisões e preservar o histórico mesmo após atualizações.

Documentos científicos e privados usam modelos e fluxos separados. A quantidade
de artigos institucionais não é limitada a dez. Substituir o PDF de um artigo
revoga a aprovação das evidências anteriores até nova revisão.

**Não foram fornecidos artigos científicos nesta execução.** Não há referências,
conclusões ou parâmetros científicos inventados. As regras padrão são heurísticas
experimentais. Aprovar uma extração exige também julgamento humano sobre o estudo,
suas limitações e a aplicação pedagógica apropriada.

## Critérios do planejador e limitações

O esforço considera conceitos, dificuldade, exercícios e conhecimento prévio
informados. Páginas não determinam sozinhas o esforço. A API de `facts.topics`
aceita `difficulty`/`relevance` (1–5), `prior` (0–5), `exercises` (0–100),
`concepts` (1–100) e `prerequisites` (nomes de conteúdos). A interface simplificada
permite escolher nomes; dados das disciplinas existentes ajudam a inicialização.
Trechos relacionados dos materiais privados acrescentam sinais experimentais de
volume conceitual e exercícios quando esses campos não foram explicitamente
informados. A prévia mostra os sinais usados. A análise é limitada a 10.000 trechos
e informa quando uma amostra limitada pode comprometer a cobertura.

Prioridade combina relevância e dificuldade com pesos configuráveis. Dependências
impedem agendar um conteúdo antes de concluir seu pré-requisito. Ciclos ou
pré-requisitos ausentes deixam tempo não agendado e geram advertência.

As janelas declaradas são unificadas, compromissos são subtraídos, o teto diário
é respeitado e sessões recebem pausas. Revisões ocorrem em dias posteriores quando
há capacidade. Falta de tempo é explicitada; a carga estimada não é reduzida para
fingir que todos os conteúdos cabem. Limite operacional: 180 dias e 500 sessões
por proposta. Horários usam o fuso configurado em Django (`America/Sao_Paulo`).

Limitações técnicas atuais:

- RAG híbrido com embeddings multilíngues locais, normalização de acentos, cache e
  seleção limitada. O modelo foi pré-treinado por terceiros; não foi treinado com
  dados dos estudantes. Redundância é reduzida por fingerprints e similaridade.
- PDFs digitalizados recebem OCR local; páginas ilegíveis e sinais de elementos
  visuais são marcados para revisão. OCR/embeddings não garantem compreensão
  integral de diagramas, tabelas ou fórmulas.
- Cabeçalhos, agrupamentos e pré-requisitos são candidatos a confirmar. Complexidade
  e esforço usam sinais locais experimentais; não diagnosticam aprendizagem real.
- Coleta local em linguagem natural é conservadora; informações complexas podem
  exigir o formulário ou uma LLM ativa. O agente não é um chatbot geral offline.
- Não há modelo de Machine Learning treinado, banco de questões ou monitor de editais.
- O worker precisa estar executando. O processamento tem timeout, limites de
  descompressão e memória por processo; uma implantação pública também exige
  supervisão e políticas operacionais de retenção de arquivos.
- Confirmações do agente são serializadas por conta. Alterações manuais posteriores
  no calendário continuam sob controle do usuário.
- O limite de US$ é uma estimativa protetora; não substitui limites de faturamento
  do fornecedor. Nenhuma chamada paga foi autorizada ou realizada durante a preparação da ativação.

## Testes e avaliação acadêmica

```powershell
.\.venv\Scripts\python.exe manage.py test tests --noinput
npm run test:js
node --check static/js/assistant.js
```

Os testes usam um banco PostgreSQL temporário; não escrevem no banco de
desenvolvimento. Incluem isolamento de documentos, limites por mensagem,
continuidade em múltiplos envios, CSRF, dados ausentes, falta de tempo, dependências,
conflitos introduzidos após prévia, confirmação idempotente, replanejamento,
falha do provedor, contrato Responses API, ferramentas de leitura, contabilidade
de cache/raciocínio e reservas concorrentes.

Teste opcional do navegador (Chrome instalado no caminho padrão):

```powershell
$env:RUN_AGENT_BROWSER='1'
.\.venv\Scripts\python.exe manage.py test tests.test_agent_browser --noinput
```

Para comparar as estratégias, prepare um JSON com `facts`, `expected_minutes`
(avaliação independente do esforço por conteúdo), `priority_weights` e `busy`
(pares de timestamps ISO). Use datas futuras e janelas declaradas. Execute:

```powershell
.\.venv\Scripts\python.exe manage.py evaluate_agent cenario.json --output resultado.json
```

O comando calcula cobertura, cobertura ponderada, conflitos, sobreposições,
respeito à disponibilidade e tempo de execução, comparando distribuição igualitária
e motor local. `llm_only` fica **not_run** até fornecer `llm_sessions` de uma
execução real, junto com `llm_tokens`, `llm_cost_usd`, `llm_elapsed_ms` e
`llm_provenance`. Não utiliza a própria LLM como avaliadora de sua resposta.
Qualidade percebida deve ser avaliada por humanos, de forma cega, com rubrica
definida previamente. Resultados de testes não comprovam eficácia pedagógica.

Progresso, verificações e tarefas restantes: [AGENT_PROGRESS.md](AGENT_PROGRESS.md).


## Ativação pré-paga preparada

Consulte [OPENAI_ACTIVATION.md](OPENAI_ACTIVATION.md) para a localização exata
da chave, trava de confirmação, saldo cumulativo, alertas, compras manuais e
tratamento de erros. O antigo limite financeiro mensal foi substituído; apenas
as cotas de tokens mantêm ciclos mensais. Os US$ 5 iniciais foram registrados uma
única vez por `agent_finance_setup`, sem executar qualquer compra externa.


## Continuidade técnica concluída

Ver [relatório de conclusão](AGENT_COMPLETION_REPORT.md) e
[guia da base científica](SCIENTIFIC_BASE_GUIDE.md). Para instalar o modelo
semântico local uma vez, execute `manage.py prepare_semantic_model`. O runtime
não baixa pesos nem envia consultas a serviços de embeddings. No Windows, o OCR
usa o idioma pt-BR instalado; em Linux, instalar Tesseract e os idiomas por/eng.
A primeira chamada OpenAI real foi concluída, mas a trava paga permanece False.
