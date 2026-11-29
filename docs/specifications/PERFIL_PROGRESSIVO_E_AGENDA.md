# ELEVA — Evolução do perfil inteligente, cadastro progressivo e agenda personalizada

## 1. Contextualização e objetivo

Atue como um Engenheiro de Software Sênior, Engenheiro de Inteligência Artificial e especialista em UX/UI Design, com experiência em plataformas SaaS, sistemas de produtividade e planejamento inteligente.

Dê continuidade ao desenvolvimento da ELEVA, preservando sua arquitetura, identidade visual, sistema modular de temas e funcionalidades existentes.

Após realizar testes com o Assistente IA, identifiquei problemas relacionados à demora no processamento, excesso de informações técnicas nas respostas, compreensão contextual e dificuldade de integração entre os planejamentos e a agenda.

Antes de reformular o comportamento do agente principal, quero construir uma estrutura sólida de informações individuais e organização acadêmica.

A ELEVA deverá ser capaz de conhecer o usuário, compreender suas características comportamentais, interpretar sua rotina, organizar seus compromissos e acompanhar a execução dos planejamentos.

O objetivo é estabelecer um ciclo contínuo:

**Conhecer → Planejar → Executar → Avaliar → Adaptar.**

Nesta implementação, priorize a construção das estruturas necessárias para conhecer o usuário e acompanhar a execução de suas atividades.

A inteligência artificial principal será aprimorada posteriormente, utilizando essas informações.

## 2. Diagnóstico inicial

Antes de implementar as alterações, analise o repositório, a documentação e as funcionalidades existentes, especialmente:

- Autenticação e cadastro.
- Perfil do usuário.
- Rotina e disponibilidade.
- Agenda e compromissos recorrentes.
- Meu Semestre.
- Planos de Estudo.
- Assistente IA.
- Base científica e artigos disponibilizados.
- Gateway de inteligência artificial.
- Controle financeiro e monitoramento de tokens.
- Sistema de navegação.
- Sistema modular de temas.

Identifique o que já está implementado, o que precisa ser aprimorado e quais estruturas podem ser reutilizadas.

Não reconstrua funcionalidades que já estejam funcionando corretamente.

Consulte os artigos científicos disponibilizados para identificar quais informações individuais, comportamentais e acadêmicas são relevantes para a personalização dos planejamentos.

## 3. Direção visual e princípios de UX

Toda a implementação deverá seguir a identidade visual da ELEVA, utilizando o tema New Horizon como principal referência estética.

Preserve:

- Logotipo e símbolo oficial.
- Degradê característico da marca.
- Tipografia oficial.
- Barra lateral global preta no tema New Horizon.
- Superfícies limpas.
- Destaques em laranja.
- Ícones modernos e consistentes.
- Sistema modular de temas Claro, Escuro e New Horizon.

Utilize como referências conceituais de experiência:

- TickTick: organização de tarefas e checklists.
- Google Calendar: visualizações semanal e mensal.
- Sunsama: integração entre tarefas e disponibilidade.
- Structured: organização cronológica da rotina.

Não copie suas identidades visuais.

A interface deverá transmitir a qualidade de uma plataforma SaaS profissional, jovem, tecnológica e minimalista.

Priorize facilidade de utilização, hierarquia visual, consistência, acessibilidade e informações acionáveis.

Evite excesso de cards, gráficos, sombras, textos, indicadores e elementos decorativos sem finalidade.

# ETAPA 1 — PERFIL INTELIGENTE E CADASTRO PROGRESSIVO

## 4. Cadastro inicial do usuário

Mantenha o processo de criação de conta simples e objetivo.

Solicite inicialmente apenas as informações essenciais para autenticação e utilização da plataforma.

Não obrigue o usuário a preencher um questionário comportamental extenso ou cadastrar toda sua rotina antes de acessar a ELEVA.

Após criar sua conta, o usuário deverá acessar normalmente a plataforma e completar progressivamente suas informações.

Preserve o sistema de autenticação existente.

Diferencie informações obrigatórias, opcionais e necessárias apenas para determinadas funcionalidades.

## 5. Reformulação da página inicial

Preserve a identidade institucional da página Início e o banner principal com o slogan oficial:

**"Uma inteligência que conecta você com o futuro que você deseja."**

Mantenha os acessos rápidos às funcionalidades principais:

- Assistente IA.
- Minha Agenda.
- Meu Semestre.
- Planos de Estudo.

A página inicial deverá adaptar seu conteúdo conforme o nível de preenchimento do perfil e a utilização da plataforma.

### 5.1. Perfil incompleto

Logo abaixo do banner institucional, implemente uma seção denominada:

