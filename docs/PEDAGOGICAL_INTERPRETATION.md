# Interpretação pedagógica de materiais

## Diagnóstico e implementação

| Camada | Implementação e limite |
| --- | --- |
| Extração | pypdf, decodificação de fontes e OCR local; detecta texto corrompido |
| Busca semântica | Embeddings multilíngues locais; recuperação seletiva não prova compreensão |
| Tópicos superficiais | Cabeçalhos e agrupamentos locais continuam identificados como candidatos |
| Conceitos explícitos | LLM gera nós estruturados, relacionados a passagens reais |
| Conhecimentos implícitos | Nó inferido, finalidade, métodos/habilidades e incerteza explícita |
| Pré-requisitos | Relações por nomes/aliases e fechamento local do grafo; lacunas permanecem incertas |
| Interpretação aprofundada | Questão, objetivo, conceitos, dificuldade provisória, fontes, lacunas e conexões entre materiais |
| Planejamento | Conceitos exigidos e pré-requisitos alimentam o motor existente; disponibilidade e confirmação continuam obrigatórias |

`apps/assistant/pedagogy.py` usa JSON Schema estrito. A LLM seleciona identificadores
de trechos; **o backend**, e não o modelo, recupera a citação literal e a página.
Isso evita transformar uma correção de fonte/fórmula feita pelo modelo em evidência
supostamente literal. Referências inexistentes são rejeitadas.

O grafo é um objeto JSON no cache privado de interpretação, sem nova infraestrutura
de banco de grafos. Cada conceito contém disciplina, descrição, subtópicos,
habilidades, métodos, dependências, questões, complexidade, origem e incerteza.
Os enunciados selecionados são fontes da inferência, não prova de que ela é correta.
Pré-requisitos apenas nomeados pelo modelo viram nós explicitamente incompletos e de
alta incerteza; sua descrição e complexidade não são apresentadas como calibradas.

## Reutilização e cobertura

`MaterialInterpretation` armazena resultados por documento. O fingerprint inclui hash
do PDF, texto extraído, estado, versão do mecanismo e modelo. Reuso entre conversas
só ocorre dentro da mesma conta. Trocar material, extração ou versão invalida o cache.
As seções concluídas são gravadas imediatamente; uma continuação não paga novamente
pelas seções anteriores. A exclusão da conversa apaga também suas interpretações.

Os conceitos são agrupados entre documentos por nomes canônicos/aliases, preservando
fontes e questões. Essa equivalência local ainda exige avaliação semântica independente.
Lacunas e fontes parciais são mantidas no resultado e na proposta.

A saída estruturada tem limite configurável próprio, pois mapas e questões exigem mais
espaço que uma resposta curta. Cotas, preço versionado, reservas e saldo global continuam
obrigatórios. O material é dividido em seções para evitar truncamento. Se o limite da
interação for atingido, a cobertura fica explícita e o progresso é preservado; outra
mensagem pode continuar a análise. O sistema não renova limites ou orçamento por conta própria.

## Planejamento e estimativas

Pedidos como “Tenho uma prova na quarta-feira. Organize meus estudos com esta lista”
resolvem o próximo dia indicado, extraem os conhecimentos e consultam a rotina existente.
Sem disponibilidade declarada, são solicitados os horários; os assuntos identificados
não precisam ser redigitados. O usuário pode revisar a data e todos os dados da prévia.

Pré-requisitos determinam a sequência; recorrência e dificuldade informam prioridades.
O conhecimento prévio já declarado é preservado. Métodos, fontes e incertezas acompanham
o plano. Estratégias científicas aprovadas e questionário existente continuam disponíveis.
Duração/esforço são estimativas experimentais, não calibração comprovada nem diagnóstico.
Frequência na lista não garante cobrança na prova. O agente não cria eventos sem confirmação.

## Validação

Os testes de software verificam isolamento, referências, cache, relações, integração com
planejamento e transporte. Respostas sintéticas de teste não comprovam qualidade real.
O corpus em `docs/experiments/materials.json` reúne três PDFs reais de disciplinas
acadêmicas; as referências de conceitos são preliminares, com revisão humana pendente.
`evaluate_materials` registra tempo, tokens, custo/reservas e correspondência por aliases.
Essas métricas são proxies e não substituem revisão independente, cega, por questão.

Fórmulas, diagramas e tabelas podem continuar ambíguos após OCR. Texto legível e uma
citação válida não garantem interpretação visual completa. Tais casos precisam de
revisão humana ou de suporte visual do provedor verificado antes de sua ativação.
