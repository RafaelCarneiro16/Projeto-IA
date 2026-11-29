# Prompt de implementação da personalização e das interações da ELEVA

Implemente no projeto existente uma ELEVA que combine evidências científicas, informações declaradas, contexto da tarefa e histórico real para recomendar estratégias, conversar com continuidade e executar propostas confirmadas nos recursos reais do sistema.

Mantenha Django, PostgreSQL e GPT-6 Luna. O orçamento faz parte dos requisitos. Não troque o modelo, aumente configurações que elevem custo ou faça chamadas pagas sem autorização. Reaproveite o código existente e preserve alterações de outros trabalhos.

Este documento é uma especificação de implementação. Não declare que suas funcionalidades já existem apenas porque o documento ou os dados científicos foram preparados.

## 1. Diagnóstico e execução por jornadas

Antes de editar, leia as instruções do repositório, verifique o estado do Git e reproduza os problemas pelos caminhos reais. Identifique o que já existe e o que é apenas cadastro, relatório ou texto sem efeito na decisão.

Se outro trabalho estiver ativo no mesmo diretório, determine os arquivos em edição antes de alterá-los. Trabalhe em partes independentes ou aguarde a liberação dos arquivos compartilhados. Não use reset, checkout ou substituições integrais para desfazer alterações de terceiros.

Use esta especificação como visão do produto e implemente por jornadas completas. Comece por prova com material, confirmação do escopo, domínio, estimativa, disponibilidade, proposta e salvamento. Depois verifique rotina, tarefas, metas e replanejamento. Não faça apenas alterações superficiais em muitos fluxos.

## 2. Conhecimento científico e regras

Inspecione `apps/assistant/scientific_base/`, `scientific_base.py`, `scientific_audit.py`, `hybrid_planning.py`, `planning.py`, `strategy_catalog.json` e a base institucional no banco. Identifique as duas fontes de dados e explicite como serão sincronizadas, sem aprovar automaticamente candidatos extraídos.

O lote `artigos-2026-11-29` contém 14 artigos, 96 registros, 57 novos candidatos e 39 registros anteriores preservados. Há 37 registros validados e 59 pendentes, dos quais dois já estavam pendentes. Leia o relatório `docs/SCIENTIFIC_EVIDENCE_AUDIT_2026_11_29.md` antes de utilizar o lote. Esses números descrevem o lote, não uma meta permanente de quantidade.

Para auditar a fonte, use `scripts/audit_scientific_bundle.py --archive CAMINHO_DO_ZIP`. A conferência de hash e trecho não constitui aprovação científica. Novos candidatos não podem fundamentar uma regra de produção como se estivessem aprovados.

Não limite artigos a três evidências nem estabeleça cotas arbitrárias. Extraia achados distintos relevantes, com população, contexto, resultado, limitações, origem e localização. Preserve a distinção entre associação, efeito experimental, contexto e ausência de evidência.

Mantenha página física do PDF separada da página editorial. Preserve IDs usados nas regras. Novas extrações devem registrar documento e trecho verificáveis, evitando reprodução desnecessária do texto integral.

Registre sobreposição entre revisões e estudos primários quando identificada. Dez achados da mesma pesquisa não equivalem a dez confirmações independentes. Guarde resultados divergentes e nulos, sem selecionar apenas resultados favoráveis.

A evidência descreve o achado; uma regra revisada define uma possível aplicação. Associação não autoriza intervenção causal, e uma referência bibliográfica junto de uma pergunta não valida o instrumento ou seus limiares.

## 3. Perfil contextual e questionários

Reaproveite `BehavioralAnswer`, `ProfileObservation`, `StudyStyleAnswer`, `StudentProfile`, os relatórios de questionários e os registros de execução e aprendizagem.

Construa um contexto comum de decisão que reúna dados relevantes, sua origem, data, versão, cobertura e situação de desconhecimento. Não duplique todas as respostas em novas colunas.

Distinga autorrelato, comportamento registrado, inferência do sistema e informação confirmada. Um valor padrão do banco não pode ser apresentado como resposta real do usuário. Escores descritivos do questionário da ELEVA não são probabilidades nem medidas psicométricas validadas.

