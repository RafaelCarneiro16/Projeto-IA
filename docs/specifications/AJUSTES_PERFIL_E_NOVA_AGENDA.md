# ELEVA — Ajustes finais do perfil e continuidade da implementação da agenda

Antes de prosseguir com a implementação da nova agenda, realize os seguintes ajustes nas funcionalidades existentes.

## 1. Questionários e perfil do usuário

O questionário atual possui 24 perguntas e está excessivamente direcionado às técnicas e aos hábitos de estudo.

Quero conhecer melhor o usuário, incluindo suas características pessoais, dificuldades, tendências comportamentais e reações diante de situações cotidianas.

Para evitar um cadastro cansativo, divida a avaliação em dois questionários independentes.

### Conhecendo você — Perfil comportamental

Considere aproximadamente 25 a 30 perguntas que investiguem:

- Procrastinação e satisfação imediata.
- Concentração e distrações digitais.
- Disciplina e consistência.
- Organização e gestão do tempo.
- Motivação e objetivos.
- Persistência diante de dificuldades.
- Autonomia e iniciativa.
- Autocontrole.
- Adaptabilidade a imprevistos.
- Cansaço e sobrecarga.
- Desenvolvimento e manutenção de hábitos.
- Perfeccionismo e reação à frustração.

Utilize perguntas interessantes e contextualizadas com situações reais, como:

- Você tem uma tarde livre e uma atividade importante para realizar. O que normalmente acontece?
- Quando chega em casa após um dia cansativo, como lida com suas responsabilidades restantes?
- Quando não consegue cumprir uma atividade planejada, como costuma reagir?
- Quando precisa realizar uma atividade importante, mas está sem motivação, como costuma agir?
- Quando deixa de cumprir uma rotina por um dia, consegue retomá-la no dia seguinte?
- Quando acredita que não conseguirá realizar uma atividade da maneira ideal, como reage?
- Quando surge um compromisso inesperado, como reorganiza seu planejamento?
- Quando recebe uma notificação durante uma atividade importante, o que normalmente faz?
- Quando dedica bastante tempo a uma atividade e não consegue o resultado esperado, como reage?
- O que mais ajuda você a continuar trabalhando em um objetivo de longo prazo?

Combine situações com alternativas comportamentais, escalas de frequência e concordância.

Evite perguntas repetitivas, genéricas ou com respostas idealizadas excessivamente previsíveis.

### Como você aprende — Perfil de aprendizagem

Considere aproximadamente 12 a 15 perguntas sobre:

- Técnicas de aprendizagem.
- Estratégias de revisão.
- Resolução de exercícios.
- Preparação para provas.
- Distribuição dos estudos.
- Dificuldades acadêmicas.
- Organização dos conteúdos.
- Autopercepção da aprendizagem.

Reaproveite as perguntas relevantes do questionário atual.

Consulte os artigos científicos disponíveis para fundamentar as dimensões e perguntas dos dois questionários.

Priorize a qualidade das perguntas em vez da quantidade.

### Experiência dos questionários

Substitua o formulário extenso atual por uma experiência mais moderna e interativa.

Cada questionário deverá possuir:

- Uma pergunta por tela, preferencialmente.
- Indicador de progresso.
- Alternativas visualmente claras e selecionáveis.
- Salvamento automático.
- Navegação entre perguntas.
- Possibilidade de pular perguntas.
- Possibilidade de continuar posteriormente.
- Resultados independentes.
- Possibilidade de refazer a avaliação.

O usuário não deverá ser obrigado a concluir ambos na mesma sessão.

Preserve as respostas anteriores compatíveis, evitando exigir que o usuário responda novamente perguntas que não foram alteradas.

Apresente os dois questionários como etapas independentes nos cadastros pendentes da página inicial.

## 2. Resultados do perfil comportamental

Apresente os resultados por meio de barras horizontais, indicadores percentuais e breves interpretações.

Exemplo ilustrativo:

- Tendência à procrastinação: 80%.
- Facilidade de distração: 75%.
- Capacidade de concentração: 40%.
- Disciplina e consistência: 35%.
- Organização pessoal: 55%.
- Motivação para aprender: 85%.
- Capacidade de gestão do tempo: 45%.
- Adaptabilidade a mudanças: 70%.
- Persistência: 65%.
- Autonomia: 60%.

Calcule os indicadores localmente a partir das respostas, utilizando múltiplas perguntas por dimensão e uma metodologia transparente, documentada e reproduzível.

Trate adequadamente respostas ausentes, evitando apresentar resultados sem informações suficientes.

Os percentuais deverão representar pontuações normalizadas e tendências comportamentais estimadas, não diagnósticos psicológicos ou probabilidades estatísticas validadas.

Apresente também um resumo dos pontos fortes e das dificuldades identificadas.

Mantenha os resultados estruturados para utilização futura pelo motor de planejamento e pelos modelos próprios de Machine Learning da ELEVA.

## 3. Minha rotina

Simplifique a configuração de compromissos fixos e recorrentes.

Inclua um botão "Adicionar compromisso fixo", contendo:

- Nome do compromisso.
- Categoria.
- Horário de início.
- Horário de término.
- Dias da semana.
- Recorrência.

Exemplo:

Trabalho, das 07:00 às 17:30, de segunda a sexta-feira, com repetição semanal.

Utilize seletores visuais para os dias da semana e atalhos para dias úteis, finais de semana e todos os dias.

