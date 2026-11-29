# ELEVA

Aplicação Django Full Stack para organizar agenda, vida acadêmica e planos de estudo.
Interface em português, Tailwind CSS 4, Alpine.js e FullCalendar; persistência no
PostgreSQL local. Inclui agente híbrido com planejamento local, processamento de PDFs,
histórico privado, OCR, busca semântica local e integração OpenAI opcional. Veja
[o relatório técnico](docs/AGENT_COMPLETION_REPORT.md),
[o guia do agente](docs/AGENT.md) e [a ingestão científica](docs/SCIENTIFIC_BASE_GUIDE.md).

A identidade ELEVA utiliza o símbolo reforçado e os arquivos do kit fornecido.
Títulos usam Sora e textos usam Inter, com fontes locais. Veja a aplicação,
os arquivos e a validação em [docs/ELEVA.md](docs/ELEVA.md). Os identificadores
técnicos StudyAgent foram preservados para manter compatibilidade com dados e ferramentas.

## Estado da implementação

- Design system centralizado; temas claro, escuro e automático.
- Sidebar com quatro áreas, menu mobile e navbar com perfil/configurações.
- Assistente com histórico, PDFs privados, prévias de estudo, confirmação na agenda e controle de consumo.
- Agenda mensal, semanal e diária; eventos e avaliações com categorias.
- Períodos letivos, disciplinas, professores, horários e avaliações.
- Planos com objetivos, prazos, atividades e progresso calculado.
- Rotina semanal, disponibilidade e questionário científico opcional para adaptar os planos.
- Cadastro, login, logout, edição de perfil, preferências e alteração de senha.
- CRUDs autenticados, CSRF e consultas restritas ao proprietário.
- Rascunhos de visitantes no navegador, sem importação automática para a conta.

O fluxo do agente foi validado em testes de integração e Chrome headless, com
banco temporário e inspeção das capturas de desktop e celular. Não foi feito deploy.
Veja o relatório e checkpoint em [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md).

## Requisitos

- Python 3.13; Django 5.2.19 e Psycopg 3 conforme `requirements.txt`.
- Node.js 22+ e npm 10+; ambiente validado com Node 24.14.0 e npm 11.9.0.
- PostgreSQL instalado e ativo localmente.

## Instalação no Windows / PowerShell

Na raiz do repositório, com Python 3.13 instalado:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m ensurepip --upgrade
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm ci
npm run build
```

O `uv` pode ser usado opcionalmente no lugar de pip, como nas etapas anteriores.
`requirements.in` declara dependências Python diretas e `requirements.txt` fixa
as versões resolvidas. `package-lock.json` fixa as ferramentas do frontend.

Copie `.env.example` para `.env` **somente se o arquivo ainda não existir**:

```powershell
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Salve a chave gerada em `DJANGO_SECRET_KEY` no `.env`, entre aspas simples.
Configure `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` e `DB_PORT` para o
PostgreSQL local. O exemplo usa o banco `studyagent`, o usuário `postgres`,
host `localhost` e porta `5432`; preencha a senha correspondente à sua instalação.
Crie o banco `studyagent` pelo pgAdmin ou com `createdb -U postgres studyagent`.
Não envie senhas pelo chat, Git ou capturas de tela.

Variáveis do processo prevalecem sobre `.env`. `DJANGO_READ_DOT_ENV=False`
desabilita sua leitura. `DB_CONN_MAX_AGE=0` mantém conexões curtas por padrão.

## Migrações e execução

Antes de migrar, confirme que o serviço PostgreSQL local está ativo e que as
variáveis `DB_*` apontam para o banco correto:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py check_database
.\.venv\Scripts\python.exe manage.py migrate --plan
```

`check_database` confirma a conexão e o banco local configurado. Use
`--expected-database` para conferir um nome diferente de `DB_NAME`.

Após conferir o plano e o destino:

```powershell
.\.venv\Scripts\python.exe manage.py migrate --noinput
.\.venv\Scripts\python.exe manage.py runserver
```

Abra `http://127.0.0.1:8000/`. Durante alterações de interface, mantenha em outro
terminal:

```powershell
npm run dev
```

O watcher compila CSS; não inicia o Django. Não foi criado um superusuário nem
uma conta de demonstração. Se necessário, crie sua própria conta pelo cadastro.

## Público e privado

