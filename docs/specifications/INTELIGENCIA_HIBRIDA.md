# ELEVA — Evolução da inteligência híbrida e do ecossistema de aprendizagem personalizada

## 1. Papel e objetivo

Atue como um arquiteto de software sênior, engenheiro de inteligência artificial, especialista em sistemas de recomendação, ciência da aprendizagem, otimização de algoritmos, engenharia de dados e experiência do usuário.

O objetivo é evoluir a ELEVA para uma plataforma inteligente capaz de compreender as necessidades dos usuários, interpretar materiais acadêmicos, elaborar estratégias personalizadas de aprendizagem e transformar essas estratégias em ações concretas dentro da plataforma.

A ELEVA não deverá ser simplesmente um chatbot conectado a uma LLM.

Seu diferencial deverá ser uma arquitetura híbrida que combine:

- Capacidade semântica e conceitual da LLM.
- Motor próprio de planejamento e tomada de decisões.
- Evidências científicas sobre aprendizagem.
- Contexto individual do usuário.
- Histórico comportamental.
- Integração operacional com os módulos da plataforma.
- Adaptação progressiva baseada em resultados.

A prioridade absoluta neste momento é a qualidade, a velocidade, a precisão e a funcionalidade do Assistente IA.

## 2. Organização obrigatória do desenvolvimento

Divida o desenvolvimento em duas grandes etapas.

**ETAPA 1 — Inteligência, estabilidade e funcionalidade do agente.**

**ETAPA 2 — Refinamento da agenda, acompanhamento acadêmico e inteligência comportamental.**

Execute integralmente a primeira etapa antes de iniciar a segunda.

Ao finalizar a primeira etapa, disponibilize a aplicação funcionando localmente, apresente os resultados e aguarde minha aprovação explícita.

Após minha aprovação, prossiga com a segunda etapa.

Não solicite aprovações para pequenas decisões técnicas durante cada etapa. Trabalhe com autonomia, respeitando as restrições financeiras, científicas, de segurança e de privacidade.

---

# ETAPA 1 — INTELIGÊNCIA, ESTABILIDADE E FUNCIONALIDADE DO AGENTE

## 3. Diagnóstico da implementação existente

Antes de desenvolver novas funcionalidades, analise o estado atual do projeto.

Consulte:

- Código-fonte.
- Arquitetura existente.
- Modelos de dados.
- Serviços de inteligência artificial.
- Integração com a LLM.
- Serviços de planejamento.
- Integração com a agenda.
- Perfil comportamental e de aprendizagem.
- Base científica.
- Processamento de documentos.
- Testes existentes.
- Documentação de desenvolvimento.
- AGENT.md.
- AGENT_PROGRESS.md.
- AGENT_COMPLETION_REPORT.md.
- SCIENTIFIC_BASE_GUIDE.md.
- OPENAI_ACTIVATION.md.
- Demais documentos relevantes, quando existentes.

Identifique o que está implementado, o que funciona corretamente, o que está incompleto e o que precisa ser corrigido.

Investigue especialmente os problemas anteriores:

- Respostas excessivamente demoradas.
- Falhas na geração de respostas.
- Perda de contexto.
- Perguntas repetidas.
- Respostas aleatórias ou pouco relacionadas à solicitação.
- Exposição de informações técnicas ao usuário.
- Interpretação insuficiente de documentos.
- Dificuldade para identificar informações ausentes.
- Falhas na integração com a agenda.
- Estados de processamento que permanecem bloqueados.
- Planejamentos pouco personalizados.

Não reinicie o projeto do zero.

Reutilize e aprimore a infraestrutura existente.

## 4. Princípio fundamental da arquitetura híbrida

A divisão de responsabilidades deverá ser obrigatoriamente respeitada.

**A LLM deverá compreender O QUE o usuário precisa aprender.**

**O motor próprio da ELEVA deverá determinar COMO, QUANDO e POR QUANTO TEMPO estudar.**

A LLM deverá fornecer capacidade de compreensão semântica, interpretação conceitual, identificação de intenções e comunicação natural.

O motor próprio deverá combinar essas informações com evidências científicas, contexto pessoal, disponibilidade, restrições e histórico para tomar decisões de planejamento.

O backend deverá validar e executar as ações.

Não delegue todo o planejamento à LLM.

Também não tente substituir a compreensão semântica da LLM por regras fixas ou palavras-chave insuficientes.

## 5. Responsabilidades da LLM

Utilize a LLM para:

- Compreender solicitações em linguagem natural.
- Interpretar mensagens simples e complexas.
- Identificar múltiplas intenções.
- Compreender referências a mensagens anteriores.
- Identificar ambiguidades.
- Identificar informações importantes que não foram fornecidas.
- Interpretar materiais acadêmicos.
- Identificar conhecimentos explícitos e implícitos.
- Interpretar requisitos de trabalhos.
- Compreender solicitações de alterações.
- Formular perguntas complementares.
- Explicar decisões do motor próprio.
- Elaborar respostas naturais e contextualizadas.

Utilize a LLM inclusive em solicitações aparentemente simples quando houver necessidade de compreensão contextual.

Operações determinísticas, cálculos, consultas, validações e alterações de dados deverão ser executadas preferencialmente pelo código da aplicação.

## 6. Motor centralizado de contexto pessoal

Desenvolva ou aprimore um User Context Engine responsável por disponibilizar informações relevantes do usuário ao agente.

Considere os dados já existentes:

- Informações pessoais.
- Perfil comportamental.
- Perfil de aprendizagem.
- Preferências.
- Rotina.
- Compromissos recorrentes.
- Compromissos pontuais.
- Disponibilidade confirmada.
- Contexto acadêmico.
- Disciplinas.
- Avaliações.
- Trabalhos.
- Cursos.
- Objetivos.
- Planos de estudo.
- Histórico de atividades.
- Histórico de conversas relevantes.
- Dificuldades registradas.
- Progresso.

Avalie a utilização de uma representação estruturada, como JSON, snapshot ou cache de contexto.

O PostgreSQL deverá permanecer como fonte oficial dos dados.

A representação otimizada deverá ser atualizada ou invalidada quando os dados originais forem modificados.

