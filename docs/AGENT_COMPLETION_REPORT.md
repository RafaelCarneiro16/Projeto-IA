# Conclusão técnica do agente ELEVA

**Entrega posterior, 29/11/2026:** consulte o [relatório das duas etapas híbridas](HYBRID_FINAL_REPORT.md)
e o [progresso vigente](AGENT_PROGRESS.md). As seções abaixo preservam o resultado
histórico de 26/11, inclusive suas autorizações e métricas daquele momento.

Execução local de continuidade em 26/11/2026. Sem commit, push ou deploy.

## Resultado real da API

Uma única requisição autorizada a `gpt-6-luna` foi concluída em 26/11/2026,
22:19, horário de São Paulo. Sem ferramentas, documentos ou retentativas;
limite de saída de 96 tokens.

| Registro real | Valor |
| --- | --- |
| Interação | `3c41c067-990b-436b-83e4-0acca162854f` |
| Status | `succeeded` |
| Tokens de entrada / saída | 182 / 32 |
| Total informado | 214 |
| Custo estimado USD | 0,00003420 |
| Saldo estimado USD | 4,99996580 |
| Disponível antes da margem USD | 4,74996580 |
| Resposta recebida e armazenada | Sim |

O saldo foi atualizado pelo gateway e fica disponível no painel administrativo.
O preço usado foi a versão `2026-11-26-standard-usd-v2`. O valor é estimado,
não uma consulta ao faturamento oficial. A chave não foi exibida nem registrada.
**AGENT_EXTERNAL_CALLS_ENABLED permanece False.** Não há autorização para repetir
esse teste ou executar avaliações extensivas com créditos reais.

## Funcionalidades concluídas ou aprimoradas

- Extração local, renderização e OCR de PDFs digitalizados; método, páginas
  recuperadas, páginas ainda ilegíveis, progresso e advertências são registrados.
- Subprocessos PDF/OCR têm timeout, limites de descompressão e memória; no Windows,
  um Job Object também encerra processos filhos se o processamento for interrompido.
- Busca semântica multilíngue neural em CPU com vetores locais de 384 dimensões,
  combinada com recuperação lexical. Modelo público ONNX quantizado, sem API paga.
- Fragmentos longos são divididos antes de gerar embeddings e depois agregados;
  evita interpretar apenas o início por truncamento silencioso do modelo.
- Índices e recuperação respeitam conta/conversa; o cache privado não reutiliza
  conteúdo de outra conta. Histórico, documentos e evidências continuam separados.
- Reutilização de extrações, embeddings e resultados de busca; fallback lexical
  explícito se o modelo local estiver indisponível.
- Agrupamentos de assuntos, redundâncias, possíveis pré-requisitos e sinais de
  complexidade/exercícios. São candidatos experimentais, sujeitos à revisão.
- Cadastro/importação de artigos, bibliografia estruturada, categorias, tags,
  extração de candidatos literais, aprovação/rejeição humana e busca de evidências.
- Histórico de versões de artigos e regras; mudança de fonte revoga aprovações.
- Coleta local mais natural de objetivos, conteúdos, datas e disponibilidade;
  informações conhecidas não são solicitadas novamente sem necessidade.
- Interpretação estruturada complementar pela LLM, preparada com spans de origem
  e confirmação do usuário, testada com fixtures. Sem chamadas pagas adicionais.
- Planejamento considera preferências, esforço, progresso, dependências, materiais,
  eventos, disponibilidade declarada e horário da avaliação quando identificado.
- Formulário de ajuste de dificuldade, relevância, conhecimento prévio, conceitos,
  exercícios e pré-requisitos; alterações sempre voltam à prévia.
- Confirmação revalida disponibilidade, conflitos, regras e fontes vigentes;
  replanejamento preserva atividades cumpridas/passadas e não duplica eventos.
- Painel apresenta consumo por conta, interação e componente, tempos locais,
  compras, saldo, reservas, alertas, erros e estado da base científica.
- Modelo pode ser escolhido na política administrativa, sujeito à lista permitida
  e à existência de preços. A configuração entregue continua usando `gpt-6-luna`.
- Avaliador independente com orçamento igualitário, cobertura válida, eficiência
  do esforço e detecção de conflitos, sobreposições e violações de prazo.

## Arquivos e decisões relevantes

| Área | Arquivos principais |
| --- | --- |
| OCR e segurança de processamento | `pdf_extract.py`, `ocr.py`, `ocr_windows.ps1`, `process_limits.py` |
| Semântica, agrupamento e RAG | `semantic.py`, `knowledge.py`, `documents.py` |
| Conversa e planejamento | `facts.py`, `orchestrator.py`, `planning.py`, `actions.py` |
| Ciência, versões e importação | `science.py`, `models.py`, `admin.py`, `import_scientific_articles.py` |
| Operação e monitoramento | `agent_worker.py`, `reindex_documents.py`, `monitoring.py`, `dashboard.py` |
| Interface | `static/js/assistant.js`, `templates/assistant/` |
| Testes | `test_agent_continuity.py`, `agent_fixtures.py`, `test_agent_browser.py`, testes financeiros existentes |