**"Vamos conhecer você melhor?"**

Utilize uma descrição semelhante a:

"Complete seu perfil para que a ELEVA possa criar planejamentos cada vez mais personalizados para você."

Apresente um indicador de progresso e as seguintes etapas de configuração:

1. Informações pessoais.
2. Perfil comportamental.
3. Minha rotina.
4. Preferências e hábitos de estudo.
5. Contexto acadêmico.
6. Meus objetivos.

Cada etapa deverá apresentar:

- Ícone representativo.
- Título.
- Breve descrição do benefício.
- Status de preenchimento.
- Tempo estimado de conclusão, quando possível.
- Botão para iniciar ou continuar o preenchimento.

Utilize os estados Pendente, Em andamento e Concluído.

Calcule o progresso utilizando informações efetivamente registradas no banco de dados.

Permita salvar preenchimentos parciais e continuar posteriormente.

Ao concluir uma etapa, atualize automaticamente o progresso da página inicial.

Permita dispensar temporariamente essa seção e retomá-la posteriormente pelo perfil.

Não utilize mecanismos que pressionem excessivamente o usuário.

### 5.2. Perfil completo

Após a conclusão das etapas de configuração, substitua a seção extensa de cadastro por uma visão resumida do cotidiano do usuário.

Apresente, quando houver informações disponíveis:

- Atividades de hoje.
- Próximos compromissos.
- Próximas provas e entregas.
- Tempo de estudo planejado.
- Progresso diário.
- Planos de estudo ativos.
- Próximas ações recomendadas.

Mantenha um indicador discreto de perfil completo e um acesso para atualização das informações.

Utilize exclusivamente dados reais.

Quando não houver atividades cadastradas, apresente estados vazios úteis, orientando o usuário sobre como começar.

A integração completa desse resumo com a nova agenda deverá ser finalizada na Etapa 2.

## 6. Reformulação do perfil do usuário

Transforme Meu Perfil em uma central de informações individuais utilizadas para personalização da ELEVA.

Organize a interface em abas ou seções:

### Informações pessoais

Dados básicos e informações relevantes para contextualização do usuário.

### Perfil comportamental

Avaliação das características individuais relacionadas à aprendizagem, organização e execução de atividades.

### Minha rotina

Compromissos recorrentes, horários habituais, disponibilidade e descrição da rotina atual.

### Preferências e hábitos de estudo

Informações sobre como o usuário costuma estudar, suas dificuldades, estratégias, preferências e experiências anteriores.

### Meus objetivos

Objetivos acadêmicos e demais metas relevantes para a organização dos estudos.

### Minha evolução

Histórico de execução, regularidade, progresso e dificuldades observadas ao longo da utilização da plataforma.

O contexto acadêmico deverá permanecer integrado ao módulo Meu Semestre.

Permita consultar, editar, complementar e atualizar as informações posteriormente.

Não crie formulários ou estruturas de dados duplicadas entre os módulos.

## 7. Avaliação comportamental inteligente

Implemente uma avaliação comportamental direcionada à aprendizagem, produtividade e organização pessoal.

Não desenvolva apenas um teste genérico de personalidade. O objetivo é obter informações que possam influenciar efetivamente as decisões do motor de planejamento.

Considere dimensões como:

- Procrastinação.
- Concentração.
- Disciplina.
- Organização.
- Persistência.
- Autonomia.
- Motivação.
- Gestão do tempo.
- Regularidade.
- Autoconhecimento acadêmico.
- Capacidade de seguir planejamentos.
- Dificuldade para retomar atividades interrompidas.

Consulte os artigos científicos disponibilizados para determinar quais dimensões possuem fundamentação relevante.

### 7.1. Questionário

Considere inicialmente aproximadamente 20 a 30 perguntas, ajustando a quantidade conforme a fundamentação científica e a experiência do usuário.

Utilize perguntas estratégicas, linguagem simples e escalas de resposta adequadas.

Exemplos ilustrativos:

- Costumo deixar atividades importantes para perto do prazo.
- Consigo manter a concentração durante atividades que exigem esforço mental prolongado.
- Tenho facilidade para seguir uma rotina previamente planejada.
- Quando não consigo cumprir uma atividade, tenho dificuldade para retomar meu planejamento.
- Costumo subestimar o tempo necessário para concluir minhas tarefas.
- Tenho dificuldade para começar atividades que considero complexas.
- Consigo identificar quando realmente compreendi determinado conteúdo.

Esses exemplos não constituem um questionário cientificamente validado. Utilize os artigos para fundamentar a seleção e a interpretação das perguntas definitivas.

A interface deverá ser interativa, moderna e dividida em etapas, com indicador de progresso.