Diferencie informações declaradas, confirmadas, observadas, inferidas, estimadas e desconhecidas.

Não invente valores para preencher informações ausentes.

Não envie todo o perfil para a LLM em todas as solicitações.

Recupere somente o contexto necessário para cada tipo de interação.

Compare alternativas de implementação e selecione a abordagem que apresente melhor equilíbrio entre desempenho, precisão, segurança e manutenção.

Não adote JSON apenas por conveniência sem avaliar seu impacto real.

## 7. Contexto conversacional e continuidade

O agente deverá manter o contexto durante toda a conversa.

Implemente mecanismos adequados para recuperar:

- Mensagens recentes.
- Resumos estruturados.
- Intenção atual.
- Informações já fornecidas.
- Perguntas pendentes.
- Restrições confirmadas.
- Documentos associados.
- Propostas em andamento.
- Ações solicitadas.
- Alterações realizadas.

O agente deverá compreender naturalmente mensagens como:

"Pode adicionar tudo."

"Na verdade, só tenho disponibilidade no sábado."

"Troque o estudo de terça para quinta."

"A prova foi adiada."

"Considere os mesmos conteúdos."

"Retire a atividade que eu mencionei anteriormente."

Não repita perguntas já respondidas.

Não perca informações quando o usuário solicitar pequenas alterações.

Diferencie informações temporárias de informações permanentes do perfil.

## 8. Comportamento quando o cadastro estiver incompleto

O usuário deverá conseguir utilizar o agente mesmo sem concluir todos os cadastros.

Quando informações relevantes estiverem ausentes, apresente um componente visual amigável diretamente no chat.

Exemplo:

"Posso personalizar melhor suas recomendações conhecendo um pouco mais sobre você. Ainda existem algumas informações pendentes no seu perfil."

Apresente:

- Etapas pendentes relevantes.
- Estimativa realista do tempo de preenchimento.
- Botão Completar meu perfil.
- Botão Continuar sem preencher.

A estimativa de tempo deverá ser configurável ou fundamentada em dados observados.

Caso o usuário escolha continuar, informe brevemente que algumas recomendações poderão ser menos precisas devido à ausência de informações.

Prossiga normalmente com o atendimento.

Pergunte somente pelas informações indispensáveis à solicitação atual.

Não obrigue o usuário a concluir todo o cadastro.

Não apresente repetidamente o mesmo aviso durante uma conversa.

## 9. Identificação inteligente de intenções

O agente deverá identificar solicitações relacionadas a:

- Orientação acadêmica.
- Organização pessoal.
- Configuração da rotina.
- Consulta à agenda.
- Criação, alteração e exclusão de compromissos.
- Planejamento para provas.
- Preparação antecipada.
- Planejamento emergencial.
- Acompanhamento semestral.
- Revisão de conteúdos.
- Trabalhos acadêmicos.
- Projetos.
- Cursos.
- Concursos.
- Aprendizagem contínua.
- Análise de materiais.
- Replanejamento.
- Acompanhamento de progresso.

Permita que uma mensagem possua múltiplas intenções relacionadas.

Exemplo:

"Tenho uma prova na quarta-feira, preciso estudar estes materiais e quero que organize tudo na minha agenda."

O agente deverá compreender que precisa interpretar documentos, identificar conteúdos, consultar o contexto pessoal, estimar esforço, verificar disponibilidade, elaborar um planejamento e preparar sua inclusão na agenda.

Preserve o escopo acadêmico e de organização pessoal da ELEVA, conforme as diretrizes existentes.

## 10. Identificação de informações importantes não esclarecidas

Esta é uma das funcionalidades prioritárias.

O agente deverá identificar quais informações são necessárias para resolver cada solicitação.

Classifique as informações como obrigatórias, úteis ou opcionais.

Consulte primeiro os dados já existentes e pergunte somente pelo que estiver ausente, desatualizado ou ambíguo.

Exemplo:

"Trabalho das 7h às 17h."

O agente deverá compreender que pode existir um intervalo para almoço e que os dias da semana não foram informados.

Uma resposta adequada seria:

"Você trabalha de segunda a sexta-feira? E qual é seu horário de almoço, caso tenha um intervalo?"

Não invente os horários nem presuma que todos os trabalhadores possuem a mesma rotina.

Outro exemplo:

"Tenho uma prova na quarta-feira e preciso estudar essa lista."

O agente deverá interpretar o material e identificar quais informações ainda são necessárias, como disponibilidade e conhecimento prévio.

Se essas informações já estiverem cadastradas e forem adequadas à situação, não pergunte novamente.

Caso sejam necessárias várias informações, agrupe perguntas relacionadas de maneira natural e objetiva.

Evite formulários burocráticos e interrogatórios extensos.

O motor próprio deverá possuir regras de completude específicas para cada modalidade de planejamento, enquanto a LLM deverá compreender as respostas e formular as perguntas naturalmente.

## 11. Interpretação obrigatória de PDFs e materiais pela LLM

A utilização da LLM para interpretação semântica de materiais acadêmicos é obrigatória.

O motor próprio não deverá tentar conhecer previamente todas as disciplinas existentes.

A ELEVA deverá conseguir interpretar materiais de diferentes áreas, mesmo quando nunca tiver processado conteúdos daquela disciplina.

Utilize a LLM para interpretar:

- PDFs.
- Slides.
- Apostilas.
- Listas de exercícios.
- Trabalhos acadêmicos.
- Artigos.
- Documentos.
- Imagens, tabelas, fórmulas e diagramas, quando suportados.

A interpretação deverá identificar:

- Disciplinas.
- Assuntos.
- Conceitos explícitos.
- Conceitos implícitos.
- Pré-requisitos.
- Fórmulas.
- Métodos.
- Procedimentos.
- Habilidades necessárias.
- Dependências.
- Complexidade estimada.
- Relações entre materiais.
- Possíveis lacunas de conhecimento.
- Requisitos e entregáveis.

Ao receber uma lista de exercícios, a LLM deverá identificar os conhecimentos necessários para resolver as questões, mesmo quando esses conhecimentos não estiverem explicitamente mencionados.