Permita cadastrar múltiplos períodos para representar intervalos.

Exemplo:

- Trabalho: 07:00 às 11:00.
- Trabalho: 12:30 às 17:30.

Os compromissos deverão aparecer automaticamente na agenda e ser considerados pelo motor de planejamento.

Preserve a configuração da rotina por inteligência artificial, utilizando a mesma estrutura de dados para ambas as formas de cadastro.

Não considere automaticamente todos os horários sem compromissos como disponíveis para estudar.

## 4. Preferências e hábitos

Remova os seguintes campos:

- Duração preferida de estudo.
- Limite de estudos.
- Meta semanal de estudos.

Essas definições deverão ser construídas futuramente por meio de conversas com a inteligência artificial, considerando o perfil comportamental, a rotina, os objetivos e a evolução dos hábitos do usuário.

Atualize as validações e os indicadores de preenchimento do perfil para que não dependam desses campos.

Evite perguntas duplicadas entre Preferências e hábitos e os novos questionários.

Preserve os dados existentes quando necessário para compatibilidade.

Não implemente ainda o futuro módulo de hábitos.

## 5. Contexto acadêmico

Realize os seguintes ajustes:

- Incluir a opção de graduação em andamento.
- Ampliar o catálogo de graduações disponíveis.
- Permitir pesquisar cursos.
- Permitir cadastrar manualmente cursos que não estejam no catálogo.
- Permitir cadastrar múltiplos cursos simultaneamente.
- Incluir cursos livres, técnicos, profissionalizantes, especializações e outras formações.
- Permitir identificar a situação de cada formação.
- Permitir identificar uma formação principal.

Apresente apenas os campos relevantes para cada tipo de curso.

Preserve a integração com Meu Semestre e Planos de Estudo, evitando cadastros duplicados.

## 6. Barra lateral principal e responsividade

Adicione um botão na parte inferior da barra lateral global para alternar entre o modo expandido e o modo compacto, exibindo apenas os ícones.

Utilize o seguinte comportamento responsivo como referência:

| Largura da tela | Comportamento padrão |
|---|---|
| A partir de 1440 px | Expandida |
| Entre 768 e 1439 px | Compacta |
| Abaixo de 768 px | Oculta, acessível pelo menu |
| Páginas com barra secundária | Compacta, exceto no modo móvel |

Ao acessar páginas como Assistente IA e Minha Agenda, recolha automaticamente a barra principal para ampliar o espaço disponível.

Ao sair dessas páginas, restaure a preferência anterior do usuário, respeitando o tamanho da tela.

No modo compacto, exiba tooltips ao passar o mouse sobre os ícones.

Não expanda automaticamente toda a barra por hover.

Permita expansão manual quando houver espaço suficiente. Em telas menores, utilize um painel temporário sobreposto ao conteúdo.

Armazene a preferência manual do usuário sem permitir que os ajustes automáticos a sobrescrevam permanentemente.

Centralize essa lógica para todas as páginas e preserve a compatibilidade com os temas Claro, Escuro e New Horizon.

## 7. Cadastro progressivo

Atualize a seção de cadastros pendentes da página inicial para apresentar:

- Informações pessoais.
- Perfil comportamental.
- Perfil de aprendizagem.
- Minha rotina.
- Preferências e hábitos.
- Contexto acadêmico.
- Meus objetivos.

Cada etapa deverá possuir seu próprio indicador de conclusão e permitir preenchimento independente.

Calcule o progresso com base nos dados efetivamente registrados.

Garanta que os campos removidos não interfiram no percentual de conclusão do cadastro.

## 8. Autorização para continuidade da nova agenda

Após concluir todos os ajustes anteriores, realizar os testes necessários e corrigir os problemas identificados, você está autorizado a iniciar automaticamente a próxima etapa de implementação da nova agenda.

Não é necessário aguardar minha aprovação intermediária.

Siga integralmente as diretrizes estabelecidas anteriormente para o redesign da agenda, incluindo:

- Barra lateral contextual.
- Meu dia como visualização principal.
- Minha semana.
- Calendário mensal.
- Compromissos.
- Minha rotina.
- Criação e edição de atividades.
- Checklists.
- Acompanhamento de progresso.
- Integração com Planos de Estudo.
- Integração com Meu Semestre.
- Resumo diário na página inicial.
- Coleta de dados comportamentais.
- Responsividade e acessibilidade.

Reutilize as estruturas desenvolvidas durante os ajustes do perfil e da rotina.

## 9. Diretrizes de execução

Preserve a arquitetura, a identidade visual, os dados e as funcionalidades existentes.

Evite refatorações desnecessárias, análises repetidas e chamadas pagas à API sem autorização.

Priorize a eficiência no consumo de tokens.

Execute as atividades autonomamente e mantenha o arquivo `docs/AGENT_PROGRESS.md` atualizado, permitindo retomar o desenvolvimento caso a execução seja interrompida.

Realize testes automatizados e valide as interfaces diretamente no navegador.

Ao finalizar os ajustes e toda a implementação da nova agenda, disponibilize a aplicação funcionando localmente e apresente um resumo das alterações, testes, limitações e pendências.

**Aguarde minha aprovação somente após concluir a implementação completa da nova agenda.**

Não inicie ainda a reformulação do Assistente IA principal, do módulo de hábitos ou do painel administrativo.