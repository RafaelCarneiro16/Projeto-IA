# Política de acesso e dados locais

As quatro áreas principais são públicas para navegação. Não aplicar
LoginRequiredMiddleware a toda a aplicação nem login_required às páginas índice.

## Rotas públicas

`/`, `/healthz/`, `/assistente/`, `/agenda/`, `/semestre/`, `/planos/`,
`/contas/login/`, `/contas/cadastro/` e GET de `/contas/configuracoes/`.
Visitantes recebem apenas dados locais/estados vazios; as views não consultam
registros acadêmicos de contas. As notas locais e os novos rascunhos permanecem
sem sincronização ou envio automático ao servidor.

## Operações privadas

- Criação/edição/exclusão de períodos e disciplinas em `/semestre/`.
- Cadastro de avaliações e eventos; o feed `/agenda/eventos/` também exige login.
- Planos e atividades, incluindo conclusão/reabertura por POST.
- Perfil, preferências acadêmicas, alteração de senha e persistência na conta.
- `/assistente/conversas/`: mensagens autenticadas, CSRF, limites e chave de idempotência.
- Histórico, PDFs e propostas: sempre filtrados pela conta autenticada; objetos alheios retornam 404.
- Calendário pelo agente: somente confirmação explícita por POST; revalidação e transação.
- `/assistente/gestao/`: exige staff e permissões de leitura de interações/chamadas.
- PDFs privados não devem ser servidos diretamente por MEDIA_URL.
- Admin exige conta administrativa e permissões do Django.

Logout só aceita POST com CSRF. Tentativas anônimas de operações privadas são
redirecionadas ao login; um POST sem CSRF pode receber 403 antes disso.
Exclusões exigem formulário de confirmação. GET nunca exclui ou conclui tarefas.

Cada busca de registro é limitada por request.user. Um ID recebido do cliente
não muda o proprietário; objetos alheios retornam 404. ModelChoiceFields são
limitados aos registros da conta e os modelos repetem a verificação das relações.
Páginas privadas e listas acadêmicas não são armazenadas em cache compartilhado.
O perfil não tem rota por ID e ignora user_id enviado em GET/POST.

## Armazenamento no navegador

- Notas: `studyagent:guest:v1:calendar|academics|study_plans` (formato anterior preservado).
- Eventos: `studyagent:events:v1`, objeto `{version:1, events:[...]}`.
- Períodos/planos locais: `studyagent:organizer:v1:academics|study_plans`,
  objeto `{version:1, records:[...]}`.
- Aparência: `studyagent:theme:v1`; estado de sidebar: `studyagent:sidebar`.

Notas têm limite de 10.000 caracteres, rascunhos estruturados de 200 registros
por módulo e eventos locais de 1.000 registros. Conteúdo é tratado como texto,
sem interpolar HTML do usuário. Falhas de storage são informadas e o navegador
não oferece garantia de backup. O armazenamento é compartilhado por pessoas que
usam o mesmo navegador/origem. Logout não apaga rascunhos e login não os importa.

## Importação futura

Não existe endpoint de importação nesta versão. A futura implementação deverá
mostrar dados selecionáveis e pedir confirmação antes de enviar/vincular dados,
validar versão, campos, limites e propriedade de relações, usar POST autenticado
com CSRF e transação, evitar duplicações e só remover dados locais após sucesso
e escolha explícita. A fonte local nunca é confiável por si só.

Histórico e recomendações do agente exigem conta autenticada. Resultados de
avaliação acadêmica humana e treinamento comportamental continuam pendentes.
O uso de dados em pesquisa requer consentimento aplicável e processo próprio.

## Testes

Há testes para rotas públicas sem conexão, CSRF, IDs e relações forjadas,
isolamento nas duas direções, formulários, senha e dados locais. A suíte com
escrita só usa o runner de banco isolado descrito no README. O runner padrão
continua recusando setup de banco na configuração compartilhada.