Ao receber slides, deverá identificar os conceitos fundamentais, exemplos, relações e conhecimentos necessários para compreender o conteúdo.

Ao receber vários materiais, deverá relacioná-los e identificar redundâncias e lacunas.

Preserve a capacidade existente de receber até dez arquivos por mensagem, quando suportada pela infraestrutura, mantendo o contexto dos materiais entre mensagens.

## 12. Processamento estruturado dos materiais

Utilize processamento local para:

- Extração de texto.
- OCR.
- Identificação de páginas.
- Organização.
- Agrupamento.
- Eliminação de redundâncias.
- Busca semântica.
- Recuperação seletiva.
- Cache.

Utilize a LLM para realizar a interpretação conceitual dos materiais relevantes.

A interpretação deverá produzir dados estruturados, preferencialmente utilizando esquemas JSON validados pela aplicação.

Esses dados deverão alimentar o motor próprio.

Preserve referências às páginas, questões e fontes.

Diferencie informações explícitas de conceitos inferidos.

Comunique limitações quando fórmulas, tabelas, imagens ou documentos não puderem ser interpretados adequadamente.

Não sacrifique a cobertura e a qualidade da interpretação apenas para economizar tokens.

Evite reprocessar integralmente documentos já analisados.

## 13. Base científica

Analise os artigos científicos já disponibilizados no projeto.

Identifique evidências relacionadas a:

- Recuperação ativa.
- Prática distribuída.
- Revisões espaçadas.
- Resolução de exercícios.
- Intercalação.
- Autoexplicação.
- Aprendizagem por exemplos.
- Autorregulação.
- Metacognição.
- Gestão do tempo.
- Priorização.
- Procrastinação.
- Aprendizagem de longo prazo.
- Adaptação ao desempenho.
- Preparação para avaliações.

Transforme evidências revisadas em conhecimento estruturado que possa ser utilizado pelo motor próprio.

Registre:

- Estratégia.
- Artigo de origem.
- Referência.
- População estudada.
- Condições de aplicação.
- Resultados.
- Limitações.
- Regras de utilização.
- Estado de revisão.
- Versão.

Diferencie evidências científicas, interpretações de implementação, heurísticas e hipóteses.

Não invente resultados científicos, pesos ou fórmulas supostamente comprovados.

Não trate preferências por vídeos, leitura ou áudio como comprovação de estilos fixos de aprendizagem.

Utilize recuperação seletiva das evidências relevantes, evitando enviar toda a base científica à LLM a cada solicitação.

Prepare a base para receber novos artigos e estratégias sem exigir grandes alterações no código.

## 14. Motor próprio de seleção de estratégias

O motor próprio deverá selecionar estratégias de aprendizagem considerando:

- Tipo de conteúdo.
- Objetivo.
- Prazo.
- Conhecimento prévio.
- Complexidade.
- Dificuldade.
- Perfil comportamental.
- Disponibilidade.
- Histórico.
- Evidências científicas.
- Desempenho observado.

Por exemplo, um conteúdo matemático que exige resolução de exercícios poderá necessitar de estratégias diferentes de um conteúdo predominantemente conceitual.

A LLM deverá interpretar as características do conteúdo.

O motor próprio deverá selecionar as estratégias aplicáveis.

Não utilize uma única estratégia universal para todos os estudantes e disciplinas.

As regras de seleção deverão ser transparentes, configuráveis, versionadas e testáveis.

## 15. Motor próprio de estimativa de esforço

Desenvolva ou aprimore um mecanismo próprio para estimar o tempo necessário para atingir determinado objetivo.

Considere:

- Volume de conteúdo.
- Complexidade.
- Pré-requisitos.
- Conhecimento prévio.
- Dificuldades.
- Quantidade de exercícios.
- Necessidade de prática.
- Necessidade de revisão.
- Tipo de avaliação.
- Histórico de desempenho.
- Tempo observado em atividades semelhantes.

A LLM poderá fornecer classificações semânticas e características dos conteúdos.

A estimativa final deverá ser produzida pelo motor próprio mediante regras reproduzíveis e configuráveis.

Quando não houver dados suficientes, apresente intervalos estimados e comunique a incerteza.

Por exemplo:

"Considerando o conteúdo e seu conhecimento atual, estimei entre oito e dez horas de preparação."

Não apresente estimativas como garantias de aprendizagem.

Permita recalibrar o esforço conforme o progresso real.

Não invente coeficientes científicos para converter automaticamente páginas ou questões em horas de estudo.

## 16. Motor próprio de planejamento

O motor próprio deverá combinar:

- Conteúdos interpretados pela LLM.
- Estratégias científicas.
- Esforço estimado.
- Prazo.
- Prioridades.
- Dependências.
- Conhecimento prévio.
- Perfil pessoal.
- Disponibilidade confirmada.
- Compromissos.
- Restrições.
- Histórico.

O motor deverá determinar:

- Ordem dos conteúdos.
- Estratégias de estudo.
- Duração das sessões.
- Distribuição temporal.
- Exercícios recomendados.
- Momentos de revisão.
- Pausas.
- Etapas intermediárias.
- Margens de segurança, quando adequadas.

Não distribua automaticamente o tempo de maneira igual entre todos os assuntos.

Uma demanda estimada em dez horas poderá ser distribuída em quatro dias de duas horas e meia, mas somente se essa distribuição for adequada ao contexto.

Caso o usuário possua disponibilidades diferentes entre os dias, adapte o planejamento.

O motor deverá ser capaz de explicar os fatores que influenciaram suas decisões.

## 17. Planejamento emergencial

O agente deverá reconhecer situações nas quais o usuário precisa aprender ou revisar conteúdos em pouco tempo.

Classifique a urgência considerando:

- Prazo restante.
- Esforço estimado.
- Disponibilidade.
- Complexidade.
- Conhecimento prévio.
- Progresso.
- Dependências.

Não utilize somente a quantidade de dias restantes.

Em situações emergenciais, o motor deverá compreender que poderá ser necessária uma dedicação mais intensa.

Priorize:

- Conteúdos essenciais.
- Pré-requisitos indispensáveis.
- Assuntos recorrentes nos materiais.
- Exercícios representativos.
- Recuperação ativa.
- Revisão de erros.
- Dificuldades críticas.

