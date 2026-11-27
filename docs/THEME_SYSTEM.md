# Sistema de temas da ELEVA

## Estrutura

- `static/themes/registry.json`: registro único das opções de aparência.
- `static/themes/light.css`, `dark.css`, `new-horizon.css`: propriedades visuais de cada tema.
- `static/images/eleva-v2/` e `static/images/new-horizon/`: recursos oficiais das identidades.
- `assets/css/tokens.css`: ponte entre os tokens semânticos e o Tailwind CSS 4, além das medidas comuns do layout.
- `assets/css/components.css`: estrutura compartilhada dos componentes; utiliza variáveis, sem condições por tema.
- `apps/core/themes.py`: leitura do registro para os formulários e templates Django.
- `apps/core/templatetags/appearance.py` e `templates/components/theme_head.html`: cabeçalho compartilhado, inclusive na página de erro 500 que funciona sem banco.
- `static/js/theme-init.js`: aplicação da preferência antes da renderização, persistência e sincronização entre abas.

O tema Automático acompanha a preferência do sistema operacional usando Claro ou Escuro. New Horizon é uma escolha independente. A preferência local continua em `studyagent:theme:v1`; a conta continua utilizando o campo `StudentProfile.theme` e a sessão existente. A preferência local tem prioridade sobre a conta. A escolha não exige autenticação.

## Modificar um tema

Edite seu arquivo em `static/themes/`. Mantenha os nomes semânticos e ajuste apenas seus valores. As folhas são carregadas pelo template base a partir do registro, depois do CSS compartilhado. Não precisam passar pelo compilador Tailwind. Alterações nos componentes ou utilitários continuam exigindo `npm run build`.

As paletas e os recursos dos temas Claro e Escuro anteriores foram preservados. A configuração visual deixou de ficar misturada em `tokens.css`; as opções antes repetidas no JavaScript e no template agora são lidas do registro.

## Criar e registrar um tema

1. Copie `static/themes/new-horizon.css` para `static/themes/meu-tema.css` e troque o seletor por `[data-theme="meu-tema"]`. Defina todos os tokens visuais utilizados. Use um identificador estável com até 32 caracteres.
2. Coloque os recursos em `static/images/meu-tema/`. Aponte as variáveis de imagem para esses arquivos, com caminhos relativos à folha CSS, por exemplo `url("../images/meu-tema/logo.svg")`. Use os logotipos oficiais, sem redesenhá-los.
3. Adicione uma entrada no registro:

```json
{
  "id": "meu-tema",
  "label": "Meu tema",
  "icon": "sun",
  "css": "themes/meu-tema.css",
  "browserColor": "#101114",
  "favicon": "images/meu-tema/favicon.svg"
}
```

Escolha um ícone já existente em `templates/components/icons.html`. A ordem do registro determina a ordem das opções. Preserve as entradas `system`, `light` e `dark`. A folha Claro deve continuar sendo a primeira folha de tema: fornece a aparência padrão e os tokens herdados.

Reinicie o servidor após modificar o registro, pois sua leitura é armazenada em memória. Em produção, execute também `collectstatic` pelo processo habitual. Não é necessário editar templates, JavaScript, componentes, formulários ou criar uma migração para cada novo tema.

## Propriedades disponíveis

| Grupo | Tokens principais |
|---|---|
| Tipografia | `--font-sans`, `--font-display` |
| Marca | `--brand-gradient`, `--logo`, `--sidebar-logo`, `--symbol`, `--brand-pattern` |
| Ações e seleção | `--primary`, `--primary-hover`, `--on-primary`, `--primary-soft`, `--primary-text`, `--secondary`, `--hover`, `--focus` |
| Superfícies | `--canvas`, `--surface`, `--surface-alt`, `--navbar`, `--hero-background` |
| Conteúdo e formulários | `--text`, `--muted`, `--border`, `--input-border` |
| Barra lateral | `--sidebar`, `--sidebar-text`, `--sidebar-muted`, `--sidebar-border`, `--sidebar-surface`, `--sidebar-hover`, `--sidebar-active`, `--sidebar-active-text` |
| Feedback | `--success`, `--warning`, `--danger`, `--info`, e suas variantes `-soft` |
| Acabamento | `--shadow`, `--shadow-menu`, `--backdrop`, `--radius`, `--radius-lg`, `--motion` |
| Calendário | `--calendar-*`: bordas, superfícies, eventos, texto, botões, hover, seleção e dia atual |

`--control-accent` define a cor dos controles nativos (checkbox/radio). `faviconPng`, `appIcon` e `manifest` são metadados opcionais do registro para ícones de instalação e dispositivos móveis; seguem o mesmo padrão de caminhos relativos ao diretório estático.

