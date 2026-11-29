Implemente na ELEVA uma experiência de conversa contextual, progressiva, interativa e funcional.

O objetivo é permitir que o usuário converse naturalmente, envie materiais, responda perguntas organizadas e receba propostas que possam ser efetivamente aplicadas aos recursos existentes do sistema: rotina, agenda, planos de estudo, tarefas, metas diárias e acompanhamento.

Não se limite aos exemplos deste pedido. Eles ilustram o comportamento esperado, mas a solução precisa funcionar para diferentes objetivos e combinações de intenções.

Não entregue apenas uma reformulação do prompt do modelo ou uma interface demonstrativa. Implemente o fluxo completo, da interpretação até a persistência e a visualização do resultado.

1. ENTENDA O PROJETO ANTES DE ALTERAR

Inspecione a arquitetura atual do assistente, seus provedores, a memória das conversas, os serviços de planejamento e os recursos de rotina, agenda, tarefas, metas e acompanhamento.

Identifique:

- Quais entidades existem.
- Como elas se relacionam.
- Quais serviços realizam as gravações.
- Como propostas e confirmações funcionam.
- Quais componentes interativos já existem.
- Como o frontend recebe e apresenta respostas.
- Quais regras diferem entre execução local e generativa.

Reaproveite os recursos existentes. Se faltar uma estrutura necessária, implemente a menor extensão coerente com a arquitetura e documente a decisão.

Não invente integrações ou declare como funcional algo que não foi implementado.

2. PRINCÍPIO CENTRAL DA CONVERSA

A cada interação, a ELEVA deve determinar:

- O que o usuário quer alcançar.
- O que já sabe sobre essa solicitação.
- O que ainda falta para o próximo avanço.
- Se precisa perguntar, analisar, explicar, propor ou executar uma ação confirmada.
- Qual formato de resposta facilita a participação do usuário.
- Qual resultado concreto deve existir ao final.

Uma resposta útil deve avançar a tarefa. Evite mensagens que apenas reconhecem o recebimento quando já é possível realizar o próximo passo.

A condução não deve depender de o usuário conhecer os nomes das funcionalidades ou pedir explicitamente cada etapa.

Exemplo: ao entrar por “Organizar minha rotina”, o objetivo de organizar uma proposta de rotina já está estabelecido.

3. CONTEXTO, CONTINUIDADE E MÚLTIPLAS INTENÇÕES

Mantenha estado persistido suficiente para representar:

- Objetivo ativo.
- Objetivos secundários.
- Dados conhecidos e sua origem.
- Informações inferidas ainda não confirmadas.
- Dúvidas e conflitos relevantes.
- Perguntas pendentes.
- Respostas já recebidas.
- Etapa atual.
- Proposta vigente e sua versão.
- Ações confirmadas e resultados reais.
- Avisos exibidos ou dispensados.

Diferencie informação declarada, extraída de material, estimada pelo sistema e confirmada pelo usuário.

Interprete respostas curtas usando a pergunta e o contexto pendentes.

Uma pergunta lateral não deve apagar a tarefa principal. Responda e retome o fluxo quando adequado.

Uma mudança explícita de objetivo deve ser respeitada. Não force a continuidade de uma tarefa que o usuário abandonou.

Recarregar a página, abrir o histórico ou retornar de um formulário não deve reiniciar a coleta.

4. PERGUNTAS PROGRESSIVAS

Não exiba todas as dúvidas de uma vez.

Pergunte apenas o necessário para o próximo avanço útil, consultando primeiro a conversa, o cadastro e os materiais disponíveis.

Use:

- Uma pergunta principal quando houver uma decisão isolada.
- Um pequeno grupo de campos quando as perguntas forem relacionadas.
- Etapas separadas quando os assuntos exigirem decisões diferentes.

Não imponha uma pergunta por mensagem como regra absoluta e não transforme toda conversa em um formulário.

Se o usuário informar vários dados em uma mensagem, aproveite todos e pule as etapas resolvidas.

Se responder parcialmente, preserve as respostas e pergunte somente pelo restante.

Não bloqueie uma explicação útil porque faltam dados necessários apenas para uma etapa posterior de planejamento.

5. INTERAÇÕES ADEQUADAS AO TIPO DE RESPOSTA

Implemente cartões interativos dentro da conversa conforme a necessidade:

- Escolha única.
- Múltipla escolha.
- Data e horário.
- Faixas de disponibilidade por dia.
- Avaliação de domínio por conteúdo.
- Confirmação de entendimento.
- Revisão e correção de propostas.
- Texto livre.

Cada cartão deve apresentar uma ação principal clara.

Mantenha o campo de mensagem disponível. O usuário deve conseguir responder pelo chat mesmo quando houver um cartão.

As respostas por cartão e por texto devem alimentar o mesmo estado da conversa, com as mesmas validações.

Depois de respondido, o cartão deve mostrar um resumo compacto e permitir correção quando pertinente.

Cartões antigos não podem alterar silenciosamente uma proposta mais recente. Trate versões e respostas desatualizadas.

Use componentes existentes e preserve acessibilidade, navegação por teclado, rótulos, foco e funcionamento em telas menores.

6. REMOVA A CONCORRÊNCIA ENTRE AÇÕES

Remova do fluxo automático de perguntas:

- “Responder pelo chat”.
- “Editar dados do planejamento”.
- “Orientações gerais”.

Não apresente simultaneamente perguntas, convite genérico para cadastro e vários caminhos alternativos sem relação com o próximo passo.

Informações auxiliares, como detalhes da extração de arquivos, devem ficar em áreas secundárias e recolhidas quando não exigirem atenção.

Preserve ferramentas manuais com finalidade própria, sem inseri-las automaticamente em toda resposta.

7. PERFIL E CADASTRO CONTEXTUAIS

Não use “perfil incompleto” como impedimento genérico.

Diferencie:

- Dados indispensáveis para a próxima ação.
- Dados úteis para personalização.
- Dados irrelevantes para a tarefa.

Cadastrar rotina não exige questionário comportamental.

Explicar um conteúdo não exige rotina.

Começar a ajudar em uma prova não exige agenda completa.

Distribuir sessões em horários exige disponibilidade suficiente, que pode ser informada pontualmente pelo chat.

Solicite dados no momento em que se tornarem necessários e explique brevemente sua finalidade.

Se o usuário dispensar um cadastro opcional:

- Preserve o contexto.
- Evite repetir o aviso.
- Continue a tarefa na mesma resposta.
- Pergunte apenas pelo dado realmente indispensável, caso exista.

Não termine a ação de dispensa com uma resposta fixa e genérica.

8. INTERPRETAÇÃO DE MATERIAIS

Analise os arquivos e o pedido em conjunto.

Identifique, conforme o material:

- Conteúdos e subtemas.
- Exercícios e tipos de questão.
- Entregáveis e critérios declarados.
- Pré-requisitos.
- Dificuldade aparente.
- Relações, redundâncias e dependências.
- Limitações da extração ou da análise.

Diferencie claramente:

- Conteúdo presente no material.
- Conteúdo que o usuário declarou que será cobrado.
- Conteúdo que o sistema considera potencialmente relevante.

Não afirme que tudo que aparece nos arquivos cairá na prova.

Quando a interpretação definir o escopo de um plano, apresente uma síntese para confirmação:

“Pelo seu pedido e pelos materiais, entendi que precisamos trabalhar estes conteúdos: [...]. Está correto?”

Ações:

- “Correto”.
- “Corrigir conteúdos”.

Permita acrescentar, excluir ou ajustar itens sem reenviar os materiais.

Se parte do arquivo estiver ilegível ou não tiver sido analisada, informe isso antes da confirmação. Não alegue análise completa com base em amostras ou trechos parciais.

A confirmação do escopo não é autorização para gravar atividades na agenda.

9. CONHECIMENTO PRÉVIO E ESTIMATIVA DE ESFORÇO

Quando necessário, consulte o domínio do usuário sobre os conteúdos relevantes, usando um cartão organizado.

Não repita perguntas já respondidas.

Após obter informações suficientes, estime automaticamente o esforço. Não transfira ao usuário a obrigação de saber quantas horas precisa estudar.

Considere:

- Escopo confirmado.
- Quantidade e natureza das atividades.
- Complexidade e pré-requisitos.
- Conhecimento declarado ou demonstrado.
- Objetivo e nível de desempenho esperado.
- Compreensão, prática, correção e revisão.

Apresente uma faixa de tempo ou estimativa com grau de incerteza e uma divisão compreensível.

Evite precisão artificial e não prometa domínio garantido.

Não use valores fixos para qualquer pessoa ou conteúdo.

Evite dupla contagem: resolver uma lista pode ser parte da preparação para a prova.