Quando não houver tempo suficiente, não prometa cobertura integral.

Apresente o melhor planejamento possível dentro das restrições.

Registre desde esta etapa os dados básicos da demanda, sua classificação inicial de urgência, prazo, esforço estimado e disponibilidade.

Esses registros serão utilizados nas métricas comportamentais da segunda etapa.

## 18. Preparação antecipada

Quando houver tempo suficiente antes de uma avaliação, o motor deverá selecionar estratégias de aprendizagem distribuídas.

Considere:

- Progressão de conteúdos.
- Dependências.
- Prática.
- Recuperação ativa.
- Revisões espaçadas.
- Consolidação.
- Exercícios.
- Simulados, quando adequados.

Evite concentrar desnecessariamente todas as sessões nos dias anteriores à avaliação.

A estrutura deverá permitir acompanhar e adaptar o planejamento conforme o desempenho do usuário.

## 19. Trabalhos acadêmicos e projetos

O agente deverá conseguir interpretar solicitações relacionadas a trabalhos e projetos.

A LLM deverá identificar:

- Objetivo.
- Requisitos.
- Entregáveis.
- Critérios de avaliação.
- Conhecimentos necessários.
- Dependências.
- Possíveis etapas.

O motor próprio deverá organizar:

- Atividades menores.
- Estimativas de esforço.
- Sequenciamento.
- Distribuição entre dias ou semanas.
- Marcos intermediários.
- Revisões.
- Margens de segurança.
- Preparação da entrega.

Considere o progresso atual, o prazo e a disponibilidade.

Não utilize uma estrutura genérica para todos os trabalhos.

Um projeto de programação deverá poder receber um planejamento diferente de uma pesquisa bibliográfica ou apresentação acadêmica.

Nesta primeira etapa, priorize a capacidade do agente de interpretar, planejar e inserir as atividades na agenda.

As interfaces avançadas de acompanhamento serão desenvolvidas na segunda etapa.

## 20. Planejamento semestral

O agente deverá conseguir responder a solicitações relacionadas à organização de um semestre inteiro.

Consulte as disciplinas, aulas, avaliações, trabalhos, dificuldades e disponibilidades existentes.

O motor deverá conseguir propor uma estratégia inicial de acompanhamento acadêmico, incluindo:

- Distribuição semanal.
- Revisão de conteúdos.
- Preparação antecipada.
- Priorização de disciplinas.
- Organização de trabalhos.
- Prevenção de acúmulo.

Nesta primeira etapa, implemente a inteligência necessária para compreender e planejar esse tipo de objetivo.

Os mecanismos avançados de avaliação após aulas, métricas e acompanhamento contínuo serão implementados na segunda etapa.

## 21. Disponibilidade e realidade individual

O agente deverá compreender a realidade de pessoas que trabalham, estudam e possuem compromissos pessoais.

Não considere automaticamente todos os horários vazios como disponibilidade para estudar.

Considere:

- Trabalho.
- Faculdade.
- Deslocamentos.
- Alimentação.
- Sono.
- Descanso.
- Responsabilidades pessoais.
- Finais de semana.
- Férias.
- Feriados.
- Carga acumulada.

Quando o usuário trabalhar durante o dia e estudar à noite, priorize horários livres confirmados e finais de semana, quando adequados.

Não presuma que os finais de semana estão totalmente disponíveis.

Não recomende estudos durante a madrugada como estratégia habitual.

Em situações urgentes, avalie alternativas excepcionais, preservando o sono e explicando as limitações.

Não incentive privação de sono.

## 22. Análise de viabilidade

Antes de apresentar um planejamento, compare o esforço estimado com a disponibilidade confirmada.

Identifique:

- Tempo necessário.
- Tempo disponível.
- Déficit de tempo.
- Conflitos.
- Sobrecarga.
- Dependências.
- Restrições.

Exemplo:

Uma pessoa precisa de aproximadamente dez horas de estudo, mas possui somente seis horas disponíveis.

O agente deverá explicar a situação e perguntar, quando adequado:

"Temos seis horas disponíveis para uma preparação estimada em dez. Existe algum compromisso flexível durante a semana que você poderia reorganizar ou prefere que eu priorize os conteúdos mais importantes?"

Não altere compromissos automaticamente.

Não sugira dispensar compromissos obrigatórios sem conhecer suas consequências.

Diferencie atividades fixas de atividades flexíveis.

Se não houver disponibilidade adicional, adapte o planejamento ao tempo existente.

## 23. Personalização comportamental

Utilize os dados já existentes do perfil comportamental e de aprendizagem.

Considere:

- Tendência à procrastinação.
- Concentração.
- Distração.
- Organização.
- Disciplina.
- Persistência.
- Autonomia.
- Motivação.
- Gestão do tempo.
- Adaptabilidade.

Possíveis adaptações incluem:

- Divisão de tarefas extensas.
- Redução da complexidade da primeira ação.
- Priorização mais clara.
- Sessões ajustáveis.
- Entregas intermediárias.
- Momentos de acompanhamento.
- Margens de segurança.
- Replanejamento.

Não estabeleça associações arbitrárias entre porcentagens comportamentais e estratégias.

Não trate o questionário próprio como diagnóstico ou instrumento cientificamente validado.

Utilize evidências disponíveis e registre as limitações.

## 24. Integração operacional com Minha Agenda

O agente deverá conseguir interpretar e executar solicitações relacionadas à agenda.

Implemente ou aprimore ações estruturadas para:

- Consultar compromissos.
- Consultar disponibilidade.
- Criar atividades.
- Criar compromissos recorrentes.
- Cadastrar rotinas.
- Alterar horários.
- Alterar dias.
- Excluir compromissos.
- Cancelar ocorrências específicas.
- Alterar séries recorrentes.
- Configurar exceções.
- Adicionar sessões de estudo.
- Replanejar atividades.

Exemplos:

"Adicione academia de segunda a sexta às 18h."

"Na próxima terça-feira não vou trabalhar."

"Remova minhas aulas de sexta-feira."

"Altere meu horário de trabalho."

