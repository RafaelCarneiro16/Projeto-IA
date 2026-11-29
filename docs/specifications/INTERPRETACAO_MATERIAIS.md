# Diretriz obrigatória — Interpretação inteligente de materiais acadêmicos

Uma das principais funcionalidades da ELEVA deverá ser a capacidade de compreender autonomamente os materiais acadêmicos enviados pelos usuários.

Não quero que o agente apenas extraia textos, identifique palavras-chave, recupere trechos ou apresente resumos dos documentos.

Quero que ele compreenda quais conhecimentos o estudante precisa adquirir para dominar os conteúdos apresentados e resolver os exercícios disponibilizados.

## 1. Diagnóstico da capacidade atual

Analise o código existente e identifique se o agente já possui capacidade efetiva de interpretação pedagógica de documentos.

Diferencie:

- Extração textual.
- Busca semântica.
- Identificação superficial de tópicos.
- Compreensão de conceitos explícitos.
- Inferência de conhecimentos implícitos.
- Identificação de pré-requisitos.
- Interpretação pedagógica aprofundada.

Não considere a funcionalidade concluída apenas porque o sistema consegue processar PDFs ou recuperar trechos relevantes.

Caso a implementação atual seja insuficiente, realize os aprimoramentos necessários.

## 2. Interpretação de listas de exercícios

Ao receber uma lista de exercícios, o agente deverá ser capaz de:

- Identificar individualmente as questões.
- Compreender o objetivo de cada exercício.
- Identificar a disciplina e a área de conhecimento.
- Identificar conceitos explícitos.
- Inferir conhecimentos implícitos necessários para resolver as questões.
- Identificar fórmulas, métodos, algoritmos e procedimentos relevantes.
- Identificar habilidades exigidas.
- Identificar possíveis pré-requisitos.
- Estimar a complexidade das questões.
- Identificar conteúdos recorrentes.
- Agrupar exercícios que exigem conhecimentos semelhantes.
- Identificar os conteúdos que o estudante precisa dominar.

Não dependa exclusivamente da presença literal de palavras-chave.

Por exemplo, uma questão que solicita o cálculo da distância mínima entre dois vértices pode exigir conhecimentos sobre grafos e algoritmos de caminhos mínimos, mesmo que esses termos não estejam presentes explicitamente no enunciado.

Diferencie conteúdos efetivamente exigidos pelas questões de conteúdos apenas relacionados ou complementares.

## 3. Interpretação de slides e materiais teóricos

Ao receber slides, apostilas ou outros materiais acadêmicos, o agente deverá:

- Identificar os assuntos principais.
- Identificar conceitos secundários.
- Compreender a hierarquia dos conteúdos.
- Identificar definições importantes.
- Identificar métodos e procedimentos.
- Identificar exemplos relevantes.
- Diferenciar conteúdo acadêmico de elementos decorativos.
- Identificar redundâncias.
- Identificar relações entre conceitos.
- Identificar pré-requisitos.
- Reconhecer níveis de complexidade.
- Agrupar conteúdos semelhantes entre documentos distintos.

Quando necessário, utilize recursos de interpretação visual para compreender fórmulas, diagramas, tabelas e representações gráficas, respeitando as capacidades do modelo e os limites financeiros estabelecidos.

## 4. Processamento de múltiplos documentos

O agente deverá compreender conjuntamente os materiais enviados pelo estudante.

Por exemplo, caso o estudante envie cinco apresentações de slides e três listas de exercícios, o sistema deverá conseguir relacionar os conhecimentos apresentados nos slides com os conhecimentos exigidos pelas questões.

Deverá identificar:

- Quais slides abordam os conteúdos necessários para cada exercício.
- Quais conteúdos aparecem em múltiplos documentos.
- Quais assuntos possuem maior recorrência.
- Quais exercícios podem ser utilizados para praticar determinados conceitos.
- Quais conhecimentos necessários não estão suficientemente explicados nos materiais disponíveis.

Não trate cada documento como uma unidade completamente isolada.

## 5. Representação estruturada do conhecimento

Transforme a interpretação dos documentos em conhecimento estruturado e reutilizável.

Para cada conceito identificado, registre, quando aplicável:

- Nome do conceito.
- Disciplina.
- Descrição.
- Subtópicos.
- Conhecimentos necessários.
- Pré-requisitos.
- Documentos relacionados.
- Páginas de origem.
- Questões relacionadas.
- Complexidade estimada.
- Evidências documentais.
- Natureza explícita ou inferida.
- Grau de incerteza da interpretação.

