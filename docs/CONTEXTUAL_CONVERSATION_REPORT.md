# Conversa contextual e diagnóstico — ELEVA

Entrega do novo pedido de 29/11/2026. Escopo:
[conversa contextual](specifications/CONVERSA_CONTEXTUAL.md),
[simulação contínua](specifications/SIMULACAO_CONTINUA.md) e rubrica de diagnóstico
recebida no chat. Alterações locais, sem commit, push ou deploy.

## Resultado

Aplicação em **http://127.0.0.1:8000/**. A arquitetura Django existente foi preservada.
O Luna interpreta; os motores locais estimam esforço e escolhem horários; o backend
valida e executa propostas confirmadas. Modelo, raciocínio e limites de produção
não foram elevados. As interpretações simuladas e reais estão distinguidas abaixo.

- Estado `_flow` persistido: etapa, objetivo, objetivos secundários, perguntas,
  cartão/versionamento e referência da proposta. Perguntas laterais preservam a
  tarefa; substituição/cancelamento explícitos invalidam propostas pendentes sem
  apagar registros salvos. Fatos e origens continuam no contexto existente.
- Cartões de escolha única/múltipla, data, janelas com início/fim, domínio por
  conteúdo e texto. Mensagem livre continua disponível; respostas passam pela mesma
  validação. Cartões antigos não alteram silenciosamente a etapa atual.
- Removidos botões automáticos concorrentes e aviso genérico de perfil na coleta.
  Dispensar o perfil retoma a pergunta ou avança o planejamento local quando possível.
  Dados opcionais e categoria de avaliação não impedem estudar conteúdos até um prazo.
- Materiais selecionados por objetivo; análise anterior disponível ao próximo turno.
  Conteúdos candidatos e limitações são apresentados antes de confirmar escopo.
  Aceitar escopo por cartão/texto não autoriza gravação. Nova análise exige conferência.
- StudyTask representa a ação; DailyGoal vincula o resultado diário à mesma tarefa.
  Meta sem horário não inventa evento. Sessões têm tarefas/metas vinculadas, com
  explicação na prévia. Metas aparecem em Meu dia e tarefas nos planos existentes.
- Proposta conjunta coordena prova, entrega, metas e sessões em transação. O vínculo
  `plan_related` preserva o mesmo plano mesmo quando as descrições do objetivo diferem;
  tarefas explicitamente independentes continuam separadas. Confirmação revalida
  propriedade, referência, versão e conflitos; falha não produz sucesso nem gravação parcial.
- Tarefas sem sessão podem ser editadas/excluídas; progresso pode ser registrado por
  proposta confirmada. Tarefas com sessão/concluídas exigem revisão adequada para
  alterações destrutivas. Correções manuais também sincronizam a data da meta.
- Confirmação natural tem interpretação focada, preservando o backend como executor.
  Correção junto do aceite não confirma. Repetir aceite de algo já salvo informa o
  estado existente sem duplicar entidades. Extração de rotina pode ser separada
  quando a interpretação geral não produz operações válidas.

Migrações aditivas aplicadas: `assistant.0017_interaction_evidence` e
`study_plans.0005_daily_goal`. Dados pessoais reais não foram usados nos ensaios.

## Diagnóstico e evidências

InteractionEvidence registra: entrada/materiais; recuperação e cortes; contexto,
instruções e contrato efetivamente enviados; saída do provedor antes do parse;
interpretação validada; erros de processamento; resposta construída e persistida;
recibo do cliente quando apresentado. O recibo não comprova inspeção visual: isso
é verificado separadamente no navegador e nas capturas.

Evidências são privadas à interação e não são devolvidas pelo histórico HTTP comum.
Credenciais reconhecíveis são removidas. Retenção operacional: sete dias, últimas
50 interações por conversa, até 100 registros por interação e teto por registro;
omissões por tamanho são marcadas. A limpeza ocorre na gravação de evidências.
O ledger financeiro não é apagado. Isso não promete retenção indefinida de dados antigos.

Diagnóstico local, sem API:

```powershell
.venv\Scripts\python.exe manage.py diagnose_interaction ID --user ID_DO_USUARIO
```

Para conteúdo privado, usar explicitamente `--include-evidence --output arquivo.json`.
As evidências completas não são impressas no console. Acesso no comando é restrito
à conta indicada; não encaminhar o arquivo a terceiros sem autorização.

