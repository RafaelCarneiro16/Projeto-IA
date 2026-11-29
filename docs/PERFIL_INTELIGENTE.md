# Perfil progressivo e rotina — Etapa 1

Atualização posterior: a continuidade foi autorizada em
`specifications/AJUSTES_PERFIL_E_NOVA_AGENDA.md`. Consulte [questionários v2](QUESTIONARIOS_V2.md)
e [nova agenda](AGENDA.md). O restante registra a primeira entrega, incluindo o
questionário antigo de 24 itens e o antigo ponto de aprovação.

Especificação: [pedido integral](specifications/PERFIL_PROGRESSIVO_E_AGENDA.md).
Esta entrega implementa exclusivamente a primeira etapa desse pedido. A nova agenda
e a reformulação do agente principal aguardam autorização posterior.

## Utilização

- Início: `http://127.0.0.1:8000/`. Contas novas entram na plataforma diretamente;
  não há questionário obrigatório após o cadastro.
- Perfil: `/contas/perfil/`, também acessível no menu da conta.
- Avaliação: `/contas/perfil/behavior/`, 24 perguntas em quatro páginas.
  Salve uma página para continuar depois; respostas podem ser alteradas ou removidas.
- Hábitos: `/contas/perfil/habits/`. Campos opcionais, com salvamento parcial.
- Rotina: `/contas/perfil/rotina/`. Configure manualmente ou por conversa.
- Conversa: `/contas/perfil/rotina/eleva/`. Informe os compromissos, esclareça
  os dias/horários ausentes, edite a proposta e confirme explicitamente.
- Contexto acadêmico e objetivos apontam para Meu Semestre e Planos de Estudo.
  Não existem disciplinas, avaliações ou planos duplicados no perfil.
- Minha evolução mostra status de sessões registrados nos últimos 30 dias e
  atualizações do perfil. Não estima tempo realizado ou domínio do conteúdo.

O Início calcula seis etapas com os registros da conta. Cada etapa tem a mesma
participação no indicador de preenchimento (não se trata de um escore comportamental).
Informações básicas de autenticação podem estar completas desde o cadastro.
Hábitos exigem respostas explícitas; os valores numéricos padrão do perfil não
contam como hábitos declarados. Rotina pode ser concluída por compromissos,
disponibilidade informada ou revisão explícita de que não há horários fixos.
Contexto aceita período cadastrado ou nível educacional informado; objetivo aceita
uma descrição ou um plano existente. A seção pode ser adiada por sete dias e
retomada no perfil. Ao completar as etapas, aparece um resumo com dados reais e
estados vazios. A integração mais ampla com a nova agenda pertence à Etapa 2.

## Arquitetura e migrações

Reutilizados: `User`, `StudentProfile`, `StudyStyleAnswer`, `AvailabilityWindow`,
`Event`, `Semester`, `Subject`, `StudyPlan`, `StudyTask`, gateway `providers.complete`,
`Interaction`, `ComponentRun`, `LLMCall`, políticas financeiras e tokens de temas.

- `accounts.0004`: hábitos declarados, descrição autorizada, revisão da rotina,
  adiamento do cadastro; `BehavioralAnswer` apenas para os 12 itens adicionais;
  `ProfileObservation` com origem, versão, data e dados da atualização.
- `accounts.0005`: condições/dificuldades da rotina declaradas pelo usuário.
- `calendar_app.0004`: `RoutineCommitment` (série canônica), `RoutineException`
  (ocorrências removidas), `RoutineDraft` (conversa e proposta editável), vínculo
  opcional entre Event e a série/data de ocorrência, indicador de alteração individual.

Nenhuma migração apaga ou reclassifica registros anteriores. A recorrência é semanal
com dias selecionados e vigência explícita de até 366 dias. A proposta começa com
90 dias apresentados nos campos editáveis; o usuário confirma a vigência.
Sono e outros períodos podem atravessar a meia-noite. Os eventos materializados
são os mesmos exibidos pela agenda e considerados pelo planejador existente.
Não se gera disponibilidade a partir de lacunas.

A confirmação bloqueia a conta e a proposta, verifica a versão e salva a proposta
inteira em transação. Falhas de conflito/validação não deixam metade de uma rotina.
Interpretações são reivindicadas com uma transação curta no rascunho; chamadas de
rede não seguram bloqueios de conta ou de orçamento. Requisições simultâneas não
repetem a consulta. Após interrupção, o rascunho pode ser recuperado sem repetição
automática de chamadas pagas.
Restrições únicas de série/data e exceções previnem duplicação. Duplicatas exatas
ou sobreposições exigem ajuste. Reenvio de uma confirmação não recria eventos.
Editar uma ocorrência pela agenda a protege contra alterações posteriores da série;
remover uma ocorrência gera uma exceção. Editar/excluir a série exige ação explícita.
Na exclusão da série, ocorrências individualmente alteradas são preservadas.

## Interpretação e privacidade

O interpretador local reconhece intervalos como “das 8h às 17h”, dias da semana,
intervalos de dias, finais de semana e categorias usuais. Não supõe os dias ausentes.
Uma resposta complementar resolve os dias ainda não informados; os campos da proposta
sempre oferecem uma alternativa manual completa. Linguagem livre fora desses padrões
pode exigir ajuste ou a opção de IA externa.