Se as informações ainda forem insuficientes, ofereça uma estimativa inicial explicitamente provisória ou faça uma pergunta relevante.

A estimativa deve alimentar o motor de planejamento por um contrato validado. Se o contrato atual aceitar esforço somente quando declarado pelo usuário, evolua-o para distinguir esforço declarado e esforço estimado, mantendo origem e justificativa.

Recalcule o esforço restante quando houver evidências de progresso, dificuldade ou mudança de escopo.

10. DISPONIBILIDADE E VIABILIDADE

Consulte a disponibilidade já cadastrada antes de perguntar.

Se faltar, permita informar somente os horários relevantes para o objetivo atual. Não exija cadastrar toda a rotina.

Não interprete automaticamente lacunas entre compromissos como tempo disponível.

Não use sono, refeições, deslocamentos, trabalho ou descanso como horários de estudo sem informação explícita.

Compare esforço estimado com capacidade disponível.

Se não houver tempo suficiente:

- Mostre a diferença.
- Apresente prioridades e alternativas.
- Explique o que poderá ficar de fora.
- Solicite uma decisão quando houver uma escolha relevante.

Não reduza artificialmente o esforço para fazer o plano caber.

Datas relativas devem usar o fuso do usuário. Esclareça ambiguidades que afetem o resultado.

11. ROTINA E COMPROMISSOS RECORRENTES

Extraia atividades, dias, horários, intervalos, deslocamentos, recorrências e exceções de descrições naturais.

Não pergunte novamente o que já foi informado.

Não deduza dias de aula a partir dos dias de trabalho.

Não altere horários para esconder conflitos.

Se uma aula termina depois da saída do transporte, esclareça a incompatibilidade.

Trate duração variável e datas aproximadas como tais.

Aplique férias e exceções somente às atividades correspondentes. Férias acadêmicas não devem suspender o trabalho.

Assim que houver dados suficientes, apresente automaticamente a rotina organizada e sua proposta de cadastro.

Não exija objetivo de estudo ou conteúdos para cadastrar rotina.

12. TRANSFORME A CONVERSA EM ENTIDADES CORRETAS

Antes de salvar, converta o resultado em uma proposta estruturada usando os conceitos reais do projeto.

Diferencie semanticamente:

- Compromisso: evento com data e horário.
- Rotina: compromisso recorrente com regras e exceções.
- Tarefa: ação ou entrega a concluir.
- Meta diária: resultado esperado para determinado dia.
- Sessão de estudo: bloco de execução vinculado a conteúdos e objetivos.
- Prazo: limite de entrega ou realização.
- Plano: organização dessas atividades em torno de um objetivo.

Um mesmo objetivo pode exigir várias entidades relacionadas.

Exemplo:
“Preparar a prova e entregar a lista” pode gerar:

- Registro da prova, se data e horário forem conhecidos.
- Tarefa de entrega da lista com seu prazo.
- Sessões de estudo distribuídas nos horários disponíveis.
- Metas diárias vinculadas às sessões e ao plano.

Não crie um compromisso com horário inventado para representar uma meta sem horário.

Se o usuário pedir “resolver cinco questões amanhã”, represente isso como tarefa ou meta diária conforme o domínio existente. Só gere uma sessão com horário se houver base para agendá-la.

Evite representar o mesmo trabalho como obrigações independentes duplicadas. Vincule tarefa, meta e sessão quando forem partes do mesmo objetivo.

Se não existir uma entidade necessária, implemente o suporte coerente antes de declarar a funcionalidade concluída.

13. PROPOSTA CLARA E EXECUTÁVEL

Apresente o que será criado ou alterado, com detalhes proporcionais ao pedido:

- Compromissos e horários.
- Metas de cada dia.
- Tarefas e prazos.
- Recorrências e exceções.
- Relações com o plano.
- Estimativas e limitações relevantes.

Não exponha nomes internos de modelos ou detalhes técnicos ao usuário.

O resumo visível e a proposta estruturada devem representar a mesma operação.

Exiba ações contextuais, como:

- “Adicionar à agenda”.
- “Ajustar proposta”.

Quando a proposta também incluir tarefas ou metas, explique isso no resumo antes da confirmação. O botão deve aplicar tudo o que foi claramente apresentado, sem exigir cadastros adicionais para cada item.

14. CONFIRMAÇÃO E EXECUÇÃO REAL