As cinco categorias solicitadas estão na rubrica. Falta de evidência resulta em causa
inconclusiva. `--review revisao.json` aceita análise explícita com categoria, certeza,
interpretação esperada/observada, fundamento, correções e novas verificações. Atribuir
ao modelo exige entrada/saída disponíveis, dados suficientes/claros e verificação de
que o backend preservou a interpretação. Uma resposta não estabelece limitação persistente.

## Causas observadas e correções

| Problema | Categoria e certeza | Correção e resultado |
|---|---|---|
| Resposta salva ausente na tela | 4, alta: leitura das mensagens ocorria antes da consulta final de pendências | Consultar pendências antes das mensagens; teste determinístico da corrida e jornadas Chrome passaram |
| Rotina com intenções corretas de rotina e agenda não chegava ao extrator | 4, alta: condição exigia somente rotina | Aceitar múltiplas intenções e preservar pergunta anterior; rotina final gravou seis séries e 63 ocorrências |
| Confirmação barrada antes de chamar o modelo | 2, alta: reserva 24.448 para limite de 24.000 tokens | Compactar instruções de 11.157 para cerca de 6 mil caracteres e focar confirmação; limite mantido |
| Contrato permitia categoria de evento inválida para recorrência | 2/4, alta: `break` era válido no schema, inválido para rotina | Enum alinhado ao domínio da entidade; validação de conflito/domínio preservada |
| Tipo/campo de cartão incompatíveis | 2, alta: schema permitia combinações que o backend recusava | Variantes estruturadas; seis tipos enviados, persistidos e recarregados no Chrome |
| Aceite de conteúdos reapresentava o mesmo escopo | 2/4, alta: reconhecimento do conteúdo não era aceite de gravação | `scope_decision` separado; PDF final passou de escopo para prévia e gravação |
| Plano composto omitia prova/entrega e pedia horário opcional da lista | 5, moderada: saída já omitia operações, mas instrução também era restritiva | Contrato esclarecido; prévia final incluiu prova, tarefa e sessões, aplicadas juntas |
| Descrições diferentes do mesmo objetivo criavam dois planos | 4, alta: comparação literal de textos | Vínculo estruturado; resultado final conferido com um plano e uma demanda |
| Perguntas por categoria do objetivo/horas opcionais bloqueavam avanço | 5: interpretação/coleta e bloqueio no backend | Objetivo proposto pode resumir tópicos; duração é estimada; dados validados permitem prévia |
| Aceite natural reabria dúvida anterior | 5, moderada: memória da coleta e estado da prévia divergiam | Etapa focada de aceite/correção; navegador real confirmou sete eventos |
| Seleção de documentos causou regressão interna durante a implementação | 4, alta: variável de lista sobrescrita por QuerySet | Variáveis separadas; testes de materiais repetidos e aprovados |

Os testes também detectaram colisão de horários em um dado de preparação e e-mail
duplicado entre contas sintéticas. As preparações foram corrigidas sem remover
validações de conflito, isolamento ou unicidade.

No caso composto, o usuário pediu prova com início/fim, lista com data e preparação
nos horários disponíveis. O Luna recebeu a mensagem completa, data/fuso, contrato
e contexto. Esperava-se `create` da prova e `create_task` da entrega junto do plano.
A saída registrada pediu horário opcional e depois trouxe operações vazias: essa
omissão ocorreu antes do backend. Entretanto, havia instrução restritiva sobre quais
operações propor. Por isso o diagnóstico é misto, não exclusivamente uma limitação
do modelo. Após esclarecer o contrato, corrigir bloqueios de coleta e vincular
entidades por relação estruturada, o mesmo pedido chegou a um único plano/demanda.

Houve interpretações inadequadas pontuais e elas não foram descartadas do diagnóstico.
Não foi demonstrada incapacidade persistente do Luna. Falhas históricas sem entrada/
saída completas continuam inconclusivas; sucesso final tampouco prova confiabilidade universal.

## Verificações executadas

