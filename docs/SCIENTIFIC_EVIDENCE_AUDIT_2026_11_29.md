# Auditoria e ampliação das evidências científicas

Em 29/11/2026, o arquivo fornecido `ARTIGOS.zip` foi extraído localmente e seus 14 PDFs foram associados aos 14 artigos existentes. As 428 páginas possuem texto extraível. A curadoria passou de 39 para 96 registros: 57 candidatos novos e os 39 registros anteriores preservados.

Esta entrega amplia os dados científicos e sua rastreabilidade no código. Não implementa o motor de personalização, treinamento do Luna ou novas regras de produção. A especificação dessa evolução está em [Prompt de arquitetura e personalização](specifications/PROMPT_ARQUITETURA_PERSONALIZACAO_ELEVA.md).

## Quantidades e revisão

| Artigo | Anteriores | Novos | Total |
|---|---:|---:|---:|
| ART-001 Dunlosky | 3 | 11 | 14 |
| ART-002 Cepeda | 2 | 4 | 6 |
| ART-003 Steel | 3 | 5 | 8 |
| ART-004 Aeon | 4 | 4 | 8 |
| ART-005 Poropat | 3 | 3 | 6 |
| ART-006 Pashler | 2 | 3 | 5 |
| ART-007 Tabibian | 2 | 4 | 6 |
| ART-008 Hartwig | 4 | 3 | 7 |
| ART-009 Karpicke | 2 | 3 | 5 |
| ART-010 Credé | 4 | 3 | 7 |
| ART-011 Plant | 2 | 3 | 5 |
| ART-012 Gollwitzer | 3 | 5 | 8 |
| ART-013 Metcalfe | 2 | 3 | 5 |
| ART-014 Albulescu | 3 | 3 | 6 |
| **Total** | **39** | **57** | **96** |

Os 57 candidatos novos estão `pendente`. Os dois registros de Aeon anteriormente pendentes continuam nesse estado. Os 37 registros anteriormente validados mantêm seu estado; não houve nova aprovação automática nem validação independente de todas as suas interpretações.

Os 39 IDs anteriores, descrições, referências de página legadas e decisões de aprovação foram preservados. Para todos os 96 registros, acrescentou-se página física e trecho da fonte. Correspondência textual demonstra localização, não qualidade metodológica ou validade de uma recomendação.

A extração abrange o texto de todas as páginas. A curadoria abrange os achados selecionados nas seções citadas, não todos os resultados possíveis dos artigos, suas referências ou suplementos não enviados. Não há quota mínima ou máxima por artigo. A quantidade resultante não mede força científica.

## Rastreabilidade e compatibilidade

Cada artigo contém `fonte_documental` com entrada no ZIP, SHA-256 do arquivo e do PDF, quantidade de páginas e cobertura. Cada evidência contém `rastreabilidade` com páginas físicas iniciadas em 1, trecho normalizado e seu SHA-256. A normalização expande ligaturas, reúne palavras divididas no fim da linha e colapsa espaços; não parafraseia o trecho.

Nos novos registros, `referencia_pagina` usa a página física e `sistema_paginacao` explicita isso. Nas versões anteriores, esse campo pode indicar página editorial ou de manuscrito. Para localizar qualquer trecho deste lote, usar `rastreabilidade.paginas_pdf`; não somar um deslocamento universal. Poropat e Credé foram enviados em versões de repositório/manuscrito, e Karpicke contém capa editorial.

O esquema principal permanece 2.0 com metadados adicionais, compatíveis com o carregador atual. Novos candidatos têm temas, desfecho, lote e revisão pendente. Aplicação pertence às regras, não ao texto da evidência.

O carregador versionado já lê os novos registros, mas `validated_rules_for` continua exigindo evidências e regras aprovadas. As regras existentes não foram alteradas. O catálogo de estratégias e o banco institucional de `ScientificArticle`/`ScientificEvidence` não foram reimportados ou sincronizados nesta entrega. Assim, ampliar os JSONs não significa que o chat já recupere todos os novos achados ou que eles mudem seu planejamento.

Antes de promover candidatos, revisar interpretação, contexto, relação, limitações e sobreposição de fontes. Depois revisar a regra de aplicação e testar sua integração efetiva. Não substituir esse processo por alteração em lote de `pendente` para `validada`.

## O que a ampliação acrescenta

- Condições de aplicação e custos das técnicas, além das classificações gerais de utilidade.
- Limites do espaçamento, da aquisição inicial e da superioridade de intervalos crescentes.
- Associações entre procrastinação, aversividade, impulsividade, organização e distração, sem classificação individual automática.
- Limitações de questionários, efeitos do formato das perguntas e distinção entre preferência e eficácia.
- Diferenças entre executar exercícios e recuperar respostas sem consultar.
- Limitações observacionais e temporais do algoritmo adaptativo avaliado com idiomas.
- Separação entre tempo, conclusão, notas, retenção e bem-estar.
- Variação dos efeitos de planos se-então e limites da generalização de pausas para estudo acadêmico.

## Verificação reproduzível

Na raiz do projeto:

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts\audit_scientific_bundle.py
.\.venv\Scripts\python.exe -X utf8 scripts\audit_scientific_bundle.py --archive C:\Users\Rafael\Downloads\ARTIGOS.zip --json
.\.venv\Scripts\python.exe -X utf8 apps\assistant\scientific_base\validar_base.py
.\.venv\Scripts\python.exe -X utf8 -m unittest tests.test_scientific_provenance -v
.\.venv\Scripts\python.exe -X utf8 manage.py test tests.test_scientific_base --noinput
```

Sem `--archive`, a auditoria confere metadados e integridade interna dos trechos; não declara conferência da fonte. Com o ZIP, compara hashes dos documentos e procura cada trecho nas páginas indicadas. Não escreve no banco, não aprova registros e não chama uma LLM. O validador antigo pode sincronizar status em `regras.json`; conferir seu diff após executá-lo.

A conferência contra o ZIP encontrou os 96 trechos nas páginas registradas. Foram renderizadas e inspecionadas páginas representativas dos 14 artigos; tabelas e paginação exigem especial atenção por causa da extração em colunas. Isso não constitui inspeção visual de todas as 428 páginas.

Na execução desta entrega, passaram os 23 testes combinados de `tests.test_scientific_base` e `tests.test_scientific_provenance`, sem problemas no system check do Django. O validador da base retornou OK e manteve as 13 regras existentes ativas. A comparação dos JSONs com o estado inicial confirmou a preservação dos campos dos 39 registros anteriores; somente a rastreabilidade foi acrescentada a eles. Não houve chamadas pagas, migração, alteração do modelo ou teste de qualidade conversacional do Luna nesta entrega.

Os originais e textos extraídos ficam em `.cache/article-audit/`, fora do versionamento; o ZIP fornecido é a fonte para reprodução. O repositório armazena os achados e trechos de apoio, sem adicionar os PDFs completos. O manifesto `apps/assistant/scientific_base/lote_artigos_2026_11_29.json` resume o lote e as páginas citadas.

## Coordenação com o outro trabalho

O chat “Evoluir o Assistente IA da ELEVA” tinha seu último turno interrompido no momento da inspeção, com alterações em conversa, cartões e agenda. Esta entrega ficou nos JSONs científicos, no auditor independente, nos testes de rastreabilidade e nesta documentação. O prompt consolidado deve ser executado após reconciliar o estado atual daquele trabalho, evitando editar simultaneamente os mesmos arquivos centrais ou testar com migrações concorrentes.