Permita interromper, continuar e refazer a avaliação.

### 7.2. Interpretação dos resultados

Estruture as respostas de maneira que possam ser utilizadas pelo motor de planejamento.

Diferencie instrumentos cientificamente validados de questionários próprios desenvolvidos para a ELEVA.

Respeite requisitos de licenciamento e aplicação de instrumentos científicos.

Não invente pesos, coeficientes, correlações ou níveis de confiança.

Não apresente a avaliação como diagnóstico psicológico ou clínico.

Não atribua validade estatística a indicadores que ainda não foram validados.

Os resultados deverão permitir futuramente a personalização de aspectos como:

- Duração das sessões.
- Divisão de atividades complexas.
- Antecipação de tarefas.
- Frequência de revisões.
- Distribuição da carga de estudos.
- Estratégias de acompanhamento.
- Metas intermediárias.
- Replanejamento.

Diferencie recomendações fundamentadas cientificamente de heurísticas experimentais.

## 8. Preferências e hábitos de estudo

Crie uma seção específica para compreender como o usuário estuda atualmente.

Considere informações como:

- Frequência de estudos.
- Tempo habitual dedicado aos estudos.
- Horários em que percebe maior produtividade.
- Dificuldades para iniciar atividades.
- Dificuldades de concentração.
- Estratégias de revisão.
- Utilização de exercícios.
- Familiaridade com técnicas de aprendizagem.
- Preferências por leitura, vídeos, exercícios e outros formatos.
- Ambiente habitual de estudos.
- Percepção sobre o próprio desempenho.

Utilize essas informações para complementar a avaliação comportamental.

Não trate preferências por determinado formato como comprovação de que o usuário aprende necessariamente melhor por esse formato.

Permita atualizar essas informações conforme os hábitos do estudante evoluírem.

## 9. Descrição individual da rotina

Disponibilize uma área em que o usuário possa descrever livremente como está sua rotina atual.

Exemplo:

"Trabalho de segunda a sexta das 8h às 17h, tenho faculdade à noite, gasto uma hora com deslocamento e geralmente tenho mais disponibilidade aos finais de semana. Tenho dificuldade para estudar durante a semana porque chego cansado em casa."

A ELEVA deverá ser capaz de interpretar tanto os horários e compromissos quanto informações contextuais relevantes.

Considere:

- Trabalho.
- Faculdade ou escola.
- Deslocamentos.
- Sono.
- Alimentação.
- Atividades físicas.
- Compromissos fixos.
- Atividades flexíveis.
- Descanso.
- Responsabilidades pessoais.
- Disponibilidade para estudos.
- Diferenças entre os dias da semana.
- Dificuldades relacionadas à rotina.

Preserve a descrição original quando necessário e autorizado, juntamente com as informações estruturadas e confirmadas pelo usuário.

Não invente horários ou compromissos que não foram informados.

## 10. Assistente inteligente de configuração da rotina

Implemente uma funcionalidade denominada:

**"Configurar minha rotina com a ELEVA".**

Essa funcionalidade deverá utilizar uma inteligência artificial especializada na interpretação de linguagem natural e organização da rotina.

Não é necessário criar outro modelo de inteligência artificial ou uma infraestrutura independente.

Reutilize o gateway existente, com instruções, contexto e ferramentas específicas para essa finalidade.

### 10.1. Fluxo conversacional

O assistente deverá:

1. Solicitar uma descrição natural da rotina.
2. Interpretar as informações fornecidas.
3. Identificar compromissos, horários e recorrências.
4. Detectar ambiguidades e informações ausentes.
5. Fazer perguntas complementares objetivas.
6. Estruturar os dados.
7. Apresentar uma proposta de rotina semanal.
8. Permitir ajustes.
9. Solicitar confirmação.
10. Registrar os compromissos na agenda.

Exemplo de conversa:

**ELEVA:** Conte como costuma ser sua rotina durante a semana.

**Usuário:** Trabalho das 8h às 17h e tenho faculdade das 19h às 22h30.

**ELEVA:** Esses horários são de segunda a sexta-feira? Quanto tempo você costuma gastar no deslocamento até a faculdade?

Após obter as informações necessárias, apresente uma proposta visual e editável da rotina.

### 10.2. Experiência conversacional

A comunicação deverá ser natural, breve, contextual e direcionada à configuração da rotina.

Não apresente ao usuário:

- JSON.
- Classificações internas.
- Logs.
- Análises técnicas extensas.
- Processos intermediários desnecessários.
- Informações sobre componentes internos do agente.

Faça apenas perguntas relevantes e não solicite novamente informações já fornecidas.