| Área | Visitante | Conta autenticada |
| --- | --- | --- |
| Assistente | Interface pública; conversa exige login | Histórico privado, PDFs, planejamento local e geração externa opcional |
| Agenda | Eventos em rascunho no navegador | Eventos salvos na conta |
| Meu Semestre | Rascunhos locais de períodos e disciplinas | CRUD de períodos, disciplinas e avaliações |
| Planos | Rascunhos locais com progresso manual | Planos, atividades e progresso real calculado |
| Configurações | Aparência no navegador | Aparência, preferências acadêmicas e segurança |
| Perfil / senha | Exige login | Edição apenas da própria conta |

As operações de banco exigem autenticação e CSRF; as quatro páginas principais
permanecem públicas. Exclusões exigem confirmação por formulário POST.
O tema local tem prioridade no dispositivo; em um navegador sem preferência,
a aparência salva no perfil é recuperada após login. Salvar preferências atualiza
a conta e o navegador explicitamente.

Rascunhos ficam na origem do navegador, sem backup/sincronização. Evite informações
sensíveis em dispositivos compartilhados. Login/logout não importam nem apagam
rascunhos automaticamente. Não existe importação de rascunhos para a conta ainda.

## Modelos e regras

- `accounts.User` e `StudentProfile`: identidade, preferências, senha gerenciada pelo Django.
- `academics.Semester` e `Subject`: períodos, datas, professores, horários e notas.
- `calendar_app.Event`: compromissos, sessões, aulas, provas e entregas; disciplina opcional.
- `study_plans.StudyPlan` e `StudyTask`: objetivos, prazos, status e atividades.

Avaliações usam `Event`, evitando duplicação de datas com a agenda. O progresso
é a proporção de atividades concluídas, não uma estimativa fictícia. O status do
plano é uma escolha manual do estudante e não altera esse cálculo.

Datas são validadas no backend; eventos exigem término posterior ao início.
Prazos de atividades devem ficar dentro das datas do plano. Horários dos
formulários usam `America/Sao_Paulo`; o calendário usa o fuso do navegador.
Para eventos de dia inteiro, o término é exclusivo: meia-noite do dia seguinte.

Excluir período remove suas disciplinas; os eventos permanecem sem esse vínculo.
Excluir plano remove suas atividades. As telas de confirmação informam os efeitos.

## Testes

Os testes que usam banco rodam no banco de teste criado pelo Django
(`test_<DB_NAME>`). A role do PostgreSQL local precisa ter permissão `CREATEDB`.
Para verificações que não dependem de banco:

```powershell
.\.venv\Scripts\python.exe manage.py test tests.test_bootstrap tests.test_settings tests.test_database_config tests.test_access.AnonymousAccessTests tests.test_ui
npm run test:js
```

Para a suíte completa, execute:

```powershell
.\.venv\Scripts\python.exe manage.py test tests
```

O Django aplica as migrações no banco de teste e o remove ao terminar. Os dados
do banco de desenvolvimento não são usados pelos testes.

## Estilos e scripts

- `assets/css/tokens.css`: cores semânticas dos dois temas, tipografia, espaçamento, raios e sombras.
- `assets/css/base.css`: reset, foco, acessibilidade e comportamento global.
- `assets/css/components.css`: botões, campos, cards, alertas, badges, modais e layout.
- `assets/css/app.css`: imports, camadas e fontes de detecção do Tailwind.
- `templates/components/`: componentes Django reutilizáveis.
- `static/js/theme-init.js`: tema aplicado antes do CSS para evitar flashes.
- `static/js/app.js`: shell Alpine, preferências e interações comuns.
- `scripts/build-vendor.mjs`: copia Alpine e FullCalendar para estáticos locais.

`npm run build` copia bibliotecas e compila CSS minificado. `npm run dev` prepara
bibliotecas e observa o CSS; `dev:css` observa somente CSS; `build:css` compila
somente CSS; `build:vendor` copia bibliotecas; `test:js` verifica o JavaScript.
Não há CDN ou fonte externa obrigatória. HTMX não foi adicionado: não havia
atualização parcial que justificasse outra dependência.

## Produção

Configure `DJANGO_SETTINGS_MODULE=config.settings.production`, chave forte,
hosts explícitos e as variáveis `DB_*` do PostgreSQL. HTTPS, cookies seguros e
HSTS estão habilitados. Configure proxy/TLS conforme a infraestrutura; não
presumir cabeçalhos de proxy confiáveis. DEBUG deve ficar desabilitado.

```powershell
npm ci
npm run build
.\.venv\Scripts\python.exe manage.py collectstatic --noinput --settings=config.settings.production
```

