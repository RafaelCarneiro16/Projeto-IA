# Diretriz obrigatória — Etapas de aprovação e painel administrativo

## 1. Organização da execução

Divida toda a implementação em duas grandes etapas, com dois momentos principais de aprovação humana.

### Etapa 1 — Redesign visual do assistente

Execute integralmente as alterações visuais solicitadas no prompt, incluindo:

- Interface conversacional inspirada no ChatGPT.
- Navegação global compacta.
- Barra lateral de histórico.
- Nova caixa de mensagens.
- Menu de ferramentas.
- Anexação de documentos.
- Comportamento da rolagem.
- Responsividade.
- Compatibilidade com os temas existentes.
- Testes visuais e funcionais.

Execute essa etapa autonomamente, sem solicitar aprovação para decisões técnicas intermediárias.

Não inicie alterações substanciais na inteligência artificial durante essa etapa.

Ao concluir, disponibilize a aplicação no ambiente local, apresente um resumo das alterações e interrompa a execução para que eu possa testar e aprovar o redesign.

Realize eventuais correções solicitadas antes de prosseguir.

**Somente inicie a segunda etapa após minha autorização explícita.**

### Etapa 2 — Evolução da inteligência artificial

Após a aprovação do redesign, execute autonomamente as demais atividades previstas no prompt:

- Integração dos artigos científicos.
- Extração e estruturação de evidências.
- Interpretação inteligente de materiais acadêmicos.
- Identificação de conhecimentos explícitos e implícitos.
- Identificação de pré-requisitos.
- Calibração do motor de planejamento.
- Aprimoramento da compreensão contextual.
- Otimização do consumo de tokens.
- Aprimoramento do painel administrativo.
- Testes funcionais.
- Experimentos acadêmicos.
- Documentação final.

Não solicite aprovação individual para cada módulo, alteração de código ou decisão técnica simples.

Agrupe as atividades que dependam de intervenção humana, incluindo revisão científica, autorizações financeiras e avaliações pedagógicas.

Continue executando todas as atividades independentes enquanto essas pendências aguardam resolução.

Ao finalizar as atividades possíveis, disponibilize a aplicação para minha segunda aprovação, permitindo que eu teste a inteligência artificial e avalie a qualidade dos resultados.

## 2. Painel administrativo de inteligência artificial

A implementação deverá contemplar obrigatoriamente um painel administrativo moderno, intuitivo e integrado à identidade visual da ELEVA.

Analise a infraestrutura de monitoramento existente e reutilize os componentes que já estiverem implementados.

Não quero apenas registros técnicos no Django Admin. Quero uma interface administrativa dedicada, com indicadores, gráficos, tabelas, filtros e detalhamento das operações realizadas pelo agente.

### Visão geral

Apresente:

- Total de tokens consumidos.
- Tokens de entrada e saída.
- Tokens em cache, quando informados pelo provedor.
- Total de chamadas à API.
- Total de interações.
- Média de tokens por interação.
- Custo acumulado.
- Custo médio por interação.
- Saldo estimado.
- Orçamento disponível.
- Usuários ativos.
- Tempo médio de processamento.
- Quantidade de documentos processados.
- Erros e chamadas bloqueadas.

### Gráficos e filtros

Disponibilize gráficos de:

- Consumo diário, semanal e mensal.
- Evolução dos custos.
- Consumo por usuário.
- Consumo por modelo.
- Consumo por componente do agente.
- Consumo por tipo de solicitação.

Permita filtrar por período, usuário, conversa, modelo, componente e status.

### Monitoramento por usuário

Permita selecionar um usuário e visualizar seu histórico de consumo, quantidade de interações, custos, limites e utilização acumulada.

### Monitoramento por mensagem

Permita selecionar uma interação específica e visualizar:

- Identificador da interação.
- Usuário.
- Data e horário.
- Tipo de solicitação.
- Modelo utilizado.
- Quantidade de documentos processados.
- Número de chamadas externas.
- Tokens de entrada.
- Tokens de saída.
- Tokens em cache, quando disponíveis.
- Consumo total.
- Custo estimado.
- Tempo de processamento.
- Status da execução.
- Componentes utilizados.

Apresente também o detalhamento individual de cada chamada externa associada à interação.

Evite contabilizar tokens duplicadamente.

### Monitoramento por componente

Identifique quais componentes são responsáveis pelo consumo, incluindo:

- Classificação de intenções.
- Interpretação de solicitações.
- Interpretação de documentos.
- Análise semântica.
- Recuperação científica.
- Planejamento.
- Replanejamento.
- Geração de respostas.
- Outras operações externas.

Diferencie claramente operações locais de chamadas pagas.

Operações comprovadamente executadas localmente deverão apresentar consumo zero de tokens da API. Dados indisponíveis deverão ser identificados como desconhecidos, e não como zero.

### Controle financeiro

Permita acompanhar e administrar os limites financeiros existentes, incluindo:

- Orçamento global.
- Limites individuais.
- Consumo acumulado.
- Margem de segurança.
- Alertas.
- Reservas financeiras.
- Bloqueios de utilização.
- Preços dos modelos.
- Habilitação e desabilitação das chamadas externas.

Preserve os limites atuais e não autorize automaticamente aumentos de orçamento.

Diferencie custos estimados internamente de valores efetivamente confirmados pelo provedor.

### Administração científica

Integre ao painel a administração da base científica, permitindo acompanhar:

- Artigos importados.
- Evidências extraídas.
- Evidências pendentes de revisão.
- Evidências aprovadas.
- Regras pedagógicas.
- Versões das regras.
- Utilização das evidências nos planejamentos.

### Segurança e identidade visual

O painel deverá ser acessível exclusivamente por usuários com permissões administrativas.

Não exponha chaves de API, documentos privados ou informações pessoais desnecessárias.

Utilize o sistema modular de temas da ELEVA, mantendo uma interface profissional, minimalista e responsiva.

Não utilize dados fictícios para preencher indicadores reais. Quando não houver registros, apresente estados vazios adequados.

## 3. Critérios de aprovação

Existirão dois momentos principais de aprovação:

**Aprovação 1:** conclusão do redesign visual.

**Aprovação 2:** conclusão das melhorias do agente, integração científica, painel administrativo e testes.

Não interrompa o desenvolvimento desnecessariamente entre essas aprovações.

Solicite intervenções adicionais somente quando forem indispensáveis por razões científicas, financeiras, de segurança ou integridade dos dados.

Mantenha o arquivo `docs/AGENT_PROGRESS.md` atualizado para permitir a retomada do desenvolvimento entre as etapas.

Estas diretrizes prevalecem sobre instruções anteriores referentes à ordem de execução e aos momentos de aprovação.