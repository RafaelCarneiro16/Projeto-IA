# ELEVA

Aplicação Django Full Stack para organizar agenda, vida acadêmica e planos de estudo.
Interface em português, Tailwind CSS 4, Alpine.js e FullCalendar; persistência no
Neon PostgreSQL. Não há integração real de inteligência artificial nesta versão.

A identidade ELEVA utiliza o símbolo reforçado e os arquivos do kit fornecido.
Títulos usam Sora e textos usam Inter, com fontes locais. Veja a aplicação,
os arquivos e a validação em [docs/ELEVA.md](docs/ELEVA.md). Os identificadores
técnicos StudyAgent foram preservados para manter compatibilidade com dados e ferramentas.

## Estado da implementação

- Design system centralizado; temas claro, escuro e automático.
- Sidebar com quatro áreas, menu mobile e navbar com perfil/configurações.
- Assistente com interface de chat e indicação explícita de indisponibilidade da IA.
- Agenda mensal, semanal e diária; eventos e avaliações com categorias.
- Períodos letivos, disciplinas, professores, horários e avaliações.
- Planos com objetivos, prazos, atividades e progresso calculado.
- Cadastro, login, logout, edição de perfil, preferências e alteração de senha.
- CRUDs autenticados, CSRF e consultas restritas ao proprietário.
- Rascunhos de visitantes no navegador, sem importação automática para a conta.

A revisão automatizada passou. A inspeção visual em navegador ficou pendente
porque a ferramenta de Computer Use bloqueou o Chrome ao não conseguir
identificar com segurança sua URL no Windows. Não foi feito deploy.
Veja o relatório e checkpoint em [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md).

## Requisitos

- Python 3.13; Django 5.2.19 e Psycopg 3 conforme `requirements.txt`.
- Node.js 22+ e npm 10+; ambiente validado com Node 24.14.0 e npm 11.9.0.
- Neon PostgreSQL com conexão direta e SSL obrigatório. Não exige PostgreSQL local.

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

Salve a chave gerada em `DJANGO_SECRET_KEY` no `.env`, entre aspas simples. Obtenha
privadamente uma URL direta no painel Neon: projeto `studyagent`, branch
`development`, banco `studyagent`, role autorizada. Desative **Connection pooling**
e salve a URL em `NEON_DATABASE_URL`. Preserve SSL e channel binding. Não envie
URLs completas ou senhas pelo chat, Git ou capturas de tela.

Variáveis do processo prevalecem sobre `.env`. `DJANGO_READ_DOT_ENV=False`
desabilita sua leitura. Não há fallback local/SQLite e variáveis `DB_*` antigas
não são utilizadas. `NEON_CONNECT_TIMEOUT=15` é o padrão; timeout da URL prevalece.
`NEON_CONN_MAX_AGE=0` evita conexões persistentes entre requisições.

## Migrações e execução

Antes de migrar, confirme no painel que o endpoint pertence à branch desejada:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py check_database
.\.venv\Scripts\python.exe manage.py migrate --plan
```

`check_database` consulta banco, role, TLS e IDs do Neon. Use também
`--expected-host` e `--expected-branch-id` com os identificadores conferidos no
painel. O nome `studyagent` sozinho não comprova a branch.

Somente após conferir o SQL, os efeitos e o destino:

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
| Assistente | Interface pública; tentativa de conversa direciona ao login | Interface; backend informa indisponibilidade (501), sem salvar mensagens |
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

## Testes seguros

O runner padrão bloqueia criação/exclusão de bancos de teste na configuração da
aplicação. Para verificações sem banco:

```powershell
.\.venv\Scripts\python.exe manage.py test tests.test_bootstrap tests.test_settings tests.test_database_config tests.test_access.AnonymousAccessTests tests.test_ui
npm run test:js
```

Para a suíte completa, use **um banco isolado novo**. A role precisa de CREATEDB;
isso não é uma exigência para o usuário de runtime em produção. O nome deve ser
único, no formato a seguir:

```powershell
$env:NEON_ISOLATED_TEST_DATABASE = 'studyagent_test_' + ([guid]::NewGuid().ToString('N').Substring(0,12))
.\.venv\Scripts\python.exe manage.py test tests --settings=config.settings.testing
```

O runner recusa `studyagent`, nomes inválidos, bancos preexistentes, `--keepdb` e
execução paralela. Cria um banco separado, aplica as migrações nele e remove
somente o banco criado por aquela execução. Não executa os testes de escrita
nas tabelas do banco compartilhado. Não contorne essas proteções trocando o
runner. Em caso de interrupção abrupta, revise o nome do banco isolado antes de
qualquer limpeza; nunca remova o compartilhado.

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
hosts explícitos e uma URL Neon do ambiente correto. HTTPS, cookies seguros e
HSTS estão habilitados. Configure proxy/TLS conforme a infraestrutura; não
presumir cabeçalhos de proxy confiáveis. DEBUG deve ficar desabilitado.

```powershell
npm ci
npm run build
.\.venv\Scripts\python.exe manage.py collectstatic --noinput --settings=config.settings.production
```

O manifesto gera nomes com hash, usados pelos templates. A hospedagem deverá
servir `STATIC_ROOT`; o servidor de produção não foi provisionado nesta tarefa.
Uploads de documentos e sua entrega autenticada não foram implementados.

## Colaboração e IA futura

O segundo desenvolvedor poderá configurar seu ambiente virtual, executar
`npm ci`, copiar o exemplo de ambiente e obter privadamente acesso autorizado
à branch. O convite não foi realizado. Coordenem migrações e mantenham branches
de código separadas. Não publiquem `.env`, dados pessoais ou ambientes locais.

A futura IA deve entrar por `apps/assistant`, chamar serviços de domínio e
aplicar as mesmas regras de usuário dos CRUDs. Conversas, testes de perfil,
resultados e recomendações exigirão autenticação e autorização explícita para
uso de dados. Não há chamadas a LLM, RAG, predição ou extração inteligente de PDF.

Documentação: [arquitetura](docs/architecture.md), [estado e validação](docs/IMPLEMENTATION_STATUS.md),
[Neon](docs/neon.md), [estilos](docs/tailwind.md), [política de acesso](docs/access-policy.md).

## Licença

MIT, preservada no arquivo `LICENSE`. Não foram feitos commits, pushes ou deploys.