"Estarei de férias entre 15 de dezembro e 15 de março."

O agente deverá compreender quais registros serão afetados.

Diferencie alterações pontuais de alterações permanentes.

Caso exista ambiguidade, pergunte antes de executar.

Não permita que a LLM execute SQL arbitrário ou modifique diretamente o banco de dados.

Utilize serviços existentes, ações estruturadas e validação no backend.

## 25. Componentes visuais diretamente no chat

O Assistente IA deverá apresentar componentes visuais modernos e funcionais.

Implemente um mecanismo reutilizável de respostas estruturadas, permitindo renderizar:

- Cards de planejamento.
- Cards de rotina semanal.
- Cards de compromissos.
- Cards de disponibilidade.
- Cards de confirmação.
- Cards de alterações propostas.
- Cards de conflitos.
- Cards de cadastro incompleto.
- Cards de recomendações.

Os componentes poderão possuir ações como:

- Confirmar planejamento.
- Adicionar à agenda.
- Editar proposta.
- Solicitar alterações.
- Cancelar.
- Abrir agenda.
- Abrir plano de estudos.
- Completar perfil.
- Continuar sem preencher.
- Reorganizar atividades.

As ações deverão funcionar efetivamente.

Não utilize HTML arbitrário gerado pela LLM.

Utilize componentes conhecidos, esquemas estruturados, validação e renderização controlada pelo frontend.

Preserve a identidade visual original da ELEVA, incluindo temas, tipografia, ícones, cores, espaçamentos e componentes existentes.

A experiência deverá ser natural e integrada à conversa, sem aparência de formulário administrativo.

## 26. Confirmação de ações

Antes de executar alterações persistentes, apresente uma proposta clara.

Permita confirmar por botão ou linguagem natural.

Exemplos:

"Pode adicionar tudo."

"Confirme o planejamento."

"Retire a atividade de sexta-feira."

"Altere somente o horário de sábado."

Associe a confirmação à versão correta da proposta.

Quando houver alterações, invalide confirmações antigas quando necessário.

Garanta:

- Autenticação.
- Autorização.
- Isolamento de dados.
- Validação de horários.
- Identificação de conflitos.
- Prevenção de duplicações.
- Tratamento de recorrências.
- Integridade das operações.
- Tratamento de falhas.
- Auditoria adequada.

Não informe que uma ação foi concluída antes de receber a confirmação de sucesso do backend.

## 27. Qualidade da comunicação

O agente deverá apresentar respostas naturais, inteligentes, rápidas e proporcionais à solicitação.

Evite:

- Respostas aleatórias.
- Informações inventadas.
- Perguntas repetidas.
- Respostas genéricas.
- Exposição de JSON.
- Logs.
- Detalhes técnicos.
- Informações internas de processamento.
- Textos excessivamente extensos.
- Repetição integral da análise de materiais.
- Afirmações incorretas de sucesso.

Se o usuário solicitar um planejamento, apresente o planejamento.

Se solicitar uma alteração, compreenda e execute o fluxo de alteração.

Se houver informações ausentes, formule perguntas específicas.

Se solicitar uma explicação, apresente os fundamentos relevantes.

Permita consultar detalhes científicos e conceituais adicionais sem sobrecarregar a resposta principal.

Não obrigue o usuário a selecionar manualmente entre processamento local e LLM.

Essa decisão deverá ser gerenciada internamente, respeitando permissões, consentimento e limites financeiros.

## 28. Otimização de desempenho e latência

Esta é uma prioridade absoluta.

Investigue o tempo gasto em cada componente da arquitetura atual.

Avalie:

- Recuperação seletiva de contexto.
- Cache de informações pessoais.
- Cache de documentos.
- Cache de interpretações semânticas.
- Resumos estruturados.
- Consultas otimizadas ao banco.
- Eliminação de consultas redundantes.
- Redução de chamadas sequenciais à LLM.
- Paralelização de operações independentes.
- Processamento assíncrono.
- Streaming, quando suportado.
- Recuperação seletiva de evidências.
- Reutilização de resultados.
- Redução de tokens desnecessários.

Não execute toda a cadeia de planejamento para responder a uma mensagem simples.

Não consulte toda a base científica em cada interação.

Não utilize múltiplas chamadas à LLM quando uma única chamada estruturada for suficiente.

Implemente roteamento inteligente conforme a complexidade da solicitação.

Mensagens simples, perguntas complementares e alterações pontuais deverão possuir fluxos leves.

Análises extensas de documentos poderão utilizar processamento assíncrono e apresentar progresso real.

Não simule etapas de processamento inexistentes.

Implemente mecanismos adequados de timeout, cancelamento e recuperação de falhas.

Evite otimizações que comprometam a qualidade da interpretação.

## 29. Segurança e controle financeiro

Preserve os mecanismos existentes de segurança e controle financeiro.

Respeite:

- Limites globais.
- Limites individuais.
- Reservas de consumo.
- Controle de chamadas externas.
- Configuração de modelos.
- Consentimento.
- Permissões.
- Proteção de credenciais.
- Isolamento entre usuários.

Trate documentos anexados como dados não confiáveis, impedindo que instruções presentes nos materiais alterem o comportamento autorizado do agente.

Não exponha dados pessoais desnecessários à LLM.

Não habilite chamadas pagas desativadas sem autorização.

Não aumente limites financeiros automaticamente.

Utilize testes locais e simulados quando adequados.

Quando forem necessários testes reais com a LLM, utilize as autorizações financeiras existentes ou solicite uma autorização consolidada.

## 30. Métricas técnicas da primeira etapa

Embora os indicadores comportamentais sejam desenvolvidos posteriormente, a qualidade técnica do agente deverá ser medida desde esta etapa.

Registre:

- Tempo até o início da resposta.
- Tempo total de resposta.
- Latência mediana.
- Latência P95.
- Tempo por componente.
- Chamadas à LLM.
- Consumo de tokens.
- Custo estimado.
- Taxa de utilização de cache.
- Taxa de falhas.
- Precisão de interpretação.
- Identificação de informações ausentes.
- Perguntas repetidas.
- Consistência contextual.
- Viabilidade dos planejamentos.
- Sucesso das operações.