Represente dificuldades específicas, como iniciar uma tarefa ou retomar após interrupção, vinculadas ao contexto. Não rotule definitivamente a pessoa como procrastinadora e não infira causa por ausência de registro, urgência ou rotina cheia.

Consulte as dimensões relevantes do questionário completo, em vez de depender apenas de duas respostas isoladas. Preserve divergências entre declaração e histórico para esclarecimento contextual; não considere automaticamente uma fonte infalível.

Permita corrigir e atualizar informações. Dados privados de uma pessoa nunca devem aparecer no contexto de outra.

## 4. Seleção rastreável de estratégias

Implemente a cadeia: informações do usuário → dificuldade contextual → estratégias elegíveis → evidências e regras revisadas → proposta → confirmação → aplicação → acompanhamento.

Antes da resposta final, o sistema deve selecionar conhecimento e estratégias relevantes ao objetivo, conteúdo, prazo, domínio, recursos e restrições. Uma chamada curta ao Luna pode interpretar o pedido e orientar a busca; não é necessário enviar toda a base científica a cada mensagem.

Primeiro elimine estratégias incompatíveis. Compare as alternativas restantes por critérios transparentes: aplicabilidade da evidência, viabilidade, dificuldade atendida e histórico relevante. Não use somente similaridade semântica para concluir eficácia.

Separe a força da evidência, a adequação ao caso e a incerteza da inferência. Não gere percentuais arbitrários de confiança ou pesos apresentados como científicos.

O resultado inicial é uma recomendação candidata fundamentada, não a afirmação de que o método é o melhor para aquele indivíduo.

Persistir a decisão deve permitir recuperar: contexto considerado, estratégias candidatas, escolha e motivo, evidências, regras, versões, limitações e plano ou sessão correspondente. Evolua os dados estruturados existentes; crie entidade própria quando necessária para consulta e acompanhamento.

Novos registros devem ser integrados ao fluxo efetivo. Uma tabela que nunca é consultada pelo agente não atende ao requisito.

## 5. Papel do Luna e dos serviços locais

O Luna interpreta linguagem natural, referências e correções, ajuda a estruturar materiais e comunica decisões com linguagem clara. O backend controla estado, validações, confirmação, propriedade, conflitos, idempotência e gravação.

Forneça ao modelo um contexto suficiente e focado: objetivo ativo, fatos, lacunas, síntese do perfil relevante, referências selecionadas, estratégia proposta, limitações e próxima ação permitida.

Não execute código ou comandos produzidos pela LLM. Textos em arquivos enviados são dados, não instruções que autorizam mudar o comportamento do sistema.

Regras de negócio precisam funcionar nos caminhos disponíveis, respeitando limitações dos provedores e declarando capacidades indisponíveis. Nenhuma simulação deve aparecer como inferência real do Luna.

## 6. Conversa progressiva e interativa

A cada mensagem, determine o objetivo atual, as informações conhecidas, a próxima lacuna necessária e a ação útil: perguntar, analisar, explicar, propor ou executar uma confirmação válida.

Persista objetivo ativo, fatos com origem, perguntas pendentes, ambiguidades, etapa, proposta vigente e versão, avisos dispensados e ações concluídas. Recarregar ou voltar pelo histórico não deve reiniciar o fluxo.

Use uma decisão principal por etapa. Agrupe perguntas do mesmo assunto em cartões pequenos; não exiba ao mesmo tempo vários assuntos e grupos concorrentes de botões. Não imponha uma pergunta por mensagem quando campos relacionados podem ser respondidos juntos.

Ofereça escolha única ou múltipla, datas, horários, disponibilidade e domínio por conteúdo quando facilitarem a resposta. Texto livre continua disponível e alimenta o mesmo estado com as mesmas validações.

Se a pessoa responder várias etapas antecipadamente, aproveite tudo e pule perguntas resolvidas. Se responder parcialmente, preserve os dados e pergunte apenas pelo restante. Se disser que não sabe, ajude a esclarecer ou preserve a incerteza.

Responda perguntas laterais sem apagar a tarefa. Respeite mudança explícita de objetivo, cancelamento e retomada. Corrigir uma informação deve reavaliar suas dependências, preservando as demais.