Suíte ampla: **369 testes em 369,916 s, OK, dois opcionais ignorados**, incluindo
seis fluxos Chrome. Depois das últimas correções: **67 testes em 50,032 s, OK**,
com cartões/plano/confirmações no Chrome; **98 testes em 17,227 s, OK**, para contexto,
materiais, planejamento, acompanhamento e orçamento. Último ajuste dos rótulos móveis:
**um teste Chrome em 14,914 s, OK**. Também passaram 15 testes JavaScript, build,
sintaxe, verificações Django/migrações e diff check.

Os opcionais ignorados são o benchmark de 700 páginas e o teste independente de temas
globais; os três temas foram cobertos nas jornadas desta entrega. Cartões verificados
em 1440/390/320 px, três temas, Enter, recarga e consulta das metas. Capturas inspecionadas.

Jornadas finais com Luna real e contas sintéticas, com banco conferido:

| Jornada | Resultado |
|---|---|
| Rotina longa → aceite → confirmação repetida | Seis séries, 63 ocorrências, sem duplicação |
| Plano → pergunta lateral → correção de disponibilidade → aceite | Quatro sessões/tarefas/metas, um plano |
| Meta sem horário → aceite → conclusão confirmada | Uma tarefa/meta concluída; nenhum evento artificial |
| Prova + lista + preparação | Uma prova, sete tarefas, seis metas, um plano e uma demanda |
| PDF sintético → confirmação de escopo → prévia → gravação | Quatro sessões/tarefas/metas; escopo não autorizou gravação |
| Explicação de derivada sem rotina | Resposta direta; nenhum evento, tarefa ou plano |
| Chrome → HTTP → fila/worker → Luna → prévia → aceite natural | Sete eventos gravados |

Simulações adicionais cobrem respostas parciais, objetivo novo/cancelado, materiais
parciais, isolamento, versões antigas, rollback, falha de gravação e retentativas.
Fixtures não são prova da compreensão do Luna nesses casos adicionais. O teste
documental real novo usa PDF sintético curto e não substitui avaliação acadêmica
de PDFs longos, visuais ou contraditórios.

## Custos e estado final

Autorização adicional: **US$ 0,05 acumulados para este pedido**, distinta da autorização
noturna encerrada. Custo registrado: **US$ 0,03667750**, 71 chamadas, 249330 tokens de
entrada e 23489 de saída, sem uso desconhecido. Restam US$ 0,01332250 da autorização.
O total inclui falhas, reproduções e casos finais. É estimativa do ledger pela versão
de preços cadastrada, não reconciliação de fatura.

Teto compartilhado entre contas sob lock; saldo e limites existentes preservados.
Nenhuma compra, mudança de modelo/raciocínio ou redefinição de cota. Ensaios pagos
encerrados: não há conta sintética ativa ou interação experimental inacabada, nem
novas chamadas programadas. O restante do teto não será gasto para preencher orçamento.

Dados: [resultados, casos e custos](experiments/contextual-conversation-results.json).
Entradas/saídas privadas e negativos permanecem no banco da aplicação e em `.cache/`,
sob a retenção descrita. Alterações do workspace preservadas.

## Próximo passo recomendado

1. **Manter o Luna com as etapas corrigidas e revisar esta versão local.** Conferir
   prévia, agenda, tarefas e metas nos casos acima. Revisão visual/testes simulados
   não custam API; novas conversas reais usam os limites normais. Amostra pequena
   e sintética não demonstra eficácia pedagógica ou confiabilidade universal.
2. **Em nova falha, comparar entrada, saída, validação, banco e tela antes de alterar
   o modelo.** Corrigir primeiro recuperação, truncamento ou descarte demonstrados;
   reproduzir a saída como fixture. Verificação local não custa tokens. Truncamento
   só é causa quando se identifica qual dado necessário foi perdido.
3. **Se a saída continuar errada com dados claros, ajustar a menor instrução/contrato
   ou separar a etapa problemática.** Repetir mesmos casos e critérios antes/depois.
   Instrução maior pode elevar tokens; separação pode elevar chamadas/latência, embora
   o contrato focado possa ser menor. Não há garantia universal de redução de custo.
4. **Somente após falha repetida isolada considerar raciocínio suportado ou modelo
   mais capaz naquela etapa, mediante aprovação.** Comparar qualidade, custo e
   latência com os mesmos critérios. Não há justificativa demonstrada para trocar
   o modelo do projeto inteiro nesta entrega.
