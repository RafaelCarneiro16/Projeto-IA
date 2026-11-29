19. SIMULAÇÃO E CORREÇÃO CONTÍNUA DAS INTERAÇÕES

Não considere a implementação concluída apenas porque os componentes foram criados ou os testes existentes passaram.

Execute diversas jornadas simuladas no sistema, avalie a fluidez e a funcionalidade de cada etapa e corrija os problemas encontrados durante esse processo.

Não entregue apenas um relatório apontando falhas que você consegue corrigir dentro do escopo autorizado.

CICLO OBRIGATÓRIO

Para cada jornada:

1. Defina o objetivo do usuário e o resultado esperado.
2. Execute a interação pelos caminhos reais da aplicação.
3. Observe cada resposta, cartão, pergunta e transição.
4. Identifique problemas de entendimento, continuidade, apresentação ou execução.
5. Investigue e corrija a causa.
6. Repita a jornada desde o ponto necessário.
7. Verifique se a correção não prejudicou os demais fluxos relacionados.
8. Registre o resultado observado.

Use dados e contas de teste. Não altere dados pessoais reais nem faça chamadas pagas sem autorização.

DIVERSIDADE DAS SIMULAÇÕES

Não se limite aos exemplos fornecidos. Construa jornadas variadas a partir das capacidades reais da ELEVA.

Inclua pelo menos:

- Usuário novo, com perfil incompleto.
- Usuário com rotina e disponibilidade já cadastradas.
- Cadastro de rotina a partir de um texto longo.
- Cadastro de rotina por várias mensagens curtas.
- Preparação para prova com e sem arquivos.
- Organização de trabalho ou entrega acadêmica.
- Pedido de explicação que não exige planejamento.
- Criação de compromisso pontual e recorrente.
- Objetivo que gera tarefas, metas diárias e sessões de estudo relacionadas.
- Alteração de um plano já salvo.
- Replanejamento após atividade não realizada.
- Tempo disponível insuficiente.
- Materiais incompletos, contraditórios ou parcialmente legíveis.
- Usuário que não sabe responder uma pergunta.
- Usuário que dispensa uma informação opcional.
- Usuário que corrige uma resposta anterior.
- Usuário que responde várias perguntas antecipadamente.
- Usuário que interrompe com uma dúvida e depois retoma.
- Usuário que muda ou cancela o objetivo.
- Recarga da página durante a coleta ou confirmação.
- Falha de salvamento e nova tentativa.
- Confirmação repetida ou de proposta desatualizada.

Varie a forma de escrever: mensagens informais, erros de digitação, respostas parciais e referências como “nesse dia”, “a segunda opção” e “mude só esse horário”.

Não construa apenas jornadas ideais em que o usuário segue exatamente o roteiro previsto.

AVALIAÇÃO DA FLUIDEZ

Em cada etapa, verifique:

- Está claro o que a ELEVA entendeu?
- Está claro o que o usuário precisa responder ou fazer?
- A pergunta é necessária neste momento?
- Essa informação já está disponível?
- Existem assuntos ou decisões demais na mesma resposta?
- O formato escolhido facilita responder?
- O usuário consegue responder pelo chat e pelos controles disponíveis?
- A resposta aproveitou tudo o que foi informado?
- O agente avançou quando já tinha dados suficientes?
- Uma informação opcional está bloqueando a tarefa?
- Uma correção preservou os dados que continuam válidos?
- O agente retomou a tarefa após uma interrupção?
- O sistema distingue o que foi entendido, proposto e salvo?

Considere falhas de fluidez, entre outras:

- Pedir novamente um dado conhecido.
- Responder apenas “Entendido” quando já pode apresentar a proposta.
- Exibir aviso de perfil sem necessidade para a ação atual.
- Apresentar vários grupos concorrentes de botões.
- Fazer perguntas desconectadas na mesma etapa.
- Obrigar o usuário a navegar para continuar algo que pode responder no chat.
- Deixar a conversa sem um próximo passo útil.
- Recomeçar a coleta após uma correção ou recarga.
- Repetir uma pergunta sem ajudar quando o usuário diz “não sei”.
- Continuar perguntando depois de o objetivo estar resolvido.

Corrija a regra ou transição que causa o problema. Não resolva apenas substituindo uma frase específica.

AVALIAÇÃO DA FUNCIONALIDADE

Não avalie apenas a aparência da conversa.

Ao confirmar uma proposta, execute a ação pela interface e verifique o resultado persistido:

- Compromissos aparecem na agenda com datas e horários corretos.
- Rotinas possuem recorrências e exceções corretas.
- Tarefas possuem os prazos correspondentes.
- Metas diárias aparecem nos dias corretos.
- Sessões de estudo estão vinculadas ao objetivo e aos conteúdos adequados.
- Entidades relacionadas representam o mesmo plano sem duplicar obrigações.
- Recarregar a página mantém os registros.
- Repetir a confirmação não duplica dados.
- Cancelar não aplica a proposta.
- Corrigir invalida versões anteriores.
- Uma falha não é apresentada como sucesso.

Uma mensagem “Adicionado à agenda” não é evidência suficiente. Verifique a resposta da operação, os registros e sua apresentação nas telas correspondentes.

MÉTODO DE VERIFICAÇÃO

Combine:

- Testes determinísticos para regras, transições, contratos e persistência.
- Simulações controladas de interpretação para cobrir variações.
- Jornadas no navegador para validar cartões, botões, mensagens e navegação.

Diferencie o que foi comprovado com interpretação simulada do que foi observado com o provedor real. Não use respostas previamente programadas como prova de qualidade da compreensão do modelo.

Não faça um teste passar removendo validações necessárias ou ajustando a expectativa para aceitar o comportamento defeituoso.

CRITÉRIO PARA ENCERRAR

Continue o ciclo de simular, corrigir e verificar até que as jornadas prioritárias possam ser concluídas sem falhas conhecidas de continuidade, confirmação ou persistência.

Não repita testes sem motivo: depois de uma correção, execute a jornada afetada e as regressões pertinentes.

Se houver um impedimento externo, informe exatamente o que não pôde ser verificado e preserve o trabalho realizado. Não declare como validado o que não foi executado.

RELATÓRIO FINAL

Apresente de forma objetiva:

- Jornadas efetivamente executadas.
- Problemas encontrados.
- Correções realizadas.
- Resultados das novas execuções.
- Evidências de gravação e visualização.
- Limitações ou verificações pendentes.

Destaque qualquer problema conhecido que permaneça. A conclusão deve refletir o comportamento observado no sistema.