O manifesto gera nomes com hash, usados pelos templates. A hospedagem deverá
servir `STATIC_ROOT`; o servidor de produção não foi provisionado nesta tarefa.
PDFs do assistente usam entrega autenticada. Não exponha MEDIA_ROOT como diretório
público. Para documentos em segundo plano, mantenha `manage.py agent_worker` ativo.

## Colaboração e inteligência artificial

O segundo desenvolvedor poderá configurar seu ambiente virtual, executar
`npm ci` e criar um PostgreSQL local conforme o exemplo de ambiente. Coordenem
migrações e mantenham branches de código separadas. Não publiquem `.env`, dados
pessoais ou ambientes locais.

A inteligência está em `apps/assistant`, com serviços separados para escopo,
contexto, PDFs, recuperação lexical, planejamento, ferramentas, consumo e provedores.
O modo padrão é local; chamadas OpenAI precisam de configuração explícita.
Consulte [execução, configuração e limitações](docs/AGENT.md) e o
[acompanhamento da implementação](docs/AGENT_PROGRESS.md).

Documentação: [arquitetura](docs/architecture.md), [estado e validação](docs/IMPLEMENTATION_STATUS.md),
[estilos](docs/tailwind.md), [política de acesso](docs/access-policy.md).

## Licença

MIT, preservada no arquivo `LICENSE`. Não foram feitos commits, pushes ou deploys.

## Evolução local de 28/11/2026

A página inicial fica em `/`, com o slogan oficial e os quatro acessos rápidos.
O assistente permanece em `/assistente/`, com histórico, anexos e exclusão de conversas.
O painel próprio está em `/administracao/`, preservando `/admin/`.

Consulte [administração e primeiro superadministrador](docs/ADMINISTRACAO.md),
[interpretação pedagógica e limites](docs/PEDAGOGICAL_INTERPRETATION.md),
[avaliação real exploratória](docs/experiments/README.md) e
[o checkpoint de continuidade](docs/AGENT_PROGRESS.md).

O artigo de Dunlosky et al. (2013) foi importado e processado com 150 candidatos
à revisão. Nenhuma dessas novas evidências foi aprovada automaticamente.
A interpretação estruturada alimenta o planejador; validade pedagógica, calibração
de esforço e novos usos científicos continuam sujeitos à revisão independente.

## Perfil progressivo e rotina

O perfil em `/contas/perfil/` reúne informações pessoais, avaliação de autorrelato,
hábitos, rotina, objetivos e evolução. A página Início permite completar os dados
progressivamente. Novas contas acessam a plataforma sem questionário obrigatório.
Configure compromissos recorrentes manualmente ou pela conversa em
`/assistente/?entry=routine`, sempre com revisão e confirmação antes de registrar
na agenda existente. Consulte [uso, arquitetura e limites científicos](docs/PERFIL_INTELIGENTE.md).
A continuidade da agenda foi autorizada no pedido complementar. Consulte
[nova agenda e central de execução](docs/AGENDA.md) e [questionários independentes](docs/QUESTIONARIOS_V2.md).

## Inteligência híbrida e acompanhamento — 29/11/2026

A atualização de conversa contextual acrescenta cartões versionados, confirmação
separada de conteúdos, metas ligadas às tarefas, proposta conjunta e evidências de
diagnóstico por etapa. Consulte [entrega, ensaios reais e causas corrigidas](docs/CONTEXTUAL_CONVERSATION_REPORT.md).

A LLM interpreta intenções e materiais; os motores locais escolhem estratégias,
esforço e horários; o backend valida e executa propostas confirmadas. Minha Agenda
centraliza a rotina e a disponibilidade. Aulas têm acompanhamento opcional e revisões
com confirmação. Meu Semestre reúne os registros da semana; Minha evolução distingue
cadastro, conhecimento da demanda, início registrado e tempo realizado informado.

Consulte [validação da inteligência híbrida](docs/HYBRID_STAGE1_REPORT.md),
[acompanhamento e limites dos indicadores](docs/LEARNING_OBSERVATIONS.md) e
[entrega das duas etapas](docs/HYBRID_FINAL_REPORT.md).
Para iniciar servidor e worker localmente: `powershell -File scripts/run-eleva.ps1`.
Para reiniciar apenas os processos Python deste projeto:
`powershell -File scripts/restart-eleva.ps1`. Ambos usam janela oculta para o worker;
os logs ficam em `.cache/`. O worker acompanha alterações de código em desenvolvimento.