Priorize processamento local quando possível e utilize a LLM para interpretação de linguagem natural e resolução de ambiguidades.

### 10.3. Integração com a agenda

Após a confirmação explícita do usuário, registre os compromissos recorrentes na agenda.

Permita editar a proposta antes de confirmar.

Garanta:

- Validação de horários.
- Tratamento de recorrências.
- Prevenção de duplicações.
- Identificação de conflitos.
- Preservação dos compromissos existentes.
- Persistência correta.
- Isolamento dos dados.

Diferencie alterações em uma ocorrência específica de alterações em toda uma série recorrente.

Nenhum compromisso deverá ser criado, alterado ou removido pela IA sem confirmação explícita.

Não considere automaticamente todos os horários sem compromissos como disponíveis para estudar.

### 10.4. Configuração manual

Preserve uma alternativa completa de configuração manual da rotina.

O usuário não deverá depender da inteligência artificial para cadastrar ou modificar seus compromissos.

## 11. Contexto acadêmico e objetivos

Integre o cadastro progressivo aos módulos Meu Semestre e Planos de Estudo.

Permita registrar informações relevantes, como:

- Curso ou contexto educacional.
- Disciplinas.
- Horários acadêmicos.
- Provas.
- Trabalhos.
- Entregas.
- Prazos.
- Objetivos de aprendizagem.
- Conteúdos com maior dificuldade.
- Metas acadêmicas.

Não duplique cadastros existentes.

Cada informação deverá ser mantida no módulo responsável e recuperada pelos demais quando necessário.

## 12. Estrutura de dados comportamentais

Prepare uma estrutura que permita registrar e analisar informações individuais ao longo do tempo.

Diferencie:

- Informações declaradas pelo usuário.
- Resultados da avaliação comportamental.
- Informações interpretadas pela inteligência artificial.
- Informações confirmadas pelo usuário.
- Comportamentos efetivamente observados.
- Estimativas e inferências ainda não validadas.

Prepare os dados para utilização futura pelo motor de planejamento e por modelos próprios de Machine Learning.

Não implemente modelos preditivos apresentados como confiáveis sem dados suficientes para treinamento e validação.

Preserve a privacidade e evite coletar informações pessoais ou sensíveis sem finalidade definida.

## 13. Critérios de aprovação da Etapa 1

Antes de concluir esta etapa, valide:

- Cadastro e autenticação.
- Navegação entre as seções do perfil.
- Avaliação comportamental.
- Persistência das respostas.
- Preenchimento parcial.
- Atualização das informações.
- Indicadores reais de conclusão do perfil.
- Cadastros pendentes na página inicial.
- Configuração manual da rotina.
- Configuração assistida por inteligência artificial.
- Interpretação de horários e recorrências.
- Confirmação antes do registro.
- Integração com a agenda existente.
- Prevenção de duplicações.
- Isolamento de dados entre usuários.
- Responsividade.
- Compatibilidade com todos os temas.

Ao finalizar, disponibilize a aplicação localmente e interrompa a execução para minha primeira aprovação.

Não inicie a Etapa 2 sem minha autorização explícita.

# ETAPA 2 — REDESIGN DA AGENDA E CENTRAL DE EXECUÇÃO

## 14. Objetivo da nova agenda

Após a aprovação da Etapa 1, transforme Minha Agenda em uma central de organização e execução das atividades do estudante.

A agenda deverá responder principalmente às perguntas:

- O que preciso fazer hoje?
- Como está distribuído meu tempo durante a semana?
- Quais compromissos e prazos estão próximos?
- Como estou evoluindo em direção aos meus objetivos?

O usuário deverá conseguir executar seus planejamentos sem precisar conversar constantemente com a inteligência artificial.

## 15. Navegação contextual

Utilize o mesmo conceito de navegação contextual adotado no Assistente IA.

Ao acessar Minha Agenda, organize a interface em três regiões.

### 15.1. Barra lateral global

A barra lateral principal deverá assumir sua versão compacta.

- Exibir apenas os ícones dos módulos principais.
- Preservar o símbolo da ELEVA.
- Destacar Minha Agenda como módulo ativo.
- Exibir tooltips.
- Manter consistência com o Assistente IA.
- Restaurar o comportamento normal ao acessar outros módulos, respeitando as preferências existentes.

### 15.2. Barra lateral contextual da agenda

Crie uma segunda barra lateral contendo:

**Minha Agenda**

- Meu dia.
- Minha semana.
- Calendário.
- Compromissos.
- Minha rotina.

Inclua um botão destacado denominado **"Nova atividade"**.

Na parte inferior, apresente uma seção discreta de próximos prazos, com provas, entregas e objetivos relevantes.