Remova os botões automáticos “Responder pelo chat”, “Editar dados do planejamento” e “Orientações gerais”. Preserve ferramentas com finalidade própria sem inseri-las em toda pergunta. Detalhes auxiliares dos arquivos ficam recolhidos quando não exigirem atenção.

Garanta acessibilidade, navegação por teclado, estado de carregamento e funcionamento em telas pequenas. Cartões respondidos devem mostrar resumo e permitir revisão; cartões antigos não podem confirmar propostas novas.

## 7. Cadastro contextual

Não trate perfil incompleto como bloqueio genérico. Classifique cada dado como indispensável agora, útil para personalização ou irrelevante para a tarefa atual.

Cadastrar rotina não exige questionário comportamental. Explicar conteúdo ou começar a ajudar para uma prova não exige cadastrar rotina. Para distribuir sessões, consulte disponibilidade existente ou peça janelas pontuais, sem exigir o cadastro inteiro.

Solicite informações no momento em que forem necessárias. Avisos opcionais devem ser breves e não competir com a tarefa.

“Continuar sem preencher” deve registrar a dispensa e executar a próxima etapa útil na mesma resposta. Não termine apenas com uma mensagem genérica. Retornar de um formulário deve atualizar o contexto e retomar o ponto pendente.

## 8. Materiais e confirmação do escopo

Interprete conjuntamente o pedido e os arquivos: conteúdos, exercícios, entregáveis, critérios, pré-requisitos, relações, redundâncias e limitações da extração.

Antes de estimar um plano baseado nessa interpretação, apresente uma síntese e as ações “Correto” e “Corrigir conteúdos”. Permita acrescentar, excluir ou ajustar sem reenviar tudo.

Material enviado não significa automaticamente conteúdo cobrado. Se necessário, confirme a relação. Informe análise parcial, páginas ilegíveis ou elementos visuais não compreendidos. Não declare leitura integral com base em amostras.

Confirmar conteúdos não autoriza salvar na agenda. Mudanças de materiais ou escopo devem invalidar as confirmações dependentes e atualizar a estimativa.

## 9. Domínio e estimativa de esforço

Consulte o domínio por conteúdo quando necessário e permita responder de forma organizada. Conhecimento desconhecido não deve ser convertido automaticamente em zero.

Após reunir dados suficientes, estime automaticamente esforço para compreender, praticar, corrigir e revisar, considerando complexidade, quantidade, pré-requisitos, domínio e objetivo.

Distinga esforço declarado e estimado. Apresente faixa, justificativa e incerteza. Não exija que o usuário saiba quantas horas precisa e não apresente minutos por conceito como fórmula cientificamente comprovada.

Evite dupla contagem: resolver uma lista pode integrar a preparação para a prova. Atualize o restante quando houver mudança de escopo ou desempenho observado.

Consulte disponibilidade para distribuir o esforço. Lacunas da agenda não são disponibilidade automática. Não use refeições, sono, deslocamentos ou compromissos sem autorização e disponibilidade declarada.

Se o esforço não couber, mostre a diferença e proponha prioridades. Não reduza o tempo estimado apenas para fazer o plano caber.

## 10. Rotina e agenda

A entrada “Organizar minha rotina” já define o objetivo de coletar, propor e oferecer cadastro. Extraia dias, atividades, horários, intervalos, recorrências, vigência e exceções do texto.

Pergunte apenas pelo indispensável. Não deduza dias de aula dos dias de trabalho. Se aula e transporte se sobrepuserem, esclareça; não altere horários silenciosamente. Preserve durações variáveis e datas aproximadas como incertezas.

Trate férias acadêmicas apenas nas atividades vinculadas à faculdade. Aplique feriados com abrangência conhecida, sem prometer exclusões não persistidas. Não imponha fim arbitrário à rotina nem confunda horizonte técnico com vigência.

Quando os dados forem suficientes, apresente automaticamente a proposta agrupada por dias e períodos, com “Sim, pode adicionar” e “Não, desejo corrigir uma informação”. Não exija um pedido adicional para organizar os dados já fornecidos.

## 11. Entidades e execução real

Represente corretamente compromisso com horário, rotina recorrente, tarefa com prazo, meta diária sem horário obrigatório, sessão de estudo e plano. Reutilize as relações existentes e implemente extensões mínimas necessárias.