Os arquivos Python acima ficam em `apps/assistant/`, exceto comandos de gestão
em `apps/assistant/management/commands/`. Migrações aditivas `0005` a `0009`
foram aplicadas. Dependências diretas novas: Pillow, pypdfium2 e FastEmbed;
`requirements.txt` fixa também dependências transitivas, preservando o Django.

Não foram introduzidos Celery, Redis, uma segunda aplicação ou acesso de escrita
pela LLM. A fila existente no PostgreSQL e os serviços Django foram reutilizados.
O OCR usa o idioma pt-BR já instalado no Windows. A busca neural usa pesos públicos
baixados uma vez; documentos e consultas permanecem locais durante a inferência.

## Validação técnica

As verificações usam banco PostgreSQL temporário e materiais explicitamente
sintéticos. Nenhuma fixture ou evidência sintética foi cadastrada na base real.

- Suíte completa final: **173 testes Python aprovados**, em **89,579 segundos**,
  sem skips, incluindo navegador, OCR, semântica e o benchmark de 700 páginas.
- **14 testes JavaScript aprovados**, build CSS, sintaxe JS, checks Django,
  migrações e integridade das dependências aprovados.
- OCR real recuperou o texto de uma página digitalizada sintética em português.
- Busca neural distinguiu frases semanticamente próximas sem depender de palavras
  idênticas; testes confirmaram isolamento e exclusão de evidências não aprovadas.
- Cenário de **10 PDFs × 70 páginas = 700 páginas** processado integralmente;
  primeira execução medida em **26,144 segundos**, com **zero chamadas externas**.
  O tempo é de um cenário sintético específico, não garantia para PDFs reais.
- Navegador headless validou upload, processamento assíncrono, fontes, ajustes,
  prévia, confirmação e eventos efetivamente persistidos no banco de teste.
- Capturas de desktop/mobile/admin em `.cache/agent-*.png`; ausência de overflow
  horizontal a 390 px e de exceções de runtime é verificada pelo teste.
- Testes cobrem cotas, orçamento cumulativo, concorrência, confirmação idempotente,
  CSRF, arquivos incompatíveis, OCR incompleto, cache, regras alteradas após prévia
  e falhas de modelo local/fornecedor.

A execução final e as correções ficam registradas em
[AGENT_PROGRESS.md](AGENT_PROGRESS.md).

## Limites e pendências reais

- A base científica institucional contém **zero artigos reais**. Heurísticas e
  estimativas não são apresentadas como fórmulas cientificamente validadas.
- OCR não garante reconhecimento de manuscritos, tabelas complexas ou fórmulas.
  Embeddings e agrupamentos não equivalem a compreensão integral de diagramas;
  casos incompletos exigem revisão ou interpretação complementar autorizada.
- Datas/regras de editais só são consideradas oficiais se sustentadas pelas fontes
  fornecidas. Não foi criado monitor automático de editais ou banco de questões.
- A coleta local reconhece padrões úteis, mas não interpreta toda linguagem humana.
  O formulário e a camada LLM estruturada cobrem ajustes explícitos e ambiguidades.
- Limites operacionais: 180 dias/500 sessões por proposta, até 200 páginas/PDF
  inicialmente, até 100 páginas candidatas ao OCR por arquivo e seleção limitada
  de trechos. Tudo isso deve ser considerado em casos fora do cenário testado.
- Não houve teste extensivo de qualidade com a LLM real, treinamento de ML
  comportamental, estudo pedagógico ou experimento definitivo.
- A aplicação foi validada localmente. Publicação exige operação de hospedagem,
  supervisão de processos, retenção privada e teste de carga no destino escolhido.

Não há bloqueio técnico local que dependa dos artigos para cadastrar/processar
materiais ou demonstrar o fluxo do agente. A fundamentação e calibração científica,
por sua natureza, aguardam os materiais e a revisão da equipe.

## Executar e continuar

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate --noinput
.\.venv\Scripts\python.exe manage.py prepare_semantic_model
npm run build
```

Em terminais separados: `manage.py runserver` e `manage.py agent_worker`, usando
o Python do ambiente virtual. O script `scripts/run-eleva.ps1` reúne os processos
de desenvolvimento. Manter a trava de chamadas pagas em False durante testes.

Guias: [agente](AGENT.md), [base científica](SCIENTIFIC_BASE_GUIDE.md),
[OpenAI e orçamento](OPENAI_ACTIVATION.md).

Próximos passos da equipe: fornecer artigos reais, importar/processar, revisar e
aprovar evidências, calibrar heurísticas, definir rubricas cegas, executar os
experimentos e autorizar separadamente testes extensivos da LLM.

Referências de implementação: [OCR nativo do Windows](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr.ocrengine),
[modelos locais FastEmbed](https://qdrant.github.io/fastembed/examples/Supported_Models/).