Permita recolher a barra contextual para ampliar a área de visualização.

Evite duas barras laterais excessivamente largas.

### 15.3. Área principal

Exiba o conteúdo correspondente à funcionalidade selecionada.

Aproveite adequadamente o espaço disponível e mantenha uma hierarquia visual consistente.

## 16. Meu dia — Visualização principal

Meu dia deverá ser a página padrão ao acessar Minha Agenda.

Sua finalidade é responder imediatamente:

**"O que preciso fazer hoje?"**

Apresente:

- Data selecionada.
- Navegação entre os dias.
- Próximos objetivos e prazos.
- Compromissos fixos.
- Sessões de estudo.
- Tarefas acadêmicas.
- Atividades pessoais.
- Prioridades.
- Progresso diário.
- Tempo de estudo planejado.
- Tempo realizado, quando informado.

Organize as atividades preferencialmente em uma linha do tempo cronológica.

Diferencie visualmente compromissos fixos, tarefas flexíveis, sessões de estudo, avaliações e atividades concluídas ou atrasadas.

Disponibilize filtros simples:

- Tudo.
- Estudos.
- Compromissos.
- Pendentes.
- Concluídos.

Permita navegar entre dias anteriores e futuros e retornar facilmente ao dia atual.

### 16.1. Resumo do próximo objetivo

Apresente um resumo compacto do objetivo acadêmico relevante mais próximo.

Exemplo:

**Prova de Pesquisa Operacional**

Faltam 4 dias.

2 de 6 etapas concluídas.

Inclua um acesso ao respectivo plano de estudo.

Não transforme essa seção em uma segunda página completa de gerenciamento de planos.

### 16.2. Indicadores diários

Utilize poucos indicadores, priorizando informações úteis:

- Tempo planejado.
- Tempo realizado.
- Atividades concluídas.
- Atividades restantes.

Não utilize dados fictícios.

Não considere automaticamente o tempo planejado de uma atividade concluída como tempo efetivamente realizado.

## 17. Checklists e execução das atividades

As tarefas executáveis deverão possuir checkboxes para registrar sua conclusão.

Disponibilize, quando aplicável, ações para:

- Marcar como concluída.
- Marcar como parcialmente concluída.
- Adiar.
- Editar.
- Registrar dificuldade.
- Informar tempo realizado.
- Solicitar replanejamento.

Compromissos fixos não deverão ser tratados obrigatoriamente como tarefas que precisam ser concluídas.

Uma sessão de estudo poderá possuir um checklist de atividades menores.

Exemplo:

**Estudar Simplex de Duas Fases**

- Revisar forma padrão.
- Revisar variáveis auxiliares.
- Compreender a primeira fase.
- Compreender a segunda fase.
- Resolver os exercícios selecionados.
- Registrar dificuldades.

Ao concluir atividades vinculadas a um plano de estudo, atualize automaticamente o progresso correspondente.

Não confunda conclusão de tarefas com comprovação de domínio dos conteúdos.

Permita registrar a percepção de aprendizagem e dificuldades quando relevante, sem tornar o processo burocrático.

## 18. Minha semana

Implemente uma visualização semanal inspirada na experiência de calendários modernos.

Organize os sete dias da semana em colunas, com horários distribuídos verticalmente.

Apresente blocos correspondentes a:

- Trabalho.
- Faculdade ou escola.
- Deslocamentos.
- Compromissos pessoais.
- Sessões de estudo.
- Atividades físicas.
- Descanso.
- Provas.
- Outros eventos.

Utilize cores semânticas consistentes para diferenciar categorias.

Permita:

- Navegar entre semanas.
- Retornar à semana atual.
- Criar atividades diretamente no calendário.
- Consultar detalhes.
- Editar atividades.
- Visualizar períodos disponíveis.
- Identificar conflitos de horários.

Quando tecnicamente adequado, implemente a movimentação de atividades flexíveis por arrastar e soltar.

Valide conflitos e preserve as restrições dos planos de estudo e compromissos fixos.

A visualização deverá facilitar a compreensão da distribuição do tempo e a identificação de possíveis sobrecargas.

## 19. Calendário mensal

Implemente uma visualização mensal voltada à organização de médio e longo prazo.

Destaque:

- Provas.
- Trabalhos acadêmicos.
- Entregas.
- Prazos.
- Eventos.
- Compromissos importantes.
- Objetivos próximos.

Permita navegar entre meses e selecionar datas para consultar suas atividades.

Evite sobrecarregar as células com todos os compromissos recorrentes.

Utilize indicadores compactos e mecanismos para consultar atividades adicionais.

