# Agente ELEVA — checkpoint de continuidade

Atualizado em 26/11/2026, fuso America/Sao_Paulo. Alterações locais, sem commit,
push ou deploy. Guias: [relatório técnico](AGENT_COMPLETION_REPORT.md),
[base científica](SCIENTIFIC_BASE_GUIDE.md), [OpenAI](OPENAI_ACTIVATION.md).

## Estado atual

Implementação técnica local concluída, integrada e testada dentro dos limites
documentados. A validação científica e os experimentos definitivos aguardam
artigos reais e revisão humana. A execução final de regressão é registrada abaixo.

## Única chamada real autorizada — concluída, não repetir

- `gpt-6-luna`, 26/11/2026 às 22:19, sem ferramentas/documentos, teto de 96 tokens.
- Interação `3c41c067-990b-436b-83e4-0acca162854f`; status `succeeded`.
- Entrada 182, saída 32, total 214 tokens informados pela API.
- Custo estimado US$ 0,00003420; saldo estimado US$ 4,99996580.
- Disponível para novas chamadas, descontada a margem: US$ 4,74996580.
- **AGENT_EXTERNAL_CALLS_ENABLED=False**. A autorização inicial foi utilizada;
  novas chamadas ou testes extensivos precisam de nova autorização explícita.
- Recibo local: `.cache/initial-real-probe-attempt.json`. Não contém a chave.

## Funcionalidades concluídas

| Etapa | Implementação e evidência técnica |
| --- | --- |
| Diagnóstico/arquitetura | Django/PostgreSQL preservados; serviços em `apps/assistant`, sem troca de stack |
| Fundação | Orquestração seletiva, intenções, escopo, contexto incremental e logs por interação/componente |
| LLM | Responses API, schemas, ferramenta permitida de leitura, sugestões estruturadas a confirmar, mock identificado e teste real único |
| Finanças | Créditos cumulativos imutáveis, US$ 5 iniciais, teto US$ 4,75, margem US$ 0,25, reservas concorrentes, alertas e compras manuais |
| Documentos | Até dez PDFs por mensagem, múltiplas mensagens, worker, extração, OCR, páginas, progresso, cache, limites de tempo/memória |
| Semântica | Modelo neural multilíngue ONNX em CPU, embeddings locais, recuperação híbrida, cache e fallback lexical explícito |
| Análise local | Agrupamentos, redundâncias, possíveis dependências e estimativas experimentais de complexidade/esforço |
| Ciência | Cadastro/importação, bibliografia, tags, categorias, candidatos literais, aprovação/rejeição, rastreabilidade e versões |
| Planejamento | Objetivo/prazo/disponibilidade/conteúdos obrigatórios, perfil, eventos, preferências, esforço, dependências, revisões e limitações |
| Chat/calendário | Histórico privado, fontes, ajuste de dificuldade/conhecimento, prévia, confirmação explícita, cancelamento e replanejamento |
| Administração | Tokens/custos por usuário/mensagem/componente, tempos, saldo, alertas, limites, modelo, ciência e auditoria |
| Avaliação | Baseline igualitário, avaliador independente de cobertura/eficiência/conflitos/prazos e importação de resultados LLM reais |

## Decisões relevantes

- Algoritmos locais tomam decisões estruturadas. A LLM não escreve no banco.
- Nenhum horário é inferido como disponível só por estar livre no calendário.
- Propostas não alteram eventos. Confirmação revalida proprietário, disponibilidade,
  conflitos, parâmetros e referências. Mudanças posteriores exigem nova prévia.
- OCR usa pt-BR do Windows neste ambiente; Linux pode usar Tesseract por/eng.
- Embeddings usam `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`,
  pesos ONNX quantizados públicos, revisão `faf4aa4225822f3b…`, 384 dimensões.
  O runtime usa somente arquivos locais, sem enviar documentos/consultas para APIs.
- Fragmentos são segmentados antes de embeddings, evitando truncamento do início.
- Evidências candidatas são literais e não aprovadas. Nunca viram ciência por
  inferência automática. Mudança de fonte revoga aprovações e preserva versões.
- Sem evidências institucionais, o plano informa que usa heurísticas provisórias.
- Reservas e custos de todos os meses permanecem comprometidos; excluir conversa
  não pode apagar chamadas e recompor saldo. Não existe recarga automática.
- PDFs são dados não confiáveis; OCR e parser não executam instruções do material.
  Job Object/limites do SO protegem memória e encerramento dos filhos do parser.

## Testes e resultados