Utilize uma representação adequada para alimentar o motor de planejamento existente.

Avalie a utilização de grafos de conhecimento para representar relações entre conteúdos, sem introduzir complexidade arquitetural desnecessária.

## 6. Arquitetura híbrida

Preserve a arquitetura híbrida da ELEVA.

Utilize processamento local para extração, segmentação, agrupamento, indexação, recuperação semântica, deduplicação e cálculos determinísticos.

Utilize a LLM quando necessário para interpretação contextual, identificação de conhecimentos implícitos, compreensão de exercícios e análise conceitual aprofundada.

Não limite artificialmente o uso da LLM quando isso comprometer a compreensão do material.

Entretanto, evite enviar documentos completos repetidamente.

Armazene e reutilize as interpretações estruturadas, respeitando a privacidade dos usuários e invalidando o cache quando os documentos ou mecanismos de interpretação forem alterados.

## 7. Integração com o planejamento inteligente

A interpretação pedagógica deverá alimentar diretamente o motor de planejamento da ELEVA.

Considere:

- Conteúdos identificados.
- Relevância para o objetivo.
- Frequência nos exercícios.
- Complexidade.
- Pré-requisitos.
- Conhecimento prévio do estudante.
- Disponibilidade.
- Prazo.
- Evidências científicas aprovadas.
- Estratégias de aprendizagem.

O agente deverá decidir o que estudar, em qual sequência, durante quanto tempo e utilizando quais estratégias.

Não confunda frequência de um conteúdo com garantia de que ele será cobrado em uma avaliação.

Não obrigue o estudante a informar manualmente os assuntos quando eles puderem ser identificados nos documentos.

Solicite esclarecimentos apenas quando houver ambiguidades importantes ou informações indispensáveis ausentes.

## 8. Generalização

A funcionalidade não deverá depender exclusivamente de conteúdos de computação.

Prepare o agente para interpretar materiais de diferentes áreas, incluindo:

- Matemática.
- Física.
- Química.
- Biologia.
- História.
- Geografia.
- Português.
- Programação.
- Inteligência Artificial.
- Engenharia.
- Administração.
- Conteúdos de concursos, ENEM e vestibulares.

Evite listas fixas de palavras-chave específicas de uma única disciplina.

Reconheça limitações quando o agente não possuir informações suficientes para interpretar determinado conteúdo.

## 9. Validação obrigatória

Realize experimentos utilizando materiais acadêmicos reais de diferentes disciplinas.

Para cada documento, prepare uma referência de avaliação contendo os conceitos e conhecimentos esperados, preferencialmente revisada por um avaliador humano.

Avalie:

- Precisão dos conceitos identificados.
- Cobertura dos conteúdos necessários.
- Identificação de conhecimentos implícitos.
- Identificação de pré-requisitos.
- Correção das relações entre conceitos.
- Quantidade de conteúdos incorretamente identificados.
- Qualidade do planejamento resultante.
- Tempo de processamento.
- Consumo de tokens.
- Custo financeiro.

Compare, quando possível:

1. Extração textual e busca semântica isoladas.
2. Interpretação direta por uma LLM.
3. Arquitetura híbrida da ELEVA.

Não utilize resultados simulados como comprovação de qualidade.

Preserve a segurança, os limites financeiros e a necessidade de autorização para novos testes pagos.

## 10. Resultado esperado

Considere a seguinte situação:

O estudante envia uma lista de exercícios e informa:

"Tenho uma prova na quarta-feira e será cobrado todo o conteúdo necessário para resolver esta lista. Organize meus estudos."

A ELEVA deverá compreender autonomamente o material, identificar os conhecimentos necessários, estabelecer relações entre os conteúdos, consultar o contexto do estudante e gerar um planejamento personalizado.

Não deverá simplesmente devolver trechos recuperados do documento ou solicitar que o usuário identifique manualmente os assuntos presentes na lista.

Essa capacidade deverá ser considerada uma funcionalidade central da ELEVA.

Verifique o estado atual da implementação, desenvolva os aprimoramentos necessários e valide o resultado antes de considerar essa etapa concluída.

Preserve todas as funcionalidades, a arquitetura híbrida, a interface atual e o controle financeiro existente.