Ao selecionar uma data, permita acessar diretamente a visualização Meu dia correspondente.

## 20. Compromissos

Crie uma área específica para consulta e gerenciamento dos compromissos cadastrados.

Apresente uma lista cronológica, organizada por data.

Considere informações como:

- Nome.
- Categoria.
- Data.
- Horário.
- Duração.
- Recorrência.
- Origem.
- Status.

Disponibilize pesquisa e filtros por período, categoria, recorrência e situação.

Permita criar, consultar, editar e excluir compromissos.

Diferencie compromissos cadastrados manualmente, compromissos recorrentes e atividades provenientes de planos de estudo.

Permita identificar a origem de cada registro.

Não crie registros duplicados para atender às diferentes visualizações.

## 21. Minha rotina

Integre à agenda uma área específica para gerenciamento da rotina habitual.

Apresente uma visualização clara dos compromissos recorrentes durante a semana.

Permita consultar e configurar:

- Horários de trabalho.
- Horários acadêmicos.
- Deslocamentos.
- Sono.
- Alimentação.
- Atividades físicas.
- Descanso.
- Compromissos recorrentes.
- Disponibilidade para estudos.

Disponibilize duas formas de configuração:

- Configuração manual.
- Configuração inteligente por conversa com a ELEVA.

Reutilize integralmente o assistente de configuração desenvolvido na Etapa 1.

A rotina exibida na agenda e a rotina presente no perfil deverão compartilhar os mesmos registros e componentes.

Não crie duas estruturas independentes.

## 22. Criação de atividades

O botão Nova atividade deverá abrir uma interface moderna e objetiva.

Permita selecionar o tipo de atividade:

- Compromisso.
- Tarefa.
- Sessão de estudo.
- Prova ou avaliação.
- Atividade recorrente.
- Atividade pessoal.

Apresente apenas os campos relevantes para o tipo selecionado.

Considere:

- Título.
- Descrição.
- Data.
- Horário.
- Duração.
- Categoria.
- Prioridade.
- Recorrência.
- Vínculo acadêmico.
- Checklist, quando aplicável.

Utilize formulários simples e validações claras.

Evite exigir informações desnecessárias.

## 23. Integração com Planos de Estudo

Preserve Planos de Estudo como um módulo independente.

A divisão de responsabilidades deverá ser:

**Planos de Estudo:** o que precisa ser aprendido para atingir determinado objetivo.

**Minha Agenda:** quando cada atividade será realizada.

**Meu dia:** o que precisa ser executado na data selecionada.

**Meu Semestre:** disciplinas, avaliações e organização acadêmica.

**Meu Perfil:** características individuais, hábitos, preferências e rotina.

**Assistente IA:** criação, orientação e adaptação dos planejamentos.

Na agenda, apresente apenas resumos dos objetivos ativos e acessos aos respectivos planos.

Ao selecionar uma sessão de estudo, permita consultar:

- Plano de origem.
- Disciplina.
- Conteúdo.
- Objetivo da sessão.
- Atividades propostas.
- Materiais relacionados.
- Prazo final.

Garanta sincronização entre os módulos.

Uma atividade concluída na agenda deverá refletir sua conclusão no plano correspondente.

Utilize uma fonte de dados consistente.

Não crie cadastros independentes para a mesma atividade.

## 24. Acompanhamento dos objetivos

Aprimore, quando necessário, a integração com os planos de estudo para permitir o acompanhamento da evolução até uma prova ou outro objetivo acadêmico.

Apresente no respectivo plano:

- Objetivo.
- Prazo.
- Dias restantes.
- Conteúdos planejados.
- Etapas de aprendizagem.
- Atividades concluídas.
- Atividades pendentes.
- Próximas ações.
- Progresso.
- Dificuldades registradas.

Utilize checklists e indicadores calculados a partir de atividades reais.

Permita solicitar replanejamento quando houver atrasos, dificuldades ou alterações de disponibilidade.

Não realize alterações automáticas sem confirmação.

## 25. Coleta de dados comportamentais

A agenda deverá contribuir para a evolução futura da inteligência própria da ELEVA.

Estruture registros relevantes para análise, incluindo:

- Atividades planejadas.
- Atividades concluídas.
- Atividades parcialmente concluídas.
- Atividades adiadas.
- Tempo planejado.
- Tempo efetivamente realizado, quando informado.
- Horários com maior taxa de cumprimento.
- Frequência de replanejamentos.
- Dificuldades relatadas.
- Regularidade dos estudos.
- Cumprimento de prazos.
- Evolução dos objetivos.

Essas informações deverão complementar os dados declarados no perfil.