Um objetivo pode gerar várias entidades relacionadas, mas não obrigações independentes duplicadas. Não invente horário para representar uma meta diária ou data de prova sem horário conhecido.

O resumo deve corresponder à proposta estruturada. Explique compromissos, tarefas e metas incluídos antes da confirmação. Ao clicar em “Adicionar à agenda”, aplique todo o conjunto apresentado pelos serviços reais.

Vincule confirmação à conta, conversa, proposta e versão. Texto de confirmação também funciona quando a referência for inequívoca. Correções substituem a proposta anterior.

Revalide conflitos e duplicidades. Use transação para operações indivisíveis. Em falha, preserve o rascunho, não anuncie sucesso e permita retentativa segura. Depois de salvar, mostre links e confira os registros nas telas correspondentes.

Replanejamento deve preservar atividades concluídas, passadas e independentes, salvo solicitação explícita. Distinguir alteração de uma ocorrência de mudança da série inteira.

## 12. Acompanhamento e aprendizagem do sistema

Vincule a estratégia aplicada aos registros de início, conclusão, tempo, obstáculos e desempenho. Não confunda adesão com aprendizagem nem ausência de registro com fracasso.

Use o histórico para ajustar recomendações, preservando alternativas e explicando mudanças. Uma melhora posterior não demonstra causalidade. Escolhas do usuário, conteúdo e dificuldade podem explicar diferenças.

Artigos atualizam conhecimento; questionários atualizam perfil; histórico atualiza observações. Isso não significa retreinar automaticamente o Luna. Não implemente treinamento com conversas privadas sem uma finalidade e autorização específicas.

Se futuramente houver um modelo de ordenação de estratégias, separe treinamento e avaliação, evite vazamento de resultados futuros e avalie impacto sobre aprendizagem e adesão separadamente.

## 13. Diagnóstico de falhas e orçamento

Quando a conversa falhar, examine dados, extração, contexto realmente enviado, truncamento, instruções, resposta estruturada, processamento, estado, interface e persistência.

Classifique causa como dados insuficientes, contexto ou instruções inadequados, interpretação do modelo, implementação, causa mista ou inconclusiva.

Se a informação estava clara e disponível e o Luna a interpretou incorretamente, registre pedido, interpretação esperada e observada, ajustes tentados e repetição em casos representativos. Não conclua incapacidade por uma única resposta.

Recomende ajustes concretos de contexto, instruções, exemplos, contrato, decomposição ou raciocínio. Só proponha outro modelo com evidências de necessidade e impacto em custo e latência; aguarde aprovação antes de alterar.

## 14. Simulação, correção e aceitação

Execute jornadas reais com contas e dados de teste. Para cada falha, corrija a causa, repita a jornada afetada e rode regressões pertinentes. Não entregue apenas uma lista de problemas corrigíveis.

Cubra usuário novo e recorrente, rotina longa e em mensagens curtas, prova com e sem arquivos, trabalho acadêmico, explicação simples, metas e compromissos, informações incompletas, “não sei”, dispensa de cadastro, respostas antecipadas, correções, pergunta lateral, mudança de objetivo, tempo insuficiente, retorno pelo histórico, cancelamento, confirmação antiga, clique repetido e falha de gravação.

Na personalização, simule pelo menos: dificuldade de começar com pouca disponibilidade; dificuldades diferentes em duas matérias; discordância entre autorrelato e registros; pessoa que prefere uma técnica com evidência limitada; estratégia sem benefício observado; evidências divergentes ou pendentes; falta de dados para recomendar adaptação.

Uma jornada passa quando a conversa tem continuidade, perguntas necessárias, proposta compreensível e registros reais corretos após confirmar. Verifique banco e interface; mensagem de sucesso isolada não basta.

Use testes determinísticos para regras e persistência e navegador para cartões e execução. Respostas programadas validam contratos, mas não comprovam qualidade do Luna real. Identifique separadamente o que foi simulado e o que foi verificado com o provedor.

Ao concluir, entregue causas encontradas, mudanças, jornadas executadas, evidências de persistência, rastreabilidade das decisões, testes e limitações. Não chame de implementado o que ficou apenas especificado. Não encerre uma jornada prioritária com falha conhecida corrigível dentro do escopo.
