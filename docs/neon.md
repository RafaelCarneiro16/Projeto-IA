# Neon PostgreSQL — Etapa 4.1

> Atualização das Etapas 4.3–9: as três migrações iniciais de academics,
> calendar_app e study_plans foram aplicadas após revisão de SQL e reconfirmação
> do destino. Há 22 migrações aplicadas e 16 tabelas. A configuração padrão
> continua protegida contra setup de testes; `config.settings.testing` oferece
> um runner separado que cria um banco isolado novo de nome único e remove
> somente esse banco. Consulte README e IMPLEMENTATION_STATUS.md. Os números
> abaixo registram a validação histórica da Etapa 4.1.

## Arquitetura atual

A fonte única do banco é `NEON_DATABASE_URL`, lida do ambiente ou do `.env` na
raiz. Variáveis de processo prevalecem sobre o arquivo. Não existe fallback para
PostgreSQL local, SQLite ou variáveis `DB_*`. Os seis apps, o modelo de usuário,
as regras de acesso e a migração `accounts/0001_initial.py` foram preservados.

O parser é o do próprio Psycopg/libpq e mantém os parâmetros da URL. A configuração
exige endpoint Neon direto, credenciais completas e SSL obrigatório. Não aceita
endpoint `-pooler`, múltiplos hosts ou um host alternativo via `hostaddr`/serviço.
`sslmode=require` e `channel_binding=require` são os padrões quando omitidos;
modos SSL mais fortes fornecidos na URL são preservados.

O timeout padrão é 15 segundos, configurável com `NEON_CONNECT_TIMEOUT`. O
`connect_timeout` da URL tem precedência. `NEON_CONN_MAX_AGE=0` evita manter
conexões entre requisições; conexões persistentes habilitadas explicitamente têm
health checks. Não foi adicionada dependência de pool ou driver serverless.

Django 5.2.19, Psycopg 3.3.9 e libpq 18 foram encontrados neste ambiente. O
servidor conectado informou PostgreSQL **18.7**, embora anteriormente tenha sido
descrito como versão 17. Não foi alterada a versão no painel.

## Destino validado

- Projeto informado pelo responsável: `studyagent`.
- Branch: `development`, confirmada pelo responsável ao comparar o endpoint no painel.
- Banco: `studyagent`, verificado por `current_database()`.
- Role: `neondb_owner`, verificada por `current_user`.
- ID de branch reportado pelo servidor: `br-divine-shape-b64x06eb`.
- ID de endpoint reportado pelo servidor: `ep-young-moon-b6r22mqq`.
- Região no hostname: `sa-east-1` (São Paulo).

O nome humano da branch não é deduzido do nome do banco. A associação ao painel
foi confirmada pelo usuário; as consultas ao servidor fornecem os IDs técnicos.
`check_database --expected-host ... --expected-branch-id ...` permite comparar
essas identidades antes de migrar. Esses identificadores não contêm senhas.

A URL inicialmente apontava para `neondb`. Após confirmar por leitura que
`studyagent` existia no mesmo endpoint, somente o caminho do banco na URL local
foi ajustado. Endpoint, credenciais e parâmetros de segurança foram preservados.

## Migrações e dados

O banco de destino não possuía tabelas antes da aplicação. As 19 migrações
versionadas do Django e de `accounts` foram inspecionadas e aplicadas no sentido
normal. Não houve reversão, reset, exclusão de tabelas ou exclusão manual de
registros. As evoluções históricas internas do Django ocorreram sobre tabelas
criadas nessa mesma inicialização; não havia colunas com dados preexistentes.

Cadastro, login e logout de usuários continuam usando as implementações Django
existentes. Validá-los de ponta a ponta envolve gravações de usuários, perfis,
`last_login` e sessões, portanto depende de autorização específica ou de um
ambiente isolado. As verificações de somente leitura não simulam persistência.

Depois de autorização explícita do responsável, duas contas fictícias foram
cadastradas em uma única transação externa. Foram validados hash de senha,
leitura dos registros recém-gravados, criação de perfil, login, logout, sessão,
CSRF e isolamento dos perfis nas duas direções. A transação foi revertida por
rollback, sem exclusão de dados preexistentes ou criação de banco. O logout do
Django gerencia a própria sessão temporária dentro dessa transação. As contagens anteriores de usuários,
perfis e sessões foram preservadas e nenhum registro temporário permaneceu.
Contadores de IDs podem avançar mesmo após rollback.

A verificação posterior confirmou **19 migrações aplicadas**, **zero pendentes**
e **11 tabelas Django presentes**. Não foram deixadas contas de demonstração.
Passaram **29 testes Django sem banco** e **5 testes JavaScript**. O check do
Django, a compatibilidade das dependências e a inspeção de segredos nos arquivos
versionáveis também passaram; URL e senha reais não foram encontradas nesses
arquivos. O `.env` foi confirmado como ignorado e não rastreado pelo Git.

## Testes sem risco de recriação do banco compartilhado

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py check_database
.\.venv\Scripts\python.exe manage.py migrate --check
.\.venv\Scripts\python.exe manage.py test tests.test_bootstrap tests.test_settings tests.test_database_config tests.test_access.AnonymousAccessTests --verbosity 2
node --test tests/guest-drafts.test.cjs
```

O runner bloqueia suítes que solicitem setup de banco antes de criar ou apagar
qualquer banco. Os testes de integração anteriores continuam no repositório,
mas precisam de ambiente isolado autorizado para voltar a executar. Não
contornar a proteção trocando o runner contra esta branch compartilhada.

## Novo desenvolvedor

1. Clonar o repositório e instalar Python e `requirements.txt` em um ambiente virtual.
2. Copiar `.env.example` para `.env`, sem sobrescrever configuração existente.
3. Gerar uma chave Django própria, conforme o README.
4. Obter acesso autorizado ao projeto Neon e selecionar branch `development`,
   banco `studyagent` e a role autorizada. O convite será realizado posteriormente.
5. Copiar a URL **direta**, com pooling desativado, para `NEON_DATABASE_URL`.
6. Preservar os parâmetros SSL e channel binding. Não publicar URL nem senha.
7. Conferir o endpoint no painel, executar `check_database` e `migrate --check`.
   Coordenar qualquer migração pendente com o outro desenvolvedor.
8. Usar somente os testes sem banco documentados até haver ambiente isolado.

Não é necessário instalar servidor PostgreSQL local. O `.env`, o cluster local
antigo, ambientes virtuais e arquivos temporários continuam ignorados pelo Git.

## Segredos e erros

URLs não são registradas pelo código de configuração. Erros do parser e do
comando de conexão são resumidos sem propagar mensagens brutas que possam incluir
credenciais. O filtro de erros de produção também trata `DATABASE_URL` como
segredo. Não habilitar DEBUG em um ambiente publicamente acessível.

Não é possível provar a rotação de todas as credenciais anteriormente expostas
somente testando a nova conexão. A rotação foi confirmada pelo responsável para
a role utilizada; outras credenciais expostas devem ser revisadas no provedor,
sem voltar a compartilhá-las. Não foram testadas senhas antigas.

## Referências

- [Conectar ao Neon](https://neon.com/docs/connect/connect-from-any-app)
- [Conexões diretas e pooling](https://neon.com/docs/connect/connection-pooling)
- [PostgreSQL no Django 5.2](https://docs.djangoproject.com/en/5.2/ref/databases/)