O objetivo é permitir que futuramente a ELEVA personalize os planejamentos não apenas com base no que o usuário informa sobre si mesmo, mas também em seu comportamento observado.

Prepare esses registros para utilização pelo motor de planejamento e por futuros modelos de Machine Learning.

Não invente informações ausentes nem apresente conclusões comportamentais sem evidências suficientes.

## 26. Integração da página inicial com a agenda

Finalize a integração da página Início com a nova agenda.

Quando o perfil estiver completo, apresente um resumo objetivo do cotidiano do usuário.

Considere:

- Atividades prioritárias de hoje.
- Próximos compromissos.
- Próximas provas.
- Planos ativos.
- Progresso diário.
- Tempo de estudo planejado.
- Acesso direto à visualização Meu dia.

Evite duplicar toda a interface da agenda na página inicial.

A página Início deverá funcionar como uma visão resumida, enquanto Minha Agenda será a central completa de organização e execução.

# DIRETRIZES TÉCNICAS E INTEGRAÇÃO FUTURA

## 27. Preparação para evolução do Assistente IA

Estruture as informações de maneira que o Assistente IA possa posteriormente consultar:

- Perfil comportamental.
- Preferências.
- Hábitos.
- Rotina.
- Compromissos.
- Disponibilidade.
- Contexto acadêmico.
- Objetivos.
- Planos ativos.
- Histórico de execução.
- Progresso.
- Dificuldades.
- Desempenho observado.

Prepare interfaces internas e mecanismos de recuperação contextual eficientes.

Não envie todo o perfil, rotina e histórico do usuário para a LLM em todas as interações.

Recupere apenas as informações relevantes para cada solicitação.

Quando uma informação necessária estiver ausente, o agente deverá futuramente permitir que o usuário:

- Complete a etapa correspondente do perfil.
- Forneça a informação diretamente na conversa.
- Continue com um planejamento menos personalizado, quando tecnicamente possível.

Não invente características comportamentais, disponibilidade ou preferências.

Preserve o motor próprio de planejamento e a arquitetura híbrida existente.

Prepare a integração para solicitações futuras como:

- Organize meus estudos até quarta-feira.
- Consulte minha rotina e encontre horários disponíveis.
- Reorganize as atividades que não consegui concluir.
- Ajuste meu planejamento considerando um novo compromisso.
- Adapte minhas sessões de estudo às minhas dificuldades.

Nesta implementação, prepare e valide as estruturas necessárias, mas não realize ainda uma reformulação completa do comportamento conversacional do Assistente IA principal.

## 28. Segurança, privacidade e controle financeiro

Preserve os mecanismos existentes de:

- Autenticação.
- Autorização.
- Isolamento de dados entre usuários.
- Privacidade.
- Validação no backend.
- Controle financeiro.
- Limites de consumo.
- Monitoramento de tokens.
- Proteção de credenciais.

Registre o consumo do assistente de configuração da rotina separadamente dos demais componentes do agente.

Utilize a infraestrutura de monitoramento existente para registrar chamadas externas, tokens, custos estimados, latência e erros.

Priorize processamento local e evite chamadas desnecessárias à LLM.

Não aumente os limites financeiros existentes.

Não habilite chamadas pagas ou realize testes pagos sem autorização específica.

Caso as chamadas externas estejam desativadas, implemente e teste as funcionalidades possíveis localmente, identificando claramente quais validações dependem de uma chamada real.

Não utilize dados simulados como se fossem resultados reais.

## 29. Arquitetura e manutenção

Preserve a arquitetura existente do projeto.

Reutilize modelos de dados, serviços, componentes visuais e mecanismos de integração.

Garanta:

- Fonte de dados consistente.
- Persistência correta.
- Prevenção de duplicações.
- Tratamento de recorrências.
- Validação de conflitos.
- Tratamento de erros.
- Consistência entre módulos.
- Preservação dos registros existentes.
- Migrações seguras.
- Facilidade de manutenção.

Evite dependências, refatorações e funcionalidades desnecessárias.

Utilize o sistema modular de temas e tokens semânticos existentes.

Não crie sistemas paralelos de autenticação, agenda, perfil ou integração com a LLM.

## 30. Responsividade e acessibilidade

Garanta uma experiência adequada em computadores, tablets e smartphones.

Em dispositivos móveis:

- Utilize navegação contextual recolhível ou adaptada.
- Priorize a visualização Meu dia.
- Preserve o acesso às demais funcionalidades.
- Facilite a conclusão de tarefas.
- Adapte as visualizações semanal e mensal.
- Evite rolagem horizontal da página inteira.
- Preserve a legibilidade dos compromissos.

Garanta contraste adequado, navegação por teclado, estados de foco e identificação acessível dos controles.