A caixa “Usar IA externa” autoriza o envio daquela configuração na ação do usuário;
não habilita provedor, não aumenta orçamento e não inicia consultas no carregamento.
Só é consultada quando a interpretação local está incompleta. Reutiliza o gateway
com esquema próprio e ferramentas desativadas. Registros separados em `routine_setup`
contabilizam tokens, custo, latência e falhas. Apenas as seis últimas mensagens e a
proposta pertinente são enviadas; o perfil inteiro não é enviado. Não há repetição
automática de consultas pagas. A indisponibilidade preserva o fluxo manual.

A conversa fica no rascunho para retomada, até confirmar ou descartar. Após a
confirmação, a conversa e o original são removidos do rascunho. A descrição original
só permanece no perfil com consentimento específico; pode ser apagada desmarcando
a opção. Condições e dificuldades são um campo separado, visível e editável,
salvo ao confirmar. O ledger guarda metadados e consumo, sem copiar a descrição.
O histórico de autorrelatos é privado e não implica consentimento de pesquisa.

Todas as rotas exigem autenticação, POST e CSRF para escrita. A propriedade vem da
sessão. Não há rota para selecionar outro usuário. Páginas pessoais usam no-store.
O módulo interno `profile_data.personalization_context(user, section)` oferece
recuperação por seção com limites de quantidade e proveniência explícita; não
integra automaticamente novos dados ao agente principal nesta etapa.

## Fundamentação e limites científicos

Foram consultados o texto local processado de Dunlosky et al. (2013), especialmente
a introdução sobre condições, características e estratégias, e os dossiês de
evidências já presentes em `apps/assistant/scientific_base/`. Não foram aprovados
novos candidatos científicos nem comprados instrumentos.

As 12 perguntas existentes Q01–Q12 permanecem em `StudyStyleAnswer` com os mesmos
códigos e regras. Os 12 itens B01–B12 são redações próprias da ELEVA: não copiam
instrumentos licenciados e não reivindicam licença ou propriedades de uma escala
validada. A seleção de temas é informada pela literatura; cada pergunta e sua
interpretação individual continuam experimentais.

| Tema / itens próprios | Fonte existente | Utilização permitida e limite |
| --- | --- | --- |
| Início, persistência, autonomia, motivação (B01, B05–B07) | Steel 2007, ART-003 | Investigar dificuldades declaradas. A associação agregada com procrastinação não valida estes itens nem classifica pessoas. Persistência/autonomia/motivação são exploração contextual. |
| Organização, regularidade, estimativa e acompanhamento (B03–B04, B08–B09) | Aeon et al. 2021, ART-004 | Registrar hábitos de gestão do tempo. Não converter associações em causalidade ou coeficientes de duração de sessões. |
| Compreensão e estratégias (B10; Q01–Q03) | Dunlosky et al. 2013, ART-001; Karpicke/Roediger, ART-009 | Perguntar sobre recuperação e revisão. A resposta não comprova aprendizagem nem valida autorrelato como teste de domínio. |
| Próximos passos e retomada (B11–B12) | Gollwitzer/Sheeran 2006, ART-012 | Investigar execução e interrupções; não atribuir ao item o efeito agregado de intervenções se-então. |
| Concentração (B02; Q10–Q11) | Contexto de condições de aprendizagem em ART-001 e prática em ART-011 | Item exploratório de autorrelato. Não há escala de atenção validada ou diagnóstico. |
| Preferências de formato | Pashler et al. 2008, ART-006 | Preferência de uso, sem classificar “estilos de aprendizagem” ou combinar instrução como garantia de eficácia. |

Referências completas/limitações e status de cada evidência estão nos dossiês.
Não há pesos, notas agregadas, faixas clínicas, confiança estatística ou modelo
preditivo. Os resultados exibem respostas reais e a origem `self_report`. A
validação acadêmica dos itens próprios e sua futura conversão em estratégias do
planejador exigem revisão humana. Recomendações científicas existentes não foram
substituídas por novas heurísticas.

## Avaliação local

Arquivos principais: `apps/accounts/profile_views.py`, `profile_forms.py`,
`profile_data.py`, `behavior.py` e modelos/migrações de accounts;
`apps/calendar_app/routine_models.py`, `routine_services.py`, `routine_forms.py`,
`routine_interpreter.py`, `routine_views.py` e migração de calendar_app;
`templates/accounts/`, `templates/core/index.html`, `static/css/profile.css`;
integrações em `apps/core/views.py`, `crud.py`, `context_processors.py`,
`apps/calendar_app/forms.py` e URLs de accounts; testes em
`tests/test_progressive_profile.py`, `tests/test_profile_browser.py` e
`scripts/profile-browser-flow.mjs`. O teste de cadastro existente foi atualizado
para esperar o redirecionamento direto ao Início.

Execute `.venv\Scripts\python.exe manage.py test tests.test_progressive_profile tests.test_accounts --noinput`.
Para Chrome instalado no caminho já usado pelo projeto, defina `RUN_AGENT_BROWSER=1`
e execute `manage.py test tests.test_profile_browser --noinput`.
O navegador usa banco temporário, contas sintéticas explicitamente de teste e
`AGENT_EXTERNAL_CALLS_ENABLED=False`. As capturas ficam em `.cache/profile-*.png`.
Gateway é verificado com resposta controlada em testes, sem afirmar uma validação
real do provedor. Teste pago do novo assistente depende de autorização específica.
