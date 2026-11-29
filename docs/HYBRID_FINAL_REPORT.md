# ELEVA — entrega local das etapas 1 e 2

Execução de 28–29/11/2026, horário de Brasília. Autorização:
[escopo original](specifications/INTELIGENCIA_HIBRIDA.md) e
[continuidade noturna](specifications/AUTORIZACAO_NOTURNA.md).
Este relatório consolida o estado atual; relatórios anteriores preservam seus marcos históricos.
**Encerramento técnico: 29/11/2026, 01h54 BRT, com as duas etapas entregues para revisão.**

## Resultado e acesso

Aplicação local em **http://127.0.0.1:8000/**; assistente em `/assistente/`.
Servidor e worker usam o mesmo PostgreSQL. Migrações aditivas aplicadas;
alterações anteriores do workspace preservadas. Sem commit, push ou deploy.
Contas dos experimentos estão inativas e sem senha utilizável; sessões temporárias
dos ensaios reais foram encerradas.

## Inteligência híbrida

A LLM interpreta intenções, fatos incrementais, conteúdos e requisitos dos documentos.
Os motores próprios selecionam estratégias, estimam esforço e distribuem sessões
segundo disponibilidade declarada, dependências, prazos e limites. O backend executa
somente propostas confirmadas e revalida usuário, versão, alvos e conflitos.

- Contexto pessoal consultado novamente no banco, com origem dos dados, limites de
  tamanho e recuperação por finalidade. Histórico resumido preserva correções;
  informações ausentes não viram declarações do usuário.
- Planejamento para provas, projetos e acompanhamento semestral; cenários urgentes
  expõem déficit e prioridades. Conhecimento prévio desconhecido aparece como tal;
  esforço estimado é uma faixa inicial, sem promessa de domínio.
- Interpretação real de PDFs de cálculo, física e economia, com conceitos,
  pré-requisitos, fontes e continuação com cache. Concluir texto não garante leitura
  visual integral de fórmulas e figuras.
- Criação, edição, exclusão, exceções de rotina e mudança pontual de uma sessão.
  Alterar uma sessão preserva as demais e mantém o vínculo com seu progresso.
- Confirmação por controles ou linguagem natural. A interface vincula mensagens à
  proposta e versão exibidas; não depende da LLM copiar corretamente um UUID.
  Uma referência antiga não confirma uma proposta nova.
- Cancelamento, recuperação por heartbeat, publicação única de resultado e tratamento
  de falhas sem retentativa paga automática. Saudação inicial simples é imediata.
- Referências científicas e explicações de estimativa ficam disponíveis em seções
  expansíveis, mantendo o resumo e os controles de decisão acessíveis.

Evidências e comparação exploratória: [relatório da Etapa 1](HYBRID_STAGE1_REPORT.md).

## Agenda, aprendizagem e acompanhamento

- Minha Agenda reúne Meu dia, semana, mês, compromissos e rotina. A navegação
  contextual mostra prazos próximos; a página usa a largura disponível. O resumo
  diário mostra carga planejada concluída/restante, separada de tempo realizado.
- Disponibilidade e restrições ficam na rotina da agenda. O editor é recolhível;
  cada janela pode ser expandida. A visão semanal distingue vigência e exceções.
  Configurar pelo assistente abre a conversa principal com contexto de rotina.
  Rotas antigas redirecionam para os destinos atuais; salvar rotina não obriga
  preencher questionário.
- Questionários concluídos abrem resultados diretamente, com opção de editar e
  histórico das respostas anteriores. Contas continuam utilizáveis sem questionários.
- Após aulas, registro opcional de presença, concentração/compreensão/importância
  percebidas, conteúdo, dificuldades e interesse em revisar. São relatos, não notas
  nem diagnóstico. Séries alteradas preservam ocorrências com observações.
- Revisões começam como propostas. Confirmação escolhe e revalida um horário dentro
  da disponibilidade, capacidade diária, compromissos e avaliação próxima. Após a
  tentativa, recuperação, explicação, aplicação e acertos informados orientam a
  próxima proposta; não há criação automática de eventos.
- Meu Semestre apresenta o acompanhamento semanal com prazos, dificuldades relatadas,
  revisões pendentes, atividades com resultado registrado e capacidade livre declarada.
  Ausência de disponibilidade permanece informação desconhecida.
- Projetos e planos compartilham tarefas, entregas, dependências, progresso,
  dificuldades e pedidos de replanejamento com a agenda. Tarefas atrasadas não são
  transferidas em massa para o dia seguinte.
- Uma demanda representa um objetivo, mesmo com várias sessões ou replanejamentos.
  Avaliação existente e seu plano compartilham a demanda. Cadastro, conhecimento
  declarado, prazo e início efetivamente acionado são datas diferentes.
- Minha evolução reúne demandas emergenciais, antecedência de início, adiamentos,
  resultados registrados, consistência, revisões e comparação de tempos do mesmo
  conjunto de atividades. Cada indicador mostra suas observações e limites.
- Recomendações preventivas usam prazos e registros reais, com linguagem construtiva
  e sem notificações em massa. O assistente recebe esses indicadores com suas
  observações, separados dos questionários. Uma comparação entre duas semanas só
  aparece com pelo menos três resultados informados em cada; ausências não viram
  fracassos. Nenhuma sugestão cria atividades sem confirmação.