Estabeleça uma linha de base antes das otimizações.

Compare os resultados anteriores e posteriores em cenários equivalentes.

Defina metas realistas de desempenho com base nas medições.

Não invente resultados nem prometa tempos de resposta que não possam ser demonstrados.

Não é necessário desenvolver agora novos dashboards complexos para essas métricas.

Priorize a coleta, a análise e a utilização dos resultados para melhorar o agente.

## 31. Validação comparativa

Sempre que viável, compare:

1. Planejamento convencional baseado em regras simples.
2. Planejamento produzido exclusivamente por uma LLM.
3. Planejamento híbrido da ELEVA.

Utilize os mesmos objetivos, materiais, prazos, disponibilidades e restrições.

Avalie:

- Cobertura.
- Personalização.
- Viabilidade.
- Consistência.
- Estratégias selecionadas.
- Respeito às restrições.
- Tempo de resposta.
- Consumo de tokens.
- Custo.

Utilize critérios independentes e reproduzíveis.

Não utilize exclusivamente a avaliação da própria LLM como comprovação da superioridade do modelo híbrido.

Documente limitações e resultados negativos.

## 32. Cenários obrigatórios de teste

Valide, no mínimo:

- Conversa simples.
- Usuário com perfil completo.
- Usuário com perfil incompleto.
- Continuação sem concluir o cadastro.
- Usuário sem disponibilidade confirmada.
- Configuração de rotina com informações incompletas.
- Interpretação de horário de trabalho sem intervalo informado.
- Prova próxima com PDF anexado.
- Lista de exercícios com conceitos implícitos.
- Interpretação de múltiplos documentos.
- Prova com semanas de antecedência.
- Planejamento estimado em dez horas.
- Disponibilidade insuficiente.
- Usuário que trabalha durante o dia e estuda à noite.
- Planejamento de trabalho acadêmico.
- Planejamento semestral.
- Alteração de prazo.
- Alteração de disponibilidade.
- Replanejamento.
- Conversa extensa.
- Criação, edição e exclusão de compromissos.
- Recorrências e exceções.
- Confirmação por texto.
- Confirmação por botão.
- Falha da LLM.
- Falha na execução de uma ação.
- Prevenção de duplicações.
- Componentes visuais em diferentes temas e resoluções.

Utilize testes automatizados e testes reais no navegador.

Corrija os problemas encontrados.

## 33. Critérios de conclusão da primeira etapa

A primeira etapa somente deverá ser considerada concluída quando:

- O agente compreender solicitações naturais.
- Utilizar adequadamente os dados existentes.
- Manter o contexto.
- Evitar perguntas repetidas.
- Identificar informações importantes ausentes.
- Interpretar materiais acadêmicos pela LLM.
- Utilizar o motor próprio para planejamento.
- Estimar esforço de maneira reproduzível.
- Selecionar estratégias fundamentadas.
- Elaborar planejamentos viáveis.
- Integrar ações com a agenda.
- Apresentar componentes visuais funcionais.
- Permitir confirmação por texto e botão.
- Tratar falhas adequadamente.
- Apresentar melhorias mensuráveis de desempenho.
- Possuir testes e documentação atualizados.

Disponibilize a aplicação funcionando localmente.

Apresente um relatório contendo:

- Alterações realizadas.
- Arquitetura implementada.
- Problemas corrigidos.
- Métricas antes e depois.
- Testes executados.
- Resultados observados.
- Custos.
- Limitações.
- Pendências.

**INTERROMPA O DESENVOLVIMENTO NESTE PONTO E AGUARDE MINHA APROVAÇÃO EXPLÍCITA.**

Não inicie a segunda etapa automaticamente.

---

# ETAPA 2 — AGENDA, ACOMPANHAMENTO ACADÊMICO E INTELIGÊNCIA COMPORTAMENTAL

Inicie esta etapa somente após minha aprovação explícita da primeira etapa.

## 34. Refinamento visual de Minha Agenda

Utilize os screenshots da aplicação atual e os templates fornecidos como referências conceituais.

As imagens não deverão ser reproduzidas exatamente.

Elas apresentam diferenças em relação ao layout original da ELEVA.

Preserve a identidade visual existente e utilize as referências para compreender:

- Distribuição das barras laterais.
- Aproveitamento do espaço.
- Hierarquia das informações.
- Organização dos calendários.
- Apresentação de atividades.
- Indicadores de progresso.
- Simplicidade da experiência.

Em caso de divergência, priorize as instruções textuais e a identidade visual existente.

## 35. Estrutura da agenda

Organize Minha Agenda em três regiões:

### Barra lateral global

Preserve a barra lateral existente.

Ao acessar Minha Agenda, utilize automaticamente o modo compacto com ícones, mantendo a possibilidade de expansão manual.

### Barra lateral contextual

Inclua:

- Minha Agenda.
- Nova atividade.
- Meu dia.
- Minha semana.
- Calendário.
- Compromissos.
- Minha rotina.

Apresente próximos prazos na parte inferior quando houver informações relevantes.

### Área principal

Utilize toda a área útil disponível.

Evite containers excessivamente estreitos e grandes espaços vazios.

Cada funcionalidade deverá possuir organização adequada à sua finalidade.

## 36. Meu dia

Utilize Meu dia como visualização padrão da agenda.

Apresente:

- Data selecionada.
- Navegação entre dias.
- Botão Hoje.
- Próximos objetivos.
- Progresso.
- Tempo planejado.
- Tempo concluído.
- Tempo restante.
- Atividades organizadas cronologicamente.
- Compromissos fixos.
- Checklists.
- Filtros.
- Situação das atividades.

Permita registrar atividades concluídas, parcialmente concluídas, adiadas ou não realizadas.

Diferencie compromissos fixos de tarefas flexíveis.

Utilize dados reais.

## 37. Minha semana

Utilize uma visualização semanal inspirada no conceito do Google Calendar.

Apresente:

- Sete colunas.
- Horários verticais.
- Blocos proporcionais à duração.
- Categorias visualmente distintas.
- Navegação entre semanas.
- Identificação do dia atual.
- Detalhes dos compromissos.
- Edição e exclusão.

