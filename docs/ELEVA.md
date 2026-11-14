# Identidade visual ELEVA

## Fonte e preservação

O kit `ELEVA_Kit_IdentidadeVisual.zip` fornecido pelo responsável é a fonte dos
elementos de marca. Foram copiados 20 SVGs/PNGs, sem editar seus bytes, para
`static/images/eleva-v2/`. O inventário com SHA-256 está em
`assets/brand/eleva/asset-manifest.json`; paleta e README originais estão ao lado.

O símbolo ascendente reforçado foi preservado: stroke-width 72 no símbolo,
logotipos e ícone vetorial, e 34 na geometria própria do favicon. Não foi
reconstruído com CSS, fontes, ícones de terceiros ou outro desenho.

Os SVGs dos logotipos completos contêm texto com dependência de DejaVu Sans,
em vez de letras convertidas em curvas. Para não alterar a aparência fornecida
por fallback de fontes no navegador, os logotipos completos usam os PNGs do
próprio kit, com 3300px de largura. Símbolo, favicon e ícone vetorial continuam
SVG. As imagens usam object-fit: contain e dimensões proporcionais, sem filtros.
Não foi usado painel de branding como logotipo.

O README do kit identifica o material como reconstrução vetorial aproximada e
não como arquivo mestre original. Esta implementação utiliza o material
fornecido como aprovado, sem tentar corrigir ou redesenhar a marca.

## Aplicações

- Sidebar e cabeçalho mobile: componente `brand_logo.html` com variantes claro/escuro.
- Login, cadastro e página inicial: mesmo componente e arquivos originais.
- Rodapé: marca consistente em todas as páginas do layout.
- Assistente e estado de carregamento do envio: símbolo reforçado SVG.
- Erro 500: símbolo e favicon em caminhos diretos, sem depender do manifesto.
- Favicon SVG/PNG, apple-touch-icon e manifesto do aplicativo: arquivos novos do kit.
- Todos os títulos e referências visíveis à marca passaram de StudyAgent para ELEVA.

Não existiam arquivos ELEVA antigos no repositório inspecionado. A marca anterior
era StudyAgent com um ícone genérico. Identificadores técnicos, nomes de banco,
rotas, chaves de localStorage e APIs JavaScript internas foram mantidos para não
alterar funcionalidades nem perder preferências e rascunhos existentes.

## Cores e tipografia

`assets/css/tokens.css` centraliza a paleta oficial:

| Token | Valor |
| --- | --- |
| brand-navy | #081F40 |
| brand-electric | #5B5EFF |
| brand-mint | #22D3B6 |
| brand-gray | #E5E7EB |
| brand-purple | #B66BFF |
| brand-cyan | #22D9F3 |
| brand-white | #FFFFFF |

Variantes semânticas são tons derivados para contraste, foco e hover. Cores
funcionais de erro/aviso foram preservadas. O gradiente copia os stops do SVG
fornecido; sua aplicação decorativa é discreta, sem alterar os arquivos da marca.
As ações principais usam azul elétrico sólido com texto branco, evitando texto
de baixo contraste sobre a parte ciano do gradiente.

Sora Bold/ExtraBold é usada em títulos e destaques; Inter nos textos, menus,
campos e botões. As fontes não estavam incluídas no kit. Foram adicionados
`@fontsource-variable/inter` e `@fontsource-variable/sora`, ambos 5.3.0, com WOFF2
Latin/Latin Extended servidos localmente e licenças SIL OFL preservadas.
O desenho do logotipo não é recriado com essas fontes.

`assets/css/fonts.css` define as fontes. `scripts/build-vendor.mjs` copia os
arquivos e licenças para `static/fonts/`, ignorado pelo Git. Execute `npm ci` e
`npm run build` ao preparar outro ambiente. Não há chamadas a Google Fonts/CDN
durante a navegação. A distribuição e licença estão documentadas em
[Inter](https://fontsource.org/fonts/inter/use) e
[Sora](https://fontsource.org/fonts/sora/use).

## Arquivos alterados

- `assets/css/app.css`, `tokens.css`, `base.css`, `components.css`; novo `fonts.css`.
- `scripts/build-vendor.mjs`, `package.json`, `package-lock.json`, `.gitignore`.
- Novos `assets/brand/eleva/*`, `static/images/eleva-v2/*` e `static/eleva-v2.webmanifest`.
- Novos componentes `brand_logo.html`, `brand_symbol.html`, `brand_head.html`, `footer.html`.
- `templates/layouts/base.html`, componentes de sidebar/navbar e navegação antiga.
- Templates de início, assistente, login, cadastro, perfil, configurações, senha,
  agenda, semestre, planos, formulários, confirmações e erros: marca/títulos.
- `static/js/theme-init.js`: cor do navegador acompanha o tema efetivo.
- `apps/core/context_processors.py`: apenas o título público padrão mudou para ELEVA.
- `tests/test_bootstrap.py`: expectativa do nome público atualizada.
- `README.md` e esta documentação.

Não foram alterados modelos, migrações, regras de negócio, autenticação, URLs,
endpoints ou credenciais. Não houve operações de banco nesta atualização.

## Verificações

- 20 assets comparados byte a byte com o ZIP, incluindo versões de fundo claro/escuro.
- SVGs inspecionados quanto a scripts/referências externas antes da cópia.
- Logotipos e símbolo PNG inspecionados visualmente como arquivos locais.
- Build e collectstatic de produção concluídos, com fontes e padrão gráfico resolvidos.
- Oito páginas públicas renderizadas em produção com zero consultas ao banco.
- 19 URLs estáticas referenciadas conferidas; WOFF2, ícones e manifesto íntegros.
- 38 testes Django seguros e 14 testes JavaScript aprovados; manage.py check sem problemas.
- Contraste de texto, estados, campos e foco passou nos dois temas.
- Nenhuma referência visível a StudyAgent ou ao antigo brand-mark permaneceu nos templates.

Os caminhos `eleva-v2` evitam reutilizar URLs de assets antigos. Em produção,
CSS, fontes e imagens carregados por static usam nomes com hash do manifesto,
invalidando o cache quando mudam. O manifesto de aplicativo usa os ícones
originais nesse novo caminho de versão; ele não acrescenta suporte offline.

O navegador conectado retornou `The browser access host is unavailable`.
Portanto não foi possível confirmar visualmente a interface renderizada,
responsividade ou o estado do cache de uma sessão real. Essas verificações
manuais continuam pendentes; não se usou outro mecanismo para contornar o bloqueio.

Não foram feitos commits, pushes ou deploys.
