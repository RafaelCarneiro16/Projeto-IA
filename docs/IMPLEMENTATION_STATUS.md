# Checkpoint — Etapas 4.3 a 9

Atualizado em 14/11/2026. Trabalho local, sem commits, pushes ou deploys.

## Situação individual

| Etapa | Situação |
| --- | --- |
| 4.3 | Implementada: tokens semânticos e componentes centralizados, formulários, feedback e modais |
| 4.4 | Implementada: light/dark/system, persistência local, preferência da conta, foco e padrões responsivos |
| 5 | Implementada: sidebar de quatro destinos, estado ativo, recolhimento, menu mobile e navbar |
| 6 | Implementada: chat sem IA, calendário mensal/semanal/diário, semestre e planos, com rascunhos visitantes |
| 7 | Implementada: cinco modelos, três migrações aditivas aplicadas e CRUD autenticado |
| 8 | Implementada: perfil, preferências acadêmicas/aparência, alteração de senha e mensagens |
| 9 | Verificações automatizadas aprovadas; revisão visual em navegador bloqueada pela ferramenta |

## Validações realizadas

- A suíte completa de 71 testes Django passou em um banco separado de nome único.
- Mais 3 testes de proteção do runner isolado passaram, sem tocar no banco.
- 14 testes JavaScript passaram: notas locais, calendário local, temas e contraste.
- Tema automático acompanha mudanças do SO; tema explícito é preservado em reload;
  preferência local prevalece sobre a da conta; storage indisponível é tratado.
- Pares centrais de texto/fundo e feedback cumprem contraste AA (4,5:1) nos dois
  temas; bordas de campos e foco também foram verificados com mínimo de 3:1.
- CRUD, datas, relacionamentos, CSRF, login/logout, senha, perfil e isolamento foram
  verificados por testes no banco isolado, incluindo IDs e relações forjados.
- `manage.py check` passou; `makemigrations --check --dry-run` não encontrou mudanças.
- Build de CSS/bibliotecas e `collectstatic` de produção passaram.
- Oito páginas públicas renderizaram em configuração de produção, resolvendo
  CSS/JavaScript com hash pelo manifesto sem realizar consulta ao banco.
- Sintaxe dos arquivos JavaScript verificada com `node --check`.

O banco isolado criado para cada execução foi removido pelo runner. Não foram
criadas contas ou registros de demonstração no banco compartilhado.

## Neon compartilhado

Destino conferido: banco `studyagent`, branch `development`, endpoint
`ep-young-moon-b6r22mqq`, ID de branch `br-divine-shape-b64x06eb`. A associação do
nome humano ao endpoint foi confirmada pelo responsável anteriormente e os IDs
foram conferidos novamente por leitura. TLS ativo; servidor informa PostgreSQL 18.7.

Migrações aplicadas após inspeção de SQL e efeitos:

- `academics/0001_initial`: Semester e Subject; constraint de datas.
- `calendar_app/0001_initial`: Event; índice usuário/início e constraints.
- `study_plans/0001_initial`: StudyPlan e StudyTask; constraints de datas/status.

Somente CREATE TABLE, índices e ADD CONSTRAINT previstos. Contagens de usuários
e perfis anteriores foram preservadas. Nenhuma migração destrutiva ou reversão.

## Limite da revisão visual

O preview local respondeu HTTP 200. A tentativa de abrir o navegador integrado
retornou `The browser access host is unavailable`. O inventário mostrou Chrome
disponível, mas a seleção de sua janela foi bloqueada por não ser possível
determinar a URL atual com confiança suficiente para a política da ferramenta.
Computer Use foi encerrado e não houve tentativa de contornar o bloqueio com
outro mecanismo de automação de navegador.

Portanto, não há captura ou inspeção visual real concluída de desktop/mobile.
Os controles de teclado, menu, responsividade e formulários devem receber essa
última revisão manual no navegador antes de considerar toda a Fase 9 encerrada.
Os testes DOM controlados não são apresentados como substitutos de navegador.

## Continuação sem repetir trabalho

1. Ler README e este checkpoint; não reinstalar Tailwind ou refazer migrações.
2. Executar `npm ci` somente se dependências estiverem ausentes ou alteradas;
   executar `npm run build` se fontes mudarem.
3. Iniciar `manage.py runserver` e revisar visualmente as quatro páginas, perfil,
   configurações, formulários e confirmações, em desktop, tablet e celular.
4. Conferir claro, escuro, automático, ausência de overflow horizontal e foco.
5. Para testar escrita, usar exclusivamente o runner isolado documentado; não
   cadastrar dados de teste na branch compartilhada.
6. Corrigir somente problemas observados e repetir checks proporcionais.

Não há autorização para integração de LLM, agentes, RAG, PDFs inteligentes,
convites, commits, pushes ou deploys. Importação de rascunhos para conta não existe.
O servidor de preview criado para a revisão foi encerrado ao finalizar as
verificações. Para revisar manualmente, inicie-o com o comando do README.