Clicar em “Adicionar à agenda” deve executar a proposta confirmada e persistir as entidades correspondentes.

Não pode apenas enviar uma mensagem, desenhar um cartão ou simular sucesso.

Use o serviço de aplicação apropriado para coordenar as gravações.

Garanta:

- Autenticação e isolamento por usuário.
- Validação dos dados.
- Referência à proposta e à versão correta.
- Proteção contra duplicidade.
- Revalidação de conflitos.
- Consistência entre entidades relacionadas.
- Tratamento transacional quando aplicável.

Confirmações por texto também devem funcionar quando a proposta atual for identificável sem ambiguidade.

Uma correção gera nova versão e invalida a confirmação anterior.

Quando a proposta for indivisível, evite salvar apenas parte dela. Se alguma operação externa não puder ser atômica, registre e apresente claramente o resultado de cada parte, permitindo recuperação segura.

Informe sucesso somente após confirmar a gravação.

Mostre links para os locais reais em que o resultado pode ser consultado.

Se houver falha, preserve a proposta e permita tentar novamente sem duplicar registros.

15. CORREÇÕES E REPLANEJAMENTO

O usuário pode alterar informações em qualquer etapa.

Atualize somente o que foi afetado e reavalie suas dependências.

Exemplos:

- Alterar a data da prova exige reavaliar o plano.
- Excluir um conteúdo exige atualizar esforço, sessões e metas relacionadas.
- Alterar disponibilidade exige redistribuir sessões futuras.
- Alterar um compromisso recorrente exige distinguir uma ocorrência da série inteira.

Preserve atividades concluídas e registros independentes, salvo solicitação explícita em contrário.

Quando o resultado já estiver salvo, apresente uma proposta de alteração antes de aplicar mudanças que dependam de confirmação.

16. ARQUITETURA DO AGENTE

Separe responsabilidades:

- Interpretação contextual.
- Estado e continuidade.
- Escolha da próxima ação.
- Estimativa de esforço.
- Planejamento.
- Validação.
- Construção de propostas.
- Confirmação e persistência.
- Apresentação interativa.

A interpretação generativa pode reconhecer intenções e produzir dados estruturados, mas gravações devem passar por serviços controlados e validações do backend.

Não execute código produzido pelo modelo.

Não dependa apenas de palavras-chave ou sequências fixas de perguntas.

Também não deixe regras essenciais, como confirmação, propriedade e idempotência, exclusivamente sob decisão do modelo.

Escolha a menor mudança arquitetural que sustente esse comportamento. Evite criar uma infraestrutura genérica desnecessária.

17. VERIFICAÇÃO

Teste jornadas completas e variações, incluindo:

- Rotina com perfil incompleto.
- Ajuda de estudo sem rotina cadastrada.
- Materiais com vários conteúdos.
- Correção do escopo interpretado.
- Respostas parciais ou várias respostas em uma mensagem.
- Pergunta lateral e retomada.
- Mudança explícita de objetivo.
- Estimativa de esforço e atualização após correção.
- Tempo disponível insuficiente.
- Disponibilidade informada só para uma prova.
- Proposta com compromissos, tarefas e metas relacionadas.
- Clique real em “Adicionar à agenda”.
- Consulta dos registros criados nas telas correspondentes.
- Correção e rejeição de confirmação antiga.
- Duplo clique e retentativa sem duplicação.
- Falha de gravação sem mensagem falsa de sucesso.
- Recarga da página e retomada do histórico.
- Isolamento entre usuários.
- Interação por teclado e em tela pequena.

Use testes determinísticos para regras e persistência, além de verificação da jornada no navegador. Não dependa de chamadas pagas para executar os testes automatizados.

18. CRITÉRIO DE CONCLUSÃO

O trabalho estará concluído quando a ELEVA conseguir:

- Entender diferentes solicitações sem exigir um roteiro rígido.
- Fazer perguntas relevantes de forma organizada.
- Interpretar e confirmar materiais quando necessário.
- Estimar esforço com origem e incerteza explícitas.
- Manter a continuidade entre mensagens e cliques.
- Gerar propostas coerentes com os dados.
- Aplicar a proposta confirmada aos recursos reais do sistema.
- Exibir compromissos, tarefas, metas e sessões nos locais adequados.
- Permitir correção e retomada sem perda de dados ou duplicação.

Ao concluir, descreva o que foi implementado, quais verificações passaram e quais limitações reais permaneceram.