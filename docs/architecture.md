# Arquitetura do StudyAgent

## Fronteiras de domínio

`core` mantém infraestrutura, componentes e helpers compartilhados. `accounts`
mantém identidade e preferências. `academics` mantém períodos/disciplinas;
`calendar_app` centraliza datas e avaliações; `study_plans` mantém objetivos e
atividades; `assistant` contém exclusivamente a interface e o limite autenticado
da futura conversa. Não há dependências cíclicas de modelos.

Todos os modelos acadêmicos derivam de `OwnedModel`: usuário, criação e última
alteração. O `save()` valida o modelo e a propriedade das relações. Os formulários
recebem `user` do servidor, nunca do POST, e filtram os ModelChoiceFields pelo
proprietário. Views buscam objetos por `user=request.user` antes de usar o ID.
Prefetch de disciplinas e atividades também é limitado ao usuário.

Não usar `QuerySet.update`, `bulk_create` ou SQL direto para criar/mudar relações
de domínio sem repetir as validações: esses mecanismos ignoram `Model.save`.
Constraints no PostgreSQL protegem datas, categorias e status locais; validações
que atravessam relações ficam no modelo e nos formulários do backend.

## Relacionamentos

```mermaid
erDiagram
    User ||--o| StudentProfile : possui
    User ||--o{ Semester : organiza
    Semester ||--o{ Subject : contem
    User ||--o{ Subject : possui
    User ||--o{ Event : possui
    Subject o|--o{ Event : relaciona
    User ||--o{ StudyPlan : possui
    StudyPlan ||--o{ StudyTask : contem
    User ||--o{ StudyTask : possui
```

Avaliações não possuem uma tabela redundante: são eventos `exam`/`assignment`
vinculados a uma disciplina e aparecem no semestre e no calendário. Ao remover
uma disciplina, eventos são preservados com `subject=NULL`. A remoção de um
período remove disciplinas; a de um plano remove suas atividades. Confirmações
explícitas precedem essas ações via POST e CSRF.

Progresso é calculado a partir de atividades concluídas. Não há IA, estimação de
desempenho ou progresso simulado. Datas de atividade devem pertencer ao intervalo
do plano; mudar datas de um plano com atividades incompatíveis é recusado.

## Views, templates e operações

`core/crud.py` implementa formulários de criação/edição e confirmação de exclusão.
Cada módulo declara suas URLs e form classes explicitamente. Páginas de listagem
permanecem públicas; consultas acadêmicas só são feitas se o usuário estiver
autenticado. `calendar_app:events` é um feed JSON privado e sem cache, limitado
ao intervalo pedido e ao usuário. Datas e intervalos são validados.

Templates herdam `layouts/base.html`, que inclui sidebar, navbar, ícones e
mensagens. A sidebar lista exatamente quatro destinos. Perfil/configurações
ficam na navbar. O navegador usa Alpine para o shell e FullCalendar para a agenda;
CRUD persistente usa formulários Django e redirecionamentos, sem frontend separado.

`assistant:start_conversation` exige autenticação e CSRF, mas retorna 501 até
existir integração real. A interface não envia o conteúdo digitado nem produz
respostas falsas. Estados de carregamento/erro e área de histórico estão preparados.

## Visitantes e aparência

Rascunhos de notas antigos continuam nas chaves `studyagent:guest:v1:*`.
Eventos usam `studyagent:events:v1`; planos/períodos locais usam
`studyagent:organizer:v1:*`. Os documentos têm versão, limites e uso de texto
seguro no DOM. Nenhum rascunho é enviado automaticamente ao servidor.

Não há importação implementada. Uma futura importação deverá mostrar os dados,
pedir confirmação e usar uma transação autenticada com validação de versão,
limites e propriedade das relações. Login não implica consentimento para importar.

`studyagent:theme:v1` mantém light/dark/system. O script no head escolhe o tema
antes do CSS. Automático reage ao SO e alterações sincronizam entre abas.
Preferência explícita local prevalece; num navegador sem escolha local, a
preferência do perfil é disponibilizada após login. Salvar preferências da conta
atualiza explicitamente conta, sessão e navegador.

## Persistência e testes

O banco é PostgreSQL, configurado pelos valores `DB_NAME`, `DB_USER`,
`DB_PASSWORD`, `DB_HOST` e `DB_PORT` do ambiente ou do `.env`. O desenvolvimento
usa a instalação local; os testes usam o banco temporário criado pelo runner
padrão do Django.

As três novas migrações são iniciais/aditivas e criam cinco tabelas. Nenhum
modelo de usuário ou migração anterior foi substituído. O SQL foi revisado antes
de aplicar no destino conferido por hostname, ID de branch e current_database.

## Integração futura da IA

Criar uma camada de serviços em `assistant` que receba o usuário autenticado e
dependa dos serviços de domínio. Manter chamadas externas fora de templates e
modelos. Cada ferramenta do agente deverá validar propriedade no backend;
um ID sugerido pelo modelo não autoriza acesso. Histórico, resultados de testes
e uso de preferências precisam de modelos e consentimento próprios quando esse
escopo for autorizado. Não expor credenciais de provedores ao navegador.

## Planejador e ritmo de estudo

`apps/planner` mantém as janelas semanais de disponibilidade e a tela de rotina,
que salva preferências e horários em uma única transação. As respostas opcionais
do questionário de estilo são armazenadas em `StudyStyleAnswer`, uma linha por
usuário e pergunta; a pontuação de adiamento atualiza o perfil. As questões são
autorrelatos originais, não uma adaptação validada de escalas psicológicas, e
geram tendências para ajustar o plano, não rótulos sobre a pessoa.