- Extrator interno para pesquisa exige conta ativa e consentimento atualizado,
  separa features/outcomes e preserva ausências. Não exporta dados nem treina modelos.

Critérios dos indicadores, política de revisão e requisitos de pesquisa:
[acompanhamento e observações](LEARNING_OBSERVATIONS.md).

## Validação

Suíte final: **341 testes em 296,533 s, OK, com dois opcionais ignorados** — 339
executados, incluindo os cinco fluxos completos no Chrome. Em seguida, **70 testes
direcionados em 10,119 s, OK**, validaram o último ajuste de contagem das atividades
parcialmente concluídas e a preservação da orientação junto às perguntas.
Também aprovados: **15 testes JavaScript**, compilação de CSS/vendor, sintaxe dos
scripts, `manage.py check`, migrações aplicadas, ausência de alterações de modelo
sem migração e `git diff --check`, respeitando os términos CRLF do Windows.

Os dois opcionais ignorados são o benchmark explícito de 700 páginas e o fluxo
independente de temas globais. Os três temas foram testados nos fluxos desta entrega.
Evidências: [validação final](experiments/hybrid-final-validation.json).

O Chrome cobre os três temas,
larguras 1440/1024/768/390/320 e seis fatores de zoom emulados por viewport/DPR.
Isso verifica dimensões de layout; não é operação manual do zoom nativo do navegador.
Capturas do chat, agenda, aulas, revisões, evolução e semestre foram inspecionadas.

Fluxo com API real: envio HTTP → fila persistente → worker → interpretação semântica
→ motor local → proposta → confirmação natural → seis eventos. Na execução final:
229/108 ms para recebimento HTTP, 4009 ms até a proposta e 8518 ms para o fluxo total.
São medições de uma execução; não há streaming nem medição de primeiro token.

Outro ensaio real verificou no banco uma exceção só na terça-feira do trabalho e
remoção permanente apenas da sexta-feira das aulas. Um pedido sem novo horário
gerou esclarecimento. Cinco de seis repetições adicionais preservaram Limites e
Derivadas e perguntaram só pela disponibilidade ausente. Uma retornou formato
inválido, sem escrita na agenda; a causa remota não foi reproduzida nas três
execuções diagnósticas posteriores. Não houve repetição automática.

No ensaio preventivo, a LLM recebeu três registros históricos explicitamente
sintéticos, recuperou a antecedência média de um dia, destacou a amostra pequena
e recomendou preparação distribuída sem atribuir causas. Aproveitou os horários
cadastrados e perguntou pelos conteúdos da prova que ainda faltavam. Isso valida
a integração dos dados; não é evidência longitudinal de mudança comportamental.

Regressões encontradas também foram preservadas: cópia incorreta de identificador
na confirmação, pergunta redundante, consulta SQL a propriedade calculada e uma rota
antiga de rotina com redirecionamento extra. Correções e testes constam do workspace.

## Recursos e custos

Às **01h47 de 29/11/2026**, o ledger acumulava **US$ 0,03740350** em 93 chamadas,
225615 tokens de entrada e 29684 de saída. Sem uso ou reserva desconhecidos.
Modelo: `gpt-6-luna`; versão de preços cadastrada `2026-11-26-standard-usd-v2`.
Saldo da autorização: US$ 0,46259650 de um teto total de US$ 0,50.
Valores são estimativas do ledger, não reconciliação de fatura do fornecedor.

O orçamento é acumulado entre etapas e contas sintéticas, sob lock da política;
os controles de saldo e limites existentes continuam ativos. Não houve compra,
recarga ou aumento de limites. Nenhuma redefinição Codex utilizada ou observada.
Os ensaios pagos desta entrega foram encerrados.

Dados consolidados: [evidências da madrugada](experiments/hybrid-night-results.json).
Resultados negativos e logs detalhados permanecem em `.cache/`; não contêm chaves
ou tokens de sessão nos relatórios entregues.

## Limitações e próximos passos

Não há pendência externa para abrir e revisar os fluxos locais descritos. A revisão
final do produto pelo responsável continua necessária. A validação técnica não
substitui avaliação com estudantes ou revisão científica independente.

As comparações de latência e qualidade usam amostras pequenas e casos sintéticos.
A ablação histórica reduziu chamadas/latência, mas aumentou tokens de entrada;
não é prova de redução universal de custo. Não foram medidos ganhos de aprendizagem.

Intervalos de revisão, critérios de urgência e coeficientes de esforço são heurísticas
versionadas. Percepções, acertos informados e conclusão não comprovam domínio.
Documentos longos podem exigir continuação e conferência de fórmulas/figuras.
Falhas ocasionais do provedor continuam possíveis e são tratadas sem executar ações.

Antes de pesquisa preditiva: revisão de evidências/citações e inferências, estimativas
independentes de esforço, avaliação humana cega e dados longitudinais com consentimento.
Futuros modelos exigem snapshots no instante da previsão, rótulos/horizonte definidos,
separação de estudantes entre treino/teste e avaliação de viés e calibração.
Nenhum treinamento ou resultado preditivo foi simulado.