Permita reorganizar atividades flexíveis quando adequado, validando conflitos e restrições.

Aproveite a largura disponível.

## 38. Calendário mensal

Utilize uma grade mensal tradicional.

Priorize:

- Provas.
- Trabalhos.
- Entregas.
- Eventos.
- Prazos.
- Compromissos importantes.
- Objetivos.

Evite poluição visual causada por compromissos recorrentes excessivos.

Permita consultar os demais registros de uma data e navegar para Meu dia.

## 39. Compromissos

Desenvolva uma central de gerenciamento organizada, contendo:

- Pesquisa.
- Filtros.
- Nome.
- Categoria.
- Data.
- Horário.
- Recorrência.
- Situação.
- Edição.
- Exclusão.

Diferencie compromissos únicos, recorrentes, acadêmicos e sessões de estudo.

## 40. Minha rotina

Minha rotina deverá representar a estrutura habitual da semana do usuário.

Utilize uma visualização semanal de compromissos recorrentes.

Permita cadastrar:

- Trabalho.
- Faculdade.
- Cursos.
- Deslocamentos.
- Academia.
- Sono.
- Alimentação.
- Descanso.
- Compromissos pessoais.

Permita configurar horários, dias, intervalos, recorrências, férias, feriados e exceções.

Centralize a configuração da rotina dentro de Minha Agenda.

Não duplique essa funcionalidade em Meu Perfil.

Preserve o acesso pela seção de cadastros pendentes da página inicial.

## 41. Configurar rotina pelo Assistente IA

Dentro de Minha rotina, inclua uma opção destacada:

**Organizar minha rotina com a ELEVA.**

Ao selecionar essa opção:

1. Redirecione o usuário para o Assistente IA principal.
2. Crie uma nova conversa contextualizada.
3. Apresente uma mensagem inicial convidando o usuário a descrever sua rotina.
4. Utilize o agente desenvolvido na primeira etapa.
5. Interprete os compromissos.
6. Identifique informações ausentes.
7. Formule perguntas complementares.
8. Apresente uma proposta visual.
9. Permita editar, cancelar ou confirmar.
10. Registre os compromissos após confirmação.

Não crie um chat separado dentro da agenda.

Utilize a mesma infraestrutura, histórico, componentes e inteligência do Assistente IA.

## 42. Correções de responsividade

Revise todas as páginas da agenda.

Corrija:

- Larguras fixas inadequadas.
- Componentes desalinhados.
- Espaços vazios.
- Elementos cortados.
- Sobreposições.
- Calendários estreitos.
- Rolagens desnecessárias.
- Formulários inadequados.
- Janelas modais que não se adaptam.

Teste diferentes resoluções e níveis de zoom, incluindo 75%, 90%, 100%, 110%, 125% e 150%.

Preserve os temas existentes.

## 43. Correção dos questionários

Quando o perfil comportamental ou de aprendizagem estiver concluído, apresente diretamente os resultados.

Preserve todas as respostas.

Permita:

- Visualizar respostas anteriores.
- Editar respostas.
- Refazer avaliação.
- Recalcular resultados.

Quando estiver incompleto, permita continuar de onde o usuário parou.

Não obrigue o usuário a percorrer novamente todas as perguntas para visualizar os resultados.

## 44. Acompanhamento após as aulas

Desenvolva uma funcionalidade de acompanhamento rápido das aulas diretamente na agenda.

Após uma aula, permita registrar opcionalmente:

- Presença.
- Concentração percebida.
- Compreensão percebida.
- Importância percebida do conteúdo.
- Dificuldades.
- Conteúdo estudado.
- Interesse em revisar.
- Observações.

Utilize controles visuais simples e rápidos.

Evite formulários extensos.

O agente deverá utilizar essas informações para recomendar recuperação de conteúdos, exercícios, revisões ou investigação de pré-requisitos.

Não interprete baixa concentração como diagnóstico.

Não trate compreensão autorrelatada como comprovação de domínio.

## 45. Revisões espaçadas adaptativas

Desenvolva um mecanismo de recomendação de revisões ao longo do semestre.

Considere:

- Evidências científicas.
- Complexidade.
- Compreensão inicial.
- Importância.
- Desempenho em exercícios.
- Resultado das revisões anteriores.
- Prazo.
- Disponibilidade.
- Carga acadêmica.

Não utilize obrigatoriamente os mesmos intervalos para todos os usuários.

Utilize estratégias configuráveis e fundamentadas.

Após uma revisão, permita registrar se o usuário conseguiu recuperar, explicar ou aplicar o conteúdo.

Adapte as próximas revisões conforme os resultados.

Evite gerar uma quantidade excessiva de atividades.

Apresente propostas de revisão e permita adicioná-las à agenda mediante confirmação.

## 46. Acompanhamento semestral

Desenvolva mecanismos para identificar:

- Disciplinas com dificuldades.
- Conteúdos não revisados.
- Avaliações próximas.
- Trabalhos pendentes.
- Sessões adiadas.
- Acúmulo acadêmico.
- Sobrecarga.
- Falta de disponibilidade.
- Queda no cumprimento dos planejamentos.

Permita que o agente apresente recomendações semanais.

Diferencie:

- Compreensão percebida.
- Desempenho observado.
- Notas.
- Cumprimento de atividades.
- Domínio estimado.

Não apresente porcentagens arbitrárias como medições confiáveis.

Integre os registros com Meu Semestre, Minha Agenda e Planos de Estudo.

Evite duplicação de dados.

## 47. Acompanhamento de trabalhos e projetos

Utilize a inteligência desenvolvida na primeira etapa para acompanhar trabalhos acadêmicos.

Apresente:

- Objetivo.
- Prazo.
- Etapas.
- Dependências.
- Entregas intermediárias.
- Progresso.
- Atividades concluídas.
- Atividades pendentes.
- Dificuldades.

Permita registrar progresso e solicitar replanejamento.

Integre as atividades à agenda e ao contexto acadêmico.

Evite simplesmente transferir todas as tarefas atrasadas para o dia seguinte.

## 48. Motor de análise comportamental contínua

Desenvolva um mecanismo de acompanhamento do comportamento observado do usuário.