Valide as interfaces nos temas Claro, Escuro e New Horizon.

## 31. Testes e critérios de aceitação da Etapa 2

Valide obrigatoriamente:

1. Navegação entre as cinco funcionalidades da agenda.
2. Comportamento das barras laterais.
3. Visualização diária, semanal e mensal.
4. Criação, edição e exclusão de atividades.
5. Compromissos recorrentes.
6. Checklists e persistência das conclusões.
7. Registro de atividades parcialmente concluídas.
8. Sincronização com planos de estudo.
9. Integração com perfil e rotina.
10. Integração com Meu Semestre.
11. Atualização da página inicial.
12. Prevenção de duplicações.
13. Validação de conflitos.
14. Registro de dificuldades e progresso.
15. Coleta de dados comportamentais.
16. Isolamento de dados entre usuários.
17. Compatibilidade com todos os temas.
18. Responsividade e acessibilidade.
19. Preservação das funcionalidades anteriores.

Realize testes automatizados e valide a interface diretamente no navegador.

Não considere a implementação concluída apenas porque os testes automatizados foram aprovados.

Avalie também a qualidade visual, consistência, facilidade de utilização e integração entre os módulos.

# ORDEM DE EXECUÇÃO, AUTONOMIA E APROVAÇÕES

## 32. Primeira etapa — Perfil inteligente e cadastro progressivo

Execute inicialmente:

- Reformulação do perfil.
- Avaliação comportamental.
- Preferências e hábitos de estudo.
- Descrição individual da rotina.
- Assistente inteligente de configuração.
- Configuração manual da rotina.
- Integração com a agenda existente.
- Contexto acadêmico e objetivos.
- Cadastros pendentes na página inicial.
- Indicadores reais de preenchimento.
- Estruturação dos dados individuais.
- Testes funcionais e visuais.

Execute autonomamente todas as atividades possíveis.

Ao finalizar, disponibilize a aplicação localmente e aguarde minha primeira aprovação.

## 33. Segunda etapa — Nova agenda

Somente após minha aprovação explícita, execute:

- Navegação contextual.
- Barra lateral específica da agenda.
- Meu dia.
- Minha semana.
- Calendário mensal.
- Compromissos.
- Minha rotina.
- Criação de atividades.
- Checklists.
- Registro de progresso.
- Integração com planos de estudo.
- Coleta de dados comportamentais.
- Integração completa com a página inicial.
- Testes funcionais e visuais.

Ao finalizar, disponibilize a aplicação localmente e aguarde minha segunda aprovação.

## 34. Etapas posteriores — Não executar agora

Após a aprovação das duas etapas anteriores, retomaremos a evolução do Assistente IA principal.

Essa próxima fase deverá abordar:

- Melhoria da comunicação.
- Respostas mais naturais e objetivas.
- Redução da latência.
- Diagnóstico dos gargalos de processamento.
- Interpretação inteligente de slides e listas de exercícios.
- Identificação de conhecimentos explícitos e implícitos.
- Identificação de pré-requisitos.
- Integração e validação científica.
- Personalização baseada no perfil e comportamento.
- Calibração do motor de planejamento.
- Replanejamento inteligente.
- Otimização de tokens.
- Painel administrativo.
- Gerenciamento de usuários e permissões.
- Monitoramento financeiro.
- Experimentos e validação acadêmica.

Não execute agora uma reformulação completa desses componentes.

Preserve as funcionalidades existentes e prepare as estruturas necessárias para essa evolução.

## 35. Autonomia e entrega

Execute cada etapa com autonomia, sem solicitar aprovação para decisões técnicas intermediárias simples.

Solicite intervenção humana apenas quando indispensável por questões de segurança, credenciais, autorização financeira, integridade dos dados ou validação científica.

Agrupe as pendências que dependam de intervenção humana e continue executando as atividades independentes.

Mantenha a documentação de progresso atualizada, especialmente o arquivo `docs/AGENT_PROGRESS.md`.

Ao concluir cada etapa, apresente:

- Funcionalidades implementadas.
- Alterações visuais.
- Arquivos modificados.
- Alterações na estrutura de dados.
- Decisões arquiteturais relevantes.
- Testes executados e resultados.
- Limitações.
- Pendências.
- Instruções para utilização e avaliação.

Não entregue apenas um planejamento teórico.

Implemente, teste, corrija os problemas encontrados e disponibilize a aplicação funcionando localmente.

**Comece agora exclusivamente pela Etapa 1 — Perfil inteligente, cadastro progressivo e configuração da rotina.**

Aguarde minha aprovação explícita antes de iniciar a Etapa 2.