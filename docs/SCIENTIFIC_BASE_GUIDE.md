# Como incorporar os artigos científicos

A equipe pode cadastrar, processar, revisar e atualizar artigos sem alterar código.
A base institucional está separada dos PDFs privados. Na atualização de 28/11/2026 foi importado o artigo real de Dunlosky et al. (2013),
com 55 páginas e 150 candidatos a evidência pendentes de revisão. A importação não
aprova evidências. Fixtures continuam restritas ao banco de teste.

O questionário e as regras iniciais fornecidos para a ELEVA estão versionados em
`apps/assistant/scientific_base/`. O diretório contém resumos estruturados e referências,
mas não armazena PDFs. A maioria das evidências e das regras está pendente.
Atualmente, R01, R02, R03, R04, R05, R07, R08, R09, R10, R11, R12 e R13 foram sincronizadas como validadas
porque todas as evidências vinculadas estão validadas; isso não significa que a ação
tenha sido comprovada como eficaz.
R06 foi aprovada manualmente como preferência baseada no foco declarado pelo usuário.
Ela continua no nível `hipotese`: não afirma uma duração ideal cientificamente comprovada.
As evidências ART-008-E1 a E4, ART-001-E1 a E3, ART-002-E1 a E2, ART-003-E1 a E3, ART-004-E1 e E4,
ART-005-E1 a E3, ART-006-E1 a E2, ART-007-E1 a E2, ART-009-E1 a E2, ART-010-E1 a E4,
ART-011-E1 a E2, ART-012-E1 a E3, ART-013-E1 a E2 e ART-014-E1 a E3 foram conferidas nos PDFs Hartwig e Dunlosky (2012),
Dunlosky et al. (2013), Cepeda et al. (2006), Steel (2007), Aeon et al. (2021), Poropat (2009), Pashler et
al. (2008), Tabibian et al. (2019), Karpicke et al. (2009), Credé e Kuncel (2008),
Plant et al. (2005), Gollwitzer e Sheeran (2006), Metcalfe e Kornell (2003) e Albulescu et al. (2022), com páginas registradas;
os PDFs originais não foram incluídos no repositório. O PDF de Poropat é uma versão
de repositório que avisa não ser a cópia final de registro. O agente só aplica uma
adaptação quando a regra e todas as evidências associadas estiverem marcadas
`validada`. Para conferir a integridade da base:

```powershell
.\.venv\Scripts\python.exe apps\assistant\scientific_base\validar_base.py
```

Além de verificar a consistência, esse comando sincroniza os status em
`regras.json`: uma regra passa a `validada` quando todas as evidências vinculadas
estão `validada`; se alguma ficar pendente ou rejeitada, a regra volta a `pendente`.
Regras explicitamente `rejeitada` e regras sem evidências não são aprovadas
automaticamente. Revise as alterações de `regras.json` no diff antes de enviar o PR.

O questionário em **Meu ritmo de estudo** é carregado de `perguntas.json`.
Respostas usam os códigos estáveis de cada opção; perguntas múltiplas preservam
listas de códigos. Respostas do questionário são privadas por conta e não são
enviadas ao provedor de LLM. Quando aplicável, o planejador recebe somente regras
validadas, aplica ações determinísticas suportadas e registra seus IDs e fontes
na proposta. Respostas do questionário anterior são preservadas como histórico,
sem serem convertidas para a nova escala.

## 1. Organizar e cadastrar

Guarde PDFs com texto selecionável, quando possível. Digitalizações podem passar
pelo OCR local; confira o texto reconhecido antes de aprovar qualquer evidência.

No Django Admin, use **Assistente IA → Scientific articles → Adicionar**:

- PDF original, título e referência bibliográfica real são obrigatórios.
- Preencha autores, ano, DOI, URL da fonte, categoria e tags quando disponíveis.
- Não use nomes de artigos ou resultados inventados para preencher campos.
- O limite por mensagem do chat não limita a quantidade de artigos institucionais.
  O limite por arquivo/páginas é configurado na política administrativa.

Para importação em lote, coloque PDFs e um manifesto JSON na mesma pasta:

```json
[
  {
    "file": "artigo.pdf",
    "title": "SUBSTITUIR PELO TÍTULO REAL",
    "citation": "SUBSTITUIR PELA REFERÊNCIA REAL",
    "authors": "SUBSTITUIR PELOS AUTORES",
    "year": null,
    "doi": "",
    "source_url": "",
    "category": "Aprendizagem",
    "tags": ["revisão"]
  }
]
```

O exemplo contém campos a preencher, não representa uma referência científica.
Execute com os metadados reais:

```powershell
.\.venv\Scripts\python.exe manage.py import_scientific_articles CAMINHO\artigos.json
.\.venv\Scripts\python.exe manage.py agent_worker --once
```

O importador aceita somente PDFs dentro da pasta do manifesto. Repetir o mesmo
PDF/título/DOI não duplica o cadastro. O processamento reutiliza conteúdo já
extraído quando apropriado, mas nunca copia aprovações de outro artigo.

## 2. Conferir o processamento

O worker extrai páginas, texto, cabeçalhos e sinais de estrutura. Em digitalizações,
tenta OCR local. O arquivo original fica preservado. A área `extracted` contém
trechos e páginas; advertências identificam conteúdo ilegível ou parcial.

O sistema propõe **trechos literais candidatos** que mencionam aprendizagem,
resultados ou temas relacionados. Isso não é uma conclusão científica nem uma
aprovação automática. Frases podem ser irrelevantes ou incompletas; é obrigatório
avaliar o estudo original e seu contexto.

## 3. Revisar evidências

Abra **Scientific evidence** e filtre por artigo, categoria ou revisão pendente.

1. Compare trecho, página e contexto com o PDF original.
2. Registre a interpretação no campo próprio, separada da citação literal.
3. Confira método, população, limitações e aplicabilidade à ELEVA.
4. Selecione **Aprovada** ou **Rejeitada**. Também existem ações em lote para
   trechos que já foram efetivamente revisados.

O backend impede aprovar um trecho que não corresponda à página extraída.
A administração registra revisor, data e auditoria. Somente evidências aprovadas
entram no RAG; rejeitadas e pendentes não fundamentam respostas.

As evidências aprovadas recebem embeddings multilíngues locais para recuperação
semântica. Não há cobrança OpenAI nem envio do artigo ao fornecedor. Se o modelo
local falhar, a revisão continua disponível e a recuperação lexical permanece
ativa, identificada como tal.

## 4. Associar evidências a regras

Em **Planning rules**, informe nome, evidência aprovada e justificativa.
Parâmetros aceitos:

| Parâmetro | Faixa |
| --- | --- |
| `difficulty_weight` | 0 a 5 |
| `relevance_weight` | 0 a 5 |
| `review_fraction` | 0 a 0,5 |
| `break_minutes` | 0 a 30 |

Exemplo de estrutura, **sem valor científico validado**:

```json
{"difficulty_weight": 1, "relevance_weight": 2, "review_fraction": 0.2, "break_minutes": 5}
```

Não ativar esses números como se tivessem sido demonstrados por um artigo.
A equipe deve justificar a transformação de uma evidência em um parâmetro
operacional e validá-lo. Regras sem evidências continuam identificadas como
heurísticas experimentais.

Alterar uma regra cria uma revisão anterior e incrementa sua versão. As propostas
armazenam parâmetros e referências utilizados. Uma proposta pendente precisa ser
regenerada se regras ou evidências mudarem antes da confirmação.

## 5. Atualizar conhecimento

Editar PDF ou metadados relevantes de um artigo preserva a versão anterior,
o caminho do original, a extração e o estado das evidências em **Article revisions**.
Uma troca de PDF enfileira novo processamento. Aprovações anteriores são revogadas
até nova revisão; regras dependentes deixam de ser utilizadas nesse intervalo.

Para reconstruir embeddings depois de uma atualização do modelo local:

```powershell
.\.venv\Scripts\python.exe manage.py reindex_documents --science
```

Para refazer OCR/extração de documentos privados de uma conta, sem chamar a LLM:

```powershell
.\.venv\Scripts\python.exe manage.py reindex_documents --user ID --force
```

## 6. Efeitos atuais no planejador

As regras validadas só são aplicadas quando o gatilho corresponde às respostas.
Os efeitos operacionais abaixo não devem ser confundidos com parâmetros ou
durações demonstrados como ideais pelos artigos:

- **R01:** reserva os últimos cinco minutos de um bloco final por conteúdo para
  autoteste. Cinco minutos é uma heurística ajustável do produto.
- **R02:** quando acionada, distribui estudo e revisão do mesmo conteúdo em dias
  diferentes sempre que o prazo permite; perto do prazo, pode priorizar concluir
  o conteúdo em vez de manter o espaçamento.
- **R03:** usa a primeira data com disponibilidade dentro do período escolhido;
  não sobrescreve uma data de início definida pelo usuário.
- **R04:** anexa uma intenção “se-então” às sessões. Lembretes são opcionais,
  solicitam permissão do navegador e só funcionam enquanto a página do assistente
  permanece aberta; não há notificação em segundo plano.
- **R05:** ao gerar um novo plano, conteúdos de sessões explicitamente marcadas
  como não cumpridas são priorizados. O progresso cumprido é preservado; a regra
  não marca faltas nem replaneja sozinha.
- **R06:** limita a duração conforme a preferência declarada, sem alegar que esse
  limite seja ideal para todos.
- **R07:** cria eventos visíveis de pausa de cinco minutos apenas entre blocos
  consecutivos quando existe esse intervalo. A duração é uma escolha do produto,
  não um intervalo ideal comprovado.
- **R08:** apresenta uma sugestão opcional de ambiente; a evidência não demonstra
  um efeito específico de afastar o celular.
- **R09:** prioriza janelas mais cedo que já estejam disponíveis, sem garantir
  que horários noturnos serão excluídos.
- **R10:** usa datas e pesos de avaliações vinculadas ao mesmo nome de conteúdo
  quando cadastradas; sem correspondência, recorre à relevância e dificuldade
  informadas.
- **R11–R12:** não escolhe método por rótulo de estilo de aprendizagem nem promete
  notas ou resultados.
- **R13:** mostra etapas somente quando títulos numerados ou listas estruturadas
  são encontrados nos materiais enviados, mantendo fonte e página. Se não há
  estrutura explícita, não inventa etapas.

## 7. Validar academicamente

Depois da importação e aprovação:

1. Definir casos com objetivo, materiais, esforço de referência, disponibilidade,
   prazos e compromissos conhecidos.
2. Fixar versões dos artigos, evidências, regras e modelo antes da comparação.
3. Comparar distribuição igualitária, LLM isolada e agente híbrido usando o mesmo
   caso e recursos. Execuções extensivas da LLM real exigem nova autorização.
4. Usar `evaluate_agent` para cobertura, cobertura ponderada, eficiência do esforço,
   conflitos, sobreposições, prazos, tempo de execução, tokens e custos informados.
5. Fazer avaliação humana cega da clareza, viabilidade e qualidade percebida,
   com rubrica definida antes de ver qual método gerou cada plano.
6. Registrar falhas e revisar parâmetros. Não transformar um teste sintético de
   infraestrutura em uma alegação de eficácia pedagógica.

O avaliador não usa a própria LLM para julgar sua resposta. Resultados de LLM
isolada permanecem `not_run` até fornecer uma execução real e sua procedência.

## Evolução híbrida de 29/11/2026

O catálogo `apps/assistant/strategy_catalog.json` seleciona estratégias segundo a
natureza do conteúdo e mantém o vínculo com ART-001-E1 quando aplicável. Sequência
de entregas de projetos, coeficientes de esforço e classificação de urgência são
heurísticas do produto, identificadas como tal; não são novos resultados de artigos.

`apps/calendar_app/review_policy.json` versiona os intervalos, limiares e limites de
revisão. Recuperação e distribuição têm apoio geral na evidência revisada; os
intervalos específicos não foram validados individualmente. Dificuldade de disciplina
e compreensão são autorrelatos. Acertos informados em número suficiente orientam
o próximo intervalo antes da simples percepção de facilidade.

As regras não foram aprovadas nem calibradas automaticamente a partir dos 150
candidatos de evidência ainda aguardando revisão. Não foi criado modelo preditivo.
Comparação real exploratória e limitações: [Etapa 1](HYBRID_STAGE1_REPORT.md) e
[relatório consolidado](HYBRID_FINAL_REPORT.md).
