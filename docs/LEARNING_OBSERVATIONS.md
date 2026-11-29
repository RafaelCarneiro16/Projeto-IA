# Acompanhamento acadêmico e observações — Etapa 2

A ELEVA distingue cadastro, data declarada de conhecimento, início registrado,
tempo realizado informado, conclusão, percepção de compreensão e resultados de
tentativas. Nenhum deles é apresentado isoladamente como domínio ou diagnóstico.

## Registros e integração

- `LearningDemand` identifica um objetivo. Prévia, confirmação e replanejamento
  compartilham o registro; sessões não aumentam a contagem de demandas.
- Provas/trabalhos cadastrados e planos manuais também registram demandas. Quando
  um plano usa uma avaliação existente como prazo, reaproveita a demanda dessa avaliação.
- `known_on` é opcional e declarada pelo usuário. `registered_at` nunca a substitui.
  O botão Registrar início cria `actual_started_at`; horários planejados não o substituem.
- `ClassReflection` armazena participação e percepções opcionais, conteúdo, dúvidas,
  observações e interesse em revisar. Atualizar uma série preserva aulas com registros;
  excluir a série preserva essas ocorrências como compromissos individuais.
- `ReviewRecommendation` é uma proposta. `ReviewAttempt` registra recuperação,
  explicação, aplicação e, opcionalmente, acertos/tentativas informados. Só uma
  confirmação cria evento, revalidando propriedade, versão, disponibilidade e conflitos.
- Política de revisão em `apps/calendar_app/review_policy.json`: intervalos, duração,
  limiares e teto de propostas pendentes são heurísticas configuráveis. O apoio geral
  à recuperação/prática distribuída vem da evidência revisada ART-001-E1; os estudos
  não validam esses intervalos como ideais para cada pessoa.
- Resultados de exercícios informados prevalecem sobre a simples declaração de
  facilidade ao ajustar o próximo intervalo. Poucas tentativas não sustentam uma
  conclusão forte. A próxima revisão também começa como proposta, nunca evento automático.

## Indicadores reproduzíveis

Minha evolução apresenta uma janela de 90 dias, quantidades de observações e limites.
Urgência inicial conhecida é o denominador da taxa emergencial. Demandas sem essa
classificação permanecem fora dessa taxa. Início próximo do prazo e demandas conhecidas
antes são separados; três observações completas são exigidas para exibir o padrão,
sem rotulá-lo como diagnóstico de procrastinação.

Adiamentos contam mudanças para depois e registros explícitos de adiamento; antecipar
um horário não é adiamento. Conclusão entre resultados informados exclui estados
ainda desconhecidos e mostra quantos estão faltando. Minutos são comparados apenas
nas mesmas atividades com tempo realizado conhecido. Erro de esforço exige o mesmo
conjunto de conteúdos, planejamento concluído e tempos completos; não mede eficácia.

O gráfico mensal conta demandas, com emergenciais informadas em cada linha.
Uma comparação adicional usa atividades agendadas em duas janelas consecutivas de
sete dias: só exibe mudança quando cada janela tem ao menos três resultados
informados; estados desconhecidos ficam fora do denominador. É comparação descritiva,
não teste estatístico. A mesma função serve Minha evolução, Meu Semestre e o contexto
do assistente. Este também recebe os indicadores observados de antecedência e
adiamentos, separados das declarações dos questionários e com suas observações.
Recomendações são exibidas quando o usuário abre as páginas, sem notificações em massa
ou criação automática de atividades. Percepção de baixa compreensão é tratada como relato.

## Preparação para experimentos futuros

`apps/accounts/learning_dataset.py` fornece um extrator interno sem exportação de arquivo
ou envio externo. Exige conta ativa e consentimento acadêmico conferido novamente a
cada chamada; revogar consentimento impede novas extrações. A saída não inclui nomes,
e-mails, texto de objetivos, documentos ou notas livres. Ainda deve ser tratada como
potencialmente identificável em grupos pequenos; não há garantia de anonimização.

Features e outcomes são separados; valores ausentes têm máscara e não são imputados.
Os valores do estado atual não podem ser tratados como histórico disponível antes de
um evento. Antes de modelagem real será necessário congelar snapshots de features no
instante da predição, definir rótulos e horizonte, evitar vazamento temporal, separar
estudantes entre treino/teste, validar consentimento/retenção, analisar tamanho e viés
da amostra, comparar com heurísticas e publicar incerteza/calibração.

Não foi treinado, ajustado ou avaliado nenhum modelo preditivo. Não há amostra suficiente
para afirmar risco individual de atraso, não cumprimento ou ganho de aprendizagem.
Consentimento não é exigido para utilizar a plataforma e não habilita exportação externa.

## Migração de histórico

`manage.py backfill_learning_demands` inspeciona vínculos faltantes; `--apply` os adiciona
com datas reais já registradas. Não cria conhecimento prévio, início, tempo realizado,
urgência retrospectiva nem data de conhecimento. A operação é idempotente e não remove dados.