`--logo` é usado nas superfícies principais; `--sidebar-logo` permite uma versão diferente na barra lateral. Os componentes da barra lateral recebem seu próprio contexto semântico, permitindo sidebar escura e conteúdo claro sem duplicar componentes. Não redefina nesses componentes os tokens de origem como referências de volta aos próprios aliases.

Os utilitários Tailwind `bg-primary`, `bg-canvas`, `bg-surface`, `text-content`, `text-muted` e `border-line` usam os mesmos tokens. Novos componentes devem consumir esses utilitários ou variáveis semânticas, evitando cores fixas. Estenda os tokens quando uma propriedade realmente precisar variar por tema; não acrescente condições de nomes de temas aos componentes.

## Decisões do New Horizon

Sidebar `#101114`, área principal `#F4F5F7`, cards e navbar brancos, destaque `#F97316`. Botões e item ativo usam texto `#101114` sobre laranja para contraste. Links e foco usam variantes mais escuras acessíveis. O degradê mantém os quatro pontos presentes nos SVGs oficiais, incluindo o intermediário `#FA5632`; seu uso se limita à marca e ao detalhe institucional existente. Inter e Sora continuam sendo servidas localmente.

O kit recebido contém vetores, imagens, tokens e paleta; não inclui um mockup de dashboard separado. A implementação segue as diretrizes escritas, sem criar páginas ou modificar o layout para reproduzir funcionalidades de mockups.

O FullCalendar recebe os tokens no próprio elemento `.calendar-shell.fc`. O seletor anterior esperava um descendente `.fc` e não atingia o calendário. As cores efetivamente exibidas anteriormente foram mantidas nos arquivos Claro/Escuro; New Horizon usa suas próprias cores sem alterar tamanhos ou a disposição da agenda.

A migração `accounts/0003_extensible_theme_preference.py` amplia somente a preferência de tema para 32 caracteres (`new-horizon` ultrapassa os 10 anteriores) e remove a lista fechada de três valores no banco. A validação das opções permanece nos formulários e no modelo, a partir do registro. Dados e preferências existentes são mantidos. Nenhuma regra de estudo ou integração de IA foi modificada.

## Validação e manutenção

```powershell
npm.cmd run build
npm.cmd run test:js
.\.venv\Scripts\python.exe manage.py test tests.test_ui tests.test_themes --noinput
$env:RUN_THEME_BROWSER='1'
.\.venv\Scripts\python.exe manage.py test tests.test_themes --noinput
```

O teste de navegador utiliza Chrome headless instalado no Windows, uma conta sintética e um banco temporário. Valida alternância, recarga, rotas, cores anteriores, recursos oficiais e ausência de overflow em desktop, tablet e celular. As capturas ficam em `.cache/theme-new-horizon-*.png`. Nenhuma chamada paga é realizada. Os testes de contraste verificam texto AA e indicadores de foco/campos em todos os temas; os testes Django verificam persistência na conta e registro de um tema adicional sem alterações em componentes.

Não há editor de temas nem personalização de cores pela interface. A manutenção é exclusivamente por código.

### Atualização de arquivos no navegador

O cabeçalho usa a tag `versioned_static`, que acrescenta uma versão calculada pelo conteúdo às URLs do inicializador, do JavaScript compartilhado, do CSS compilado e das folhas de temas. Assim, mudanças nesses arquivos invalidam o cache automaticamente. Isso evita reutilizar a validação antiga que rejeitava `new-horizon` e voltava para Automático. Uma aba aberta antes da atualização precisa ser recarregada para receber o novo cabeçalho.

## Registro de conclusão — 26/11/2026

- Concluídos: separação dos temas, registro central, New Horizon, recursos oficiais, persistência local/conta, ícones por tema e integração com o calendário.
- Migração de preferência aplicada no PostgreSQL local, preservando os valores existentes.
- Build frontend e verificações Django aprovados, sem migrações pendentes.
- Regressão: 177 testes em 88,992 s, sem falhas; dois testes opcionais ignorados (fluxo anterior do agente no navegador e benchmark documental).
- Verificação final específica: 10 testes aprovados em 31,280 s, incluindo Chrome, painel administrativo e página 500.
- JavaScript: 15 testes aprovados, incluindo persistência, sincronização, preferência do sistema e contraste dos três temas.
- Inspeção visual: assistente, calendário, configurações, painel administrativo e menu móvel; verificação automática de nove rotas em desktop, tablet e celular, sem overflow horizontal.
- Ambiente local confirmado: configurações e CSS do New Horizon respondem HTTP 200. Selecione New Horizon em `/contas/configuracoes/`.
- Pendências: nenhuma de implementação. A próxima etapa é a avaliação visual pelo usuário. Nenhuma chamada paga à OpenAI foi realizada nesta etapa.
