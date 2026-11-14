# Estilos e componentes

O projeto usa Tailwind CSS 4.3.5, Alpine.js 3.17.5 e FullCalendar 6.1.22, com versões
fixas no npm/lockfile. Nenhuma biblioteca é carregada por CDN. `npm ci` instala as
ferramentas e `npm run build` copia as bibliotecas e compila CSS minificado.

## Onde alterar a identidade visual

- `assets/css/tokens.css`: todos os valores de cores semânticas, tipografia,
  espaçamentos, raios, sombras e dimensões globais. `:root` é claro;
  `[data-theme="dark"]` redefine os mesmos tokens para escuro.
- `assets/css/base.css`: Preflight é importado em app.css; esta camada define
  foco, comportamento global, acessibilidade e preferência por movimento reduzido.
- `assets/css/components.css`: botões, campos, cards, alertas, badges, tabelas,
  modais, estados vazios, shell, chat e customizações semânticas do calendário.
- `templates/components/`: marcação reutilizável para ícones, sidebar, navbar,
  títulos, formulários, mensagens, aparência e rascunhos de visitantes.

Não espalhar cores hexadecimais nos templates nem editar CSS compilado. Classes
semânticas existentes incluem `btn`, `btn-primary`, `btn-secondary`, `btn-danger`,
`input-base`, `card`, `page-title`, `badge`, `alert`, `empty-state` e `modal`.
O layout usa breakpoint de 800px para o drawer e de 1100px para colunas adicionais.

## Scripts

| Comando | Efeito |
| --- | --- |
| `npm run dev` | Copia bibliotecas locais e inicia watcher de CSS |
| `npm run dev:css` | Watcher somente de CSS |
| `npm run build` | Bibliotecas + CSS minificado |
| `npm run build:css` | Somente CSS minificado |
| `npm run build:vendor` | Copia Alpine, FullCalendar e locale pt-BR |
| `npm run test:js` | Testes de rascunhos, calendário local e temas |

`static/css/app.css` e `static/vendor/` são saídas ignoradas pelo Git. Fontes são
lidas apenas de templates, apps e JavaScript; `.env`, testes, ambientes Python e
arquivos compilados não entram na detecção. Use classes completas, sem montar
nomes como `bg-{{ cor }}-500`. Tailwind v4 usa configuração CSS, sem config v3.

## Temas

`static/js/theme-init.js` executa no head antes do CSS. Usa a escolha local ou,
num navegador sem preferência, o tema do perfil disponibilizado na sessão após
login. `system` consulta e acompanha `prefers-color-scheme`. A seleção persiste
em `studyagent:theme:v1`; eventos storage sincronizam abas. Falhas de armazenamento
não quebram a página. Salvar preferências explicitamente atualiza conta e navegador.
Não há flash intencional de tema claro antes de aplicar a preferência.

## Acessibilidade

Link para pular ao conteúdo, foco visível, labels, mensagens de erro, regiões
aria-live e suporte a movimento reduzido estão centralizados. O drawer mobile
usa inert no conteúdo de fundo e trap de Tab, fecha com Escape e restaura foco.
Modais de rascunho usam dialog nativo. Ícones decorativos usam aria-hidden e
botões só com ícone têm nome acessível. O tema usa tokens com contraste AA nos
pares de texto e feedback verificados pelos testes.

## Estáticos

O template-base usa `{% static %}`. Produção utiliza ManifestStaticFilesStorage:

```powershell
npm ci
npm run build
.\.venv\Scripts\python.exe manage.py collectstatic --noinput --settings=config.settings.production
```

A hospedagem deve servir STATIC_ROOT. Não há deploy ou servidor de produção
configurado por esta tarefa. Bibliotecas de calendário injetam seu CSS padrão;
as customizações de cores vêm dos tokens de components.css.

## Limite da verificação visual

Build, coleta e resolução de manifesto foram verificados, assim como temas,
contraste e interações por testes DOM controlados. A ferramenta Computer Use
bloqueou a seleção de Chrome por não conseguir determinar sua URL atual. Falta
uma inspeção visual real de desktop, tablet e celular, sem contornar esse bloqueio.