- **Suíte completa final: 173 testes Python aprovados em 89,579 segundos**, sem
  skips, com navegador e benchmark de 700 páginas habilitados.
- Execuções intermediárias e direcionadas identificaram/corrigiram problemas antes
  da regressão final; nenhum teste utiliza créditos reais.
- **14 testes JavaScript aprovados**. Build CSS, sintaxe JS, `pip check`, checks
  Django e `makemigrations --check --dry-run` aprovados.
- OCR real em PDF digitalizado sintético recuperou texto em português.
- Busca neural sem palavras idênticas, isolamento privado, fallback, cache,
  revisão, rejeição, versões e alterações de regras após prévia testados.
- **10 PDFs × 70 páginas = 700 páginas** sintéticas processadas integralmente.
  Primeira medição: 26,144 s; zero chamadas externas. Não é experimento pedagógico.
- Navegador headless: upload → worker → fontes → ajuste de dificuldade → prévia
  → confirmação → eventos no PostgreSQL temporário. Desktop/mobile/admin
  inspecionados; teste detecta erros de runtime e overflow horizontal a 390 px.
- Migrações aditivas `0005` a `0009` aplicadas; dependências diretas novas:
  pypdfium2, Pillow, FastEmbed. Lock Python atualizado sem trocar Django.
- Worker local atualizado (um único processo, PID atual em `.cache/agent-worker.pid`).
- Backup local de todo o estado, inclusive a única chamada financeira, em
  `.postgres/agent-complete-*.dump`. A base real contém zero artigos científicos.

Logs locais: `.cache/agent-delivery-tests.log`, `.cache/agent-complete-final-tests.log`,
`.cache/agent-continuity-final-focused.log`, `.cache/document-benchmark.json`.
Capturas: `.cache/agent-desktop.png`, `agent-mobile.png`, `agent-dashboard.png`.

## Erros corrigidos nesta continuidade

- Trava habilitada apenas no processo da chamada inicial, sem expor a chave ou
  ativar gastos contínuos. Erros de modelo indisponível agora têm diagnóstico seguro.
- Política PowerShell impedia o helper OCR: execução restrita ao processo do helper,
  sem mudar configurações permanentes do Windows.
- Ambiguidades locais de horários e coleta repetida: parser ampliado e dados
  pendentes persistidos; horários inválidos são recusados em vez de inventados.
- Cálculo do baseline preenchia tempo excedente: passou a distribuir o mesmo
  orçamento de estudo; cobertura desconsidera sessões inválidas ou conflitantes.
- Falha de embeddings não impede revisão científica ou recuperação lexical.
- Fonte/regra alterada após prévia impede confirmação desatualizada.
- Arquivos iguais reaproveitam extração e vetores dentro do limite privado da conta.

## Limitações e pendências externas

1. Equipe: disponibilizar artigos reais e metadados verificáveis.
2. Equipe: importar/processar e revisar/aprovar evidências reais no admin.
3. Responsáveis acadêmicos: calibrar e validar heurísticas, definir rubricas cegas,
   estimativas independentes de esforço e casos representativos.
4. Executar experimentos definitivos; autorizar separadamente avaliações extensivas
   da LLM real. Nenhum resultado científico foi inventado.

Limites normais do sistema, não alegações de cobertura completa:

- OCR não garante manuscritos, tabelas, fórmulas ou diagramas; sinais visuais e
  páginas ilegíveis exigem revisão. Busca semântica não equivale a leitura integral.
- Coleta local cobre padrões úteis; linguagem ambígua passa pelo formulário ou
  sugestões estruturadas. Qualidade da LLM além da conectividade não foi medida.
- 180 dias/500 sessões por proposta; limites configurados de arquivo/páginas,
  OCR e seleção de trechos protegem recursos.
- Monitor de editais, banco de questões e ML comportamental são escopo futuro
  expressamente excluído na especificação original.
- Publicação exige infraestrutura de hospedagem, supervisão e retenção privada
  no destino. Nenhum deploy foi solicitado ou realizado.

## Como retomar

1. Conferir este checkpoint e o relatório; não repetir o teste OpenAI inicial.
2. Manter a trava financeira False enquanto desenvolver/testar.
3. Seguir `SCIENTIFIC_BASE_GUIDE.md` quando chegarem os artigos, sem alterar código.
4. Rodar worker e reindexação local quando necessário; repetir testes direcionados
   após mudanças e a suíte completa antes de uma entrega.
5. Só mudar regras para “fundamentadas” após evidências reais aprovadas e validação.