Complemente as informações declaradas nos questionários com dados reais de utilização.

Registre:

- Data em que o usuário tomou conhecimento da demanda, quando disponível.
- Data de cadastro.
- Prazo final.
- Data de início efetivo.
- Esforço estimado.
- Tempo realizado.
- Classificação inicial de urgência.
- Atividades concluídas.
- Atividades adiadas.
- Atividades não concluídas.
- Replanejamentos.
- Revisões.
- Cumprimento de planejamentos.
- Motivos de atraso, quando informados.

Diferencie demandas recebidas com prazos curtos de demandas conhecidas anteriormente que foram adiadas.

Não considere automaticamente a data de cadastro como data de conhecimento da atividade.

Não contabilize uma mesma demanda várias vezes devido a sessões relacionadas ou replanejamentos.

## 49. Métricas comportamentais

Desenvolva indicadores reproduzíveis para acompanhar:

- Quantidade de demandas de última hora.
- Taxa de demandas emergenciais.
- Antecedência média de início.
- Frequência de adiamentos.
- Cumprimento dos planejamentos.
- Consistência.
- Tempo planejado versus realizado.
- Precisão das estimativas.
- Frequência de revisões.
- Evolução temporal.

Defina critérios transparentes para cada indicador.

Apresente quantidade de observações e limitações quando necessário.

Diferencie urgência de procrastinação.

Não apresente diagnósticos ou conclusões comportamentais sem dados suficientes.

Apresente esses indicadores em Meu Perfil, na seção Minha evolução, utilizando gráficos e componentes visuais compatíveis com a ELEVA.

## 50. Inteligência preventiva

Utilize o histórico comportamental para antecipar possíveis dificuldades.

Ao identificar novas avaliações, trabalhos ou objetivos, considere padrões anteriores para recomendar:

- Preparação antecipada.
- Distribuição semanal.
- Revisões espaçadas.
- Divisão de atividades extensas.
- Entregas intermediárias.
- Margens de segurança.
- Acompanhamento.
- Replanejamento preventivo.

Exemplo:

"Nas últimas avaliações registradas, você iniciou a preparação com pouca antecedência. Sua próxima prova acontecerá daqui a três semanas. Posso organizar uma preparação distribuída para evitar o acúmulo?"

Apresente recomendações construtivas e sem julgamentos.

Evite notificações excessivas.

Não crie atividades automaticamente sem autorização.

## 51. Preparação para modelos próprios de Machine Learning

Prepare a arquitetura e os dados para futuras evoluções, incluindo:

- Predição de risco de atraso.
- Predição de não cumprimento.
- Estimativa personalizada de esforço.
- Recomendação de estratégias.
- Identificação de padrões de disponibilidade.
- Prevenção de acúmulo acadêmico.
- Personalização de planejamentos.

Inicialmente, utilize regras transparentes, heurísticas configuráveis e evidências revisadas.

Não implemente modelos preditivos artificiais sem dados suficientes.

Não simule treinamento ou resultados inexistentes.

Documente quais dados serão necessários para futuros experimentos.

## 52. Validação da segunda etapa

Execute testes automatizados e testes reais no navegador.

Valide:

- Todas as páginas da agenda.
- Responsividade.
- Temas.
- Questionários.
- Persistência das respostas.
- Redirecionamento para o agente.
- Configuração de rotina.
- Acompanhamento das aulas.
- Revisões espaçadas.
- Trabalhos e projetos.
- Indicadores comportamentais.
- Prevenção de duplicações.
- Integridade dos registros.
- Integração com o agente.

Garanta que as alterações não provoquem regressões nas capacidades desenvolvidas na primeira etapa.

## 53. Entrega final da segunda etapa

Disponibilize a aplicação funcionando localmente.

Apresente:

- Alterações visuais.
- Funcionalidades implementadas.
- Integrações.
- Indicadores.
- Testes.
- Limitações.
- Pendências.
- Próximos passos.

Aguarde minha aprovação final.

---

# DIRETRIZES GERAIS DE EXECUÇÃO

## 54. Autonomia

Trabalhe com autonomia durante cada etapa.

Não interrompa o desenvolvimento para solicitar aprovação de decisões técnicas pequenas e reversíveis.

Agrupe intervenções humanas realmente necessárias, especialmente:

- Autorizações financeiras.
- Validação científica.
- Questões de segurança.
- Alterações irreversíveis.
- Decisões relevantes de escopo.

Quando houver um bloqueio externo, documente-o e continue trabalhando nas funcionalidades independentes.

As duas aprovações principais deverão acontecer ao final de cada etapa.

## 55. Eficiência no desenvolvimento

Evite:

- Refatorações desnecessárias.
- Releituras repetidas de arquivos.
- Implementações duplicadas.
- Complexidade excessiva.
- Reescrita de componentes funcionais.
- Consumo desnecessário de tokens.
- Criação de funcionalidades fora do escopo.

Reutilize a arquitetura, os componentes e os serviços existentes.

Preserve os dados, a identidade visual e os temas da ELEVA.

## 56. Continuidade e documentação

Mantenha AGENT_PROGRESS.md e os demais documentos relevantes atualizados.

Registre:

- Etapa atual.
- Funcionalidades concluídas.
- Funcionalidades em andamento.
- Pendências.
- Decisões arquiteturais.
- Testes.
- Resultados.
- Limitações.
- Bloqueios.
- Próximas atividades.

Caso a sessão seja interrompida por limites de utilização, a próxima sessão deverá conseguir retomar o desenvolvimento exatamente do ponto em que foi interrompido.

Não reinicie etapas concluídas.

## 57. Prioridade final

A prioridade absoluta é entregar um agente inteligente, funcional, rápido, consistente e capaz de compreender profundamente as necessidades do usuário.

A agenda, os indicadores e as demais funcionalidades deverão complementar essa inteligência.

Não permita que o desenvolvimento de interfaces secundárias prejudique a qualidade do agente.

O objetivo final é construir uma inteligência capaz de compreender, planejar, executar, acompanhar e adaptar a aprendizagem de cada usuário.

Inicie agora exclusivamente a ETAPA 1.